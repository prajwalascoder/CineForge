import {
  useEffect,
  useState,
  type ReactNode,
  type CSSProperties,
  type ButtonHTMLAttributes,
} from "react";
import { ChevronDown, Box, Map, Type, Image, Check } from "lucide-react";
import { media, type Scene, useStore } from "./model";
export function Icon({
  label,
  children,
  className = "",
  ...attr
}: {
  label: string;
  children: ReactNode;
} & ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      type="button"
      className={"icon " + className}
      title={label}
      aria-label={label}
      {...attr}
    >
      {children}
    </button>
  );
}
export function Field({
  label,
  children,
}: {
  label: string;
  children: ReactNode;
}) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
    </label>
  );
}
export function Select({
  value,
  onChange,
  options,
  label,
}: {
  value: string;
  onChange: (v: string) => void;
  options: (string | [string, string])[];
  label?: string;
}) {
  return (
    <div className="select">
      <select
        aria-label={label}
        value={value}
        onChange={(e) => onChange(e.target.value)}
      >
        {options.map((o) => {
          const [v, n] = typeof o === "string" ? [o, o] : o;
          return (
            <option key={v} value={v}>
              {n}
            </option>
          );
        })}
      </select>
      <ChevronDown size={14} />
    </div>
  );
}
export function Input({
  value,
  change,
  label,
  numeric = false,
  unit = "",
  min = 0.1,
  max = 1800,
  empty = false,
}: {
  value: string | number;
  change: (v: string) => void;
  label: string;
  numeric?: boolean;
  unit?: string;
  min?: number;
  max?: number;
  empty?: boolean;
}) {
  const [v, V] = useState(String(value));
  useEffect(() => V(String(value)), [value]);
  function save() {
    let next = numeric
      ? String(Math.min(max, Math.max(min, Number(v) || min)))
      : v.trim() || (!empty ? String(value) : "");
    V(next);
    if (next !== String(value)) change(next);
  }
  return (
    <div className="input">
      <input
        aria-label={label}
        value={v}
        type={numeric ? "number" : "text"}
        step={numeric ? 0.1 : undefined}
        maxLength={120}
        onChange={(e) => V(e.target.value)}
        onBlur={save}
        onKeyDown={(e) => {
          if (e.key === "Enter") e.currentTarget.blur();
        }}
      />
      {unit && <span>{unit}</span>}
    </div>
  );
}
export function Slider({
  value,
  change,
  min = 0,
  max = 100,
  label,
  unit = "",
}: {
  value: number;
  change: (v: number) => void;
  min?: number;
  max?: number;
  label: string;
  unit?: string;
}) {
  return (
    <div className="slider">
      <input
        type="range"
        aria-label={label}
        min={min}
        max={max}
        value={value}
        style={
          {
            "--percent": (100 * (value - min)) / (max - min) + "%",
          } as CSSProperties
        }
        onChange={(e) => change(+e.target.value)}
      />
      <span>
        {value}
        {unit}
      </span>
    </div>
  );
}
export function CheckBox({
  checked,
  label,
  change,
}: {
  checked: boolean;
  label: string;
  change: (v: boolean) => void;
}) {
  return (
    <button className="check" onClick={() => change(!checked)}>
      <i className={checked ? "on" : ""}>{checked && <Check size={13} />}</i>
      {label}
    </button>
  );
}
export function Thumb({ s }: { s: Scene }) {
  const has = useStore((st) =>
    st.assets.some((a) => a.id === s.asset_id && a.thumbnail),
  );
  return has ? (
    <img draggable={false} alt="" src={media(s.asset_id, true)} />
  ) : (
    <div className="placeholder">
      {s.template === "route" ? (
        <Map />
      ) : s.template === "title" ? (
        <Type />
      ) : s.template === "photo" ? (
        <Image />
      ) : (
        <Box />
      )}
    </div>
  );
}
