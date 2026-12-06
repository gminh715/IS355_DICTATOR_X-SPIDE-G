import { useCallback, useEffect, useState } from "react";
import { ethers } from "ethers";
import type { ActiveContractInfo, NetworkName } from "../api/types";
import {
  CHAIN_CONFIGS,
  REGISTRY_MINIMAL_ABI,
  computeReasonHashHex,
  formatEthBalance,
} from "./chains";

export type WalletRole = "Registry Owner" | "Authorized Auditor" | "DeFi User";
export type RoleSource = "onchain" | "backend-cache" | "unverified";

export interface DirectDepositReceipt {
  txHash: string;
  from: string;
  to: string;
  valueEth: number;
}

export interface ContractTxReceipt {
  txHash: string;
  blockNumber: number;
  gasUsed: string;
  sender: string;
  status: number;
}

export interface RegisterCaseTxParams {
  contractAddress: string;
  caseId: string;
  subject: string;
  subjectChainId: number;
  evidenceHash: string;
  modelVersionHash: string;
  evidenceUri: string;
}

export interface AttestCaseTxParams {
  contractAddress: string;
  caseId: string;
  decision: 1 | 2 | 3;
  reasonText?: string;
}

export interface WalletState {
  hasMetaMask: boolean;
  connected: boolean;
  connecting: boolean;
  address: string | null;
  chainId: number | null;
  balanceEth: string | null;
  role: WalletRole;
  isAlsoAuditor: boolean;
  roleSource: RoleSource;
  error: string | null;
}

function getInjectedEthereum() {
  return typeof window !== "undefined" ? window.ethereum : undefined;
}

function extractWalletError(err: unknown): string {
  if (!err) return "Unknown wallet error";
  if (typeof err === "string") return err;
  const e = err as { shortMessage?: string; reason?: string; message?: string; code?: number };
  if (e.code === 4001) return "Signature or connection request rejected in MetaMask.";
  return e.shortMessage || e.reason || e.message || "MetaMask request failed.";
}

export function useWallet(
  targetNetwork: NetworkName,
  activeContract: ActiveContractInfo | null | undefined,
) {
  const [state, setState] = useState<WalletState>(() => ({
    hasMetaMask: Boolean(getInjectedEthereum()),
    connected: false,
    connecting: false,
    address: null,
    chainId: null,
    balanceEth: null,
    role: "DeFi User",
    isAlsoAuditor: false,
    roleSource: "unverified",
    error: null,
  }));

  const targetChainId = CHAIN_CONFIGS[targetNetwork].chainId;

  const resolveRole = useCallback(
    async (
      provider: ethers.BrowserProvider,
      addr: string,
      walletChainId: number,
      contractInfo: ActiveContractInfo | null | undefined,
    ): Promise<{ role: WalletRole; isAlsoAuditor: boolean; roleSource: RoleSource }> => {
      const lowerAddr = addr.toLowerCase();
      const contractAddress = contractInfo?.address ?? null;

      if (
        walletChainId === targetChainId &&
        contractAddress &&
        ethers.isAddress(contractAddress)
      ) {
        try {
          const contract = new ethers.Contract(contractAddress, REGISTRY_MINIMAL_ABI, provider);
          const [ownerAddr, isAud] = await Promise.all([
            contract.owner() as Promise<string>,
            contract.is_auditor(addr) as Promise<boolean>,
          ]);
          const isOwner = ownerAddr.toLowerCase() === lowerAddr;
          if (isOwner) {
            return { role: "Registry Owner", isAlsoAuditor: Boolean(isAud), roleSource: "onchain" };
          }
          if (isAud) {
            return { role: "Authorized Auditor", isAlsoAuditor: true, roleSource: "onchain" };
          }
          return { role: "DeFi User", isAlsoAuditor: false, roleSource: "onchain" };
        } catch {
          // Fall through to backend status cache when RPC or contract read fails.
        }
      }

      if (contractInfo) {
        const ownerMatch = Boolean(
          contractInfo.owner && contractInfo.owner.toLowerCase() === lowerAddr,
        );
        const auditorMatch = (contractInfo.auditors ?? []).some(
          (a) => a.toLowerCase() === lowerAddr,
        );
        if (ownerMatch) {
          return {
            role: "Registry Owner",
            isAlsoAuditor: auditorMatch,
            roleSource: "backend-cache",
          };
        }
        if (auditorMatch) {
          return {
            role: "Authorized Auditor",
            isAlsoAuditor: true,
            roleSource: "backend-cache",
          };
        }
        if (contractInfo.address) {
          return { role: "DeFi User", isAlsoAuditor: false, roleSource: "backend-cache" };
        }
      }

      return { role: "DeFi User", isAlsoAuditor: false, roleSource: "unverified" };
    },
    [targetChainId],
  );

  const syncProviderAccount = useCallback(
    async (requestPermission: boolean) => {
      const eth = getInjectedEthereum();
      if (!eth) {
        setState((prev) => ({
          ...prev,
          hasMetaMask: false,
          connected: false,
          connecting: false,
          error: requestPermission
            ? "MetaMask extension not detected in this browser."
            : null,
        }));
        return;
      }

      if (requestPermission) {
        setState((prev) => ({ ...prev, connecting: true, error: null }));
      }

      try {
        const provider = new ethers.BrowserProvider(eth);
        const accounts = (await provider.send(
          requestPermission ? "eth_requestAccounts" : "eth_accounts",
          [],
        )) as string[];

        if (!accounts || accounts.length === 0) {
          setState((prev) => ({
            ...prev,
            hasMetaMask: true,
            connected: false,
            connecting: false,
            address: null,
            chainId: null,
            balanceEth: null,
            role: "DeFi User",
            isAlsoAuditor: false,
            roleSource: "unverified",
            error: null,
          }));
          return;
        }

        const signer = await provider.getSigner();
        const address = await signer.getAddress();
        const [network, balanceWei] = await Promise.all([
          provider.getNetwork(),
          provider.getBalance(address).catch(() => null),
        ]);
        const chainId = Number(network.chainId);
        const roleInfo = await resolveRole(provider, address, chainId, activeContract);

        setState({
          hasMetaMask: true,
          connected: true,
          connecting: false,
          address,
          chainId,
          balanceEth: balanceWei !== null ? formatEthBalance(balanceWei) : null,
          role: roleInfo.role,
          isAlsoAuditor: roleInfo.isAlsoAuditor,
          roleSource: roleInfo.roleSource,
          error: null,
        });
      } catch (err) {
        setState((prev) => ({
          ...prev,
          hasMetaMask: true,
          connecting: false,
          error: extractWalletError(err),
        }));
      }
    },
    [activeContract, resolveRole],
  );

  const connect = useCallback(async () => {
    await syncProviderAccount(true);
  }, [syncProviderAccount]);

  const disconnect = useCallback(() => {
    setState((prev) => ({
      ...prev,
      connected: false,
      connecting: false,
      address: null,
      chainId: null,
      balanceEth: null,
      role: "DeFi User",
      isAlsoAuditor: false,
      roleSource: "unverified",
      error: null,
    }));
  }, []);

  const clearError = useCallback(() => {
    setState((prev) => ({ ...prev, error: null }));
  }, []);

  const switchNetwork = useCallback(
    async (network: NetworkName): Promise<boolean> => {
      const eth = getInjectedEthereum();
      if (!eth) {
        setState((prev) => ({
          ...prev,
          error: "MetaMask extension not detected in this browser.",
        }));
        return false;
      }

      const cfg = CHAIN_CONFIGS[network];
      try {
        await eth.request({
          method: "wallet_switchEthereumChain",
          params: [{ chainId: cfg.chainIdHex }],
        });
        await syncProviderAccount(false);
        return true;
      } catch (err) {
        const errCode = (err as { code?: number })?.code;
        if (errCode === 4902) {
          try {
            await eth.request({
              method: "wallet_addEthereumChain",
              params: [
                {
                  chainId: cfg.chainIdHex,
                  chainName: cfg.label,
                  rpcUrls: cfg.rpcUrls,
                  nativeCurrency: cfg.nativeCurrency,
                  ...(cfg.blockExplorerUrls ? { blockExplorerUrls: cfg.blockExplorerUrls } : {}),
                },
              ],
            });
            await syncProviderAccount(false);
            return true;
          } catch (addErr) {
            setState((prev) => ({ ...prev, error: extractWalletError(addErr) }));
            return false;
          }
        }
        setState((prev) => ({ ...prev, error: extractWalletError(err) }));
        return false;
      }
    },
    [syncProviderAccount],
  );

  const sendDirectDeposit = useCallback(
    async (toAddress: string, depositEth: number): Promise<DirectDepositReceipt> => {
      const eth = getInjectedEthereum();
      if (!eth) {
        throw new Error("MetaMask extension not detected.");
      }
      if (!ethers.isAddress(toAddress)) {
        throw new Error("Invalid destination contract address.");
      }
      if (!Number.isFinite(depositEth) || depositEth <= 0) {
        throw new Error("Deposit amount must be greater than 0 ETH.");
      }

      const provider = new ethers.BrowserProvider(eth);
      const accounts = (await provider.send("eth_requestAccounts", [])) as string[];
      if (!accounts.length) {
        throw new Error("No MetaMask account authorized.");
      }
      const net = await provider.getNetwork();
      if (Number(net.chainId) !== targetChainId) {
        throw new Error(
          `Wallet is on chainId ${net.chainId}, expected ${targetChainId} (${CHAIN_CONFIGS[targetNetwork].label}). Switch network first.`,
        );
      }

      const signer = await provider.getSigner();
      const from = await signer.getAddress();
      const checksumTo = ethers.getAddress(toAddress);
      const tx = await signer.sendTransaction({
        to: checksumTo,
        value: ethers.parseEther(String(depositEth)),
      });
      return {
        txHash: tx.hash,
        from,
        to: checksumTo,
        valueEth: depositEth,
      };
    },
    [targetChainId, targetNetwork],
  );

  const getValidatedSigner = useCallback(async () => {
    const eth = getInjectedEthereum();
    if (!eth) {
      throw new Error("MetaMask extension not detected in this browser.");
    }
    const provider = new ethers.BrowserProvider(eth);
    const accounts = (await provider.send("eth_requestAccounts", [])) as string[];
    if (!accounts.length) {
      throw new Error("No MetaMask account authorized.");
    }
    const net = await provider.getNetwork();
    if (Number(net.chainId) !== targetChainId) {
      throw new Error(
        `Wallet is on chainId ${net.chainId}, expected ${targetChainId} (${CHAIN_CONFIGS[targetNetwork].label}). Switch network first.`,
      );
    }
    const signer = await provider.getSigner();
    const sender = await signer.getAddress();
    return { signer, sender };
  }, [targetChainId, targetNetwork]);

  const registerCaseOnChain = useCallback(
    async (params: RegisterCaseTxParams): Promise<ContractTxReceipt> => {
      if (!ethers.isAddress(params.contractAddress)) {
        throw new Error("Invalid RiskAttestationRegistry contract address.");
      }
      if (!ethers.isHexString(params.caseId, 32)) {
        throw new Error("Invalid bytes32 case_id.");
      }
      if (!ethers.isAddress(params.subject)) {
        throw new Error("Invalid subject contract address.");
      }
      if (!ethers.isHexString(params.evidenceHash, 32)) {
        throw new Error("Invalid bytes32 evidence_hash.");
      }
      if (!ethers.isHexString(params.modelVersionHash, 32)) {
        throw new Error("Invalid bytes32 model_version_hash.");
      }
      if (!params.evidenceUri || params.evidenceUri.length > 128) {
        throw new Error("evidence_uri must be 1..128 characters.");
      }

      try {
        const { signer, sender } = await getValidatedSigner();
        const contract = new ethers.Contract(
          ethers.getAddress(params.contractAddress),
          REGISTRY_MINIMAL_ABI,
          signer,
        );
        const tx = await contract.register_case(
          params.caseId,
          ethers.getAddress(params.subject),
          BigInt(params.subjectChainId),
          params.evidenceHash,
          params.modelVersionHash,
          params.evidenceUri,
        );
        const receipt = await tx.wait(1);
        if (!receipt || Number(receipt.status) !== 1) {
          throw new Error(`register_case reverted (tx ${tx.hash}).`);
        }
        return {
          txHash: tx.hash,
          blockNumber: Number(receipt.blockNumber),
          gasUsed: receipt.gasUsed.toString(),
          sender,
          status: Number(receipt.status),
        };
      } catch (err) {
        throw new Error(extractWalletError(err));
      }
    },
    [getValidatedSigner],
  );

  const attestCaseOnChain = useCallback(
    async (params: AttestCaseTxParams): Promise<ContractTxReceipt> => {
      if (!ethers.isAddress(params.contractAddress)) {
        throw new Error("Invalid RiskAttestationRegistry contract address.");
      }
      if (!ethers.isHexString(params.caseId, 32)) {
        throw new Error("Invalid bytes32 case_id.");
      }
      if (![1, 2, 3].includes(params.decision)) {
        throw new Error("Attestation decision must be 1, 2, or 3.");
      }

      const reasonHash = computeReasonHashHex(params.reasonText ?? "");
      try {
        const { signer, sender } = await getValidatedSigner();
        const contract = new ethers.Contract(
          ethers.getAddress(params.contractAddress),
          REGISTRY_MINIMAL_ABI,
          signer,
        );
        const tx = await contract.attest(params.caseId, params.decision, reasonHash);
        const receipt = await tx.wait(1);
        if (!receipt || Number(receipt.status) !== 1) {
          throw new Error(`attest reverted (tx ${tx.hash}).`);
        }
        return {
          txHash: tx.hash,
          blockNumber: Number(receipt.blockNumber),
          gasUsed: receipt.gasUsed.toString(),
          sender,
          status: Number(receipt.status),
        };
      } catch (err) {
        throw new Error(extractWalletError(err));
      }
    },
    [getValidatedSigner],
  );

  // Silent check on mount and whenever network/activeContract changes
  useEffect(() => {
    void syncProviderAccount(false);
  }, [syncProviderAccount]);

  // Listen to MetaMask account & chain events
  useEffect(() => {
    const eth = getInjectedEthereum();
    if (!eth?.on || !eth?.removeListener) return;

    const handleAccountsChanged = () => {
      void syncProviderAccount(false);
    };
    const handleChainChanged = () => {
      void syncProviderAccount(false);
    };

    eth.on("accountsChanged", handleAccountsChanged);
    eth.on("chainChanged", handleChainChanged);
    return () => {
      eth.removeListener?.("accountsChanged", handleAccountsChanged);
      eth.removeListener?.("chainChanged", handleChainChanged);
    };
  }, [syncProviderAccount]);

  const chainMismatch =
    state.connected && state.chainId !== null && state.chainId !== targetChainId;

  return {
    ...state,
    targetChainId,
    chainMismatch,
    connect,
    disconnect,
    clearError,
    switchNetwork,
    sendDirectDeposit,
    registerCaseOnChain,
    attestCaseOnChain,
  };
}

export type WalletController = ReturnType<typeof useWallet>;
