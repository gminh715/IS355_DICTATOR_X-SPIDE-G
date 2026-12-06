import { useEffect, useState } from "react";
import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ExternalLink,
  Loader2,
  Microscope,
  Scale,
  Shield,
  ShieldAlert,
  ShieldCheck,
  Wallet,
  X,
} from "lucide-react";
import type {
  BadgeStatus,
  CaseHistory,
  InterceptRequest,
  InterceptResponse,
  InterceptTargetPreview,
  NetworkName,
  OnChainCase,
  PackageEvidenceResponse,
  StatusResponse,
  Verdict,
} from "../api/types";
import { CHAIN_CONFIGS, getExplorerTxUrl, truncateAddress } from "../web3/chains";
import type { DirectDepositReceipt, WalletController } from "../web3/useWallet";
import { ForensicDrawer, type ForensicTabKey } from "./ForensicDrawer";
import { RiskGauge } from "./RiskGauge";
import { translateAlert, translateVerdict } from "./ui";

interface WalletSenderProps {
  connected: boolean;
  chainMismatch: boolean;
  connect: () => Promise<void>;
  switchNetwork: (network: NetworkName) => Promise<boolean>;
  sendDirectDeposit: (toAddress: string, depositEth: number) => Promise<DirectDepositReceipt>;
}

interface FirewallModalProps {
  isOpen: boolean;
  scanningTarget: InterceptTargetPreview | null;
  targetRequest: InterceptRequest | null;
  loading: boolean;
  error: string | null;
  data: InterceptResponse | null;
  network: NetworkName;
  status: StatusResponse | null;
  wallet: WalletController;
  drawerOpen?: boolean;
  drawerTab?: ForensicTabKey;
  onDrawerOpenChange?: (open: boolean) => void;
  onDrawerTabChange?: (tab: ForensicTabKey) => void;
  onOnChainStateUpdated: (update: {
    onchainCase: OnChainCase;
    history: CaseHistory | null;
    badgeStatus: BadgeStatus;
  }) => void;
  onClose: () => void;
}

export interface BypassedTarget {
  name: string;
  subjectAddress: string;
  depositEth: number;
  note?: string;
}

interface BypassedDepositModalProps {
  target: BypassedTarget | null;
  network: NetworkName;
  wallet: WalletSenderProps;
  onClose: () => void;
}

const SCAN_STEPS = [
  "Đọc mã hợp đồng",
  "Chấm điểm AI",
  "Tra sổ on-chain",
] as const;

function verdictBannerStyles(verdict: Verdict) {
  switch (verdict) {
    case "BLOCK":
      return {
        cardBg: "bg-blush",
        badgeBg: "bg-danger text-paper",
        icon: <AlertOctagon className="h-6 w-6 text-danger" />,
      };
    case "WARN":
      return {
        cardBg: "bg-butter",
        badgeBg: "bg-ink text-butter",
        icon: <AlertTriangle className="h-6 w-6 text-ink" />,
      };
    default:
      return {
        cardBg: "bg-lime-soft",
        badgeBg: "bg-forest text-paper",
        icon: <ShieldCheck className="h-6 w-6 text-forest" />,
      };
  }
}

function TxOutcomeBox({
  network,
  receipt,
  txError,
}: {
  network: NetworkName;
  receipt: DirectDepositReceipt | null;
  txError: string | null;
}) {
  if (!receipt && !txError) return null;
  const explorerUrl = receipt ? getExplorerTxUrl(network, receipt.txHash) : null;

  return (
    <div className="space-y-2">
      {receipt && (
        <div className="rounded-2xl border-2 border-ink bg-lime-soft p-3.5 text-xs text-ink">
          <div className="flex items-center justify-between gap-2 font-extrabold">
            <span className="inline-flex items-center gap-1.5 text-forest">
              <CheckCircle2 className="h-4 w-4" />
              Đã gửi giao dịch ({receipt.valueEth} ETH)
            </span>
            {explorerUrl && (
              <a
                href={explorerUrl}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 font-extrabold text-forest underline"
              >
                Explorer <ExternalLink className="h-3 w-3" />
              </a>
            )}
          </div>
          <div className="mt-1 break-all font-mono text-[11px] font-bold text-ink/80">
            Tx: {receipt.txHash}
          </div>
        </div>
      )}
      {txError && (
        <div className="rounded-2xl border-2 border-ink bg-blush p-3.5 text-xs font-bold text-danger">
          {txError}
        </div>
      )}
    </div>
  );
}

function ScanProgressRibbon({
  activeStep,
  completed,
}: {
  activeStep: number;
  completed: boolean;
}) {
  return (
    <div className="mt-4 grid grid-cols-1 gap-2 sm:grid-cols-3">
      {SCAN_STEPS.map((label, idx) => {
        const isDone = completed || idx < activeStep;
        const isCurrent = !completed && idx === activeStep;
        return (
          <div
            key={label}
            className={`flex items-center gap-2 rounded-2xl border-2 border-ink px-3 py-2 text-xs font-extrabold transition ${
              isDone
                ? "bg-lime-soft text-ink"
                : isCurrent
                  ? "bg-butter text-ink"
                  : "bg-white text-muted"
            }`}
          >
            {isDone ? (
              <CheckCircle2 className="h-4 w-4 shrink-0 text-forest" />
            ) : isCurrent ? (
              <Loader2 className="h-4 w-4 shrink-0 animate-spin text-ink" />
            ) : (
              <span className="flex h-4 w-4 shrink-0 items-center justify-center rounded-full border border-ink font-mono text-[10px]">
                {idx + 1}
              </span>
            )}
            <span className="leading-tight">{label}</span>
          </div>
        );
      })}
    </div>
  );
}

export function FirewallModal({
  isOpen,
  scanningTarget,
  targetRequest,
  loading,
  error,
  data,
  network,
  status,
  wallet,
  drawerOpen: controlledDrawerOpen,
  drawerTab: controlledDrawerTab,
  onDrawerOpenChange,
  onDrawerTabChange,
  onOnChainStateUpdated,
  onClose,
}: FirewallModalProps) {
  const [scanStep, setScanStep] = useState(0);
  const [visualDone, setVisualDone] = useState(false);
  const [internalDrawerOpen, setInternalDrawerOpen] = useState(false);
  const [internalDrawerTab, setInternalDrawerTab] = useState<ForensicTabKey>("shap");
  const drawerOpen = controlledDrawerOpen ?? internalDrawerOpen;
  const drawerTab = controlledDrawerTab ?? internalDrawerTab;
  const setDrawerOpen = onDrawerOpenChange ?? setInternalDrawerOpen;
  const setDrawerTab = onDrawerTabChange ?? setInternalDrawerTab;
  const [packagedEvidence, setPackagedEvidence] = useState<PackageEvidenceResponse | null>(null);
  const [showUnsafeOverride, setShowUnsafeOverride] = useState(false);
  const [sending, setSending] = useState(false);
  const [receipt, setReceipt] = useState<DirectDepositReceipt | null>(null);
  const [txError, setTxError] = useState<string | null>(null);

  const targetIdentity = `${scanningTarget?.name ?? ""}|${scanningTarget?.subjectAddress ?? ""}|${scanningTarget?.sampleId ?? ""}|${scanningTarget?.depositEth ?? ""}`;

  useEffect(() => {
    if (!isOpen) {
      setScanStep(0);
      setVisualDone(false);
      setInternalDrawerOpen(false);
      setInternalDrawerTab("shap");
      setPackagedEvidence(null);
      setShowUnsafeOverride(false);
      setSending(false);
      setReceipt(null);
      setTxError(null);
      return;
    }

    setScanStep(0);
    setVisualDone(false);
    setInternalDrawerOpen(false);
    setInternalDrawerTab("shap");
    setPackagedEvidence(null);
    setShowUnsafeOverride(false);
    setSending(false);
    setReceipt(null);
    setTxError(null);

    const t1 = window.setTimeout(() => setScanStep(1), 160);
    const t2 = window.setTimeout(() => setScanStep(2), 340);
    const t3 = window.setTimeout(() => setVisualDone(true), 520);

    return () => {
      window.clearTimeout(t1);
      window.clearTimeout(t2);
      window.clearTimeout(t3);
    };
  }, [isOpen, targetIdentity]);

  useEffect(() => {
    if (!isOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const isScanning = !error && (loading || !visualDone || !data);

  const handleWalletSend = async () => {
    if (!data) return;
    setTxError(null);
    setReceipt(null);
    if (!wallet.connected) {
      await wallet.connect();
      return;
    }
    if (wallet.chainMismatch) {
      await wallet.switchNetwork(network);
      return;
    }
    setSending(true);
    try {
      const res = await wallet.sendDirectDeposit(
        data.analysis.subject_address,
        data.request_meta.deposit_eth,
      );
      setReceipt(res);
    } catch (err) {
      setTxError(err instanceof Error ? err.message : String(err));
    } finally {
      setSending(false);
    }
  };

  const titleText = data
    ? data.vault
      ? data.vault.name
      : `Hợp đồng ${truncateAddress(data.analysis.subject_address)}`
    : scanningTarget?.name ?? "Kiểm tra tiền giao dịch";

  const targetAddrText = data
    ? truncateAddress(data.analysis.subject_address, 8, 6)
    : scanningTarget?.subjectAddress
      ? truncateAddress(scanningTarget.subjectAddress, 8, 6)
      : "Đang phân tích bytecode...";

  const depositEthText = data
    ? data.request_meta.deposit_eth
    : scanningTarget?.depositEth ?? 1.0;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-ink/50 p-3 backdrop-blur-sm sm:p-5"
      role="dialog"
      aria-modal="true"
      aria-label="Khiên kiểm tra giao dịch X-SPIDE-G"
    >
      <div
        className={`kt-sticker kt-fade-up max-h-[92vh] w-full overflow-y-auto rounded-[32px] bg-paper p-5 transition-all duration-200 sm:p-7 ${
          drawerOpen && !isScanning && data ? "max-w-6xl" : "max-w-2xl"
        }`}
      >
        {/* Compact Header */}
        <div className="flex items-start justify-between gap-4 border-b-2 border-ink/15 pb-4">
          <div className="min-w-0">
            <span className="inline-flex items-center gap-1.5 rounded-full border-2 border-ink bg-lime-brand px-3 py-0.5 text-[11px] font-black uppercase tracking-wider text-ink">
              <Shield className="h-3.5 w-3.5" />
              Khiên X-SPIDE-G
            </span>
            <h3 className="kt-display mt-2 truncate text-xl text-ink sm:text-2xl">{titleText}</h3>
            <p className="mt-0.5 font-mono text-xs font-bold text-muted">
              {targetAddrText} · Tạm giữ {depositEthText} ETH
            </p>
          </div>

          <button
            type="button"
            onClick={onClose}
            aria-label="Đóng cửa sổ"
            className="grid h-10 w-10 shrink-0 place-items-center rounded-full border-2 border-ink bg-white text-ink hover:bg-butter"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* 3-Step Progress */}
        <ScanProgressRibbon
          activeStep={scanStep}
          completed={!isScanning && !error && Boolean(data)}
        />

        {/* Error State */}
        {error && (
          <div className="mt-5 space-y-4">
            <div className="rounded-2xl border-2 border-ink bg-blush p-4 text-sm text-ink">
              <div className="flex items-center gap-2 font-black text-danger">
                <AlertOctagon className="h-5 w-5" />
                Không thể kiểm tra hợp đồng
              </div>
              <p className="mt-1.5 font-semibold">{error}</p>
            </div>
            <div className="flex justify-end">
              <button
                type="button"
                onClick={onClose}
                className="kt-btn rounded-full bg-white px-5 py-2.5 text-sm font-extrabold text-ink"
              >
                Đóng
              </button>
            </div>
          </div>
        )}

        {/* Scanning State */}
        {isScanning && !error && (
          <div className="mt-5 rounded-3xl border-2 border-ink bg-white p-8 text-center">
            <Loader2 className="mx-auto h-9 w-9 animate-spin text-forest" />
            <div className="kt-display mt-3 text-lg text-ink">
              Đang kiểm tra hợp đồng trước khi mở ví...
            </div>
            <p className="mt-1 text-sm font-semibold text-muted">
              Khoản gửi <span className="font-mono font-bold text-ink">{depositEthText} ETH</span> đang được giữ an toàn.
            </p>
          </div>
        )}

        {/* Layer 1: Consumer Shield Verdict */}
        {!isScanning && !error && data && (
          <>
            {(() => {
              const { firewall, analysis, onchain, request_meta } = data;
              const style = verdictBannerStyles(firewall.verdict);
              const vCopy = translateVerdict(firewall.verdict);
              const visibleAlerts = firewall.alerts.slice(0, 3);
              const voteRatio =
                onchain.case && onchain.case.required_threshold !== undefined
                  ? ` (${onchain.case.approve_count}/${onchain.case.required_threshold})`
                  : "";

              return (
                <>
                  {/* Verdict Hero Card + Risk Gauge */}
                  <div
                    data-guide="modal-verdict"
                    className={`kt-sticker-sm mt-5 rounded-3xl p-5 ${style.cardBg}`}
                  >
                    <div className="grid grid-cols-1 gap-4 md:grid-cols-[1fr_auto] md:items-center">
                      <div className="space-y-3">
                        <div className="flex items-start gap-3">
                          <div className="mt-0.5 shrink-0">{style.icon}</div>
                          <div>
                            <span
                              className={`inline-block rounded-full border-2 border-ink px-3 py-0.5 text-xs font-black tracking-wide ${style.badgeBg}`}
                            >
                              {vCopy.badge}
                            </span>
                            <h4 className="kt-display mt-2 text-xl text-ink sm:text-2xl">
                              {vCopy.headline}
                            </h4>
                            <p className="mt-1 text-sm font-bold leading-relaxed text-ink/85">
                              {vCopy.summaryFallback}
                            </p>
                          </div>
                        </div>

                        <div className="flex flex-wrap gap-2 text-xs font-extrabold">
                          <span className="rounded-full border-2 border-ink bg-white px-3 py-1 text-ink">
                            {firewall.verdict === "ALLOW" ? "Sẵn sàng gửi:" : "Đang giữ an toàn:"}{" "}
                            {request_meta.deposit_eth} ETH
                          </span>
                          <span className="rounded-full border-2 border-ink bg-white px-3 py-1 text-ink">
                            On-chain:{" "}
                            {onchain.badge_status === "Flagged by Quorum"
                              ? `Đã chặn${voteRatio}`
                              : onchain.badge_status === "Under Review"
                                ? `Đang kiểm tra${voteRatio}`
                                : onchain.badge_status === "Disputed"
                                  ? "Đang tranh chấp"
                                  : onchain.badge_status === "Rejected"
                                    ? "Đã bác bỏ"
                                    : "Chưa gắn cờ"}
                          </span>
                        </div>
                      </div>

                      <div data-guide="modal-risk-gauge">
                        <RiskGauge
                          scorePct={firewall.score_pct}
                          thresholdPct={firewall.threshold_pct}
                          verdict={firewall.verdict}
                        />
                      </div>
                    </div>
                  </div>

                  {/* Plain Vietnamese Reasons (max 3) */}
                  {visibleAlerts.length > 0 && (
                    <div data-guide="modal-alerts" className="mt-5 space-y-2.5">
                      <h5 className="text-xs font-black uppercase tracking-wider text-muted">
                        Vì sao có kết quả này
                      </h5>
                      {visibleAlerts.map((alert) => {
                        const tr = translateAlert(alert);
                        const boxBg =
                          alert.severity === "CRITICAL"
                            ? "bg-blush/60"
                            : alert.severity === "WARNING"
                              ? "bg-butter/60"
                              : "bg-lime-soft/70";
                        return (
                          <div
                            key={alert.code}
                            className={`rounded-2xl border-2 border-ink p-3.5 text-sm ${boxBg}`}
                          >
                            <div className="font-black text-ink">{tr.title}</div>
                            <p className="mt-0.5 text-xs font-bold leading-relaxed text-ink/80">
                              {tr.message}
                            </p>
                          </div>
                        );
                      })}
                    </div>
                  )}

                  <div className="mt-4">
                    <TxOutcomeBox network={network} receipt={receipt} txError={txError} />
                  </div>

                  {/* Primary Action Bar */}
                  <div className="mt-5 flex flex-wrap items-center justify-between gap-3 border-t-2 border-ink/15 pt-4">
                    {firewall.verdict === "ALLOW" ? (
                      <>
                        <div className="flex flex-wrap items-center gap-2">
                          <button
                            type="button"
                            onClick={onClose}
                            className="kt-btn rounded-full bg-white px-4 py-2.5 text-xs font-extrabold text-ink sm:text-sm"
                          >
                            Đóng
                          </button>
                          <button
                            type="button"
                            data-guide="modal-forensic-btn"
                            onClick={() => {
                              if (drawerOpen && drawerTab !== "quorum" && drawerTab !== "tamper") {
                                setDrawerOpen(false);
                              } else {
                                if (drawerTab === "quorum" || drawerTab === "tamper") {
                                  setDrawerTab("shap");
                                }
                                setDrawerOpen(true);
                              }
                            }}
                            className={`kt-btn inline-flex items-center gap-1.5 rounded-full px-4 py-2.5 text-xs font-extrabold sm:text-sm ${
                              drawerOpen && drawerTab !== "quorum" && drawerTab !== "tamper"
                                ? "bg-sky-soft text-ink"
                                : "bg-paper text-ink"
                            }`}
                          >
                            <Microscope className="h-4 w-4" />
                            {drawerOpen && drawerTab !== "quorum" && drawerTab !== "tamper"
                              ? "Ẩn bằng chứng"
                              : "Xem bằng chứng kỹ thuật"}
                          </button>
                          <button
                            type="button"
                            data-guide="modal-quorum-btn"
                            onClick={() => {
                              if (drawerOpen && drawerTab === "quorum") {
                                setDrawerOpen(false);
                              } else {
                                setDrawerTab("quorum");
                                setDrawerOpen(true);
                              }
                            }}
                            className={`kt-btn inline-flex items-center gap-1.5 rounded-full px-4 py-2.5 text-xs font-extrabold sm:text-sm ${
                              drawerOpen && drawerTab === "quorum"
                                ? "bg-butter text-ink"
                                : "bg-paper text-ink"
                            }`}
                          >
                            <Scale className="h-4 w-4" />
                            Báo cáo on-chain
                          </button>
                        </div>

                        <button
                          type="button"
                          onClick={() => void handleWalletSend()}
                          disabled={sending}
                          className="kt-btn inline-flex items-center gap-2 rounded-full bg-lime-brand px-5 py-2.5 text-xs font-black text-ink sm:text-sm"
                        >
                          {sending ? (
                            <Loader2 className="h-4 w-4 animate-spin" />
                          ) : (
                            <Wallet className="h-4 w-4" />
                          )}
                          {!wallet.connected
                            ? "Kết nối MetaMask để gửi"
                            : wallet.chainMismatch
                              ? `Đổi ví sang ${CHAIN_CONFIGS[network].shortLabel}`
                              : `Xác nhận gửi ETH (${request_meta.deposit_eth} ETH)`}
                        </button>
                      </>
                    ) : (
                      <>
                        <button
                          type="button"
                          onClick={onClose}
                          className="kt-btn inline-flex items-center gap-2 rounded-full bg-lime-brand px-5 py-3 text-sm font-black text-ink"
                        >
                          <ShieldCheck className="h-4 w-4" />
                          Hủy giao dịch & giữ an toàn
                        </button>

                        <div className="flex flex-wrap items-center gap-2">
                          <button
                            type="button"
                            data-guide="modal-forensic-btn"
                            onClick={() => {
                              if (drawerOpen && drawerTab !== "quorum" && drawerTab !== "tamper") {
                                setDrawerOpen(false);
                              } else {
                                if (drawerTab === "quorum" || drawerTab === "tamper") {
                                  setDrawerTab("shap");
                                }
                                setDrawerOpen(true);
                              }
                            }}
                            className={`kt-btn inline-flex items-center gap-1.5 rounded-full px-4 py-2.5 text-xs font-extrabold sm:text-sm ${
                              drawerOpen && drawerTab !== "quorum" && drawerTab !== "tamper"
                                ? "bg-sky-soft text-ink"
                                : "bg-white text-ink"
                            }`}
                          >
                            <Microscope className="h-4 w-4" />
                            {drawerOpen && drawerTab !== "quorum" && drawerTab !== "tamper"
                              ? "Ẩn bằng chứng"
                              : "Xem bằng chứng kỹ thuật"}
                          </button>
                          <button
                            type="button"
                            data-guide="modal-quorum-btn"
                            onClick={() => {
                              if (drawerOpen && drawerTab === "quorum") {
                                setDrawerOpen(false);
                              } else {
                                setDrawerTab("quorum");
                                setDrawerOpen(true);
                              }
                            }}
                            className={`kt-btn inline-flex items-center gap-1.5 rounded-full px-4 py-2.5 text-xs font-extrabold sm:text-sm ${
                              drawerOpen && drawerTab === "quorum"
                                ? "bg-butter text-ink"
                                : "bg-butter/80 text-ink"
                            }`}
                          >
                            <Scale className="h-4 w-4" />
                            {onchain.case?.exists
                              ? `Kiểm toán (${onchain.case.approve_count}/${onchain.case.required_threshold ?? status?.active_contract?.threshold ?? 2})`
                              : "Báo cáo on-chain"}
                          </button>
                        </div>
                      </>
                    )}
                  </div>

                  {/* Secondary Hidden Unsafe Override */}
                  {firewall.verdict !== "ALLOW" && (
                    <div className="mt-4 rounded-2xl border-2 border-ink/25 bg-white px-4 py-2.5">
                      <button
                        type="button"
                        onClick={() => setShowUnsafeOverride((prev) => !prev)}
                        className="flex w-full items-center justify-between text-xs font-extrabold text-muted hover:text-danger"
                      >
                        <span>Vẫn tiếp tục gửi (không khuyến nghị)</span>
                        {showUnsafeOverride ? (
                          <ChevronUp className="h-4 w-4" />
                        ) : (
                          <ChevronDown className="h-4 w-4" />
                        )}
                      </button>

                      {showUnsafeOverride && (
                        <div className="mt-2.5 flex flex-wrap items-center justify-between gap-3 border-t-2 border-ink/15 pt-2.5">
                          <p className="max-w-md text-xs font-bold leading-relaxed text-danger">
                            Cảnh báo: Bạn đang bỏ qua mức rủi ro {firewall.score_pct.toFixed(1)}% trên{" "}
                            <span className="font-mono">{truncateAddress(analysis.subject_address)}</span>.
                          </p>
                          <button
                            type="button"
                            onClick={() => void handleWalletSend()}
                            disabled={sending}
                            className="kt-btn inline-flex items-center gap-1.5 rounded-full bg-blush px-4 py-2 text-xs font-black text-danger"
                          >
                            {sending && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                            Gửi bất chấp rủi ro
                          </button>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Layer 2 Expandable Forensic Drawer */}
                  {drawerOpen && (
                    <ForensicDrawer
                      data={data}
                      targetRequest={targetRequest}
                      network={network}
                      status={status}
                      wallet={wallet}
                      packagedEvidence={packagedEvidence}
                      onPackagedEvidence={setPackagedEvidence}
                      onCaseStateUpdated={onOnChainStateUpdated}
                      activeTab={drawerTab}
                      onTabChange={setDrawerTab}
                      onClose={() => setDrawerOpen(false)}
                    />
                  )}
                </>
              );
            })()}
          </>
        )}
      </div>
    </div>
  );
}

export function BypassedDepositModal({
  target,
  network,
  wallet,
  onClose,
}: BypassedDepositModalProps) {
  const [sending, setSending] = useState(false);
  const [receipt, setReceipt] = useState<DirectDepositReceipt | null>(null);
  const [txError, setTxError] = useState<string | null>(null);

  useEffect(() => {
    setSending(false);
    setReceipt(null);
    setTxError(null);
  }, [target?.name, target?.subjectAddress, target?.depositEth]);

  if (!target) return null;

  const handleDirectSend = async () => {
    setTxError(null);
    setReceipt(null);
    if (!wallet.connected) {
      await wallet.connect();
      return;
    }
    if (wallet.chainMismatch) {
      await wallet.switchNetwork(network);
      return;
    }
    setSending(true);
    try {
      const res = await wallet.sendDirectDeposit(target.subjectAddress, target.depositEth);
      setReceipt(res);
    } catch (err) {
      setTxError(err instanceof Error ? err.message : String(err));
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/50 p-4 backdrop-blur-sm">
      <div className="kt-sticker kt-fade-up w-full max-w-lg rounded-[32px] bg-paper p-6">
        <div className="flex items-start justify-between gap-4 border-b-2 border-ink/15 pb-4">
          <div className="flex items-center gap-2.5">
            <div className="grid h-10 w-10 place-items-center rounded-2xl border-2 border-ink bg-blush text-danger">
              <ShieldAlert className="h-5 w-5" />
            </div>
            <div>
              <h3 className="kt-display text-lg text-ink">Gửi trực tiếp (đã tắt khiên)</h3>
              <p className="text-xs font-bold text-danger">
                Giao dịch không qua kiểm tra AI hay sổ on-chain.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Đóng cửa sổ"
            className="grid h-9 w-9 place-items-center rounded-full border-2 border-ink bg-white text-ink hover:bg-butter"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-4 space-y-3 text-xs">
          <div className="rounded-2xl border-2 border-ink bg-blush p-3.5 font-bold leading-relaxed text-ink">
            Khiên bảo vệ đang tắt. Bấm ký bên dưới sẽ chuyển thẳng ETH tới hợp đồng mục tiêu.
          </div>

          <div className="space-y-2 rounded-2xl border-2 border-ink bg-white p-3.5 font-bold">
            <div className="flex justify-between gap-2">
              <span className="text-muted">Mục tiêu</span>
              <span className="text-ink">{target.name}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-muted">Hợp đồng</span>
              <span className="break-all font-mono text-ink">
                {truncateAddress(target.subjectAddress, 10, 6)}
              </span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-muted">Số lượng</span>
              <span className="font-mono font-black text-danger tabular-nums">
                {target.depositEth} ETH
              </span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-muted">Mạng</span>
              <span className="text-ink">{CHAIN_CONFIGS[network].label}</span>
            </div>
          </div>

          <TxOutcomeBox network={network} receipt={receipt} txError={txError} />
        </div>

        <div className="mt-5 flex flex-wrap items-center justify-end gap-2.5 border-t-2 border-ink/15 pt-4">
          <button
            type="button"
            onClick={onClose}
            className="kt-btn rounded-full bg-white px-4 py-2 text-xs font-extrabold text-ink"
          >
            Đóng
          </button>
          <button
            type="button"
            onClick={() => void handleDirectSend()}
            disabled={sending}
            className="kt-btn inline-flex items-center gap-2 rounded-full bg-blush px-5 py-2 text-xs font-black text-danger"
          >
            {sending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Wallet className="h-4 w-4" />}
            {!wallet.connected
              ? "Kết nối MetaMask"
              : wallet.chainMismatch
                ? `Đổi ví sang ${CHAIN_CONFIGS[network].shortLabel}`
                : "Ký gửi trực tiếp"}
          </button>
        </div>
      </div>
    </div>
  );
}
