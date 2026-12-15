from dataclasses import dataclass, field
from typing import Self
import secrets


def genid():
    secrets.token_hex(4)


@dataclass
class Solution():
    id: str = field(default_factory=genid)
    name: str = "unknown_solution"
    composition: list = field(default_factory=list)
    flow_rate: float = 0



class liq_handling_data():
    def __init__(self,
                 pump_map: list,
                 volume: float,
                 solution: Solution | None = None,
                 pumpid: int | None = None,
                 flow_rate_override: float = 0):
        self.volume = volume
        self.pumpid = pumpid
        self.solution = solution
        self.flow_rate_override = flow_rate_override
        self.not_found = False

        if self.pumpid is None and self.solution is None:
            raise ValueError(
                "attempted to construct empty liquid handling data")
            return

        if self.pumpid is None:
            for pump_ind, ind_solution in pump_map.items():
                if ind_solution == self.solution:
                    self.pumpid = pump_ind
                    return
            self.not_found = True
            return

        if self.solution is None:
            self.solution = pump_map[pumpid]

    def __repr__(self):
        return f"{self.volume} units of {self.solution} from {self.pumpid}"


class Solution_Mix:
    def __init__(self, contents: dict[str, dict[str, Solution | float]] = dict(),
                 from_tuples: list[tuple[Solution, float]] = None):
        self.contents = contents
        if from_tuples is not None:
            for solution_obj, volume in from_tuples:
                contents[solution_obj.id] = {
                    "solution": solution_obj, "volume": volume}

    @property
    def is_empty(self):
        return self.total_volume == 0

    @property
    def total_volume(self):
        acc = 0
        for data in self.contents.values():
            volume = data["volume"]
            acc += volume
        return acc

    def gain(self, source: Self) -> None:
        for solution_id, data in source.contents.items():
            if not self.contents.get(solution_id):
                self.contents[solution_id] = data.copy()
                self.contents[solution_id]["volume"] = 0
            self.contents[solution_id]["volume"] += data["volume"]

    def release(self, volume: float) -> Self:
        if volume > self.total_volume:
            raise RuntimeWarning(
                f"""{self} got release for more volume than total volume:
                    {volume} > {self.total_volume}
                    releasing all remaining""")
            return self
        output_contents = {}
        scale_factor = volume / self.total_volume
        for solution_id, vol in self.contents.items():
            volume_released = vol * scale_factor
            self.contents[solution_id] -= volume_released
            output_contents[solution_id] = volume_released
        print(f"being released: {output_contents}")
        return Solution_Mix(contents=output_contents)

    def __repr__(self):
        return f"{self.contents}"


class Solution_Reservoir:
    def __init__(self, source: Solution = Solution()):
        self.source = source

    @property
    def is_empty(self):
        return False

    def release(self, volume: float) -> Solution_Mix:
        print(f"self: {self.source}, volume: {volume}")
        return Solution_Mix({
            self.source.id: {
                "volume": volume,
                "solution": self.source
            }})
