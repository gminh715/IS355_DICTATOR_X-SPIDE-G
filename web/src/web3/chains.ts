import { ethers } from "ethers";
import type { NetworkName } from "../api/types";

export interface ChainMeta {
  network: NetworkName;
  chainId: number;
  chainIdHex: string;
  label: string;
  shortLabel: string;
  rpcUrls: string[];
  nativeCurrency: {
    name: string;
    symbol: string;
    decimals: number;
  };
  blockExplorerUrls?: string[];
}

export const CHAIN_CONFIGS: Record<NetworkName, ChainMeta> = {
  anvil: {
    network: "anvil",
    chainId: 31337,
    chainIdHex: "0x7a69",
    label: "Anvil Local 31337",
    shortLabel: "Anvil (31337)",
    rpcUrls: ["http://127.0.0.1:8545"],
    nativeCurrency: { name: "ETH", symbol: "ETH", decimals: 18 },
  },
  sepolia: {
    network: "sepolia",
    chainId: 11155111,
    chainIdHex: "0xaa36a7",
    label: "Sepolia Testnet",
    shortLabel: "Sepolia",
    rpcUrls: ["https://rpc.sepolia.org"],
    nativeCurrency: { name: "SepoliaETH", symbol: "ETH", decimals: 18 },
    blockExplorerUrls: ["https://sepolia.etherscan.io"],
  },
  "arbitrum-sepolia": {
    network: "arbitrum-sepolia",
    chainId: 421614,
    chainIdHex: "0x66eee",
    label: "Arbitrum Sepolia",
    shortLabel: "Arb Sepolia",
    rpcUrls: ["https://sepolia-rollup.arbitrum.io/rpc"],
    nativeCurrency: { name: "ETH", symbol: "ETH", decimals: 18 },
    blockExplorerUrls: ["https://sepolia.arbiscan.io"],
  },
};

export const NETWORK_OPTIONS: NetworkName[] = ["anvil", "sepolia", "arbitrum-sepolia"];

export const REGISTRY_MINIMAL_ABI = [
  "function owner() view returns (address)",
  "function auditor_count() view returns (uint256)",
  "function threshold() view returns (uint256)",
  "function is_auditor(address) view returns (bool)",
  "function verify_evidence(bytes32, bytes32) view returns (bool)",
  "function get_case(bytes32) view returns (tuple(address subject, uint256 subject_chain_id, bytes32 evidence_hash, bytes32 model_version_hash, address registrant, uint256 created_at, uint256 approve_count, uint256 reject_count, uint256 review_count, uint8 status, uint256 required_threshold, uint256 created_roster_nonce))",
  "function get_attestation(bytes32, address) view returns (tuple(uint8 decision, uint256 revision, uint256 timestamp))",
  "function register_case(bytes32 case_id, address subject, uint256 subject_chain_id, bytes32 evidence_hash, bytes32 model_version_hash, string evidence_uri)",
  "function attest(bytes32 case_id, uint8 decision, bytes32 reason_hash)",
  "event CaseRegistered(bytes32 indexed case_id, address indexed subject, bytes32 evidence_hash, bytes32 model_version_hash, string evidence_uri, address registrant)",
  "event Attested(bytes32 indexed case_id, address indexed auditor, uint8 decision, uint256 revision, bytes32 reason_hash)",
  "event StatusChanged(bytes32 indexed case_id, uint8 old_status, uint8 new_status)",
] as const;

export function computeReasonHashHex(reasonText: string): string {
  const clean = reasonText.trim();
  if (!clean) {
    return `0x${"00".repeat(32)}`;
  }
  if (ethers.isHexString(clean, 32)) {
    return clean.toLowerCase();
  }
  return ethers.keccak256(ethers.toUtf8Bytes(clean)).toLowerCase();
}

export function computeEvidenceKeccak256(rawJson: string): string {
  return ethers.keccak256(ethers.toUtf8Bytes(rawJson)).toLowerCase();
}

export function truncateAddress(address: string | null | undefined, head = 6, tail = 4): string {
  if (!address) return "—";
  if (address.length <= head + tail + 2) return address;
  return `${address.slice(0, head)}...${address.slice(-tail)}`;
}

export function formatEthBalance(wei: bigint): string {
  const whole = wei / 10n ** 18n;
  const frac = (wei % 10n ** 18n).toString().padStart(18, "0").slice(0, 4);
  return `${whole.toString()}.${frac}`;
}

export function getExplorerTxUrl(network: NetworkName, txHash: string): string | null {
  const base = CHAIN_CONFIGS[network].blockExplorerUrls?.[0];
  return base ? `${base}/tx/${txHash}` : null;
}
