import {
  BarChart3,
  Binary,
  FileCheck2,
  GitBranch,
  Microscope,
  Scale,
  X,
} from "lucide-react";
import type {
  BadgeStatus,
  CaseHistory,
  InterceptRequest,
  InterceptResponse,
  NetworkName,
  OnChainCase,
  PackageEvidenceResponse,
  StatusResponse,
} from "../api/types";
import type { WalletController } from "../web3/useWallet";
import { QuorumActionPanel } from "./QuorumActionPanel";
import { TamperCheckPanel } from "./TamperCheckPanel";
import { InteractiveCfgViewer } from "./forensic/InteractiveCfgViewer";
import { RawTelemetryPanel } from "./forensic/RawTelemetryPanel";
import { ShapChart } from "./forensic/ShapChart";

export type ForensicTabKey = "shap" | "cfg" | "telemetry" | "quorum" | "tamper";

interface ForensicDrawerProps {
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
  activeTab: ForensicTabKey;
  onTabChange: (tab: ForensicTabKey) => void;
  onClose: () => void;
}

export function ForensicDrawer({
  data,
  targetRequest,
  network,
  status,
  wallet,
  packagedEvidence,
  onPackagedEvidence,
  onCaseStateUpdated,
  activeTab,
  onTabChange,
  onClose,
}: ForensicDrawerProps) {
  const onchainCase = data.onchain.case;
  const threshold =
    onchainCase?.required_threshold ?? status?.active_contract?.threshold ?? 2;
  const quorumPill =
    onchainCase && onchainCase.exists
      ? `${onchainCase.approve_count}/${threshold}`
      : packagedEvidence
        ? "Đã đóng gói"
        : "Chưa lưu";

  const tabs: Array<{
    key: ForensicTabKey;
    label: string;
    pill: string;
    icon: JSX.Element;
  }> = [
    {
      key: "shap",
      label: "Giải thích SHAP",
      pill: `Top ${data.analysis.shap_top_k.length}`,
      icon: <BarChart3 className="h-3.5 w-3.5" />,
    },
    {
      key: "cfg",
      label: "Đồ thị CFG",
      pill: `${data.graphs.cfg.summary.rendered_blocks} khối`,
      icon: <GitBranch className="h-3.5 w-3.5" />,
    },
    {
      key: "telemetry",
      label: "Dữ liệu thô",
      pill: `${data.analysis.bytecode_len_bytes} B`,
      icon: <Binary className="h-3.5 w-3.5" />,
    },
    {
      key: "quorum",
      label: "Đồng thuận On-Chain",
      pill: quorumPill,
      icon: <Scale className="h-3.5 w-3.5" />,
    },
    {
      key: "tamper",
      label: "Kiểm tra giả mạo",
      pill: "keccak256",
      icon: <FileCheck2 className="h-3.5 w-3.5" />,
    },
  ];

  return (
    <section
      aria-label="Ngăn bằng chứng kỹ thuật"
      className="kt-sticker-sm mt-5 rounded-3xl bg-white p-4 sm:p-5"
    >
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b-2 border-ink/15 pb-3">
        <div className="flex items-center gap-2.5">
          <div className="grid h-8 w-8 place-items-center rounded-xl border-2 border-ink bg-sky-soft text-ink">
            <Microscope className="h-4 w-4" />
          </div>
          <div>
            <h4 className="kt-display text-sm uppercase tracking-wide text-ink">
              Bằng chứng kỹ thuật &amp; Kiểm toán On-Chain
            </h4>
            <p className="text-xs font-semibold text-muted">
              Biểu đồ SHAP, đồ thị luồng điều khiển CFG, đóng gói IPFS và bỏ phiếu 2/3 kiểm toán viên
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={onClose}
          className="inline-flex items-center gap-1 rounded-full border-2 border-ink bg-paper px-3 py-1 text-xs font-extrabold text-ink hover:bg-butter"
        >
          <X className="h-3.5 w-3.5" />
          Thu gọn
        </button>
      </div>

      {/* Tabs */}
      <div className="mt-3 flex flex-wrap gap-1.5">
        {tabs.map((tab) => {
          const isActive = activeTab === tab.key;
          return (
            <button
              key={tab.key}
              type="button"
              data-guide={`drawer-tab-${tab.key}`}
              onClick={() => onTabChange(tab.key)}
              className={`inline-flex items-center gap-2 rounded-full border-2 border-ink px-3.5 py-1.5 text-xs font-extrabold transition ${
                isActive ? "bg-butter text-ink" : "bg-paper text-ink hover:bg-lime-soft"
              }`}
            >
              {tab.icon}
              <span>{tab.label}</span>
              <span className="rounded-full border border-ink/25 bg-white px-2 py-0.5 font-mono text-[10px] tabular-nums text-ink">
                {tab.pill}
              </span>
            </button>
          );
        })}
      </div>

      {/* Active Tab Content */}
      <div className="mt-4">
        {activeTab === "shap" && (
          <ShapChart analysis={data.analysis} verdict={data.firewall.verdict} />
        )}
        {activeTab === "cfg" && (
          <InteractiveCfgViewer
            cfg={data.graphs.cfg}
            transitionGraph={data.graphs.transition_graph}
          />
        )}
        {activeTab === "telemetry" && <RawTelemetryPanel data={data} />}
        {activeTab === "quorum" && (
          <QuorumActionPanel
            data={data}
            targetRequest={targetRequest}
            network={network}
            status={status}
            wallet={wallet}
            packagedEvidence={packagedEvidence}
            onPackagedEvidence={onPackagedEvidence}
            onCaseStateUpdated={onCaseStateUpdated}
            onOpenTamperTab={() => onTabChange("tamper")}
          />
        )}
        {activeTab === "tamper" && (
          <TamperCheckPanel
            data={data}
            network={network}
            packagedEvidence={packagedEvidence}
            onOpenQuorumTab={() => onTabChange("quorum")}
          />
        )}
      </div>
    </section>
  );
}
