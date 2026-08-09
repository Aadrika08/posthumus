/**
 * A proportion counted out in dots rather than drawn as a bar. 0.27 of the
 * corpus is 27 marks of 100 — countable, and harder to mistake for a
 * measurement than a filled rectangle is.
 */
export default function DotMeter({
  value,
  total = 100,
  cell = 4,
}: {
  value: number;
  total?: number;
  cell?: number;
}) {
  const filled = Math.round(Math.min(1, Math.max(0, value)) * total);
  const width = total * cell;

  let track = "";
  let ink = "";
  for (let i = 0; i < total; i += 1) {
    const x = i * cell + cell / 2;
    const mark = `M${x} ${cell / 2}L${x + 0.02} ${cell / 2}`;
    if (i < filled) ink += mark;
    else track += mark;
  }

  return (
    // Colour is inherited, so a hovered row can invert the dots with it.
    <svg
      aria-hidden="true"
      className="dots"
      preserveAspectRatio="none"
      viewBox={`0 0 ${width} ${cell}`}
      width="100%"
    >
      <path
        d={track}
        fill="none"
        opacity="0.28"
        stroke="currentColor"
        strokeLinecap="square"
        strokeWidth={cell * 0.55}
      />
      <path
        d={ink}
        fill="none"
        stroke="currentColor"
        strokeLinecap="square"
        strokeWidth={cell * 0.55}
      />
    </svg>
  );
}
