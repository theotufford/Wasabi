import { useState, useRef, useEffect, useContext } from 'react'
import { apiCall, control_call, dataStream } from '@src/backendConfig.jsx'
import Pump_row from './pump_row.jsx'
import TestButton from '@src/browserFrame.jsx'
import { Solution_Selector } from '../Solution_Selector.jsx'
import Jogger from './manual_control_interface.jsx'
import "./controller.css"
import { AppGlobalContext } from '@src/AppGlobalContext.jsx'

function Controller(props) {
  const { experiment, set_experiment } = useContext(AppGlobalContext)
  const [serialMessage, setSerialMessage] = useState(".....")
  const [pump_array, set_pump_array] = useState({})
  const [solutions, set_solutions] = useState([])
  const [solutions_needed, set_solutions_needed] = useState([])


  const load_needed = () => {
    const tmp = []
    Object.keys(experiment.forms).forEach((form_id) => {
      const form = experiment.forms[form_id]
      const solution = form.solution
      if (tmp.includes(solution)) {
        return
      }
      tmp.push(solution)
    })
    set_solutions(tmp)
    set_solutions_needed(tmp.filter(solution => (!Object.values(pump_array).includes(solution))))
  }


  // on page load
  useEffect(() => {

    //get and set key value pump array from backend db
    control_call({ route: "get_pump_map" })
      .then(apiResponse => apiResponse.data)
      .then(data => {
        set_pump_array(data)
      })
    return () => {
      dataStream.close();
    };
  }, [])

  useEffect(() => {
    load_needed()
  }, [pump_array, experiment])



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
          {solutions_needed.length > 0 ?
            <div className='needed_list_container'>
              <ul>
                {solutions_needed.map(name => (<li>{name}</li>))}
              </ul>
            </div>
            : <div>
              All solutions for experiment are loaded
            </div>
          }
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
            Object.keys(pump_array).map((id) => (
              <Pump_row
                key={id} id={id}
                solution={pump_array[id]}
                solutions={solutions}
                set_pump_array={set_pump_array}
                solutions_needed={solutions_needed}
                load_needed={load_needed} />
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
