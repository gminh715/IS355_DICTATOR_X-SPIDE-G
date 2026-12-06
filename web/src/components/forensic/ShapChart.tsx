import { useEffect, useMemo, useState } from "react";
import { AlertTriangle, ArrowDownUp, Info, TrendingDown, TrendingUp } from "lucide-react";
import type { AnalysisSummary, Verdict } from "../../api/types";

interface ShapChartProps {
  analysis: AnalysisSummary;
  verdict: Verdict;
}

interface ParsedShapRow {
  feature: string;
  featureValue: number;
  shapValue: number;
  absShap: number;
  isOpcode: boolean;
}

function classifyIsOpcode(featureName: string): boolean {
  return /^[A-Z][A-Z0-9_]*$/.test(featureName);
}

function formatSigned6(value: number): string {
  const fixed = value.toFixed(6);
  return value > 0 ? `+${fixed}` : fixed;
}

export function ShapChart({ analysis, verdict }: ShapChartProps) {
  const [sortMode, setSortMode] = useState<"abs" | "signed">("abs");
  const [selectedFeature, setSelectedFeature] = useState<string | null>(null);

  const rows = useMemo<ParsedShapRow[]>(() => {
    const parsed = analysis.shap_top_k.map((item) => {
      const rawVal = Number(item.value ?? item.feature_value ?? 0);
      const rawShap = Number(item.shap_value ?? 0);
      const featureValue = Number.isFinite(rawVal) ? rawVal : 0;
      const shapValue = Number.isFinite(rawShap) ? rawShap : 0;
      return {
        feature: item.feature,
        featureValue,
        shapValue,
        absShap: Math.abs(shapValue),
        isOpcode: classifyIsOpcode(item.feature),
      };
    });

    if (sortMode === "signed") {
      return [...parsed].sort((a, b) => b.shapValue - a.shapValue || a.feature.localeCompare(b.feature));
    }
    return [...parsed].sort((a, b) => b.absShap - a.absShap || a.feature.localeCompare(b.feature));
  }, [analysis.shap_top_k, sortMode]);

  useEffect(() => {
    setSelectedFeature(rows[0]?.feature ?? null);
  }, [analysis.sample_id, analysis.code_hash, rows]);

  const stats = useMemo(() => {
    let posSum = 0;
    let negSum = 0;
    let maxAbs = 0.01;
    for (const r of rows) {
      if (r.shapValue >= 0) posSum += r.shapValue;
      else negSum += r.shapValue;
      if (r.absShap > maxAbs) maxAbs = r.absShap;
    }
    return { posSum, negSum, maxAbs };
  }, [rows]);

  const activeRow = useMemo(
    () => rows.find((r) => r.feature === selectedFeature) ?? rows[0] ?? null,
    [rows, selectedFeature],
  );

  if (rows.length === 0) {
    return (
      <div className="rounded-2xl border-2 border-ink bg-paper p-6 text-center text-xs font-bold text-muted">
        Không có dữ liệu giải thích SHAP cho mẫu này.
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Top Summary Strip */}
      <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
        <div className="rounded-2xl border-2 border-ink bg-paper px-3.5 py-2.5">
          <div className="text-[10px] font-extrabold uppercase tracking-wider text-muted">
            Log-Odds cơ sở E[f(x)]
          </div>
          <div className="mt-0.5 font-mono text-sm font-black text-ink tabular-nums">
            {analysis.shap_base_value.toFixed(6)}
          </div>
        </div>

        <div className="rounded-2xl border-2 border-ink bg-blush/50 px-3.5 py-2.5">
          <div className="flex items-center justify-between text-[10px] font-extrabold uppercase tracking-wider text-danger">
            <span>Lực đẩy rủi ro (Top {rows.length})</span>
            <TrendingUp className="h-3.5 w-3.5 text-danger" />
          </div>
          <div className="mt-0.5 font-mono text-sm font-black text-danger tabular-nums">
            +{stats.posSum.toFixed(6)}
          </div>
        </div>

        <div className="rounded-2xl border-2 border-ink bg-lime-soft px-3.5 py-2.5">
          <div className="flex items-center justify-between text-[10px] font-extrabold uppercase tracking-wider text-forest">
            <span>Lực kéo an toàn (Top {rows.length})</span>
            <TrendingDown className="h-3.5 w-3.5 text-forest" />
          </div>
          <div className="mt-0.5 font-mono text-sm font-black text-forest tabular-nums">
            {stats.negSum.toFixed(6)}
          </div>
        </div>
      </div>

      {/* Imputed Account Feature Notice */}
      {analysis.account_features_imputed && (
        <div className="flex items-start gap-2 rounded-2xl border-2 border-ink bg-butter px-3.5 py-2.5 text-xs font-bold text-ink">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-ink" />
          <span>
            <strong>Chế độ bytecode thuần:</strong> 23 đặc trưng lịch sử tài khoản được gán{" "}
            <code className="font-mono">0.000000</code>; mô hình dựa vào tần suất opcode EVM.
          </span>
        </div>
      )}

      {/* Header + Sort Controls */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="text-xs font-bold text-muted">
          Rê hoặc bấm vào từng thanh để xem giá trị chuẩn hóa và đóng góp TreeSHAP ({verdict}).
        </div>
        <div className="inline-flex items-center rounded-full border-2 border-ink bg-paper p-0.5 text-[11px]">
          <span className="inline-flex items-center gap-1 px-2 font-extrabold text-muted">
            <ArrowDownUp className="h-3 w-3" /> Sắp xếp:
          </span>
          <button
            type="button"
            onClick={() => setSortMode("abs")}
            className={`rounded-full px-2.5 py-1 font-extrabold transition ${
              sortMode === "abs" ? "bg-butter text-ink" : "text-muted hover:text-ink"
            }`}
          >
            Theo |Độ lớn|
          </button>
          <button
            type="button"
            onClick={() => setSortMode("signed")}
            className={`rounded-full px-2.5 py-1 font-extrabold transition ${
              sortMode === "signed" ? "bg-butter text-ink" : "text-muted hover:text-ink"
            }`}
          >
            Có dấu (+ → −)
          </button>
        </div>
      </div>

      {/* Diverging Horizontal Bar Chart */}
      <div data-guide="shap-section" className="rounded-2xl border-2 border-ink bg-paper p-3.5">
        <div className="mb-2 grid grid-cols-[140px_1fr_88px] items-center gap-2 border-b-2 border-ink/15 pb-2 text-[10px] font-black uppercase tracking-wider text-muted sm:grid-cols-[185px_1fr_105px]">
          <span>Đặc trưng</span>
          <div className="grid grid-cols-2 text-center">
            <span className="text-forest">← An toàn</span>
            <span className="text-danger">Rủi ro Ponzi →</span>
          </div>
          <span className="text-right">SHAP Δ</span>
        </div>

        <div className="space-y-1.5">
          {rows.map((row) => {
            const isPos = row.shapValue >= 0;
            const widthPct = Math.max(2, (row.absShap / stats.maxAbs) * 100);
            const isActive = activeRow?.feature === row.feature;

            return (
              <button
                key={row.feature}
                type="button"
                onMouseEnter={() => setSelectedFeature(row.feature)}
                onFocus={() => setSelectedFeature(row.feature)}
                onClick={() => setSelectedFeature(row.feature)}
                className={`group grid w-full grid-cols-[140px_1fr_88px] items-center gap-2 rounded-xl px-2 py-1.5 text-left transition sm:grid-cols-[185px_1fr_105px] ${
                  isActive ? "bg-butter/70 ring-2 ring-ink" : "hover:bg-lime-soft/70"
                }`}
              >
                <div className="flex min-w-0 items-center gap-1.5">
                  <span
                    className={`h-2.5 w-2.5 shrink-0 rounded-full border border-ink ${
                      row.isOpcode ? "bg-sky-soft" : "bg-butter"
                    }`}
                    title={row.isOpcode ? "Tần suất Opcode EVM" : "Đặc trưng hành vi"}
                  />
                  <span className="truncate font-mono text-xs font-extrabold text-ink">
                    {row.feature}
                  </span>
                </div>

                <div className="relative grid h-6 grid-cols-2 items-center rounded-lg border border-ink/20 bg-white px-1">
                  <div className="pointer-events-none absolute inset-y-0 left-1/2 w-0.5 -translate-x-1/2 bg-ink/40" />

                  <div className="flex h-full items-center justify-end pr-0.5">
                    {!isPos && (
                      <div
                        className="h-3.5 rounded-l bg-forest transition-all duration-200"
                        style={{ width: `${widthPct}%` }}
                      />
                    )}
                  </div>

                  <div className="flex h-full items-center justify-start pl-0.5">
                    {isPos && (
                      <div
                        className="h-3.5 rounded-r bg-danger transition-all duration-200"
                        style={{ width: `${widthPct}%` }}
                      />
                    )}
                  </div>
                </div>

                <div
                  className={`text-right font-mono text-xs font-black tabular-nums ${
                    isPos ? "text-danger" : "text-forest"
                  }`}
                >
                  {formatSigned6(row.shapValue)}
                </div>
              </button>
            );
          })}
        </div>
      </div>

      {/* Selected Feature Readout */}
      {activeRow && (
        <div className="rounded-2xl border-2 border-ink bg-sky-soft/45 p-3.5 text-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <Info className="h-4 w-4 text-ink" />
              <span className="font-mono text-sm font-black text-ink">{activeRow.feature}</span>
              <span className="rounded-full border border-ink bg-white px-2.5 py-0.5 text-[10px] font-extrabold text-ink">
                {activeRow.isOpcode ? "Opcode EVM" : "Hành vi tài khoản"}
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-4 font-mono tabular-nums">
              <div>
                <span className="text-muted">Giá trị: </span>
                <span className="font-black text-ink">{activeRow.featureValue.toFixed(6)}</span>
              </div>
              <div>
                <span className="text-muted">SHAP: </span>
                <span className={`font-black ${activeRow.shapValue >= 0 ? "text-danger" : "text-forest"}`}>
                  {formatSigned6(activeRow.shapValue)}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
