import { useState, useRef, useEffect, useContext } from 'react'
import { AppGlobalContext } from './AppGlobalContext.jsx'
import { v4 as uuidv4 } from 'uuid';
import Dropdown_Search from './dropdown_input.jsx'
import "./Solution_Selector.css"
import apiCall from './backendConfig.jsx'
import { map, tbody } from 'motion/react-client'
import { div, option } from 'motion/react-m'


function modify_solution(metadata) {
  apiCall({
    route: "modify_solution",
    body: metadata
  })
}

function delete_solution(id) {
  apiCall({
    route: "delete_solution",
    body: {
      id: id
    }
  })
}

function add_new_solution(metadata) {
  apiCall({
    route: "add_solution",
    body: metadata
  })
}

const concentration_unit_options = [
  "M", "mM", "µM",
  "g/L", "mg/L", "µg/L"
].map((unit) => (<option key={unit} value={unit}>{unit}</option>));


function Solution_modal({ solution_metadata = { id: 0, name: "", composition: [], flow_rate: undefined } }) {
  function reagent_obj(id = null, name = "", concentration = 0, concentration_units = "M") {
    if (id == null) {
      id = uuidv4()
    }
    return {
      id: id,
      name: name,
      concentration: concentration,
      concentration_units: concentration_units,
      remove() {
        set_composition(prev => prev.filter(solution => this != solution))
      }
    }
  };

  const [composition, set_composition] = useState(solution_metadata.composition)
  const [fr_toggle, set_fr_toggle] = useState(false)

  const submit_solution_data = () => {
    if (solution_metadata.id == 0) {
      solution_metadata.id = uuidv4()
      add_new_solution(solution_metadata)
      return
    }
    modify_solution(solution_metadata)
  }

  return (
    <dialog id='solution-modal'>
      name: <input name="name"
        onInput={event => solution_metadata.name = event.target.value}
        defaultValue={solution_metadata.name} />
      {fr_toggle ?
        <div className='flow_rate_input'>
          flow rate: <input
            defaultValue={solution_metadata?.flow_rate}
            onInput={event => solution_metadata.flow_rate = event.target.value}
          />
          <button onClick={() => set_fr_toggle(false)}>x</button>
        </div>
        : <button onClick={() => set_fr_toggle(true)}>set custom flow rate</button>
      }
      {composition.length > 0 ? <div>
        composition:
        <table>
          <thead>
            <tr>
              <th>reagent name</th>
              <th>concentration</th>
            </tr>
          </thead>
          <tbody>
            {
              composition.map((reagent) => {
                return <tr key={reagent.id}>
                  <td>
                    <input
                      defaultValue={reagent.name}
                      onInput={(event) => { reagent.name = event.target.value }}
                    />
                  </td>
                  <td>
                    <input
                      defaultValue={reagent.concentration}
                      onInput={(event) => { reagent.concentration = event.target.value }}
                    />
                    <select
                      defaultValue={reagent.concentration_units}
                      onSelect={(event) => { reagent.concentration_units = event.target.value }}>
                      {concentration_unit_options}
                    </select>
                  </td>
                  <td>
                    <button onClick={() => reagent.remove()}>x</button>
                  </td>
                </tr>
              })
            }
          </tbody>
        </table>
        <button onClick={() => set_composition(prev => [...prev, reagent_obj()])}>reagent +</button>
      </div> : <button onClick={() => set_composition([reagent_obj()])}>configure reagent concentrations</button>}
      <button onClick={submit_solution_data}>commit edit</button>
      <button onClick={() => { solution_metadata.id = 0; submit_solution_data(); }}>save as new</button>
    </dialog >
  )
}


export function Solution_Selector({ selected_solution, select_solution, enable_creation = true }) {
  const [solution_options, set_solution_options] = useState([])
  const [view_state, set_view_state] = useState("display_solution")
  const most_recent_search = useRef("")

  const query_solution_lib = async (search_value) => {
    most_recent_search.current = search_value
    apiCall({
      route: "search_solutions",
      body: {
        search_value: search_value
      }
    }).then((db_resp) => {
      if (search_value == most_recent_search.current) {
        const new_opts = []
        db_resp.data.map(opt => {
          new_opts.push(JSON.parse(opt.metadata))
        })
        set_solution_options(new_opts)
        console.log("new_opts: ", new_opts)
      }
    })
  }


  return <div>
    {
      view_state == "dropdown" ?
        <div>
          <input
            autoFocus={true}
            placeholder="search for solution"
            defaultValue={""}
            onInput={(event) => {
              query_solution_lib(event.target.value)
            }}
          />
          {solution_options.map((opt) => {
            return <div onClick={() => select_solution(opt)} key={opt.id} className='solution_option'>
              {opt.name}
            </div>
          })}
        </div>
        : view_state == "display_solution" ?
          <div className='solution-display-container'>
            <div className='solution-name'>{selected_solution?.name}</div>
            <button onClick={() => { set_view_state("dropdown") }}>⇄</button>
          </div>
          : null
    }
    <button command="show-modal" commandfor="solution-modal">⚙</button>
    <Solution_modal solution_metadata={selected_solution} />
  </div>
}
