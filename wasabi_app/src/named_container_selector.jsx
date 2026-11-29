import { useState, useRef, useEffect, useContext } from 'react'
import { AppGlobalContext } from './AppGlobalContext.jsx'
import Dropdown_Search from './dropdown_input.jsx'
import {apiCall,  control_call } from './backendConfig.jsx'

export function Container_selector({ selected_container, select_container }) {
  const [container_options, set_container_options] = useState([])

  useEffect(() => {
    control_call({route: "get_named_containers"})
    .then((response) => {
      set_container_options(response.data)
    })
  }, [])

  const [view_state, set_view_state] = useState("display_container")
  if (view_state === "dropdown") {
    return <div>
      select container:
      <Dropdown_Search
        autoFocus={true}
        placeholder="input name"
        select_option_source={container_options}
        defaultValue={""}
        select_callback={(event) => {select_container(event.target.value)
        }} />
    </div>
  }
  if (view_state === "display_container") {
    return <div>
      {selected_container}
      <button onClick={() => { set_view_state("dropdown") }}>⌄</button>
    </div>
  }
}
