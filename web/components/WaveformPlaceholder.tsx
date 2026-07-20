interface WaveformPlaceholderProps {
  durationSeconds?: number;
  channels?: number;
  samplingRate?: number;
}

function synthWaveform(
  width: number,
  height: number,
  channels: number,
  durationSeconds: number,
): { x: number; y: number }[][] {
  const samples = Math.max(60, Math.floor(width / 4));
  const lines: { x: number; y: number }[][] = [];
  for (let channel = 0; channel < channels; channel += 1) {
    const row: { x: number; y: number }[] = [];
    const phase = (channel / channels) * Math.PI * 2;
    const baseFreq = 1.5 + (channel % 7) * 0.7;
    for (let i = 0; i <= samples; i += 1) {
      const t = i / samples;
      const amplitude = Math.sin(t * Math.PI * baseFreq + phase) * 0.4;
      const noise = (Math.sin(t * 47.0 + channel * 3.0) + Math.cos(t * 13.0 + channel)) * 0.05;
      const y = height / 2 + (amplitude + noise) * (height * 0.35);
      row.push({ x: (i / samples) * width, y });
    }
    lines.push(row);
  }
  void durationSeconds;
  return lines;
}

export default function WaveformPlaceholder({
  durationSeconds = 60,
  channels = 14,
  samplingRate = 128,
}: WaveformPlaceholderProps) {
  const width = 540;
  const height = 220;
  const channelHeight = height / channels;
  const lines = synthWaveform(width, channelHeight, channels, durationSeconds);

  return (
    <figure
      style={{
        margin: "16px 0",
        padding: 12,
        background: "#0e0e0e",
        border: "1px solid #2c2c2c",
        borderRadius: 4,
      }}
    >
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label="Placeholder EEG waveform (5-second excerpt, 14 channels, 128 Hz) — the v0.5+1 waveform contract ships in a follow-up slice"
        style={{ width: "100%", height: "auto", display: "block" }}
      >
        {lines.map((row, channelIndex) => (
          <polyline
            key={channelIndex}
            points={row
              .map(
                (point) =>
                  `${point.x.toFixed(1)},${(point.y + channelIndex * channelHeight).toFixed(1)}`,
              )
              .join(" ")}
            fill="none"
            stroke="#9fc"
            strokeWidth="0.7"
            opacity="0.55"
          />
        ))}
      </svg>
      <figcaption
        style={{
          fontFamily: "monospace",
          color: "#888",
          fontSize: "0.78rem",
          marginTop: 8,
        }}
      >
        Placeholder EEG excerpt · {channels} channels @ {samplingRate} Hz ·
        ~{durationSeconds}s · synthetic, not from a real recording. The
        contracted waveform assets ship in the v0.5+1 slice.
      </figcaption>
    </figure>
  );
}