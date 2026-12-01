import { useEffect } from "react";
import { useRef } from "react";
import { useState } from "react";
import "./Dropdown_Search.css"


function filter_options_with_input(options, input) {
  if (!input) {
    return options.slice(0, 3)
  }
  const inp = input.toLowerCase()
  const new_valid_options = options.filter((option_val) => {
    const opt = option_val.toLowerCase()
    const validity = opt.includes(inp)
    return validity
  })

  return new_valid_options
}

export default function Dropdown_Search({
  options = [],
  defaultValue = undefined,
  autoFocus = false,
  input_callback = (_) => { },
  preFiltered = false,
  placeholder = "",
  value_ref = null,
  select_callback,
  children,
}) {
  const [input_value, set_input_value] = useState(defaultValue)
  const [valid_options, set_valid_options] = useState(options.slice(0, 4))
  const [dropdown_visibility, set_dropdown_visibility] = useState("hidden")

  const handle_option_select = (event) => {
    set_input_value(() => event.target.value)
    select_callback(event)
  }

  useEffect(() => {
    if (!preFiltered) {
      set_valid_options(() => filter_options_with_input(options, input_value))
    }
    if (value_ref !== null) {
      value_ref.current = input_value
    }
  }, [input_value])

  return <div>
    <input
      className="dropdown-input"
      placeholder={placeholder}
      value={input_value}
      onInput={(event) => { input_callback(event.target.value); set_input_value(event.target.value) }}
      autoFocus={autoFocus}
      onFocus={() => { set_dropdown_visibility("") }}
    />
    <div className={dropdown_visibility}>
      <div className="dropdown_options_container">
        {valid_options.map((valid_option) => (
          <button className="dropdown_option" onClick={handle_option_select} value={valid_option}>{valid_option}</button>
        ))}
        {children}
      </div>
    </div>
  </div>
}
