import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FileCheck2,
  Fingerprint,
  Loader2,
  RotateCcw,
  ShieldAlert,
  ShieldCheck,
  Zap,
} from "lucide-react";
import { fetchCaseDetail, verifyEvidence } from "../api/client";
import type {
  InterceptResponse,
  NetworkName,
  PackageEvidenceResponse,
  VerifyEvidenceResponse,
} from "../api/types";
import { computeEvidenceKeccak256 } from "../web3/chains";

interface TamperCheckPanelProps {
  data: InterceptResponse;
  network: NetworkName;
  packagedEvidence: PackageEvidenceResponse | null;
  onOpenQuorumTab: () => void;
}

function mutateOneByteDeterministic(source: string): {
  mutated: string;
  description: string;
} {
  const thresholdMatch = source.match(/"threshold":"([0-9]+\.[0-9]+)"/);
  if (thresholdMatch && thresholdMatch[1].length >= 2) {
    const val = thresholdMatch[1];
    const lastDigit = Number(val[val.length - 1]);
    const nextDigit = Number.isFinite(lastDigit) ? String((lastDigit + 1) % 10) : "7";
    const nextVal = val.slice(0, -1) + nextDigit;
    const mutated = source.replace(`"threshold":"${val}"`, `"threshold":"${nextVal}"`);
    return {
      mutated,
      description: `Đã sửa thử 1 byte ở threshold: "${val}" → "${nextVal}"`,
    };
  }

  const scoreMatch = source.match(/"score":"([0-9]+\.[0-9]+)"/);
  if (scoreMatch && scoreMatch[1].length >= 2) {
    const val = scoreMatch[1];
    const lastDigit = Number(val[val.length - 1]);
    const nextDigit = Number.isFinite(lastDigit) ? String((lastDigit + 1) % 10) : "9";
    const nextVal = val.slice(0, -1) + nextDigit;
    const mutated = source.replace(`"score":"${val}"`, `"score":"${nextVal}"`);
    return {
      mutated,
      description: `Đã sửa thử 1 byte ở score: "${val}" → "${nextVal}"`,
    };
  }

  const sampleMatch = source.match(/"sample_id":"([^"]+)"/);
  if (sampleMatch && sampleMatch[1].length >= 1) {
    const val = sampleMatch[1];
    const lastChar = val[val.length - 1];
    const nextChar = lastChar === "X" ? "Y" : "X";
    const nextVal = val.slice(0, -1) + nextChar;
    const mutated = source.replace(`"sample_id":"${val}"`, `"sample_id":"${nextVal}"`);
    return {
      mutated,
      description: `Đã sửa thử 1 byte ở sample_id: "${val}" → "${nextVal}"`,
    };
  }

  if (source.length >= 2) {
    const idx = source.length - 2;
    const ch = source[idx];
    const rep = ch === "a" ? "b" : "a";
    return {
      mutated: source.slice(0, idx) + rep + source.slice(idx + 1),
      description: `Đã sửa thử 1 byte tại vị trí ${idx}: '${ch}' → '${rep}'`,
    };
  }

  return {
    mutated: `${source} `,
    description: "Đã thêm 1 khoảng trắng",
  };
}

function summarizeByteDiff(original: string, edited: string): {
  modified: boolean;
  snippet: string | null;
} {
  if (original === edited) {
    return { modified: false, snippet: null };
  }
  const minLen = Math.min(original.length, edited.length);
  let firstDiff = 0;
  while (firstDiff < minLen && original[firstDiff] === edited[firstDiff]) {
    firstDiff += 1;
  }
  const start = Math.max(0, firstDiff - 14);
  const origSlice = original.slice(start, firstDiff + 18);
  const editSlice = edited.slice(start, firstDiff + 18);
  return {
    modified: true,
    snippet: `Vị trí ${firstDiff}: "${origSlice}" → "${editSlice}"`,
  };
}

export function TamperCheckPanel({
  data,
  network,
  packagedEvidence,
  onOpenQuorumTab,
}: TamperCheckPanelProps) {
  const onchainCase = data.onchain.case;
  const activeCaseId = onchainCase?.case_id ?? packagedEvidence?.case_id ?? null;
  const anchoredHash = onchainCase?.evidence_hash ?? packagedEvidence?.evidence_hash ?? null;

  const [originalJson, setOriginalJson] = useState<string>("");
  const [editorJson, setEditorJson] = useState<string>("");
  const [sourceMeta, setSourceMeta] = useState<{
    evidenceUri: string | null;
    gitRelPath: string | null;
    sourceLabel: string;
  }>({
    evidenceUri: null,
    gitRelPath: null,
    sourceLabel: "Chưa có gói JSON chuẩn hóa",
  });
  const [loadingSource, setLoadingSource] = useState(false);
  const [sourceWarning, setSourceWarning] = useState<string | null>(null);

  const [verifying, setVerifying] = useState(false);
  const [verifyError, setVerifyError] = useState<string | null>(null);
  const [verifyResult, setVerifyResult] = useState<VerifyEvidenceResponse | null>(null);
  const [tamperNote, setTamperNote] = useState<string | null>(null);

  const verifySeqRef = useRef<number>(0);
  const userEditedRef = useRef<boolean>(false);

  const runVerify = useCallback(
    async (payloadJson: string) => {
      if (!payloadJson.trim()) {
        setVerifyResult(null);
        setVerifyError("Hãy đóng gói hoặc dán chuỗi Canonical JSON trước khi kiểm tra.");
        return;
      }
      const seq = ++verifySeqRef.current;
      setVerifying(true);
      setVerifyError(null);
      try {
        const res = await verifyEvidence({
          evidence_json: payloadJson,
          case_id: activeCaseId ?? undefined,
          expected_evidence_hash: anchoredHash ?? undefined,
          network,
          check_onchain: true,
        });
        if (verifySeqRef.current !== seq) return;
        setVerifyResult(res);
      } catch (err) {
        if (verifySeqRef.current !== seq) return;
        setVerifyError(err instanceof Error ? err.message : "Kiểm tra bằng chứng thất bại.");
      } finally {
        if (verifySeqRef.current === seq) {
          setVerifying(false);
        }
      }
    },
    [activeCaseId, anchoredHash, network],
  );

  useEffect(() => {
    let cancelled = false;
    userEditedRef.current = false;
    setTamperNote(null);
    setVerifyResult(null);
    setVerifyError(null);

    const packagedMatchesActiveCase =
      Boolean(packagedEvidence?.canonical_json) &&
      (!onchainCase?.exists ||
        packagedEvidence?.case_id.toLowerCase() === onchainCase.case_id.toLowerCase());

    if (packagedMatchesActiveCase && packagedEvidence) {
      setOriginalJson(packagedEvidence.canonical_json);
      setEditorJson(packagedEvidence.canonical_json);
      setSourceMeta({
        evidenceUri: onchainCase?.evidence_uri ?? packagedEvidence.evidence_uri,
        gitRelPath: packagedEvidence.storage_receipt?.git_rel_path ?? null,
        sourceLabel: "Gói Canonical JSON đã đóng gói (IPFS CIDv1)",
      });
      setSourceWarning(null);
      setLoadingSource(false);
      return;
    }

    if (onchainCase?.exists && onchainCase.case_id) {
      setLoadingSource(true);
      setSourceWarning(null);
      void fetchCaseDetail(onchainCase.case_id, network)
        .then((detail) => {
          if (cancelled) return;
          const gitRel =
            detail.cid_index_entry && typeof detail.cid_index_entry.git_rel_path === "string"
              ? detail.cid_index_entry.git_rel_path
              : null;
          const uri =
            detail.onchain_case?.evidence_uri ??
            detail.history?.registered?.evidence_uri ??
            onchainCase.evidence_uri ??
            null;

          if (detail.canonical_json) {
            setOriginalJson(detail.canonical_json);
            setEditorJson(detail.canonical_json);
            setSourceMeta({
              evidenceUri: uri,
              gitRelPath: gitRel,
              sourceLabel: "Tải từ kho lưu IPFS / Git",
            });
            setSourceWarning(null);
          } else {
            setOriginalJson("");
            setEditorJson("");
            setSourceMeta({
              evidenceUri: uri,
              gitRelPath: gitRel,
              sourceLabel: "Đã có case on-chain, chưa có bản JSON cục bộ",
            });
            setSourceWarning(
              "Không tìm thấy tệp JSON cục bộ cho case_id này. Hãy dán JSON vào ô bên dưới hoặc đóng gói lại.",
            );
          }
        })
        .catch((err) => {
          if (cancelled) return;
          setSourceWarning(
            err instanceof Error ? err.message : "Không tải được Canonical JSON từ kho lưu.",
          );
        })
        .finally(() => {
          if (!cancelled) setLoadingSource(false);
        });
      return () => {
        cancelled = true;
      };
    }

    setOriginalJson("");
    setEditorJson("");
    setSourceMeta({
      evidenceUri: null,
      gitRelPath: null,
      sourceLabel: "Chưa có gói JSON chuẩn hóa",
    });
    setSourceWarning(null);
    setLoadingSource(false);
    return undefined;
  }, [
    network,
    onchainCase?.case_id,
    onchainCase?.exists,
    onchainCase?.evidence_uri,
    packagedEvidence,
  ]);

  useEffect(() => {
    if (!userEditedRef.current) return;
    if (!editorJson.trim()) return;
    const timer = window.setTimeout(() => {
      userEditedRef.current = false;
      void runVerify(editorJson);
    }, 350);
    return () => window.clearTimeout(timer);
  }, [editorJson, runVerify]);

  const liveHash = useMemo(() => {
    if (!editorJson) return null;
    try {
      return computeEvidenceKeccak256(editorJson);
    } catch {
      return null;
    }
  }, [editorJson]);

  const hashMatchesAnchor = Boolean(
    liveHash && anchoredHash && liveHash.toLowerCase() === anchoredHash.toLowerCase(),
  );

  const byteDiff = useMemo(
    () => (originalJson ? summarizeByteDiff(originalJson, editorJson) : { modified: false, snippet: null }),
    [originalJson, editorJson],
  );

  const handleSimulateTamper = () => {
    if (!editorJson) return;
    const { mutated, description } = mutateOneByteDeterministic(editorJson);
    userEditedRef.current = false;
    setEditorJson(mutated);
    setTamperNote(description);
    void runVerify(mutated);
  };

  const handleRestoreOriginal = () => {
    if (!originalJson) return;
    userEditedRef.current = false;
    setEditorJson(originalJson);
    setTamperNote(null);
    void runVerify(originalJson);
  };

  const handleManualChange = (nextVal: string) => {
    userEditedRef.current = true;
    setEditorJson(nextVal);
    if (originalJson && nextVal === originalJson) {
      setTamperNote(null);
    }
  };

  const diag = (verifyResult?.diagnostics ?? {}) as {
    raw_hash_matches?: boolean;
    canonical_match?: boolean;
    identity_match?: boolean;
    schema_errors?: string[];
    identity_errors?: string[];
  };

  const isPackagedOffchainOnly = Boolean(
    verifyResult &&
      verifyResult.offchain_verified &&
      verifyResult.onchain_verified !== true &&
      !verifyResult.onchain_case?.exists,
  );

  return (
    <div className="space-y-4">
      {/* Header & Source Bar */}
      <div className="space-y-3 rounded-2xl border-2 border-ink bg-paper p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <FileCheck2 className="h-4 w-4 text-forest" />
            <h5 className="text-xs font-black uppercase tracking-wider text-ink">
              Kiểm chứng toàn vẹn &amp; Thử sửa 1 byte
            </h5>
          </div>
          <span className="rounded-full border border-ink/30 bg-white px-2.5 py-0.5 font-mono text-[10px] font-bold text-ink">
            {sourceMeta.sourceLabel}
          </span>
        </div>

        {(sourceMeta.evidenceUri || sourceMeta.gitRelPath) && (
          <div className="flex flex-wrap items-center gap-x-4 gap-y-1 font-mono text-[11px] font-bold text-muted">
            {sourceMeta.evidenceUri && (
              <span>
                URI: <span className="text-ink">{sourceMeta.evidenceUri}</span>
              </span>
            )}
            {sourceMeta.gitRelPath && (
              <span>
                Mirror: <span className="text-forest">{sourceMeta.gitRelPath}</span>
              </span>
            )}
          </div>
        )}

        {!loadingSource && !originalJson && !editorJson && (
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border-2 border-ink bg-butter p-3.5 text-xs">
            <div>
              <div className="font-black text-ink">Chưa có gói Canonical JSON nào được nạp</div>
              <p className="mt-0.5 font-semibold text-ink/80">
                Hãy đóng gói ở tab Đồng thuận On-Chain trước, hoặc dán JSON vào bên dưới.
              </p>
            </div>
            <button
              type="button"
              onClick={onOpenQuorumTab}
              className="kt-btn inline-flex items-center gap-1.5 rounded-full bg-paper px-3.5 py-1.5 text-xs font-black text-ink"
            >
              Sang tab Đồng thuận
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
        )}

        {sourceWarning && (
          <div className="rounded-xl border-2 border-ink bg-butter px-3 py-2 text-xs font-bold text-ink">
            {sourceWarning}
          </div>
        )}

        {loadingSource && (
          <div className="flex items-center gap-2 text-xs font-bold text-ink">
            <Loader2 className="h-4 w-4 animate-spin" />
            Đang tải Canonical JSON từ kho lưu IPFS / Git...
          </div>
        )}
      </div>

      {/* Side-by-Side Hash Check */}
      <div
        data-guide="tamper-hash-box"
        className="space-y-2.5 rounded-2xl border-2 border-ink bg-paper p-4"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-1.5 text-xs font-black uppercase tracking-wider text-ink">
            <Fingerprint className="h-4 w-4 text-forest" />
            Đối chiếu mã băm keccak256
          </div>
          {originalJson && (
            <span
              className={`rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-black ${
                byteDiff.modified
                  ? "border-ink bg-blush text-danger"
                  : "border-ink bg-lime-soft text-forest"
              }`}
            >
              {byteDiff.modified ? "Đã bị chỉnh sửa" : "Nguyên vẹn (0 byte thay đổi)"}
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
          <div className="rounded-xl border border-ink/20 bg-white px-3 py-2">
            <div className="text-[10px] font-extrabold uppercase tracking-wider text-muted">
              {onchainCase?.exists ? "Hash neo on-chain (D1)" : "Hash gốc đã đóng gói"}
            </div>
            <div className="mt-1 break-all font-mono text-[11px] font-bold text-ink">
              {anchoredHash ?? "Chưa neo on-chain"}
            </div>
          </div>

          <div
            className={`rounded-xl border-2 px-3 py-2 ${
              !liveHash || !anchoredHash
                ? "border-ink/20 bg-white"
                : hashMatchesAnchor
                  ? "border-ink bg-lime-soft"
                  : "border-ink bg-blush"
            }`}
          >
            <div className="text-[10px] font-extrabold uppercase tracking-wider text-muted">
              Hash tính lại từ trình soạn thảo
            </div>
            <div
              className={`mt-1 break-all font-mono text-[11px] font-black ${
                !liveHash || !anchoredHash
                  ? "text-ink"
                  : hashMatchesAnchor
                    ? "text-forest"
                    : "text-danger"
              }`}
            >
              {liveHash ?? "—"}
            </div>
          </div>
        </div>

        {(tamperNote || byteDiff.snippet) && (
          <div className="rounded-xl border border-ink bg-blush px-3 py-1.5 font-mono text-[11px] font-bold text-danger">
            {tamperNote ?? byteDiff.snippet}
          </div>
        )}
      </div>

      {/* Editor & Buttons */}
      <div className="space-y-3 rounded-2xl border-2 border-ink bg-paper p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="text-xs font-black text-ink">Dữ liệu bằng chứng Canonical JSON</div>
            <div className="text-[11px] font-semibold text-muted">
              Thử bấm nút sửa 1 byte để thấy smart contract lập tức từ chối dữ liệu giả mạo.
            </div>
          </div>
          <span className="font-mono text-[10px] font-bold text-muted">
            {new TextEncoder().encode(editorJson).length} bytes
          </span>
        </div>

        <textarea
          value={editorJson}
          onChange={(e) => handleManualChange(e.target.value)}
          rows={6}
          spellCheck={false}
          aria-label="Trình chỉnh sửa Canonical Evidence JSON"
          placeholder='{"case_schema_version":"1.0",...}'
          className={`w-full rounded-xl border-2 bg-white p-3 font-mono text-[11px] font-semibold leading-relaxed text-ink outline-none ${
            byteDiff.modified ? "border-danger" : "border-ink/40 focus:border-ink"
          }`}
        />

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={!editorJson.trim() || verifying}
            onClick={() => void runVerify(editorJson)}
            className="kt-btn inline-flex items-center gap-1.5 rounded-full bg-lime-brand px-4 py-2 text-xs font-black text-ink"
          >
            {verifying ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
            Kiểm tra khớp on-chain
          </button>

          <button
            type="button"
            disabled={!editorJson.trim() || verifying}
            onClick={handleSimulateTamper}
            className="kt-btn inline-flex items-center gap-1.5 rounded-full bg-blush px-4 py-2 text-xs font-black text-danger"
          >
            <Zap className="h-3.5 w-3.5" />
            Sửa thử 1 byte
          </button>

          {originalJson && editorJson !== originalJson && (
            <button
              type="button"
              disabled={verifying}
              onClick={handleRestoreOriginal}
              className="kt-btn inline-flex items-center gap-1.5 rounded-full bg-white px-4 py-2 text-xs font-extrabold text-ink"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Khôi phục bản gốc
            </button>
          )}
        </div>
      </div>

      {/* Verification Outcome */}
      {verifyError && (
        <div className="rounded-2xl border-2 border-ink bg-blush p-3 text-xs font-bold text-danger">
          {verifyError}
        </div>
      )}

      {verifyResult && (
        <div
          className={`space-y-3 rounded-2xl border-2 border-ink p-4 ${
            verifyResult.verified
              ? "bg-lime-soft"
              : isPackagedOffchainOnly
                ? "bg-butter"
                : "bg-blush"
          }`}
        >
          <div className="flex items-start gap-2.5">
            {verifyResult.verified ? (
              <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-forest" />
            ) : isPackagedOffchainOnly ? (
              <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-ink" />
            ) : (
              <AlertOctagon className="mt-0.5 h-5 w-5 shrink-0 text-danger" />
            )}
            <div>
              <div className="text-sm font-black text-ink">
                {verifyResult.verified
                  ? "KHỚP HOÀN TOÀN — verify_evidence() == true"
                  : isPackagedOffchainOnly
                    ? !verifyResult.rpc_connected
                      ? "HỢP LỆ CỤC BỘ (RPC đang ngoại tuyến)"
                      : "HỢP LỆ CỤC BỘ (Chưa đăng ký lên blockchain)"
                    : "PHÁT HIỆN GIẢ MẠO — verify_evidence() == false"}
              </div>
              <p className="mt-0.5 text-xs font-bold text-ink/85">
                {isPackagedOffchainOnly
                  ? !verifyResult.rpc_connected
                    ? "Byte JSON và mã băm keccak256 khớp cục bộ; kết nối RPC để đối chiếu on-chain."
                    : "Dữ liệu khớp cục bộ; hãy sang tab Đồng thuận On-Chain để đăng ký lên sổ kiểm toán."
                  : verifyResult.summary_message}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-2 font-mono text-[11px] sm:grid-cols-3">
            <div className="rounded-xl border border-ink/25 bg-white px-3 py-2">
              <div className="text-[10px] font-bold text-muted">On-Chain verify_evidence()</div>
              <div
                className={`mt-0.5 font-black ${
                  verifyResult.onchain_verified === true
                    ? "text-forest"
                    : !verifyResult.rpc_connected && verifyResult.onchain_verified === null
                      ? "text-ink"
                      : "text-danger"
                }`}
              >
                {verifyResult.onchain_verified === true
                  ? "TRUE"
                  : !verifyResult.rpc_connected && verifyResult.onchain_verified === null
                    ? "RPC OFFLINE"
                    : verifyResult.onchain_verified === false
                      ? "FALSE"
                      : "CHƯA KIỂM TRA"}
              </div>
            </div>

            <div className="rounded-xl border border-ink/25 bg-white px-3 py-2">
              <div className="text-[10px] font-bold text-muted">Hash cục bộ</div>
              <div
                className={`mt-0.5 font-black ${
                  diag.raw_hash_matches && diag.canonical_match ? "text-forest" : "text-danger"
                }`}
              >
                {diag.raw_hash_matches && diag.canonical_match ? "KHỚP" : "SAI LỆCH"}
              </div>
            </div>

            <div className="rounded-xl border border-ink/25 bg-white px-3 py-2">
              <div className="text-[10px] font-bold text-muted">Định danh hợp đồng</div>
              <div className={`mt-0.5 font-black ${diag.identity_match ? "text-forest" : "text-danger"}`}>
                {diag.identity_match ? "KHỚP" : "CHƯA ĐĂNG KÝ / LỖI"}
              </div>
            </div>
          </div>

          {((diag.schema_errors && diag.schema_errors.length > 0) ||
            (diag.identity_errors && diag.identity_errors.length > 0)) && (
            <div className="space-y-1 rounded-xl border border-ink bg-white p-2.5 text-[11px] font-bold text-danger">
              <div className="flex items-center gap-1.5 font-black">
                <ShieldAlert className="h-3.5 w-3.5" />
                Chi tiết lỗi đối chiếu
              </div>
              <ul className="list-disc space-y-0.5 pl-4">
                {(diag.schema_errors ?? []).map((err) => (
                  <li key={err}>{err}</li>
                ))}
                {(diag.identity_errors ?? []).map((err) => (
                  <li key={err}>{err}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
