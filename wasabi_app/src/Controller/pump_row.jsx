import { useEffect, useState, useRef, useContext } from "react"
import { apiCall, control_call, dataStream } from '@src/backendConfig.jsx'
import { Solution_Selector } from "../Solution_Selector"
import { AppGlobalContext } from "../AppGlobalContext"


function Pump_block({id, solution}) {
  const [selected_solution, set_selected_solution] = useState(solution)
  const commit = (new_solution) => {
    set_selected_solution(new_solution)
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

  return (
    <tr>
      <td>{id}</td>
      <td><button onClick={send_buzz}>buzz motor</button></td>
      <td>
        <Solution_Selector
          selected_solution={selected_solution}
          select_solution={(new_solution) => {
            set_selected_solution(new_solution)
            if (new_solution.id != selected_solution.id){
              commit(new_solution)
            }
          }} />
      </td>
      <td>
        <input ref={pump_action_ref} name="volume" type="number" placeholder="pump volume ul" />
        <button onClick={pump_action}>o</button>
      </td>
    </tr>
  )
}

export default Pump_block
