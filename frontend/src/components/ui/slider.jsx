export function Slider({ value, onValueChange, min = 0, max = 100, step = 1, ...props }) {
  return (
    <input
      type="range"
      min={min}
      max={max}
      step={step}
      value={value[0]}
      onChange={(e) => onValueChange([Number(e.target.value)])}
      className="w-full accent-indigo-500 cursor-pointer"
      {...props}
    />
  );
}
