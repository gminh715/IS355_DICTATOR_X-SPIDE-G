import { useState } from "react";
import { Check, ChevronDown, ChevronRight, Copy, Cpu, Database, Fingerprint } from "lucide-react";
import type { InterceptResponse } from "../../api/types";

interface RawTelemetryPanelProps {
  data: InterceptResponse;
}

interface TelemetryCardItem {
  key: string;
  label: string;
  value: string;
  highlight?: "danger" | "warn" | "safe";
}

function CopyableHashRow({
  id,
  label,
  value,
  copiedKey,
  onCopy,
}: {
  id: string;
  label: string;
  value: string;
  copiedKey: string | null;
  onCopy: (id: string, value: string) => void;
}) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border-2 border-ink/20 bg-white px-3 py-2 text-xs">
      <div className="min-w-0 flex-1">
        <div className="text-[10px] font-extrabold uppercase tracking-wider text-muted">
          {label}
        </div>
        <div className="mt-0.5 truncate font-mono text-[11px] font-bold text-ink" title={value}>
          {value}
        </div>
      </div>
      <button
        type="button"
        onClick={() => onCopy(id, value)}
        className="inline-flex shrink-0 items-center gap-1 rounded-full border-2 border-ink/30 bg-paper px-2.5 py-1 text-[11px] font-extrabold text-ink transition hover:border-ink hover:bg-butter"
      >
        {copiedKey === id ? (
          <>
            <Check className="h-3 w-3 text-forest" />
            Đã chép
          </>
        ) : (
          <>
            <Copy className="h-3 w-3 text-muted" />
            Sao chép
          </>
        )}
      </button>
    </div>
  );
}

export function RawTelemetryPanel({ data }: RawTelemetryPanelProps) {
  const [copiedKey, setCopiedKey] = useState<string | null>(null);
  const [showRawJson, setShowRawJson] = useState(false);

  const { analysis, graphs, onchain } = data;
  const gsem = analysis.gsem_features;
  const cfgSummary = graphs.cfg.summary;

  const handleCopy = async (id: string, value: string) => {
    try {
      await navigator.clipboard.writeText(value);
      setCopiedKey(id);
      window.setTimeout(() => setCopiedKey((prev) => (prev === id ? null : prev)), 1500);
    } catch {
      // Ignore clipboard failures in restricted contexts.
    }
  };

  const fmtInt = (v: number | undefined) =>
    v !== undefined && Number.isFinite(v) ? String(Math.round(v)) : "0";
  const fmtFloat = (v: number | undefined, digits = 6) =>
    v !== undefined && Number.isFinite(v) ? v.toFixed(digits) : "0.000000";

  const gsemCards: TelemetryCardItem[] = [
    { key: "n_blocks", label: "n_blocks", value: fmtInt(gsem.n_blocks) },
    { key: "n_cfg_edges", label: "n_cfg_edges", value: fmtInt(gsem.n_cfg_edges) },
    { key: "cyclomatic", label: "cyclomatic", value: fmtInt(gsem.cyclomatic) },
    {
      key: "n_scc_cycles",
      label: "n_scc_cycles",
      value: fmtInt(gsem.n_scc_cycles),
      highlight: (gsem.n_scc_cycles ?? 0) > 0 ? "warn" : undefined,
    },
    { key: "n_cycle_blocks", label: "n_cycle_blocks", value: fmtInt(cfgSummary.n_cycle_blocks) },
    {
      key: "has_loop_with_call",
      label: "has_loop_with_call",
      value: fmtInt(gsem.has_loop_with_call),
      highlight: (gsem.has_loop_with_call ?? 0) >= 1 ? "danger" : "safe",
    },
    {
      key: "n_loops_with_call",
      label: "n_loops_with_call",
      value: fmtInt(gsem.n_loops_with_call),
      highlight: (gsem.n_loops_with_call ?? 0) >= 1 ? "danger" : undefined,
    },
    {
      key: "n_loops_with_sstore",
      label: "n_loops_with_sstore",
      value: fmtInt(gsem.n_loops_with_sstore),
    },
    {
      key: "path_callvalue_to_call",
      label: "path_callvalue_to_call",
      value: fmtInt(gsem.path_callvalue_to_call),
      highlight: (gsem.path_callvalue_to_call ?? 0) >= 1 ? "danger" : "safe",
    },
    {
      key: "n_blocks_with_call",
      label: "n_blocks_with_call",
      value: fmtInt(gsem.n_blocks_with_call),
    },
    {
      key: "call_block_ratio",
      label: "call_block_ratio",
      value: fmtFloat(gsem.call_block_ratio, 6),
    },
    {
      key: "pagerank_CALL",
      label: "pagerank_CALL",
      value: fmtFloat(gsem.pagerank_CALL, 6),
    },
    {
      key: "pagerank_SSTORE",
      label: "pagerank_SSTORE",
      value: fmtFloat(gsem.pagerank_SSTORE, 6),
    },
    {
      key: "has_selfdestruct",
      label: "has_selfdestruct",
      value: fmtInt(gsem.has_selfdestruct),
      highlight: (gsem.has_selfdestruct ?? 0) >= 1 ? "danger" : "safe",
    },
    {
      key: "selfdestruct_reachable",
      label: "selfdestruct_reachable",
      value: fmtInt(gsem.selfdestruct_reachable),
      highlight: (gsem.selfdestruct_reachable ?? 0) >= 1 ? "danger" : undefined,
    },
    { key: "total_jumps", label: "total_jumps", value: fmtInt(cfgSummary.total_jumps) },
    {
      key: "unresolved_jumps",
      label: "unresolved_jumps",
      value: fmtInt(cfgSummary.unresolved_jumps),
    },
    {
      key: "unresolved_jump_ratio",
      label: "unresolved_jump_ratio",
      value: fmtFloat(cfgSummary.unresolved_jump_ratio, 6),
    },
  ];

  return (
    <div className="space-y-4">
      {/* Cryptographic Hashes */}
      <div className="space-y-2.5 rounded-2xl border-2 border-ink bg-paper p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-1.5 text-xs font-black uppercase tracking-wider text-ink">
            <Fingerprint className="h-4 w-4 text-forest" />
            Mã băm mật mã &amp; Định danh mẫu
          </div>
          <div className="flex flex-wrap gap-2 font-mono text-[11px] font-bold text-muted">
            <span>Mẫu: {analysis.sample_id}</span>
            <span>· Tập: {analysis.dataset_id}</span>
            <span>· Chain #{analysis.source_chain_id}</span>
            <span>· {analysis.bytecode_len_bytes.toLocaleString()} bytes</span>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
          <CopyableHashRow
            id="subject_address"
            label="Địa chỉ hợp đồng"
            value={analysis.subject_address}
            copiedKey={copiedKey}
            onCopy={handleCopy}
          />
          <CopyableHashRow
            id="code_hash"
            label="Keccak256 Bytecode (code_hash)"
            value={analysis.code_hash}
            copiedKey={copiedKey}
            onCopy={handleCopy}
          />
          <CopyableHashRow
            id="model_version_hash"
            label="Mã phiên bản mô hình"
            value={analysis.model_version_hash}
            copiedKey={copiedKey}
            onCopy={handleCopy}
          />
          <CopyableHashRow
            id="feature_schema_hash"
            label="Mã lược đồ đặc trưng"
            value={analysis.feature_schema_hash}
            copiedKey={copiedKey}
            onCopy={handleCopy}
          />
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2 pt-1 font-mono text-[11px] font-bold text-muted">
          <span>Thời gian UTC: {analysis.created_at_utc}</span>
          <span>
            Điểm: {analysis.score.toFixed(6)} / Ngưỡng: {analysis.threshold.toFixed(6)} (Dự đoán{" "}
            {analysis.predicted_label}
            {analysis.ground_truth_label !== null ? ` · Nhãn gốc ${analysis.ground_truth_label}` : ""})
          </span>
        </div>
      </div>

      {/* F-GSEM Structural Telemetry */}
      <div className="space-y-2.5 rounded-2xl border-2 border-ink bg-paper p-4">
        <div className="flex items-center gap-1.5 text-xs font-black uppercase tracking-wider text-ink">
          <Cpu className="h-4 w-4 text-forest" />
          Chỉ số cấu trúc đồ thị luồng (F-GSEM)
        </div>

        <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-6">
          {gsemCards.map((item) => {
            const boxStyle =
              item.highlight === "danger"
                ? "border-ink bg-blush/65"
                : item.highlight === "warn"
                  ? "border-ink bg-butter/65"
                  : item.highlight === "safe"
                    ? "border-ink bg-lime-soft/75"
                    : "border-ink/20 bg-white";
            const valStyle =
              item.highlight === "danger"
                ? "text-danger"
                : item.highlight === "safe"
                  ? "text-forest"
                  : "text-ink";

            return (
              <div key={item.key} className={`rounded-xl border-2 px-2.5 py-2 ${boxStyle}`}>
                <div className="truncate font-mono text-[10px] font-bold text-muted" title={item.label}>
                  {item.label}
                </div>
                <div className={`mt-0.5 font-mono text-xs font-black tabular-nums ${valStyle}`}>
                  {item.value}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* On-Chain Registry Snapshot */}
      <div className="space-y-2 rounded-2xl border-2 border-ink bg-paper p-4 text-xs">
        <div className="flex items-center gap-1.5 font-black uppercase tracking-wider text-ink">
          <Database className="h-4 w-4 text-forest" />
          Trạng thái sổ đăng ký On-Chain
        </div>

        <div className="grid grid-cols-1 gap-2 font-mono text-[11px] sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-ink/20 bg-white px-3 py-2">
            <div className="text-[10px] font-bold text-muted">Mạng / RPC</div>
            <div className="mt-0.5 font-bold text-ink">
              {onchain.network} · {onchain.rpc_connected ? "Trực tuyến" : "Ngoại tuyến"}
            </div>
          </div>
          <div className="rounded-xl border border-ink/20 bg-white px-3 py-2">
            <div className="text-[10px] font-bold text-muted">Hợp đồng D1</div>
            <div className="mt-0.5 truncate font-bold text-ink" title={onchain.d1_address ?? "N/A"}>
              {onchain.d1_address ?? "Chưa cấu hình"}
            </div>
          </div>
          <div className="rounded-xl border border-ink/20 bg-white px-3 py-2">
            <div className="text-[10px] font-bold text-muted">Nhãn sổ kiểm toán</div>
            <div className="mt-0.5 font-bold text-ink">{onchain.badge_status}</div>
          </div>
          <div className="rounded-xl border border-ink/20 bg-white px-3 py-2">
            <div className="text-[10px] font-bold text-muted">Số phiếu Quorum</div>
            <div className="mt-0.5 font-bold text-ink">
              {onchain.case
                ? `${onchain.case.status_label} (A:${onchain.case.approve_count} R:${onchain.case.reject_count} N:${onchain.case.review_count})`
                : "Chưa đăng ký case"}
            </div>
          </div>
        </div>

        {analysis.notes && (
          <div className="rounded-xl border border-ink/20 bg-white px-3 py-2 text-[11px] font-semibold text-ink">
            <span className="font-black text-muted">Ghi chú: </span>
            {analysis.notes}
          </div>
        )}
      </div>

      {/* Collapsible Raw JSON */}
      <div className="overflow-hidden rounded-2xl border-2 border-ink bg-paper">
        <button
          type="button"
          onClick={() => setShowRawJson((prev) => !prev)}
          className="flex w-full items-center justify-between px-4 py-2.5 text-xs font-extrabold text-ink hover:bg-lime-soft"
        >
          <span className="inline-flex items-center gap-1.5">
            {showRawJson ? (
              <ChevronDown className="h-4 w-4" />
            ) : (
              <ChevronRight className="h-4 w-4" />
            )}
            Xem JSON phân tích &amp; tóm tắt CFG gốc
          </span>
          <span className="font-mono text-[10px] text-muted">
            {showRawJson ? "Thu gọn" : "Mở rộng"}
          </span>
        </button>

        {showRawJson && (
          <pre className="max-h-64 overflow-auto border-t-2 border-ink bg-ink p-3.5 font-mono text-[11px] leading-relaxed text-paper">
            {JSON.stringify(
              {
                analysis,
                cfg_summary: cfgSummary,
                transition_summary: graphs.transition_graph.summary,
              },
              null,
              2,
            )}
          </pre>
        )}
      </div>
    </div>
  );
}
