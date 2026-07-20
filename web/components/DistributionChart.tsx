const EMOTIONS = [
  "amusement",
  "inspiration",
  "joy",
  "tenderness",
  "anger",
  "fear",
  "disgust",
  "sadness",
  "neutral",
] as const;

interface DistributionChartProps {
  distribution: Record<string, number>;
  dominant: string;
}

export default function DistributionChart({
  distribution,
  dominant,
}: DistributionChartProps) {
  const width = 540;
  const height = 220;
  const padding = { left: 96, right: 24, top: 16, bottom: 16 };
  const barHeight = (height - padding.top - padding.bottom) / EMOTIONS.length;

  return (
    <svg
      viewBox={`0 0 ${width} ${height}`}
      role="img"
      aria-label={`Prediction distribution: ${dominant} dominant at ${(
        (distribution[dominant] ?? 0) * 100
      ).toFixed(1)}%`}
      style={{
        width: "100%",
        maxWidth: width,
        height: "auto",
        display: "block",
        margin: "12px 0",
      }}
    >
      {EMOTIONS.map((emotion, index) => {
        const value = distribution[emotion] ?? 0;
        const y = padding.top + index * barHeight;
        const isDominant = emotion === dominant;
        const barWidth = Math.max(1, value * (width - padding.left - padding.right));
        const fill = isDominant ? "#9fc" : "#666";
        const labelFill = isDominant ? "#e8e8e8" : "#aaa";
        return (
          <g key={emotion}>
            <text
              x={padding.left - 8}
              y={y + barHeight / 2 + 4}
              textAnchor="end"
              fill={labelFill}
              fontFamily="Georgia, serif"
              fontSize="12"
            >
              {emotion}
            </text>
            <rect
              x={padding.left}
              y={y + 2}
              width={barWidth}
              height={barHeight - 4}
              fill={fill}
              opacity={isDominant ? 1 : 0.6}
            />
            <text
              x={padding.left + barWidth + 4}
              y={y + barHeight / 2 + 4}
              fill={labelFill}
              fontFamily="monospace"
              fontSize="11"
            >
              {(value * 100).toFixed(1)}%
            </text>
          </g>
        );
      })}
    </svg>
  );
}

export const EMOTION_LABELS = EMOTIONS;