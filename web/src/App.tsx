import { useCallback, useEffect, useRef, useState } from "react";
import { AlertCircle, RefreshCw } from "lucide-react";
import { fetchStatus, fetchVaults, interceptTransaction } from "./api/client";
import type {
  BadgeStatus,
  CaseHistory,
  InterceptRequest,
  InterceptResponse,
  InterceptTargetPreview,
  NetworkName,
  OnChainCase,
  StatusResponse,
  VaultItem,
} from "./api/types";
import {
  CustomContractPanel,
  type CustomContractSubmission,
} from "./components/CustomContractPanel";
import {
  BypassedDepositModal,
  type BypassedTarget,
  FirewallModal,
} from "./components/FirewallModal";
import type { ForensicTabKey } from "./components/ForensicDrawer";
import { GuideProvider } from "./components/GuideContext";
import { LandingPage } from "./components/LandingPage";
import { Navbar, type PageKey } from "./components/Navbar";
import { SpotlightGuide } from "./components/SpotlightGuide";
import { VaultGrid } from "./components/VaultGrid";
import { Footer } from "./components/ui";
import { useWallet } from "./web3/useWallet";

function pageFromPath(pathname: string): PageKey {
  const clean = pathname.replace(/\/+$/, "") || "/";
  if (clean === "/vaults") return "vaults";
  if (clean === "/scan") return "scan";
  return "home";
}

function pathFromPage(page: PageKey): string {
  switch (page) {
    case "vaults":
      return "/vaults";
    case "scan":
      return "/scan";
    default:
      return "/";
  }
}

export default function App() {
  const [activePage, setActivePage] = useState<PageKey>(() =>
    pageFromPath(window.location.pathname),
  );
  const [network, setNetwork] = useState<NetworkName>("anvil");
  const [firewallEnabled, setFirewallEnabled] = useState<boolean>(true);
  const [status, setStatus] = useState<StatusResponse | null>(null);
  const [vaults, setVaults] = useState<VaultItem[]>([]);
  const [initialLoading, setInitialLoading] = useState<boolean>(true);
  const [refreshing, setRefreshing] = useState<boolean>(false);
  const [apiError, setApiError] = useState<string | null>(null);

  const [activeTargetKey, setActiveTargetKey] = useState<string | null>(null);
  const [customSubmitting, setCustomSubmitting] = useState<boolean>(false);
  const [scanningTarget, setScanningTarget] = useState<InterceptTargetPreview | null>(null);
  const [interceptLoading, setInterceptLoading] = useState<boolean>(false);
  const [interceptError, setInterceptError] = useState<string | null>(null);
  const [interceptResult, setInterceptResult] = useState<InterceptResponse | null>(null);
  const [lastInterceptRequest, setLastInterceptRequest] = useState<InterceptRequest | null>(null);
  const [bypassedTarget, setBypassedTarget] = useState<BypassedTarget | null>(null);
  const [drawerOpen, setDrawerOpen] = useState<boolean>(false);
  const [drawerTab, setDrawerTab] = useState<ForensicTabKey>("shap");

  const interceptSeqRef = useRef<number>(0);

  const wallet = useWallet(network, status?.active_contract);

  useEffect(() => {
    const onPopState = () => {
      setActivePage(pageFromPath(window.location.pathname));
    };
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  const navigate = useCallback((page: PageKey) => {
    const nextPath = pathFromPage(page);
    if (window.location.pathname !== nextPath) {
      window.history.pushState(null, "", nextPath);
    }
    setActivePage(page);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }, []);

  const loadHubData = useCallback(
    async (targetNet: NetworkName, isManualRefresh = false) => {
      if (isManualRefresh) {
        setRefreshing(true);
      } else {
        setInitialLoading(true);
      }
      setApiError(null);

      try {
        const [statusRes, vaultsRes] = await Promise.all([
          fetchStatus(targetNet),
          fetchVaults(targetNet),
        ]);
        setStatus(statusRes);
        setVaults(vaultsRes.vaults);
      } catch (err) {
        const msg =
          err instanceof Error
            ? err.message
            : "Không thể kết nối máy chủ API (/api/status, /api/vaults).";
        setApiError(msg);
      } finally {
        setInitialLoading(false);
        setRefreshing(false);
      }
    },
    [],
  );

  useEffect(() => {
    void loadHubData(network, false);
  }, [network, loadHubData]);

  const handleCloseFirewallModal = useCallback(() => {
    interceptSeqRef.current += 1;
    setScanningTarget(null);
    setInterceptLoading(false);
    setInterceptError(null);
    setInterceptResult(null);
    setLastInterceptRequest(null);
    setActiveTargetKey(null);
    setCustomSubmitting(false);
    setDrawerOpen(false);
    setDrawerTab("shap");
  }, []);

  const refreshHubSilently = useCallback(async (targetNet: NetworkName) => {
    try {
      const [statusRes, vaultsRes] = await Promise.all([
        fetchStatus(targetNet),
        fetchVaults(targetNet),
      ]);
      setStatus(statusRes);
      setVaults(vaultsRes.vaults);
    } catch {
      // Preserve existing state if background refresh fails momentarily.
    }
  }, []);

  const handleOnChainStateUpdated = useCallback(
    (update: {
      onchainCase: OnChainCase;
      history: CaseHistory | null;
      badgeStatus: BadgeStatus;
    }) => {
      setInterceptResult((prev) =>
        prev
          ? {
              ...prev,
              onchain: {
                ...prev.onchain,
                badge_status: update.badgeStatus,
                case: update.onchainCase,
                history: update.history ?? prev.onchain.history,
              },
            }
          : prev,
      );

      void refreshHubSilently(network);

      if (lastInterceptRequest) {
        const seqSnapshot = interceptSeqRef.current;
        void interceptTransaction(lastInterceptRequest)
          .then((fresh) => {
            if (interceptSeqRef.current !== seqSnapshot) return;
            setInterceptResult(fresh);
          })
          .catch(() => {
            // Keep optimistic on-chain state if re-intercept fails.
          });
      }
    },
    [lastInterceptRequest, network, refreshHubSilently],
  );

  const handleDepositVault = async (vault: VaultItem, depositEth: number) => {
    setApiError(null);
    if (!firewallEnabled) {
      setBypassedTarget({
        name: vault.name,
        subjectAddress: vault.subject_address,
        depositEth,
      });
      return;
    }

    const seq = ++interceptSeqRef.current;
    setActiveTargetKey(vault.vault_id);
    setScanningTarget({
      name: vault.name,
      subjectAddress: vault.subject_address,
      sampleId: vault.sample_id,
      depositEth,
    });
    setInterceptLoading(true);
    setInterceptError(null);
    setInterceptResult(null);
    setDrawerOpen(false);
    setDrawerTab("shap");

    const reqPayload: InterceptRequest = {
      vault_id: vault.vault_id,
      deposit_eth: depositEth,
      network,
    };
    setLastInterceptRequest(reqPayload);

    try {
      const res = await interceptTransaction(reqPayload);
      if (interceptSeqRef.current !== seq) return;
      setInterceptResult(res);
    } catch (err) {
      if (interceptSeqRef.current !== seq) return;
      setInterceptError(err instanceof Error ? err.message : "Kiểm tra tường lửa thất bại.");
    } finally {
      if (interceptSeqRef.current === seq) {
        setInterceptLoading(false);
        setActiveTargetKey(null);
      }
    }
  };

  const handleCustomContractSubmit = async (submission: CustomContractSubmission) => {
    setApiError(null);
    if (!firewallEnabled) {
      if (submission.mode === "address") {
        setBypassedTarget({
          name: "Hợp đồng tùy chỉnh",
          subjectAddress: submission.subjectAddress,
          depositEth: submission.depositEth,
        });
      } else if (submission.subjectAddress) {
        setBypassedTarget({
          name: "Hợp đồng Bytecode",
          subjectAddress: submission.subjectAddress,
          depositEth: submission.depositEth,
        });
      }
      return;
    }

    const seq = ++interceptSeqRef.current;
    setCustomSubmitting(true);
    setScanningTarget({
      name:
        submission.mode === "address"
          ? "Kiểm tra địa chỉ hợp đồng"
          : "Kiểm tra mã Bytecode EVM",
      subjectAddress: submission.subjectAddress,
      depositEth: submission.depositEth,
    });
    setInterceptLoading(true);
    setInterceptError(null);
    setInterceptResult(null);
    setDrawerOpen(false);
    setDrawerTab("shap");

    const reqPayload: InterceptRequest =
      submission.mode === "address"
        ? {
            subject_address: submission.subjectAddress,
            rpc_url: submission.rpcUrl,
            source_chain_id: submission.sourceChainId,
            deposit_eth: submission.depositEth,
            network,
          }
        : {
            bytecode_hex: submission.bytecodeHex,
            subject_address: submission.subjectAddress,
            source_chain_id: submission.sourceChainId,
            deposit_eth: submission.depositEth,
            network,
          };
    setLastInterceptRequest(reqPayload);

    try {
      const res = await interceptTransaction(reqPayload);
      if (interceptSeqRef.current !== seq) return;
      setInterceptResult(res);
    } catch (err) {
      if (interceptSeqRef.current !== seq) return;
      setInterceptError(
        err instanceof Error ? err.message : "Kiểm tra hợp đồng tùy chỉnh thất bại.",
      );
    } finally {
      if (interceptSeqRef.current === seq) {
        setInterceptLoading(false);
        setCustomSubmitting(false);
      }
    }
  };

  const modalOpen = Boolean(scanningTarget || interceptResult || interceptError);

  return (
    <GuideProvider>
      <div className="min-h-screen overflow-x-clip bg-paper text-ink">
        <div className={activePage === "home" ? "bg-lime-brand" : "bg-paper"}>
          <Navbar
            activePage={activePage}
            onNavigate={navigate}
            network={network}
            onNetworkChange={setNetwork}
            firewallEnabled={firewallEnabled}
            onToggleFirewall={() => setFirewallEnabled((prev) => !prev)}
            status={status}
            statusLoading={initialLoading}
            wallet={wallet}
          />
        </div>

        {activePage === "home" ? (
          <main id="noi-dung">
            <LandingPage onNavigate={navigate} />
          </main>
        ) : (
          <main id="noi-dung" className="mx-auto min-h-[70vh] max-w-6xl space-y-6 px-4 pb-8 sm:px-6">
            {apiError && (
              <div className="kt-sticker-sm mt-4 flex flex-wrap items-center justify-between gap-3 rounded-2xl bg-blush px-4 py-3 text-sm font-bold text-ink">
                <div className="flex items-center gap-2">
                  <AlertCircle className="h-4 w-4 shrink-0 text-danger" />
                  <span>{apiError}</span>
                </div>
                <button
                  type="button"
                  onClick={() => void loadHubData(network, true)}
                  className="kt-btn inline-flex items-center gap-1.5 rounded-full bg-paper px-3.5 py-1.5 text-xs font-black text-ink"
                >
                  <RefreshCw className="h-3.5 w-3.5" />
                  Thử lại
                </button>
              </div>
            )}

            {activePage === "vaults" && (
              <VaultGrid
                vaults={vaults}
                loading={initialLoading}
                refreshing={refreshing}
                status={status}
                firewallEnabled={firewallEnabled}
                activeTargetKey={activeTargetKey}
                onRefresh={() => void loadHubData(network, true)}
                onDepositVault={(vault, amount) => void handleDepositVault(vault, amount)}
              />
            )}

            {activePage === "scan" && (
              <CustomContractPanel
                vaults={vaults}
                firewallEnabled={firewallEnabled}
                submitting={customSubmitting}
                onSubmit={(sub) => void handleCustomContractSubmit(sub)}
              />
            )}
          </main>
        )}

        <Footer />

        <FirewallModal
          isOpen={modalOpen}
          scanningTarget={scanningTarget}
          targetRequest={lastInterceptRequest}
          loading={interceptLoading}
          error={interceptError}
          data={interceptResult}
          network={network}
          status={status}
          wallet={wallet}
          drawerOpen={drawerOpen}
          drawerTab={drawerTab}
          onDrawerOpenChange={setDrawerOpen}
          onDrawerTabChange={setDrawerTab}
          onOnChainStateUpdated={handleOnChainStateUpdated}
          onClose={handleCloseFirewallModal}
        />

        <BypassedDepositModal
          target={bypassedTarget}
          network={network}
          wallet={wallet}
          onClose={() => setBypassedTarget(null)}
        />

        <SpotlightGuide
          ctx={{
            activePage,
            firewallEnabled,
            modalOpen,
            bypassedOpen: Boolean(bypassedTarget),
            interceptResult,
            drawerOpen,
            drawerTab,
            status,
            vaultCount: vaults.length,
          }}
        />
      </div>
    </GuideProvider>
  );
}
