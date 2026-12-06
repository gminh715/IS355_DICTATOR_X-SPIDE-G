import type { Verdict } from "../api/types";

interface RiskGaugeProps {
  scorePct: number;
  thresholdPct: number;
  verdict: Verdict;
}

function polarToCartesian(cx: number, cy: number, r: number, angleDeg: number) {
  const rad = (angleDeg * Math.PI) / 180;
  return {
    x: cx + r * Math.cos(rad),
    y: cy + r * Math.sin(rad),
  };
}

function describeSemiArc(
  cx: number,
  cy: number,
  r: number,
  startAngleDeg: number,
  endAngleDeg: number,
): string {
  const start = polarToCartesian(cx, cy, r, startAngleDeg);
  const end = polarToCartesian(cx, cy, r, endAngleDeg);
  const largeArcFlag = Math.abs(endAngleDeg - startAngleDeg) > 180 ? 1 : 0;
  return `M ${start.x.toFixed(2)} ${start.y.toFixed(2)} A ${r} ${r} 0 ${largeArcFlag} 1 ${end.x.toFixed(2)} ${end.y.toFixed(2)}`;
}

export function RiskGauge({ scorePct, thresholdPct, verdict }: RiskGaugeProps) {
  const clampedScore = Math.max(0, Math.min(100, Number.isFinite(scorePct) ? scorePct : 0));
  const clampedThreshold = Math.max(
    0,
    Math.min(100, Number.isFinite(thresholdPct) ? thresholdPct : 25.67),
  );

  const cx = 110;
  const cy = 104;
  const radius = 78;

  const startDeg = 180;
  const endDeg = 360;
  const scoreAngle = startDeg + (clampedScore / 100) * 180;
  const thresholdAngle = startDeg + (clampedThreshold / 100) * 180;

  const trackPath = describeSemiArc(cx, cy, radius, startDeg, endDeg);
  const progressPath =
    clampedScore > 0.2
      ? describeSemiArc(cx, cy, radius, startDeg, Math.max(startDeg + 0.6, scoreAngle))
      : "";

  const tickInner = polarToCartesian(cx, cy, radius - 11, thresholdAngle);
  const tickOuter = polarToCartesian(cx, cy, radius + 11, thresholdAngle);
  const labelPos = polarToCartesian(cx, cy, radius + 21, thresholdAngle);

  const strokeColor =
    verdict === "BLOCK" ? "#c92a2a" : verdict === "WARN" ? "#d97706" : "#075e38";

  const textColor =
    verdict === "BLOCK" ? "text-danger" : verdict === "WARN" ? "text-amber-700" : "text-forest";

  return (
    <div className="kt-sticker-sm flex flex-col items-center justify-center rounded-2xl bg-white px-4 py-3">
      <svg
        viewBox="-24 -12 268 148"
        className="h-28 w-52 overflow-visible"
        role="img"
        aria-label={`Mức độ rủi ro Ponzi: ${clampedScore.toFixed(1)}% so với ngưỡng ${clampedThreshold.toFixed(1)}%`}
      >
        <path
          d={trackPath}
          fill="none"
          stroke="#e5e7eb"
          strokeWidth="12"
          strokeLinecap="round"
        />

        {progressPath && (
          <path
            d={progressPath}
            fill="none"
            stroke={strokeColor}
            strokeWidth="12"
            strokeLinecap="round"
          />
        )}

        <line
          x1={tickInner.x}
          y1={tickInner.y}
          x2={tickOuter.x}
          y2={tickOuter.y}
          stroke="#13231b"
          strokeWidth="3"
          strokeLinecap="round"
        />
        <text
          x={labelPos.x}
          y={labelPos.y - 1}
          textAnchor={clampedThreshold < 35 ? "end" : clampedThreshold > 65 ? "start" : "middle"}
          className="fill-ink font-mono text-[9.5px] font-bold"
        >
          Ngưỡng {clampedThreshold.toFixed(1)}%
        </text>

        <text x="20" y="120" textAnchor="middle" className="fill-muted font-mono text-[9px] font-bold">
          0%
        </text>
        <text x="200" y="120" textAnchor="middle" className="fill-muted font-mono text-[9px] font-bold">
          100%
        </text>
      </svg>

      <div className="-mt-9 text-center">
        <div className={`font-mono text-2xl font-black tracking-tight tabular-nums ${textColor}`}>
          {clampedScore.toFixed(1)}%
        </div>
        <div className="mt-0.5 text-[11px] font-extrabold uppercase tracking-wider text-muted">
          Mức độ rủi ro
        </div>
      </div>
    </div>
  );
}
