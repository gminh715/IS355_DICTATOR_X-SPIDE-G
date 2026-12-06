import { useEffect, useMemo, useState } from "react";
import {
  AlertOctagon,
  AlertTriangle,
  ArrowRight,
  Check,
  CheckCircle2,
  Clock,
  Copy,
  ExternalLink,
  FileCheck2,
  KeyRound,
  Loader2,
  Package,
  Scale,
  ShieldAlert,
  ShieldCheck,
  ThumbsDown,
  ThumbsUp,
  UserCheck,
  Wallet,
} from "lucide-react";
import { anvilAct, fetchCaseDetail, packageEvidence } from "../api/client";
import type {
  AnvilAuditorInfo,
  AttestationEvent,
  BadgeStatus,
  CaseHistory,
  InterceptRequest,
  InterceptResponse,
  NetworkName,
  OnChainCase,
  PackageEvidenceResponse,
  StatusResponse,
} from "../api/types";
import {
  CHAIN_CONFIGS,
  computeReasonHashHex,
  getExplorerTxUrl,
  truncateAddress,
} from "../web3/chains";
import type { ContractTxReceipt, WalletController } from "../web3/useWallet";

type AuditorKey = "auditor_1" | "auditor_2" | "auditor_3";
type SignerMode = "anvil" | "metamask";

interface QuorumActionPanelProps {
  data: InterceptResponse;
  targetRequest: InterceptRequest | null;
  network: NetworkName;
  status: StatusResponse | null;
  wallet: WalletController;
  packagedEvidence: PackageEvidenceResponse | null;
  onPackagedEvidence: (pkg: PackageEvidenceResponse) => void;
  onCaseStateUpdated: (update: {
    onchainCase: OnChainCase;
    history: CaseHistory | null;
    badgeStatus: BadgeStatus;
  }) => void;
  onOpenTamperTab: () => void;
}

const DEFAULT_ANVIL_AUDITORS: AnvilAuditorInfo[] = [
  {
    label: "auditor_1",
    display_name: "Kiểm toán #1",
    address: "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
  },
  {
    label: "auditor_2",
    display_name: "Kiểm toán #2",
    address: "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC",
  },
  {
    label: "auditor_3",
    display_name: "Kiểm toán #3",
    address: "0x90F79bf6EB2c4f870365E785982E1f101E93b906",
  },
];

function badgeFromOnChainCase(c: OnChainCase | null): BadgeStatus {
  if (!c || !c.exists) return "Unverified";
  switch (c.status_label) {
    case "Approved":
      return "Flagged by Quorum";
    case "Open":
      return "Under Review";
    case "Disputed":
      return "Disputed";
    case "Rejected":
      return "Rejected";
    default:
      return "Unverified";
  }
}

function statusPillMeta(c: OnChainCase | null, defaultThreshold: number) {
  if (!c || !c.exists) {
    return {
      label: "Chưa đăng ký",
      classes: "border-ink/40 bg-white text-muted",
    };
  }
  const k = c.required_threshold ?? defaultThreshold;
  switch (c.status_label) {
    case "Approved":
      return {
        label: `Đã chặn (${c.approve_count}/${k})`,
        classes: "border-ink bg-blush text-danger",
      };
    case "Disputed":
      return {
        label: `Tranh chấp (A:${c.approve_count} · R:${c.reject_count})`,
        classes: "border-ink bg-butter text-ink",
      };
    case "Rejected":
      return {
        label: `Đã bác bỏ (${c.reject_count}/${k})`,
        classes: "border-ink bg-lime-soft text-forest",
      };
    default:
      return {
        label: `Đang mở (${c.approve_count}/${k})`,
        classes: "border-ink bg-butter text-ink",
      };
  }
}

function decisionPillClasses(decision: number): string {
  if (decision === 1) return "border-ink bg-blush text-danger";
  if (decision === 2) return "border-ink bg-lime-soft text-forest";
  return "border-ink bg-butter text-ink";
}

export function QuorumActionPanel({
  data,
  targetRequest,
  network,
  status,
  wallet,
  packagedEvidence,
  onPackagedEvidence,
  onCaseStateUpdated,
  onOpenTamperTab,
}: QuorumActionPanelProps) {
  const isAnvil = network === "anvil";
  const [signerMode, setSignerMode] = useState<SignerMode>(isAnvil ? "anvil" : "metamask");
  const [selectedAuditor, setSelectedAuditor] = useState<AuditorKey>("auditor_1");
  const [reasonNote, setReasonNote] = useState("");
  const [packaging, setPackaging] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const [lastAnvilReceipt, setLastAnvilReceipt] = useState<{
    txHash: string;
    blockNumber: number;
    gasUsed: number;
    sender: string;
    actionLabel: string;
  } | null>(null);
  const [lastMetaMaskReceipt, setLastMetaMaskReceipt] = useState<ContractTxReceipt | null>(null);
  const [copiedField, setCopiedField] = useState<string | null>(null);

  useEffect(() => {
    setSignerMode(isAnvil ? "anvil" : "metamask");
  }, [isAnvil]);

  const activeCase = data.onchain.case;
  const activeHistory = data.onchain.history;
  const caseExists = Boolean(activeCase && activeCase.exists);
  const defaultThreshold = status?.active_contract?.threshold ?? 2;
  const requiredThreshold = activeCase?.required_threshold ?? defaultThreshold;
  const d1Address =
    data.onchain.d1_address ??
    status?.active_contract?.address ??
    status?.networks?.[network]?.d1_address ??
    packagedEvidence?.tx_params.contract_address ??
    null;

  const anvilAuditors = useMemo(() => {
    const list = status?.anvil_auditors?.length ? status.anvil_auditors : DEFAULT_ANVIL_AUDITORS;
    return list.filter(
      (a): a is AnvilAuditorInfo & { label: AuditorKey } =>
        a.label === "auditor_1" || a.label === "auditor_2" || a.label === "auditor_3",
    );
  }, [status?.anvil_auditors]);

  const auditorLabelByAddress = useMemo(() => {
    const map: Record<string, string> = {};
    for (const item of anvilAuditors) {
      map[item.address.toLowerCase()] = item.display_name;
    }
    return map;
  }, [anvilAuditors]);

  const latestVoteByAddress = useMemo(() => {
    const votes: Record<string, AttestationEvent> = {};
    for (const att of activeHistory?.attestations ?? []) {
      votes[att.auditor.toLowerCase()] = att;
    }
    return votes;
  }, [activeHistory?.attestations]);

  const activeCaseId = activeCase?.case_id ?? packagedEvidence?.case_id ?? null;
  const activeEvidenceHash = activeCase?.evidence_hash ?? packagedEvidence?.evidence_hash ?? null;
  const activeModelVersionHash =
    activeCase?.model_version_hash ??
    packagedEvidence?.tx_params.model_version_hash ??
    data.analysis.model_version_hash;
  const activeEvidenceUri =
    activeCase?.evidence_uri ??
    activeHistory?.registered?.evidence_uri ??
    packagedEvidence?.evidence_uri ??
    null;

  const reasonHashPreview = useMemo(() => computeReasonHashHex(reasonNote), [reasonNote]);

  const activeAuditorObj =
    anvilAuditors.find((a) => a.label === selectedAuditor) ?? anvilAuditors[0];
  const selectedAuditorVote = activeAuditorObj
    ? latestVoteByAddress[activeAuditorObj.address.toLowerCase()]
    : undefined;

  const metaMaskVote = wallet.address
    ? latestVoteByAddress[wallet.address.toLowerCase()]
    : undefined;

  const statusMeta = statusPillMeta(activeCase, requiredThreshold);
  const approvePct = Math.min(
    100,
    Math.round(((activeCase?.approve_count ?? 0) / Math.max(1, requiredThreshold)) * 100),
  );
  const rejectPct = Math.min(
    100,
    Math.round(((activeCase?.reject_count ?? 0) / Math.max(1, requiredThreshold)) * 100),
  );

  const handleCopy = async (field: string, value: string) => {
    try {
      await navigator.clipboard.writeText(value);
      setCopiedField(field);
      window.setTimeout(() => setCopiedField((prev) => (prev === field ? null : prev)), 1400);
    } catch {
      // Ignore clipboard failures.
    }
  };

  const handlePackageEvidence = async () => {
    setActionError(null);
    setPackaging(true);
    try {
      const payload = targetRequest?.bytecode_hex
        ? {
            bytecode_hex: targetRequest.bytecode_hex,
            subject_address: targetRequest.subject_address ?? data.analysis.subject_address,
            source_chain_id: targetRequest.source_chain_id ?? data.analysis.source_chain_id,
            network,
            persist: true,
          }
        : targetRequest?.vault_id || data.vault?.vault_id
          ? {
              vault_id: targetRequest?.vault_id ?? data.vault?.vault_id,
              network,
              persist: true,
            }
          : targetRequest?.sample_id
            ? {
                sample_id: targetRequest.sample_id,
                network,
                persist: true,
              }
            : {
                subject_address: targetRequest?.subject_address ?? data.analysis.subject_address,
                rpc_url: targetRequest?.rpc_url,
                source_chain_id: targetRequest?.source_chain_id ?? data.analysis.source_chain_id,
                network,
                persist: true,
              };

      const pkg = await packageEvidence(payload);
      onPackagedEvidence(pkg);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Đóng gói bằng chứng IPFS thất bại.");
    } finally {
      setPackaging(false);
    }
  };

  const advanceToNextUnvotedAuditor = (
    justActed: AuditorKey,
    nextHistory: CaseHistory | null | undefined,
  ) => {
    const voted = new Set(
      (nextHistory?.attestations ?? []).map((att) => att.auditor.toLowerCase()),
    );
    const actedItem = anvilAuditors.find((a) => a.label === justActed);
    if (actedItem) {
      voted.add(actedItem.address.toLowerCase());
    }
    const nextCandidate = anvilAuditors.find((a) => !voted.has(a.address.toLowerCase()));
    if (nextCandidate) {
      setSelectedAuditor(nextCandidate.label);
    }
  };

  const handleAnvilRegister = async () => {
    if (!isAnvil || !packagedEvidence) return;
    setActionError(null);
    setLastAnvilReceipt(null);
    setSubmitting(true);
    try {
      const res = await anvilAct({
        action: "register_case",
        network: "anvil",
        auditor: selectedAuditor,
        case_id: packagedEvidence.case_id,
        subject: packagedEvidence.tx_params.subject,
        subject_chain_id: packagedEvidence.tx_params.subject_chain_id,
        evidence_hash: packagedEvidence.evidence_hash,
        model_version_hash: packagedEvidence.tx_params.model_version_hash,
        evidence_uri: packagedEvidence.evidence_uri,
      });

      const mergedCase: OnChainCase = {
        ...res.onchain_case,
        evidence_uri: res.history.registered?.evidence_uri ?? packagedEvidence.evidence_uri,
        registered_block_number: res.history.registered?.block_number ?? null,
        registered_tx_hash: res.history.registered?.tx_hash ?? null,
      };

      setLastAnvilReceipt({
        txHash: String(res.tx.tx_hash ?? res.receipt.tx_hash ?? ""),
        blockNumber: Number(res.receipt.block_number ?? res.tx.block_number ?? 0),
        gasUsed: Number(res.receipt.gas_used ?? res.tx.gas_used ?? 0),
        sender: res.auditor_address,
        actionLabel: `Đã đăng ký hồ sơ bởi ${activeAuditorObj?.display_name ?? selectedAuditor}`,
      });

      onCaseStateUpdated({
        onchainCase: mergedCase,
        history: res.history,
        badgeStatus: badgeFromOnChainCase(mergedCase),
      });
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Đăng ký case trên Anvil thất bại.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleAnvilAttest = async (decision: 1 | 2 | 3) => {
    if (!isAnvil || !activeCaseId) return;
    setActionError(null);
    setLastAnvilReceipt(null);
    setSubmitting(true);
    try {
      const res = await anvilAct({
        action: "attest",
        network: "anvil",
        auditor: selectedAuditor,
        case_id: activeCaseId,
        decision,
        reason: reasonNote,
      });

      const mergedCase: OnChainCase = {
        ...res.onchain_case,
        evidence_uri: activeEvidenceUri ?? res.history.registered?.evidence_uri ?? null,
        registered_block_number:
          activeCase?.registered_block_number ?? res.history.registered?.block_number ?? null,
        registered_tx_hash:
          activeCase?.registered_tx_hash ?? res.history.registered?.tx_hash ?? null,
      };

      const decName = decision === 1 ? "Xác nhận rủi ro" : decision === 2 ? "Bác bỏ" : "Cần xem lại";
      setLastAnvilReceipt({
        txHash: String(res.tx.tx_hash ?? res.receipt.tx_hash ?? ""),
        blockNumber: Number(res.receipt.block_number ?? res.tx.block_number ?? 0),
        gasUsed: Number(res.receipt.gas_used ?? res.tx.gas_used ?? 0),
        sender: res.auditor_address,
        actionLabel: `${activeAuditorObj?.display_name ?? selectedAuditor} đã bỏ phiếu: ${decName}`,
      });

      onCaseStateUpdated({
        onchainCase: mergedCase,
        history: res.history,
        badgeStatus: badgeFromOnChainCase(mergedCase),
      });

      advanceToNextUnvotedAuditor(selectedAuditor, res.history);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Bỏ phiếu trên Anvil thất bại.");
    } finally {
      setSubmitting(false);
    }
  };

  const syncCaseFromBackend = async (caseId: string) => {
    const detail = await fetchCaseDetail(caseId, network);
    if (detail.onchain_case && detail.onchain_case.exists) {
      const mergedCase: OnChainCase = {
        ...detail.onchain_case,
        evidence_uri: detail.history?.registered?.evidence_uri ?? activeEvidenceUri,
        registered_block_number: detail.history?.registered?.block_number ?? null,
        registered_tx_hash: detail.history?.registered?.tx_hash ?? null,
      };
      onCaseStateUpdated({
        onchainCase: mergedCase,
        history: detail.history,
        badgeStatus: badgeFromOnChainCase(mergedCase),
      });
    }
  };

  const handleMetaMaskRegister = async () => {
    if (!packagedEvidence) return;
    if (!d1Address) {
      setActionError(`Chưa cấu hình địa chỉ hợp đồng D1 cho mạng ${network}.`);
      return;
    }
    setActionError(null);
    setLastMetaMaskReceipt(null);
    setSubmitting(true);
    try {
      const receipt = await wallet.registerCaseOnChain({
        contractAddress: d1Address,
        caseId: packagedEvidence.case_id,
        subject: packagedEvidence.tx_params.subject,
        subjectChainId: packagedEvidence.tx_params.subject_chain_id,
        evidenceHash: packagedEvidence.evidence_hash,
        modelVersionHash: packagedEvidence.tx_params.model_version_hash,
        evidenceUri: packagedEvidence.evidence_uri,
      });
      setLastMetaMaskReceipt(receipt);
      await syncCaseFromBackend(packagedEvidence.case_id);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Đăng ký bằng MetaMask thất bại.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleMetaMaskAttest = async (decision: 1 | 2 | 3) => {
    if (!activeCaseId) return;
    if (!d1Address) {
      setActionError(`Chưa cấu hình địa chỉ hợp đồng D1 cho mạng ${network}.`);
      return;
    }
    setActionError(null);
    setLastMetaMaskReceipt(null);
    setSubmitting(true);
    try {
      const receipt = await wallet.attestCaseOnChain({
        contractAddress: d1Address,
        caseId: activeCaseId,
        decision,
        reasonText: reasonNote,
      });
      setLastMetaMaskReceipt(receipt);
      await syncCaseFromBackend(activeCaseId);
    } catch (err) {
      setActionError(err instanceof Error ? err.message : "Bỏ phiếu bằng MetaMask thất bại.");
    } finally {
      setSubmitting(false);
    }
  };

  const formatActor = (addr: string) => {
    const label = auditorLabelByAddress[addr.toLowerCase()];
    return label ? `${label} (${truncateAddress(addr)})` : truncateAddress(addr);
  };

  return (
    <div className="space-y-4">
      {/* Quorum Status Header */}
      <div
        data-guide="quorum-status-box"
        className="space-y-3 rounded-2xl border-2 border-ink bg-paper p-4"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Scale className="h-4 w-4 text-forest" />
            <h5 className="text-xs font-black uppercase tracking-wider text-ink">
              Hội đồng đồng thuận k-of-n (Sổ kiểm toán D1)
            </h5>
          </div>
          <span className={`rounded-full border-2 px-3 py-0.5 text-xs font-black ${statusMeta.classes}`}>
            {statusMeta.label}
          </span>
        </div>

        {/* Progress Bars */}
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <div className="rounded-xl border-2 border-ink/20 bg-white p-3">
            <div className="flex items-center justify-between text-xs font-extrabold">
              <span className="text-danger">Phiếu xác nhận Ponzi</span>
              <span className="font-mono font-black text-ink tabular-nums">
                {activeCase?.approve_count ?? 0} / {requiredThreshold}
              </span>
            </div>
            <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full border border-ink/20 bg-paper">
              <div
                className="h-full rounded-full bg-danger transition-all duration-300"
                style={{ width: `${approvePct}%` }}
              />
            </div>
          </div>

          <div className="rounded-xl border-2 border-ink/20 bg-white p-3">
            <div className="flex items-center justify-between text-xs font-extrabold">
              <span className="text-forest">Phiếu bác bỏ / Xem lại</span>
              <span className="font-mono font-black text-ink tabular-nums">
                Bác bỏ: {activeCase?.reject_count ?? 0}/{requiredThreshold} · Xem lại:{" "}
                {activeCase?.review_count ?? 0}
              </span>
            </div>
            <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full border border-ink/20 bg-paper">
              <div
                className="h-full rounded-full bg-forest transition-all duration-300"
                style={{ width: `${rejectPct}%` }}
              />
            </div>
          </div>
        </div>

        {activeCase?.status_label === "Approved" && (
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border-2 border-ink bg-blush px-4 py-3 text-xs font-bold text-ink">
            <div className="flex items-center gap-2">
              <AlertOctagon className="h-4 w-4 shrink-0 text-danger" />
              <span>
                <strong>ĐÃ CHẶN ON-CHAIN ({activeCase.approve_count}/{requiredThreshold}):</strong>{" "}
                Nhãn trên sàn Vault đã được đồng bộ trực tiếp theo {CHAIN_CONFIGS[network].label}.
              </span>
            </div>
            <button
              type="button"
              onClick={onOpenTamperTab}
              className="kt-btn inline-flex items-center gap-1 rounded-full bg-paper px-3 py-1 text-xs font-black text-ink"
            >
              Thử kiểm tra giả mạo
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
        )}

        {activeCase?.status_label === "Disputed" && (
          <div className="flex items-center gap-2 rounded-2xl border-2 border-ink bg-butter px-4 py-2.5 text-xs font-bold text-ink">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>
              <strong>Đang có ý kiến trái chiều:</strong> Kiểm toán viên thứ ba có thể bỏ phiếu để phân định.
            </span>
          </div>
        )}
      </div>

      {/* Step 1: Canonical Evidence */}
      <div className="space-y-3 rounded-2xl border-2 border-ink bg-paper p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-xs font-black uppercase tracking-wider text-ink">
            <Package className="h-4 w-4 text-forest" />
            Bước 1 · Đóng gói bằng chứng IPFS
          </div>
          {packagedEvidence && (
            <span className="rounded-full border border-ink bg-lime-soft px-2.5 py-0.5 font-mono text-[10px] font-black text-forest">
              Đã đóng gói ({packagedEvidence.storage_receipt?.byte_length ?? packagedEvidence.canonical_json.length} B)
            </span>
          )}
        </div>

        {!caseExists && !packagedEvidence ? (
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border-2 border-ink bg-sky-soft/50 p-4 text-xs">
            <div className="max-w-xl space-y-1">
              <div className="font-black text-ink">
                Hợp đồng này chưa có hồ sơ trên sổ kiểm toán.
              </div>
              <p className="font-semibold text-ink/80">
                Tạo gói JSON chuẩn hóa (<code className="font-mono">keccak256</code> + IPFS CIDv1) để kiểm toán viên ghi nhận lên chuỗi.
              </p>
            </div>
            <button
              type="button"
              onClick={() => void handlePackageEvidence()}
              disabled={packaging}
              className="kt-btn inline-flex items-center gap-2 rounded-full bg-lime-brand px-4 py-2 text-xs font-black text-ink"
            >
              {packaging ? <Loader2 className="h-4 w-4 animate-spin" /> : <Package className="h-4 w-4" />}
              Đóng gói bằng chứng
            </button>
          </div>
        ) : (
          <div className="space-y-2">
            <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
              {[
                { id: "case_id", label: "case_id (bytes32)", val: activeCaseId ?? "—" },
                { id: "evidence_hash", label: "evidence_hash (keccak256)", val: activeEvidenceHash ?? "—" },
                { id: "evidence_uri", label: "evidence_uri (IPFS CIDv1)", val: activeEvidenceUri ?? "Đã neo on-chain" },
                { id: "model_version_hash", label: "model_version_hash", val: activeModelVersionHash },
              ].map((row) => (
                <div
                  key={row.id}
                  className="flex items-center justify-between gap-2 rounded-xl border border-ink/20 bg-white px-3 py-2 text-xs"
                >
                  <div className="min-w-0">
                    <div className="text-[10px] font-extrabold uppercase tracking-wider text-muted">
                      {row.label}
                    </div>
                    <div className="mt-0.5 truncate font-mono text-[11px] font-bold text-ink" title={row.val}>
                      {row.val}
                    </div>
                  </div>
                  {row.val !== "—" && (
                    <button
                      type="button"
                      onClick={() => void handleCopy(row.id, row.val)}
                      className="inline-flex shrink-0 items-center gap-1 rounded-full border border-ink/30 bg-paper px-2 py-1 text-[10px] font-extrabold text-ink hover:bg-butter"
                    >
                      {copiedField === row.id ? (
                        <Check className="h-3 w-3 text-forest" />
                      ) : (
                        <Copy className="h-3 w-3 text-muted" />
                      )}
                      {copiedField === row.id ? "Đã chép" : "Chép"}
                    </button>
                  )}
                </div>
              ))}
            </div>
            {packagedEvidence?.storage_receipt?.git_rel_path && (
              <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] font-bold text-muted">
                <span>
                  Bản lưu Git:{" "}
                  <code className="font-mono text-ink">{packagedEvidence.storage_receipt.git_rel_path}</code>
                </span>
                <button
                  type="button"
                  onClick={onOpenTamperTab}
                  className="inline-flex items-center gap-1 font-black text-forest hover:underline"
                >
                  <FileCheck2 className="h-3.5 w-3.5" />
                  Mở tab Kiểm tra giả mạo
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Step 2: Signer Controls */}
      <div className="space-y-3.5 rounded-2xl border-2 border-ink bg-paper p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 text-xs font-black uppercase tracking-wider text-ink">
            <KeyRound className="h-4 w-4 text-forest" />
            Bước 2 · Đăng ký &amp; Bỏ phiếu ({CHAIN_CONFIGS[network].shortLabel})
          </div>

          <div className="inline-flex rounded-full border-2 border-ink bg-white p-0.5 text-[11px]">
            {isAnvil && (
              <button
                type="button"
                onClick={() => setSignerMode("anvil")}
                className={`rounded-full px-3 py-1 font-extrabold transition ${
                  signerMode === "anvil" ? "bg-butter text-ink" : "text-muted hover:text-ink"
                }`}
              >
                Anvil 1-Click (31337)
              </button>
            )}
            <button
              type="button"
              onClick={() => setSignerMode("metamask")}
              className={`rounded-full px-3 py-1 font-extrabold transition ${
                signerMode === "metamask" ? "bg-butter text-ink" : "text-muted hover:text-ink"
              }`}
            >
              Ví MetaMask
            </button>
          </div>
        </div>

        {!data.onchain.rpc_connected && (
          <div className="rounded-xl border-2 border-ink bg-butter px-3 py-2 text-xs font-bold text-ink">
            <strong>Mất kết nối RPC:</strong>{" "}
            {data.onchain.rpc_error ?? `Không kết nối được ${CHAIN_CONFIGS[network].label}.`}
          </div>
        )}

        {isAnvil && signerMode === "anvil" ? (
          <div className="space-y-3">
            <div className="rounded-xl border border-ink/25 bg-butter/50 px-3 py-2 text-[11px] font-bold text-ink">
              Chế độ thử nghiệm nội bộ Anvil (chainId = 31337): cho phép chuyển nhanh giữa 3 kiểm toán viên để demo bỏ phiếu 2/3.
            </div>

            <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
              {anvilAuditors.map((aud) => {
                const isSelected = selectedAuditor === aud.label;
                const vote = latestVoteByAddress[aud.address.toLowerCase()];
                return (
                  <button
                    key={aud.label}
                    type="button"
                    onClick={() => setSelectedAuditor(aud.label)}
                    className={`rounded-2xl border-2 p-2.5 text-left transition ${
                      isSelected ? "border-ink bg-butter" : "border-ink/25 bg-white hover:border-ink"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-black text-ink">{aud.display_name}</span>
                      {vote ? (
                        <span
                          className={`rounded-full border px-2 py-0.5 text-[10px] font-black ${decisionPillClasses(vote.decision)}`}
                        >
                          {vote.decision_label}
                        </span>
                      ) : (
                        <span className="rounded-full border border-ink/30 bg-paper px-2 py-0.5 text-[10px] font-bold text-muted">
                          Sẵn sàng
                        </span>
                      )}
                    </div>
                    <div className="mt-1 font-mono text-[10px] font-bold text-muted">
                      {truncateAddress(aud.address, 8, 6)}
                    </div>
                  </button>
                );
              })}
            </div>

            {caseExists && (
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-[1fr_auto] sm:items-end">
                <div>
                  <label className="block text-[10px] font-extrabold uppercase tracking-wider text-muted">
                    Ghi chú lý do (tùy chọn)
                  </label>
                  <input
                    type="text"
                    value={reasonNote}
                    onChange={(e) => setReasonNote(e.target.value)}
                    placeholder="Ví dụ: Có vòng lặp CALL chia tiền Ponzi"
                    className="mt-1 w-full rounded-xl border-2 border-ink bg-white px-3 py-2 text-xs font-bold text-ink outline-none"
                  />
                </div>
                <div className="rounded-xl border border-ink/25 bg-white px-2.5 py-2 font-mono text-[10px] font-bold text-muted">
                  hash: {truncateAddress(reasonHashPreview, 8, 5)}
                </div>
              </div>
            )}

            {!caseExists ? (
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-bold text-muted">
                  {packagedEvidence
                    ? `Sẵn sàng đăng ký hồ sơ bởi ${activeAuditorObj?.display_name ?? selectedAuditor}.`
                    : "Hãy bấm Đóng gói bằng chứng ở Bước 1 trước."}
                </span>
                <button
                  type="button"
                  disabled={!packagedEvidence || submitting || !data.onchain.rpc_connected}
                  onClick={() => void handleAnvilRegister()}
                  className="kt-btn inline-flex items-center gap-2 rounded-full bg-lime-brand px-4 py-2 text-xs font-black text-ink"
                >
                  {submitting ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <UserCheck className="h-4 w-4" />
                  )}
                  Đăng ký hồ sơ ({activeAuditorObj?.display_name ?? selectedAuditor})
                </button>
              </div>
            ) : (
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  disabled={
                    submitting || !data.onchain.rpc_connected || selectedAuditorVote?.decision === 1
                  }
                  onClick={() => void handleAnvilAttest(1)}
                  className="kt-btn inline-flex items-center gap-1.5 rounded-full bg-blush px-4 py-2 text-xs font-black text-danger"
                >
                  {submitting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ThumbsUp className="h-3.5 w-3.5" />}
                  Xác nhận Ponzi (1)
                </button>

                <button
                  type="button"
                  disabled={
                    submitting || !data.onchain.rpc_connected || selectedAuditorVote?.decision === 2
                  }
                  onClick={() => void handleAnvilAttest(2)}
                  className="kt-btn inline-flex items-center gap-1.5 rounded-full bg-lime-soft px-4 py-2 text-xs font-black text-forest"
                >
                  {submitting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ThumbsDown className="h-3.5 w-3.5" />}
                  Bác bỏ (2)
                </button>

                <button
                  type="button"
                  disabled={
                    submitting || !data.onchain.rpc_connected || selectedAuditorVote?.decision === 3
                  }
                  onClick={() => void handleAnvilAttest(3)}
                  className="kt-btn inline-flex items-center gap-1.5 rounded-full bg-butter px-4 py-2 text-xs font-black text-ink"
                >
                  {submitting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Clock className="h-3.5 w-3.5" />}
                  Cần xem lại (3)
                </button>

                {selectedAuditorVote && (
                  <span className="ml-auto font-mono text-[11px] font-bold text-muted">
                    Đã bỏ: {selectedAuditorVote.decision_label} (lần #{selectedAuditorVote.revision})
                  </span>
                )}
              </div>
            )}

            {lastAnvilReceipt && (
              <div className="rounded-2xl border-2 border-ink bg-lime-soft px-3.5 py-2.5 text-xs font-bold text-ink">
                <div className="flex flex-wrap items-center justify-between gap-2 font-black text-forest">
                  <span className="inline-flex items-center gap-1.5">
                    <CheckCircle2 className="h-4 w-4" />
                    {lastAnvilReceipt.actionLabel}
                  </span>
                  <span className="font-mono text-[11px]">
                    Block #{lastAnvilReceipt.blockNumber} · {lastAnvilReceipt.gasUsed.toLocaleString()} gas
                  </span>
                </div>
                <div className="mt-1 break-all font-mono text-[11px] text-ink/80">
                  Tx: {lastAnvilReceipt.txHash}
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="space-y-3">
            <div className="grid grid-cols-1 gap-2 rounded-2xl border border-ink/20 bg-white p-3 text-xs sm:grid-cols-3">
              <div>
                <div className="text-[10px] font-extrabold uppercase tracking-wider text-muted">
                  Ví đang kết nối
                </div>
                <div className="mt-0.5 font-mono font-bold text-ink">
                  {wallet.connected ? truncateAddress(wallet.address) : "Chưa kết nối"}
                </div>
              </div>
              <div>
                <div className="text-[10px] font-extrabold uppercase tracking-wider text-muted">
                  Vai trò
                </div>
                <div className="mt-0.5 font-black text-forest">
                  {wallet.connected
                    ? wallet.isAlsoAuditor
                      ? "Kiểm toán viên hợp lệ"
                      : wallet.role
                    : "—"}
                </div>
              </div>
              <div>
                <div className="text-[10px] font-extrabold uppercase tracking-wider text-muted">
                  Sổ D1 ({CHAIN_CONFIGS[network].shortLabel})
                </div>
                <div className="mt-0.5 font-mono font-bold text-ink">
                  {d1Address ? truncateAddress(d1Address) : "Chưa triển khai"}
                </div>
              </div>
            </div>

            {wallet.connected && !wallet.isAlsoAuditor && (
              <div className="flex items-center gap-2 rounded-xl border-2 border-ink bg-butter px-3 py-2 text-xs font-bold text-ink">
                <ShieldAlert className="h-4 w-4 shrink-0" />
                <span>
                  Ví hiện tại là <strong>{wallet.role}</strong>. Cần ví Kiểm toán viên hợp lệ để gọi{" "}
                  <code className="font-mono">register_case()</code> và{" "}
                  <code className="font-mono">attest()</code>.
                </span>
              </div>
            )}

            {caseExists && (
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-[1fr_auto] sm:items-end">
                <div>
                  <label className="block text-[10px] font-extrabold uppercase tracking-wider text-muted">
                    Ghi chú lý do (tùy chọn)
                  </label>
                  <input
                    type="text"
                    value={reasonNote}
                    onChange={(e) => setReasonNote(e.target.value)}
                    placeholder="Ví dụ: Xác nhận vòng lặp chia tiền trên CFG"
                    className="mt-1 w-full rounded-xl border-2 border-ink bg-white px-3 py-2 text-xs font-bold text-ink outline-none"
                  />
                </div>
                <div className="rounded-xl border border-ink/25 bg-white px-2.5 py-2 font-mono text-[10px] font-bold text-muted">
                  hash: {truncateAddress(reasonHashPreview, 8, 5)}
                </div>
              </div>
            )}

            <div className="flex flex-wrap items-center gap-2">
              {!wallet.connected ? (
                <button
                  type="button"
                  onClick={() => void wallet.connect()}
                  className="kt-btn inline-flex items-center gap-2 rounded-full bg-butter px-4 py-2 text-xs font-black text-ink"
                >
                  <Wallet className="h-4 w-4" />
                  Kết nối MetaMask
                </button>
              ) : wallet.chainMismatch ? (
                <button
                  type="button"
                  onClick={() => void wallet.switchNetwork(network)}
                  className="kt-btn inline-flex items-center gap-2 rounded-full bg-butter px-4 py-2 text-xs font-black text-ink"
                >
                  Đổi ví sang {CHAIN_CONFIGS[network].label}
                </button>
              ) : !caseExists ? (
                <button
                  type="button"
                  disabled={!packagedEvidence || !d1Address || submitting}
                  onClick={() => void handleMetaMaskRegister()}
                  className="kt-btn inline-flex items-center gap-2 rounded-full bg-lime-brand px-4 py-2 text-xs font-black text-ink"
                >
                  {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
                  Ký đăng ký hồ sơ trên MetaMask
                </button>
              ) : (
                <>
                  <button
                    type="button"
                    disabled={!d1Address || submitting || metaMaskVote?.decision === 1}
                    onClick={() => void handleMetaMaskAttest(1)}
                    className="kt-btn inline-flex items-center gap-1.5 rounded-full bg-blush px-4 py-2 text-xs font-black text-danger"
                  >
                    {submitting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ThumbsUp className="h-3.5 w-3.5" />}
                    Ký Xác nhận (1)
                  </button>
                  <button
                    type="button"
                    disabled={!d1Address || submitting || metaMaskVote?.decision === 2}
                    onClick={() => void handleMetaMaskAttest(2)}
                    className="kt-btn inline-flex items-center gap-1.5 rounded-full bg-lime-soft px-4 py-2 text-xs font-black text-forest"
                  >
                    {submitting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <ThumbsDown className="h-3.5 w-3.5" />}
                    Ký Bác bỏ (2)
                  </button>
                  <button
                    type="button"
                    disabled={!d1Address || submitting || metaMaskVote?.decision === 3}
                    onClick={() => void handleMetaMaskAttest(3)}
                    className="kt-btn inline-flex items-center gap-1.5 rounded-full bg-butter px-4 py-2 text-xs font-black text-ink"
                  >
                    {submitting ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Clock className="h-3.5 w-3.5" />}
                    Ký Xem lại (3)
                  </button>
                </>
              )}
            </div>

            {lastMetaMaskReceipt && (
              <div className="rounded-2xl border-2 border-ink bg-lime-soft px-3.5 py-2.5 text-xs font-bold text-ink">
                <div className="flex flex-wrap items-center justify-between gap-2 font-black text-forest">
                  <span className="inline-flex items-center gap-1.5">
                    <CheckCircle2 className="h-4 w-4" />
                    Đã xác nhận ở Block #{lastMetaMaskReceipt.blockNumber} ({lastMetaMaskReceipt.gasUsed} gas)
                  </span>
                  {getExplorerTxUrl(network, lastMetaMaskReceipt.txHash) && (
                    <a
                      href={getExplorerTxUrl(network, lastMetaMaskReceipt.txHash) ?? "#"}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 underline"
                    >
                      Explorer <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                </div>
                <div className="mt-1 break-all font-mono text-[11px] text-ink/80">
                  Tx: {lastMetaMaskReceipt.txHash}
                </div>
              </div>
            )}
          </div>
        )}

        {actionError && (
          <div className="rounded-xl border-2 border-ink bg-blush px-3 py-2 text-xs font-bold text-danger">
            {actionError}
          </div>
        )}
      </div>

      {/* Step 3: Event Timeline */}
      <div className="space-y-3 rounded-2xl border-2 border-ink bg-paper p-4">
        <div className="flex items-center justify-between text-xs font-black uppercase tracking-wider text-ink">
          <span>Lịch sử sự kiện On-Chain</span>
          <span className="font-mono text-[10px] font-bold text-muted">
            CaseRegistered · Attested · StatusChanged
          </span>
        </div>

        {!activeHistory ||
        (!activeHistory.registered &&
          activeHistory.attestations.length === 0 &&
          activeHistory.status_changes.length === 0) ? (
          <div className="rounded-xl border-2 border-dashed border-ink/25 bg-white px-3 py-4 text-center text-xs font-bold text-muted">
            Chưa có sự kiện nào trên {CHAIN_CONFIGS[network].label}.
          </div>
        ) : (
          <div className="space-y-2 text-xs">
            {activeHistory.registered && (
              <div className="rounded-xl border border-ink/25 bg-sky-soft/45 px-3 py-2">
                <div className="flex flex-wrap items-center justify-between gap-2 font-bold text-ink">
                  <span>Đăng ký bởi {formatActor(activeHistory.registered.registrant)}</span>
                  <span className="font-mono text-[10px] text-muted">
                    Block #{activeHistory.registered.block_number}
                  </span>
                </div>
                <div className="mt-1 flex flex-wrap items-center justify-between gap-2 font-mono text-[10px] text-muted">
                  <span className="truncate">{activeHistory.registered.evidence_uri}</span>
                  {getExplorerTxUrl(network, activeHistory.registered.tx_hash) ? (
                    <a
                      href={getExplorerTxUrl(network, activeHistory.registered.tx_hash) ?? "#"}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 font-bold text-forest underline"
                    >
                      {truncateAddress(activeHistory.registered.tx_hash)}{" "}
                      <ExternalLink className="h-3 w-3" />
                    </a>
                  ) : (
                    <span>{truncateAddress(activeHistory.registered.tx_hash)}</span>
                  )}
                </div>
              </div>
            )}

            {activeHistory.attestations.map((att) => (
              <div
                key={`${att.tx_hash}-${att.revision}`}
                className="rounded-xl border border-ink/25 bg-white px-3 py-2"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-black text-ink">Bỏ phiếu</span>
                    <span
                      className={`rounded-full border px-2 py-0.5 text-[10px] font-black ${decisionPillClasses(att.decision)}`}
                    >
                      {att.decision_label}
                    </span>
                    <span className="font-bold text-ink/80">bởi {formatActor(att.auditor)}</span>
                    <span className="font-mono text-[10px] text-muted">lần #{att.revision}</span>
                  </div>
                  <span className="font-mono text-[10px] font-bold text-muted">
                    Block #{att.block_number}
                  </span>
                </div>
              </div>
            ))}

            {activeHistory.status_changes.map((sc, idx) => (
              <div
                key={`${sc.tx_hash}-${idx}`}
                className="rounded-xl border border-ink/25 bg-blush/55 px-3 py-2"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 font-bold text-ink">
                  <span>
                    Đổi trạng thái: {sc.old_status_label} → {sc.new_status_label}
                  </span>
                  <span className="font-mono text-[10px] text-muted">
                    Block #{sc.block_number} · {truncateAddress(sc.tx_hash)}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
