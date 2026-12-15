import { useState, useRef, useEffect, useContext } from 'react'
import { apiCall, control_call, dataStream } from '@src/backendConfig.jsx'
import Pump_row from './pump_row.jsx'
import TestButton from '@src/browserFrame.jsx'
import { Solution_Selector } from '../Solution_Selector.jsx'
import Jogger from './manual_control_interface.jsx'
import "./controller.css"
import { AppGlobalContext } from '@src/AppGlobalContext.jsx'

function Controller(props) {
  const { experiment, machine_state, serial_message } = useContext(AppGlobalContext)
  const pump_map = machine_state?.pump_map || []
  console.log("machstate: ", machine_state)
  const [solutions_needed, set_solutions_needed] = useState([])

  const load_needed = () => {
    console.log("still need to implement load needed")
  }

  useEffect(() => {
    load_needed()
  }, [experiment])

  const send_run_experiment = () => {
    console.log("experiment being sent to run: ", experiment)
    control_call({
      route: "run_experiment",
      body: {
        experiment: experiment
      }
    })
  }

  const send_simulate_experiment = () => {
    console.log("experiment being sent to simulate: ", experiment)
    control_call({
      route: "simulate_experiment",
      body: {
        experiment: experiment
      }
    })
  }


  return (
    <div className='controller'>
      <Jogger />
      <div className='pump_bay'>
        <div className='solutions_needed_container'>
          needed resources container placeholder
        </div>
        <table>
          <thead>
            <tr>
              <th>pump id</th>
              <th>buzz</th>
              <th>solution select</th>
              <th>dispense volume</th>
            </tr>
          </thead>
          <tbody>{
            Object.keys(pump_map).map((id) => (
              <Pump_row
                key={id}
                id={id}
                solution={pump_map[id]} />
            ))
          }</tbody>
        </table>
      </div>
      <button onClick={send_run_experiment}>run {experiment.title}</button>
      <button onClick={send_simulate_experiment}>simulate {experiment.title}</button>
    </div>
  )
}
export default Controller
