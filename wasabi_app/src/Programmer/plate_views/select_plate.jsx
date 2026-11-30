import { useContext, useEffect } from "react"
import Plate_Wrapper from "./plate_wrapper"
import { AppGlobalContext } from "../../AppGlobalContext"

const Bool_well_element = (props) => {
  const { keystate } = useContext(AppGlobalContext)
  const value_css_class = props.value ? "active" : ""
  const selected_css_class = props.selected ? "selected" : ""
  const className = `bool-well ${value_css_class} ${selected_css_class} `

  const handle_mouseover = (event) => {
    props.change_callback(keystate != "shift")
    return props.onPointerMove(event)
  }

  return (
    <div {...props}
      className={className}
      onPointerMove={handle_mouseover} >
      {props.id}
    </div>
  )
}



function Toggle_Plate({ field_name }) {
  const { experiment, set_experiment } = useContext(AppGlobalContext)
  const selected_form = experiment.forms[experiment.selected_id]
  const toggle_map = selected_form[field_name]

  const update_toggle_map = (wellid, value) => set_experiment(prev => {
    const clone_exp = structuredClone(prev)
    const selected_form_clone = clone_exp.forms[clone_exp.selected_id]
    selected_form_clone[field_name][wellid] = value
    return clone_exp
  })

  return <Plate_Wrapper
    well_constructor={Bool_well_element}
    value_map={toggle_map}
    update_value_map={update_toggle_map} />
}

export default Toggle_Plate
