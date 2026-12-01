import { useContext, useEffect, useState } from 'react';
import SelectPlate from './plate_views/select_plate.jsx';
import { AppGlobalContext } from '@src/AppGlobalContext.jsx';
import OverviewPlate from './plate_views/OverviewPlate.jsx';
import { useRef } from 'react';
import "./css/plate.css"
import InputPlate from './plate_views/input_plate.jsx';

// range select
// range common input
// csv copy / paste
// csv drag / drop
// per-solution view that triggers sim

function PlateElement({ method_meta }) {
  const view_options = { "": <>loading...</>, "overview": <OverviewPlate /> }
  Object.entries(method_meta).forEach(([arg_name, arg_meta]) => {
    if (arg_meta.type == "Plate_Map") {
      const plate_input_type = arg_meta.sub_args[0] || "float"
      switch (plate_input_type) {
        case "int":
        case "str":
        case "float":
          view_options[arg_name] = <InputPlate field_name={arg_name} />
          break
        case "bool":
          view_options[arg_name] = <SelectPlate field_name={arg_name} />
          break
      }
    }
  })

  const [view_mode, set_view_mode] = useState("")
  useEffect(() => {
    set_view_mode(Object.keys(view_options).at(-1))
  }, [method_meta])

  return <div>
    <select
      value={view_mode}
      onChange={(ev) => { set_view_mode(ev.target.value) }}>
      {Object.keys(view_options).map((view_name) => {
        if (view_name == "") return
        return <option key={view_name} value={view_name}>{view_name}</option>
      })}
    </select>
    <div key={view_mode} id='plate_view'>
      {view_options[view_mode]}
    </div>
  </div>
}

export default PlateElement
