import { useMemo, useState } from "react";
import {
  Check,
  Copy,
  Loader2,
  RefreshCw,
  ShieldAlert,
  ShieldCheck,
} from "lucide-react";
import type { StatusResponse, VaultItem } from "../api/types";
import { truncateAddress } from "../web3/chains";
import { VaultMascotSvg } from "./Illustrations";
import { cleanVaultTagline, PageTitle, translateBadgeStatus } from "./ui";

interface VaultGridProps {
  vaults: VaultItem[];
  loading: boolean;
  refreshing: boolean;
  status?: StatusResponse | null;
  firewallEnabled: boolean;
  activeTargetKey: string | null;
  onRefresh: () => void;
  onDepositVault: (vault: VaultItem, depositEth: number) => void;
}

type FilterKey = "all" | "high-yield" | "standard" | "flagged";

const PRESET_AMOUNTS = ["0.1", "1.0", "5.0"];

function parseApyNumeric(apyStr: string): number {
  const m = apyStr.match(/[\d.]+/);
  return m ? Number(m[0]) : 0;
}

export function VaultGrid({
  vaults,
  loading,
  refreshing,
  firewallEnabled,
  activeTargetKey,
  onRefresh,
  onDepositVault,
}: VaultGridProps) {
  const [filter, setFilter] = useState<FilterKey>("all");
  const [amounts, setAmounts] = useState<Record<string, string>>({});
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const filteredVaults = useMemo(() => {
    switch (filter) {
      case "high-yield":
        return vaults.filter((v) => parseApyNumeric(v.advertised_apy) >= 25);
      case "standard":
        return vaults.filter((v) => parseApyNumeric(v.advertised_apy) < 25);
      case "flagged":
        return vaults.filter((v) => v.badge_status !== "Unverified");
      default:
        return vaults;
    }
  }, [filter, vaults]);

  const handleCopyAddress = async (vaultId: string, address: string) => {
    try {
      await navigator.clipboard.writeText(address);
      setCopiedId(vaultId);
      window.setTimeout(() => setCopiedId((prev) => (prev === vaultId ? null : prev)), 1500);
    } catch {
      // Ignore clipboard failures.
    }
  };

  const getAmountStr = (vaultId: string) => amounts[vaultId] ?? "1.0";

  const handleAmountChange = (vaultId: string, val: string) => {
    setAmounts((prev) => ({ ...prev, [vaultId]: val }));
  };

  return (
    <section className="space-y-6">
      <PageTitle
        illustration={<VaultMascotSvg className="h-20 w-20 sm:h-24 sm:w-24" />}
        title="Sàn Vault DeFi"
        note="Chọn một gói lãi suất và bấm gửi ETH để xem tường lửa bảo vệ giao dịch."
      />

      {/* Filter Pills + Refresh */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          {(
            [
              { key: "all", label: "Tất cả" },
              { key: "high-yield", label: "Lãi cao bất thường" },
              { key: "standard", label: "Staking chuẩn" },
              { key: "flagged", label: "Đã gắn cờ" },
            ] as const
          ).map((tab) => (
            <button
              key={tab.key}
              type="button"
              onClick={() => setFilter(tab.key)}
              className={`kt-sticker-sm rounded-full px-4 py-2 text-sm font-extrabold transition ${
                filter === tab.key
                  ? "bg-butter text-ink"
                  : "bg-white text-ink hover:bg-lime-soft"
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={onRefresh}
          disabled={refreshing}
          className="kt-btn inline-flex items-center gap-2 rounded-full bg-paper px-4 py-2 text-sm font-extrabold text-ink"
        >
          <RefreshCw className={`h-4 w-4 ${refreshing ? "animate-spin" : ""}`} />
          Làm mới
        </button>
      </div>

      {/* Cards Grid */}
      {loading ? (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <div
              key={i}
              className="kt-sticker h-80 animate-pulse rounded-[28px] bg-white p-5"
            />
          ))}
        </div>
      ) : filteredVaults.length === 0 ? (
        <div className="kt-sticker rounded-[28px] bg-white p-10 text-center text-base font-bold text-muted">
          Không có Vault nào khớp bộ lọc đang chọn.
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-4">
          {filteredVaults.map((vault, vaultIdx) => {
            const badge = translateBadgeStatus(vault.badge_status, vault);
            const apyNum = parseApyNumeric(vault.advertised_apy);
            const isHighBait = apyNum >= 100;
            const amountStr = getAmountStr(vault.vault_id);
            const amountVal = Number(amountStr);
            const validAmount = Number.isFinite(amountVal) && amountVal > 0;
            const isSubmitting = activeTargetKey === vault.vault_id;
            const isBlacklisted = vault.badge_status === "Flagged by Quorum";

            return (
              <article
                key={vault.vault_id}
                className={`kt-sticker flex flex-col justify-between rounded-[28px] p-5 transition-transform hover:-translate-y-1 ${
                  isBlacklisted ? "bg-blush/35" : "bg-white"
                }`}
              >
                <div className="space-y-3.5">
                  {/* Category + Concise Status */}
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="rounded-full border-2 border-ink bg-sky-soft px-2.5 py-0.5 text-[11px] font-extrabold text-ink">
                      {vault.category}
                    </span>
                    <span
                      className={`rounded-full border-2 px-2.5 py-0.5 text-[11px] font-extrabold ${badge.toneClass}`}
                    >
                      {badge.label}
                    </span>
                  </div>

                  {/* Title & 1-line Tagline */}
                  <div>
                    <h3 className="kt-display text-lg leading-snug text-ink">{vault.name}</h3>
                    <p className="mt-1 line-clamp-2 text-xs font-semibold leading-relaxed text-muted">
                      {cleanVaultTagline(vault.protocol_tagline)}
                    </p>
                  </div>

                  {/* APY & TVL Highlight Box */}
                  <div
                    data-guide={
                      vault.vault_id === "hyperyield-eth-multiplier"
                        ? "vault-hyperyield-apy"
                        : vaultIdx === 0 &&
                            !filteredVaults.some((v) => v.vault_id === "hyperyield-eth-multiplier")
                          ? "vault-hyperyield-apy"
                          : undefined
                    }
                    className={`grid grid-cols-2 gap-2 rounded-2xl border-2 border-ink p-3 ${
                      isHighBait ? "bg-butter" : "bg-lime-soft"
                    }`}
                  >
                    <div>
                      <div className="text-[10px] font-extrabold uppercase tracking-wider text-ink/70">
                        Lãi suất
                      </div>
                      <div
                        className={`mt-0.5 font-mono text-base font-black tabular-nums ${
                          isHighBait ? "text-danger" : "text-forest"
                        }`}
                      >
                        {vault.advertised_apy}
                      </div>
                    </div>
                    <div>
                      <div className="text-[10px] font-extrabold uppercase tracking-wider text-ink/70">
                        Tổng quỹ
                      </div>
                      <div className="mt-0.5 font-mono text-sm font-black text-ink tabular-nums">
                        {vault.simulated_tvl_eth.toLocaleString("en-US", {
                          maximumFractionDigits: 1,
                        })}{" "}
                        ETH
                      </div>
                    </div>
                  </div>

                  {/* Copyable Contract Chip */}
                  <div>
                    <button
                      type="button"
                      onClick={() => void handleCopyAddress(vault.vault_id, vault.subject_address)}
                      title={`Sao chép địa chỉ hợp đồng: ${vault.subject_address}`}
                      className="inline-flex items-center gap-1.5 rounded-full border-2 border-ink/25 bg-paper px-3 py-1 font-mono text-[11px] font-bold text-ink transition hover:border-ink hover:bg-lime-soft"
                    >
                      <span>{truncateAddress(vault.subject_address, 6, 4)}</span>
                      {copiedId === vault.vault_id ? (
                        <Check className="h-3 w-3 text-forest" />
                      ) : (
                        <Copy className="h-3 w-3 text-muted" />
                      )}
                    </button>
                  </div>
                </div>

                {/* Deposit Controls */}
                <div className="mt-4 space-y-2.5 border-t-2 border-ink/15 pt-3.5">
                  <div className="flex items-center gap-1.5">
                    <div className="relative min-w-0 flex-1">
                      <input
                        type="number"
                        min="0.001"
                        step="0.1"
                        value={amountStr}
                        onChange={(e) => handleAmountChange(vault.vault_id, e.target.value)}
                        aria-label={`Số ETH gửi vào ${vault.name}`}
                        className="no-spinner w-full min-w-[4.25rem] rounded-xl border-2 border-ink bg-paper py-1.5 pl-2.5 pr-8 font-mono text-xs font-extrabold text-ink outline-none tabular-nums"
                      />
                      <span className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 font-mono text-[10px] font-extrabold text-muted">
                        ETH
                      </span>
                    </div>
                    <div className="flex shrink-0 items-center gap-1">
                      {PRESET_AMOUNTS.map((preset) => (
                        <button
                          key={preset}
                          type="button"
                          onClick={() => handleAmountChange(vault.vault_id, preset)}
                          className={`rounded-lg border-2 px-1.5 py-1.5 font-mono text-[11px] font-extrabold transition ${
                            amountStr === preset
                              ? "border-ink bg-butter text-ink"
                              : "border-ink/25 bg-paper text-muted hover:border-ink hover:text-ink"
                          }`}
                        >
                          {preset}
                        </button>
                      ))}
                    </div>
                  </div>

                  <button
                    type="button"
                    data-guide={
                      vault.vault_id === "hyperyield-eth-multiplier"
                        ? "vault-hyperyield-btn"
                        : vaultIdx === 0 &&
                            !filteredVaults.some((v) => v.vault_id === "hyperyield-eth-multiplier")
                          ? "vault-hyperyield-btn"
                          : undefined
                    }
                    disabled={!validAmount || isSubmitting}
                    onClick={() => onDepositVault(vault, amountVal)}
                    className={`kt-btn flex w-full items-center justify-center gap-2 rounded-full px-4 py-2.5 text-sm font-black ${
                      firewallEnabled ? "bg-lime-brand text-ink" : "bg-blush text-danger"
                    }`}
                  >
                    {isSubmitting ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Đang kiểm tra...
                      </>
                    ) : firewallEnabled ? (
                      <>
                        <ShieldCheck className="h-4 w-4" />
                        Gửi ETH
                      </>
                    ) : (
                      <>
                        <ShieldAlert className="h-4 w-4" />
                        Gửi trực tiếp
                      </>
                    )}
                  </button>
                </div>
              </article>
            );
          })}
        </div>
      )}
    </section>
  );
}
