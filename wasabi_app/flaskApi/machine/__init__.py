import typing
import copy
import json
import time
import asyncio
import math
import inspect
import RPi.GPIO as pio
import threading
from dataclasses import asdict
from .containers import Plate, Fixture
from .method_library_class import MethodLibrary
from ..db import get_db
from .kinematics import solve_5bar_FK, solve_5bar_IK, Vec2d, Vec3d, Vec2d_Ang
from . import coms as slib
from .coms import packet
from .coms import codex
from .utils import get_solution, get_pump_id
from .liq_handling_types import liq_handling_data, Solution, Solution_Mix, Solution_Reservoir


class Machine:
    pass


class Kinematic_State:
    def __init__(self,
                 cartesian_position: Vec3d = Vec3d([0, 0, 0]),
                 angular_position: Vec2d_Ang | None = None):
        self.iksolved = angular_position is None
        self.fksolved = cartesian_position.x != 0 or cartesian_position.y != 0
        self.angular_position = angular_position
        self.position = cartesian_position

    def __repr__(self):
        return f"""{self.position.x}, {self.position.y}, {self.position.z}
                   {math.degrees(self.angular_position.a)},{math.degrees(self.angular_position.b)}
                   """

    def __add__(self, other):
        if isinstance(other, Vec3d):
            new = Kinematic_State(self.position + other)
            return new
        elif isinstance(other, list):
            new = Kinematic_State(Vec3d(other) + self.position)
            return new
        else:
            return NotImplemented

    def __sub__(self, other):
        if isinstance(other, Vec3d):
            new = Kinematic_State(self.position - other)
            return new
        elif isinstance(other, list):
            new = Kinematic_State(self.position - Vec3d(other))
            return new
        else:
            return NotImplemented

    def __mul__(self, other):
        return NotImplemented


class Machine:
    def __init__(self, settings_path, method_library):
        self.got_home_complete = threading.Event()
        self.move_complete = threading.Event()
        self.got_packet = threading.Event()
        self.new_message_available = threading.Event()
        self.state_update_available = threading.Event()
        self.messages_received = []

        self.settings_path = settings_path
        self._current_position = Kinematic_State()
        self._current_container_name = "waste"
        self.home_offset = Kinematic_State()
        self.aspiration_depth_offset = -12

        self.methods: MethodLibrary = method_library
        self.methods.machine = self

        self.fixture_name: str | None = None
        self.fixture: Fixture | None = None
        self.set_fixture("std_fixture")

        self.position_known = False
        self.in_simulation = False
        self.simulation_resource_accumulator = []
        self.coms: slib.ComsChannel

        self.pump_count = len(self.settings()["machine"]["motors"]["pumps"])

        self.pump_map: list[Solution] = [
            Solution(name=f"pump {i} contents")
            for i in range(0, self.pump_count)]

        self.pump_lines = [[] for i in range(self.pump_count)]

        self.hw_init()

        self.add_default_responses()
        self.serial_coms_thread = threading.Thread(
            target=self.coms.init_coms_handler_loop, daemon=True)
        self.serial_coms_thread.start()

    @property
    def current_position(self) -> Kinematic_State:
        return self._current_position

    @current_position.setter
    def current_position(self, value: Kinematic_State):
        self._current_position = value
        if not self.in_simulation:
            self.state_update_available.set()

    @property
    def current_container_name(self) -> str:
        return self._current_container_name

    @current_container_name.setter
    def current_container_name(self, name):
        self._current_container_name = name
        if not self.in_simulation:
            self.state_update_available.set()

    @property
    def current_container(self) -> Solution_Mix:
        if self.current_container_name == "waste":
            return Solution_Mix()
        out = self.fixture.get_named_container(self.current_container_name)
        if out is None:
            if self.in_simulation:
                self.fixture.add_named_container(
                    self.current_container_name, self.current_position)
                out = self.fixture.get_named_container(
                    self.current_container_name)
        return out

    def set_fixture(self, name, plate_name="standard 96"):
        settings = self.settings()
        self.fixture_name = name
        self.fixture = Fixture(
            settings["fixtures"]["std_plate_fixture"],
            settings["plates"]["standard 96"])
        self.state_update_available.set()

    def set_plate(self, name):
        self.fixture.plate = Plate(self.settings()["plates"][name])
        self.state_update_available.set()

    def get_state_data(self):
        return {
            "absolute_position": self.current_position.position.axes,
            "current_container": self.current_container_name,
            "pump_map": [asdict(solution) for solution in self.pump_map],
            "current_fixture": self.fixture_name,
        }

    def save_mutables(self):
        self.saved = {
            "position": copy.deepcopy(self.current_position),
            "fixture": copy.deepcopy(self.fixture),
            "pumps": copy.deepcopy(self.pump_map),
            "lines": copy.deepcopy(self.pump_lines),
        }

    def restore_mutables(self):
        self.current_position = self.saved["position"]
        self.fixture = self.saved["fixture"]
        self.pump_map = self.saved["pumps"]
        self.pump_lines = self.saved["lines"]

    def add_default_responses(self):
        def move_response(context: slib.Loopctx):
            self.move_complete.set()

        def homing_response(context: slib.Loopctx):
            mot_position = context.current_packet.get_int_argvec()
            self.current_position = self.from_steps(*mot_position)
            self.position_known = True
            self.got_home_complete.set()

        def notify_message(ctx: slib.Loopctx):
            self.messages_received.append(f"{ctx.current_packet}")
            self.new_message_available.set()

        self.coms.add_response(
            "message_notifier", lambda ctx: True,
            notify_message
        )

        self.coms.add_response(
            "homing_response", slib.code_dependent_true(slib.codex.HOME),
            homing_response
        )

        self.coms.add_response(
            "move_confirm", slib.code_dependent_true(slib.codex.MOVE),
            move_response
        )

    def hw_init(self):
        pi3b_pins = self.settings()["machine"]["pins"]["on_3b_server_board"]
        pico_reset_pin = pi3b_pins["pico_reset_pin"]
        stage_enable_pin = pi3b_pins["stage_enable_pin"]
        pump_ms1 = pi3b_pins["pump_ms1"]
        pump_ms2 = pi3b_pins["pump_ms2"]

        motor_settings = self.settings()["machine"]["motors"]

        pump_stp_per_rev = motor_settings["common_settings"]["pump_steps_per_revolution"]

        pump_ms_state_dict = {
            200: (0, 0),
            400: (1, 0),
            800: (0, 1),
            1600: (1, 1)
        }

        pump_ms_pinstate = pump_ms_state_dict[pump_stp_per_rev]
        self.coms = slib.ComsChannel(self.settings_path, timeout=3)

        # reboot the pico
        pio.setmode(pio.BCM)
        pio.setup(pico_reset_pin, pio.OUT)
        pio.setup(stage_enable_pin, pio.OUT)
        pio.setup(pump_ms1, pio.OUT)
        pio.setup(pump_ms2, pio.OUT)

        pio.output(pump_ms1, pump_ms_pinstate[0])
        pio.output(pump_ms2, pump_ms_pinstate[1])
        pio.output(stage_enable_pin, pio.HIGH)

        pio.output(pico_reset_pin, pio.LOW)
        time.sleep(0.1)
        pio.output(pico_reset_pin, pio.HIGH)
        time.sleep(0.1)

    def settings(self):
        with open(self.settings_path, "r") as conf:
            settings = json.load(conf)
            return settings

    def get_pos_FK(self, target: Kinematic_State) -> Kinematic_State:
        solved = solve_5bar_FK(self.settings(), target.angular_position)
        output_position = Vec3d([*solved.axes, target.position.z])
        output = Kinematic_State(output_position, target.angular_position)
        return output

    def get_pos_IK(self, target: Kinematic_State) -> Kinematic_State:
        angular_target = solve_5bar_IK(
            self.settings(), target.position)
        output = Kinematic_State(target.position, angular_target)
        return output

    def to_steps(self, pos: Kinematic_State) -> Vec3d:
        mach = self.settings()["machine"]
        spr = mach["motors"]["common_settings"]["kinematic_steps_per_revolution"]
        pitch = mach["machineDimensions"]["z_screw_pitch"]
        a_steps_per_rad = spr / (2 * math.pi)
        b_steps_per_rad = spr / (2 * math.pi)
        z_steps_per_mm = spr / pitch

        out = Vec3d([0, 0, 0])
        out.axes[codex.A_MOTOR] = math.ceil(
            pos.angular_position.a * a_steps_per_rad)
        out.axes[codex.B_MOTOR] = math.ceil(
            pos.angular_position.b * b_steps_per_rad)
        out.axes[codex.Z_MOTOR] = math.ceil(
            pos.position.z * z_steps_per_mm)
        return out

    def from_steps(self, a, b, z) -> Kinematic_State:
        mach = self.settings()["machine"]
        spr = mach["motors"]["common_settings"]["kinematic_steps_per_revolution"]
        pitch = mach["machineDimensions"]["z_screw_pitch"]
        a_steps_per_rad = spr / (2 * math.pi)
        b_steps_per_rad = spr / (2 * math.pi)
        z_steps_per_mm = spr / pitch
        given_pos = Kinematic_State(
            Vec3d([0, 0, z / z_steps_per_mm]),
            Vec2d_Ang([a / a_steps_per_rad, b / b_steps_per_rad])
        )
        given_pos = self.get_pos_FK(given_pos)
        return given_pos

    def goto_pos(self, pos: Kinematic_State | Vec3d) -> None:
        if type(pos) is Vec3d:
            pos = Kinematic_State(pos)
        if self.current_position == pos:
            return
        self.move_complete.clear()
        if not self.position_known:
            return
        if self.in_simulation:
            self.current_position = pos
        else:
            pos = self.get_pos_IK(pos)
            steps = self.to_steps(pos)
            mot_settings = self.settings()["machine"]["motors"]

            amove = slib.packet.MoveEntity(
                codex.A_MOTOR,
                codex.TRAPEZOIDAL,
                codex.ABSOLUTE,
                steps.axes[codex.A_MOTOR],
                mot_settings["common_settings"]["arms_angular_max_velocity"],
                mot_settings["common_settings"]["arms_angular_accel"]

            )
            bmove = slib.packet.MoveEntity(
                codex.B_MOTOR,
                codex.TRAPEZOIDAL,
                codex.ABSOLUTE,
                steps.axes[codex.B_MOTOR],
                mot_settings["common_settings"]["arms_angular_max_velocity"],
                mot_settings["common_settings"]["arms_angular_accel"]

            )
            zmove = slib.packet.MoveEntity(
                codex.Z_MOTOR,
                codex.TRAPEZOIDAL,
                codex.ABSOLUTE,
                steps.axes[codex.Z_MOTOR],
                mot_settings["common_settings"]["z_max_angular_velocity"],
                mot_settings["common_settings"]["z_angular_accel"]

            )

            if self.current_position.position.z < pos.position.z:
                self.coms.queue_packet(packet.move_packet([zmove]))
                self.coms.queue_packet(packet.move_packet([amove, bmove]))
            else:
                self.coms.queue_packet(packet.move_packet([amove, bmove]))
                self.coms.queue_packet(packet.move_packet([zmove]))
        self.current_position = pos

    def stall_for_confirm(self, confirm_prompt_message):
        if not self.in_simulation:
            input(f"{confirm_prompt_message}")

    def record_needed_resource(self, data):
        found_identical = False

        for record in self.simulation_resource_accumulator:
            found_identical = data == record
            if found_identical:
                break
        if not found_identical:
            self.simulation_resource_accumulator.append(data)

    def goto_named(self, target_name: str | None = None):
        if self.in_simulation:
            self.record_needed_resource(
                {"type": "named_container", "name": target_name})

        print(f"got goto {target_name}")
        if target_name in self.fixture.names:
            target_pos = self.fixture.get_named_position(target_name)
            self.goto_pos(target_pos)
            self.current_container_name = target_name
            return

    def goto_well(self, wellid: str):
        if wellid is None and self.in_simulation:
            return
        if self.in_simulation:
            self.record_needed_resource(
                {"type": "well", "wellid": wellid})

        target_pos = Kinematic_State(self.fixture.get_named_position(wellid))
        self.current_container_name = wellid
        self.goto_pos(target_pos)

    def vto_steps(self, pumpid, vol):
        settings = self.settings()["machine"]["motors"]
        pump = settings["pumps"][pumpid]
        common = settings["common_settings"]
        rad_per_step = 2 * math.pi / common["pump_steps_per_revolution"]
        ul_per_step = pump["ul_per_rad"] * rad_per_step
        return round(pump["compensation_factor"] * vol / ul_per_step)

    def group_dispense(self, volumes: list[liq_handling_data]):
        self.move_complete.clear()
        move_data = []
        retract_move_data = []
        for liq_data in volumes:
            if liq_data.volume == 0:
                continue

            if self.in_simulation:
                if liq_data.not_found:
                    for pumpid in range(self.pump_count):
                        if self.pump_map[pumpid].name == "unknown_solution":
                            liq_data.pumpid = pumpid
                            self.pump_map[pumpid] = liq_data.solution
                            liq_data.not_found = False
                            break
                else:
                    raise ValueError(f"missing solution!: {liq_data}")

                self.record_needed_resource(
                    {"type": "solution", "name": liq_data.solution})
                self.record_needed_resource(
                    {"type": "pump", "id": liq_data.pumpid})

            # simulation / audit-trail handling
            target_line = self.pump_lines[liq_data.pumpid]
            if liq_data.volume > 0:
                end_of_line_solution: Solution_Mix | Solution_Reservoir = None
                if len(target_line) == 0:
                    end_of_line_solution = Solution_Reservoir(
                        self.pump_map[liq_data.pumpid])
                released_volume = end_of_line_solution.release(
                    liq_data.volume)
                self.current_container.gain(released_volume)
                if end_of_line_solution.is_empty:
                    target_line.pop()
            else:
                airgap = Solution(name="air_gap")
                target_line.append(
                    Solution_Mix(from_tuples=[(airgap, 0)])
                )

            if not self.in_simulation:
                pump = self.settings()[
                    "machine"]["motors"]["pumps"][liq_data.pumpid]
                disp_step_total = self.vto_steps(liq_data.pumpid,
                                                 pump["droplet_vol_ul"] +
                                                 pump["airgap_vol_ul"] +
                                                 liq_data.volume)

                flow_rate = pump["ang_v_max"]
                if liq_data.flow_rate_override != 0:
                    flow_rate = liq_data.flow_rate_override

                move_data.append(packet.MoveEntity(
                    codex.PUMP(liq_data.pumpid),
                    codex.NO_DECEL,
                    codex.RELATIVE,
                    disp_step_total,
                    flow_rate,
                    pump["ang_accel_rad"]
                ))

                retract_move_data.append(packet.MoveEntity(
                    codex.PUMP(liq_data.pumpid),
                    codex.NO_DECEL,
                    codex.RELATIVE,
                    self.vto_steps(liq_data.pumpid,
                                   - pump["droplet_vol_ul"]
                                   - pump["airgap_vol_ul"]),
                    flow_rate,
                    pump["ang_accel_rad"]
                ))

        if not self.in_simulation:
            self.coms.queue_packet(packet.move_packet(move_data))
            self.coms.queue_packet(
                packet.make_int_vec_packet(codex.DELAY, [20]))
            self.coms.queue_packet(packet.move_packet(retract_move_data))
            self.coms.queue_packet(
                packet.make_int_vec_packet(codex.DELAY, [20]))

    def dispense(self, volume, solution=None, pumpid=None, flow_rate_override=0):
        singlet_disp_data = liq_handling_data(
            self.pump_map, volume, pumpid=pumpid, solution=solution, flow_rate_override=flow_rate_override)
        self.group_dispense([singlet_disp_data])

    def aspirate(self, volume, pumpid):
        self.move_complete.clear()
        if pumpid is not None and self.in_simulation:
            self.record_needed_resource(
                {"type": "pump", "id": pumpid})
        if volume == 0:
            return
        if volume < 0:
            raise ValueError(
                "attempting to aspirate negative volume (which would be a dispense move), fix unintended (-) sign or use dispense functions")
            return

        pump_line = self.pump_lines[pumpid]
        aspirant = self.current_container.release(volume)
        pump_line.append(aspirant)

        if not self.in_simulation:
            pump = self.settings()["machine"]["motors"]["pumps"][pumpid]
            self.goto_pos(self.current_position +
                          [0, 0, self.aspiration_depth_offset])

            self.coms.queue_packet(packet.move_packet([packet.MoveEntity(
                codex.PUMP(pumpid),
                codex.NO_DECEL,
                codex.RELATIVE,
                self.vto_steps(pumpid, -volume),
                pump["ang_v_max"],
                pump["ang_accel_rad"]
            )]))

            self.goto_pos(self.current_position +
                          [0, 0, -self.aspiration_depth_offset])

            self.coms.queue_packet(packet.move_packet([packet.MoveEntity(
                codex.PUMP(pumpid),
                codex.NO_DECEL,
                codex.RELATIVE,
                self.vto_steps(pumpid, -pump["airgap_vol_ul"]),
                pump["ang_v_max"],
                pump["ang_accel_rad"]
            )]))

    def send_home(self):
        speed_settings = self.settings(
        )["machine"]["motors"]["common_settings"]
        z_vmax = float(speed_settings["z_homing_velocity"])
        z_accel = float(speed_settings["z_angular_accel"])
        ab_vmax = float(speed_settings["arms_homing_velocity"])
        ab_accel = float(speed_settings["arms_angular_accel"])
        self.coms.queue_packet(packet.make_float_vec_packet(
            codex.HOME,
            [z_vmax,
             z_accel,
             ab_vmax,
             ab_accel]
        ))

    def swap_solution(self,
                      new_solution: Solution,
                      target_solution: Solution | None = None,
                      target_pumpid=None):

        if target_solution is None and target_pumpid is None:
            raise ValueError(
                "swapping solution without enough information for destination!")

        def find_pumpid_with_solution_id():
            for pumpid, candidate_solution in self.pump_map:
                if candidate_solution.id == target_solution.id:
                    return pumpid

        pumpid = target_pumpid or find_pumpid_with_solution_id()
        self.pump_map[pumpid] = new_solution
