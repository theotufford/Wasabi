import { useState, useRef, useEffect, useContext } from 'react'
import { AppGlobalContext } from './AppGlobalContext.jsx'
import Dropdown_Search from './dropdown_input.jsx'
import "./Solution_Selector.css"
import apiCall from './backendConfig.jsx'
import { map, pre, tbody } from 'motion/react-client'
import { div, option } from 'motion/react-m'


function modify_solution(metadata) {
  apiCall({
    route: "modify_solution",
    body: metadata
  })
}

async function add_solution_and_get_id(metadata) {
  const new_solution_response = await apiCall({
    route: "add_solution",
    body: metadata
  })
  return JSON.parse(new_solution_response).id
}

const concentration_unit_options = [
  "M", "mM", "µM",
  "g/L", "mg/L", "µg/L"
].map((unit) => (<option key={unit} value={unit}>{unit}</option>));


function Solution_modal({ solution_metadata = { id: 0, name: "", composition: [], flow_rate: undefined } }) {
  function reagent_obj(name = "", concentration = 0, concentration_units = "M") {
    return {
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
      add_solution_and_get_id(solution_metadata)
        .then(newid => { solution_metadata.id = newid })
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
      {solution_metadata.id != null && solution_metadata.id != 0 ?
        <button onClick={submit_solution_data}>
          commit edit to {solution_metadata.name}
        </button>
        : null}
      <button onClick={() => { solution_metadata.id = 0; submit_solution_data(); }}>
        save as new
      </button>
    </dialog >
  )
}

export function Solution_Selector({ selected_solution, select_solution, enable_creation = true }) {
  const [solution_options, set_solution_options] = useState([])
  const [view_state, set_view_state] = useState("display_solution")
  function delete_solution(id) {
    set_solution_options(solution_options.filter(trial_opt => trial_opt.id != id))
    apiCall({
      route: "delete_solution",
      body: {
        id: id
      }
    })
  }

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
          console.log("metadata: ", opt)
          new_opts.push(JSON.parse(opt.metadata))
        })
        set_solution_options(new_opts)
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
            return <div>
              <div onClick={() => {
                select_solution(opt)
                set_view_state("display_solution")
              }} key={opt.id} className='solution_option'>
                {opt.name}
                <button onClick={(ev) => {
                  const delete_confirmed = confirm(`delete ${opt.name}? (has metadata: ${opt})`)
                  if (delete_confirmed) {
                    delete_solution(opt.id)
                  }
                  ev.preventDefault()
                  ev.stopPropagation()
                }}>
                  x
                </button>
              </div>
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
