import { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  Check,
  ChevronDown,
  Copy,
  HelpCircle,
  Home,
  LogOut,
  Search,
  ShieldAlert,
  ShieldCheck,
  Vault,
  Wallet,
} from "lucide-react";
import type { NetworkName, StatusResponse } from "../api/types";
import { CHAIN_CONFIGS, NETWORK_OPTIONS, truncateAddress } from "../web3/chains";
import type { WalletRole, WalletState } from "../web3/useWallet";
import { useGuide } from "./GuideContext";
import { BrandLogoSvg } from "./Illustrations";
import { BRAND, Notice } from "./ui";

export type PageKey = "home" | "vaults" | "scan";

interface NavbarProps {
  activePage: PageKey;
  onNavigate: (page: PageKey) => void;
  network: NetworkName;
  onNetworkChange: (network: NetworkName) => void;
  firewallEnabled: boolean;
  onToggleFirewall: () => void;
  status: StatusResponse | null;
  statusLoading: boolean;
  wallet: WalletState & {
    targetChainId: number;
    chainMismatch: boolean;
    connect: () => Promise<void>;
    disconnect: () => void;
    clearError: () => void;
    switchNetwork: (network: NetworkName) => Promise<boolean>;
  };
}

const NAV_ITEMS: Array<{ key: PageKey; href: string; label: string; Icon: typeof Home }> = [
  { key: "home", href: "/", label: "Trang chủ", Icon: Home },
  { key: "vaults", href: "/vaults", label: "Sàn Vault", Icon: Vault },
  { key: "scan", href: "/scan", label: "Quét hợp đồng", Icon: Search },
];

function roleLabelVi(role: WalletRole): string {
  switch (role) {
    case "Registry Owner":
      return "Chủ sở hữu";
    case "Authorized Auditor":
      return "Kiểm toán viên";
    default:
      return "Người dùng";
  }
}

export function Navbar({
  activePage,
  onNavigate,
  network,
  onNetworkChange,
  firewallEnabled,
  onToggleFirewall,
  status,
  statusLoading,
  wallet,
}: NavbarProps) {
  const [popoverOpen, setPopoverOpen] = useState(false);
  const [copiedD1, setCopiedD1] = useState(false);
  const popoverRef = useRef<HTMLDivElement>(null);
  const { guideEnabled, toggleGuide } = useGuide();

  const d1Address =
    status?.active_contract?.address ??
    status?.networks?.[network]?.d1_address ??
    null;

  useEffect(() => {
    if (!popoverOpen) return;
    const onPointerDown = (e: MouseEvent) => {
      if (popoverRef.current && !popoverRef.current.contains(e.target as Node)) {
        setPopoverOpen(false);
      }
    };
    const onEsc = (e: KeyboardEvent) => {
      if (e.key === "Escape") setPopoverOpen(false);
    };
    document.addEventListener("mousedown", onPointerDown);
    window.addEventListener("keydown", onEsc);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      window.removeEventListener("keydown", onEsc);
    };
  }, [popoverOpen]);

  const handleCopyD1 = async () => {
    if (!d1Address) return;
    try {
      await navigator.clipboard.writeText(d1Address);
      setCopiedD1(true);
      window.setTimeout(() => setCopiedD1(false), 1600);
    } catch {
      // Ignore clipboard failures in restricted frames.
    }
  };

  const handleLinkClick = (e: React.MouseEvent, page: PageKey) => {
    e.preventDefault();
    onNavigate(page);
  };

  return (
    <header className="relative z-40 px-3 pt-3 sm:px-5">
      <a
        href="#noi-dung"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-1 focus:z-50 focus:rounded-full focus:bg-ink focus:px-4 focus:py-2 focus:text-paper"
      >
        Tới nội dung chính
      </a>

      <nav
        aria-label="Điều hướng chính"
        className="kt-sticker mx-auto flex max-w-6xl items-center justify-between gap-1.5 rounded-[22px] bg-paper px-2.5 py-2 sm:gap-3 sm:px-4"
      >
        {/* Left: Brand */}
        <a
          href="/"
          onClick={(e) => handleLinkClick(e, "home")}
          className="group flex shrink-0 items-center gap-1.5 sm:gap-2"
          aria-label={`${BRAND}, trang chủ`}
        >
          <BrandLogoSvg className="h-9 w-9 shrink-0 transition-transform duration-500 group-hover:-rotate-12 sm:h-11 sm:w-11" />
          <span className="kt-display whitespace-nowrap text-base leading-none text-ink sm:text-xl">
            {BRAND}
          </span>
        </a>

        {/* Center: Clean 3-item pill navigation */}
        <ul className="hidden items-center gap-1 md:flex">
          {NAV_ITEMS.map((item) => {
            const on = activePage === item.key;
            return (
              <li key={item.key}>
                <a
                  href={item.href}
                  data-guide={item.key === "vaults" ? "nav-vaults" : item.key === "scan" ? "nav-scan" : undefined}
                  onClick={(e) => handleLinkClick(e, item.key)}
                  aria-current={on ? "page" : undefined}
                  className={`block whitespace-nowrap rounded-full border-2 px-3.5 py-1.5 text-[15px] font-extrabold transition ${
                    on
                      ? "border-ink bg-butter text-ink"
                      : "border-transparent text-ink hover:bg-lime-soft"
                  }`}
                >
                  {item.label}
                </a>
              </li>
            );
          })}
        </ul>

        {/* Right: Guide Toggle + Firewall Toggle + Wallet/Network Popover */}
        <div className="flex shrink-0 items-center gap-1.5 sm:gap-2">
          <button
            type="button"
            onClick={toggleGuide}
            aria-pressed={guideEnabled}
            title={
              guideEnabled
                ? "Tắt chế độ trợ lý hướng dẫn cầm tay"
                : "Bật chế độ trợ lý hướng dẫn cầm tay"
            }
            className={`kt-btn hidden items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-black lg:inline-flex ${
              guideEnabled ? "bg-butter text-ink" : "bg-paper text-muted"
            }`}
          >
            <HelpCircle className="h-3.5 w-3.5 shrink-0" />
            <span className="whitespace-nowrap">
              Hướng dẫn: {guideEnabled ? "BẬT" : "TẮT"}
            </span>
          </button>

          <button
            type="button"
            data-guide="nav-shield"
            onClick={onToggleFirewall}
            aria-pressed={firewallEnabled}
            title={
              firewallEnabled
                ? "Tường lửa đang bật: tự động quét trước khi ký ví"
                : "Tường lửa đang tắt: giao dịch đi thẳng tới ví"
            }
            className={`kt-btn inline-flex items-center gap-1 rounded-full px-2.5 py-1.5 text-xs font-black sm:gap-1.5 sm:px-3.5 sm:text-sm ${
              firewallEnabled ? "bg-lime-brand text-ink" : "bg-blush text-danger"
            }`}
          >
            {firewallEnabled ? (
              <ShieldCheck className="h-4 w-4 shrink-0" />
            ) : (
              <ShieldAlert className="h-4 w-4 shrink-0" />
            )}
            <span className="whitespace-nowrap">
              Khiên: {firewallEnabled ? "BẬT" : "TẮT"}
            </span>
          </button>

          <div className="relative" ref={popoverRef}>
            <button
              type="button"
              data-guide="nav-wallet"
              onClick={() => setPopoverOpen((prev) => !prev)}
              aria-expanded={popoverOpen}
              className="kt-btn inline-flex items-center gap-1.5 rounded-full bg-ink px-2.5 py-1.5 text-xs font-extrabold text-paper sm:gap-2 sm:px-4 sm:text-sm"
            >
              <span
                className={`h-2 w-2 shrink-0 rounded-full ${
                  statusLoading
                    ? "animate-pulse bg-butter"
                    : status?.rpc_connected
                      ? "bg-lime-brand"
                      : "bg-gold"
                }`}
              />
              <Wallet className="hidden h-4 w-4 shrink-0 sm:block" />
              <span className="max-w-20 truncate whitespace-nowrap sm:max-w-32">
                {wallet.connected
                  ? truncateAddress(wallet.address, 5, 3)
                  : network === "anvil"
                    ? "Anvil"
                    : CHAIN_CONFIGS[network].shortLabel}
              </span>
              <ChevronDown
                className={`h-3.5 w-3.5 shrink-0 transition-transform ${
                  popoverOpen ? "rotate-180" : ""
                }`}
              />
            </button>

            {popoverOpen && (
              <div className="kt-sticker kt-fade-up absolute right-0 mt-3 w-80 max-w-[calc(100vw-1.5rem)] rounded-3xl bg-paper p-4 text-sm">
                <div className="space-y-3.5">
                  {/* Network Selector */}
                  <div>
                    <label
                      htmlFor="nav-network-select"
                      className="mb-1 block text-xs font-extrabold uppercase tracking-wider text-muted"
                    >
                      Mạng Blockchain
                    </label>
                    <select
                      id="nav-network-select"
                      value={network}
                      onChange={(e) => onNetworkChange(e.target.value as NetworkName)}
                      className="w-full rounded-2xl border-2 border-ink bg-white px-3 py-2 text-sm font-bold text-ink"
                    >
                      {NETWORK_OPTIONS.map((netKey) => (
                        <option key={netKey} value={netKey}>
                          {CHAIN_CONFIGS[netKey].label}
                        </option>
                      ))}
                    </select>
                  </div>

                  {/* RPC + Registry summary */}
                  <div className="rounded-2xl border-2 border-ink/20 bg-lime-soft/70 p-3 text-xs font-bold">
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-muted">Trạng thái mạng</span>
                      <span className={status?.rpc_connected ? "text-forest" : "text-ink"}>
                        {statusLoading
                          ? "Đang kết nối..."
                          : status?.rpc_connected
                            ? `Trực tuyến · Block #${status.latest_block_number ?? 0}`
                            : "Chế độ quét AI ngoại tuyến"}
                      </span>
                    </div>

                    {d1Address && (
                      <div className="mt-2 flex items-center justify-between gap-2 border-t border-ink/15 pt-2">
                        <span className="text-muted">Sổ kiểm toán (D1)</span>
                        <button
                          type="button"
                          onClick={() => void handleCopyD1()}
                          className="inline-flex items-center gap-1 rounded-full border border-ink/40 bg-paper px-2 py-0.5 font-mono text-[11px] font-bold text-ink hover:bg-butter"
                        >
                          {truncateAddress(d1Address, 6, 4)}
                          {copiedD1 ? (
                            <Check className="h-3 w-3 text-forest" />
                          ) : (
                            <Copy className="h-3 w-3 text-muted" />
                          )}
                        </button>
                      </div>
                    )}
                  </div>

                  {/* Wallet Section */}
                  <div className="border-t-2 border-ink/15 pt-3">
                    {!wallet.connected ? (
                      <button
                        type="button"
                        onClick={() => void wallet.connect()}
                        disabled={wallet.connecting}
                        className="kt-btn flex w-full items-center justify-center gap-2 rounded-full bg-butter px-4 py-2.5 text-sm font-black text-ink"
                      >
                        <Wallet className="h-4 w-4" />
                        {wallet.connecting ? "Đang kết nối..." : "Kết nối ví MetaMask"}
                      </button>
                    ) : (
                      <div className="space-y-2.5">
                        <div className="flex items-center justify-between gap-2 rounded-2xl border-2 border-ink bg-white p-2.5">
                          <div className="min-w-0">
                            <span className="inline-block rounded-full border border-ink bg-sky-soft px-2 py-0.5 text-[11px] font-extrabold text-ink">
                              {roleLabelVi(wallet.role)}
                            </span>
                            <p className="mt-1 truncate font-mono text-xs font-bold text-ink">
                              {truncateAddress(wallet.address, 7, 5)}
                            </p>
                          </div>
                          <div className="text-right">
                            <p className="font-mono text-xs font-extrabold text-forest tabular-nums">
                              {wallet.balanceEth !== null
                                ? `${wallet.balanceEth} ETH`
                                : `Chain ${wallet.chainId ?? "?"}`}
                            </p>
                            <button
                              type="button"
                              onClick={wallet.disconnect}
                              className="mt-1 inline-flex items-center gap-1 text-xs font-bold text-danger hover:underline"
                            >
                              <LogOut className="h-3 w-3" />
                              Ngắt ví
                            </button>
                          </div>
                        </div>

                        {wallet.chainMismatch && (
                          <button
                            type="button"
                            onClick={() => void wallet.switchNetwork(network)}
                            className="kt-btn flex w-full items-center justify-center gap-1.5 rounded-full bg-butter px-3 py-2 text-xs font-black text-ink"
                          >
                            <AlertTriangle className="h-3.5 w-3.5" />
                            Đổi ví sang {CHAIN_CONFIGS[network].shortLabel}
                          </button>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </nav>

      {/* Mobile Bottom Nav */}
      <nav
        aria-label="Điều hướng di động"
        className="fixed inset-x-0 bottom-0 z-40 border-t-[2.5px] border-ink bg-paper md:hidden"
      >
        <ul className="flex">
          {NAV_ITEMS.map((item) => {
            const on = activePage === item.key;
            return (
              <li key={item.key} className="flex-1">
                <a
                  href={item.href}
                  data-guide={item.key === "vaults" ? "nav-vaults" : item.key === "scan" ? "nav-scan" : undefined}
                  onClick={(e) => handleLinkClick(e, item.key)}
                  aria-current={on ? "page" : undefined}
                  className={`flex min-h-14 flex-col items-center justify-center gap-0.5 text-xs font-extrabold ${
                    on ? "bg-butter text-ink" : "text-ink"
                  }`}
                >
                  <item.Icon className="h-5 w-5" aria-hidden="true" />
                  {item.label}
                </a>
              </li>
            );
          })}
        </ul>
      </nav>

      {/* Bypass warning or Wallet error sub-notice */}
      {((!firewallEnabled && activePage !== "home") || wallet.error) && (
        <div className="mx-auto mt-3 flex max-w-6xl flex-col gap-2">
          {!firewallEnabled && activePage !== "home" && (
            <Notice tone="error" className="text-center">
              Chế độ không bảo vệ đang bật: thao tác gửi ETH sẽ bỏ qua kiểm tra AI và đi thẳng tới ví.
            </Notice>
          )}
          {wallet.error && (
            <Notice tone="warn" className="flex items-center justify-between gap-3">
              <span>
                <strong>Thông báo ví:</strong> {wallet.error}
              </span>
              <button
                type="button"
                onClick={wallet.clearError}
                className="shrink-0 rounded-full border-2 border-ink bg-paper px-3 py-0.5 text-xs font-extrabold hover:bg-lime-soft"
              >
                Đóng
              </button>
            </Notice>
          )}
        </div>
      )}
    </header>
  );
}
