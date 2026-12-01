import { useEffect, useState } from "react"
import { useRef } from "react"
import { apiCall, control_call, dataStream } from '@src/backendConfig.jsx'
import { Solution_Selector } from "../Solution_Selector"


function Pump_block(props) {
  const id = props.id
  const solutions_needed = props.solutions_needed
  const experiment_solutions = props.solutions
  const [solution, setSolution] = useState(props.solution)

  const commit = (new_solution) => {
    setSolution(new_solution)
    props.set_pump_array(prev => (
      { ...prev, [id]: new_solution }
    ))
    control_call({
      route: "update_solution",
      body: {
        id: id,
        solution: new_solution
      }
    })
  }
  const send_buzz = () => {
    control_call({
      route: "buzz",
      body: {
        id: id,
      }
    })
    props.load_needed()
  }

  const pump_action_ref = useRef(null)
  const pump_action = (event) => {
    event.preventDefault()
    control_call(
      {
        route: "pump_action",
        body: {
          volume: parseFloat(pump_action_ref.current.value),
          id: id
        }
      }
    )
  }
  const [selected_solution, set_selected_solution] = useState(props.solution)
  useEffect(() => {
    commit(selected_solution)
  }, [selected_solution])



  return (
    <tr>
      <td>{id}</td>
      <td><button onClick={send_buzz}>buzz motor</button></td>
      <td>
        <Solution_Selector selected_solution={selected_solution} select_solution={(new_solution) => set_selected_solution(new_solution)} />
      </td>
      <td>
        <input ref={pump_action_ref} name="volume" type="number" placeholder="pump volume ul" />
        <button onClick={pump_action}>o</button>
      </td>
    </tr>
  )
}

export default Pump_block
