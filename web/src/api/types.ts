export type NetworkName = "anvil" | "sepolia" | "arbitrum-sepolia";

export type BadgeStatus =
  | "Unverified"
  | "Flagged by Quorum"
  | "Under Review"
  | "Disputed"
  | "Rejected";

export type Verdict = "BLOCK" | "WARN" | "ALLOW";
export type Severity = "CRITICAL" | "WARNING" | "SAFE";
export type SignalSource =
  | "On-Chain Quorum"
  | "CFG Flow"
  | "SHAP Driver"
  | "Data Transparency"
  | "ML Score";

export interface NetworkConfigInfo {
  network: string;
  chain_id: number;
  d1_address: string | null;
  threshold: number | null;
  auditor_count: number | null;
  auditors: string[];
  block_number: number | null;
  verified_explorer: boolean;
  explorer_tx_base_url: string | null;
}

export interface AnvilAuditorInfo {
  label: string;
  display_name: string;
  address: string;
}

export interface ActiveContractInfo {
  address: string | null;
  owner: string | null;
  threshold: number | null;
  auditor_count: number | null;
  auditors: string[];
  auditor_status: Record<string, boolean>;
}

export interface ModelInfo {
  name: string;
  threshold: number;
  model_version_hash: string;
  feature_schema_hash: string;
  n_features: number;
  n_account_features: number;
  n_opcode_features: number;
}

export interface StatusResponse {
  status: string;
  active_network: NetworkName;
  expected_chain_id: number;
  rpc_connected: boolean;
  rpc_error: string | null;
  live_chain_id: number | null;
  latest_block_number: number | null;
  active_contract: ActiveContractInfo;
  anvil_auditors: AnvilAuditorInfo[];
  networks: Record<string, NetworkConfigInfo>;
  model_info: ModelInfo;
  d1_abi: Array<Record<string, unknown>>;
}

export interface CaseRegisteredEvent {
  case_id: string;
  subject: string;
  evidence_hash: string;
  model_version_hash: string;
  evidence_uri: string;
  registrant: string;
  block_number: number;
  tx_hash: string;
}

export interface AttestationEvent {
  auditor: string;
  decision: number;
  decision_label: string;
  revision: number;
  reason_hash: string;
  block_number: number;
  tx_hash: string;
}

export interface StatusChangeEvent {
  old_status: number;
  old_status_label: string;
  new_status: number;
  new_status_label: string;
  block_number: number;
  tx_hash: string;
}

export interface CaseHistory {
  registered: CaseRegisteredEvent | null;
  attestations: AttestationEvent[];
  status_changes: StatusChangeEvent[];
}

export interface CaseDetailResponse {
  network: NetworkName;
  case_id: string;
  rpc_connected: boolean;
  rpc_error: string | null;
  onchain_case: OnChainCase | null;
  history: CaseHistory | null;
  canonical_json: string | null;
  evidence: Record<string, unknown> | null;
  cid_index_entry: Record<string, unknown> | null;
}

export interface StorageReceipt {
  case_id: string;
  evidence_hash: string;
  cid: string;
  evidence_uri: string;
  git_rel_path: string;
  git_commit: string | null;
  backup_uri: string | null;
  pin_status: string;
  pin_detail: string;
  byte_length: number;
}

export interface OnChainCase {
  exists: boolean;
  case_id: string;
  subject: string;
  subject_chain_id: number;
  evidence_hash: string;
  model_version_hash: string;
  registrant: string;
  created_at: number;
  approve_count: number;
  reject_count: number;
  review_count: number;
  status: number;
  status_label: string;
  required_threshold?: number;
  created_roster_nonce?: number;
  evidence_uri?: string | null;
  registered_block_number?: number | null;
  registered_tx_hash?: string | null;
}

export interface VaultItem {
  vault_id: string;
  name: string;
  protocol_tagline: string;
  advertised_apy: string;
  simulated_tvl_eth: number;
  category: string;
  is_simulated_dapp_skin: boolean;
  demo_seed_hint: string;
  in_holdout_split: boolean;
  sample_id: string;
  subject_address: string;
  code_hash: string;
  ground_truth_label: number;
  bytecode_len_bytes: number;
  onchain_case: OnChainCase | null;
  onchain_status: string | null;
  badge_status: BadgeStatus;
}

export interface VaultsResponse {
  network: NetworkName;
  rpc_connected: boolean;
  rpc_error: string | null;
  d1_address: string | null;
  vaults: VaultItem[];
}

export interface RiskAlert {
  code: string;
  severity: Severity;
  source: SignalSource;
  title: string;
  message: string;
  evidence: Record<string, unknown>;
}

export interface FirewallEvaluation {
  verdict: Verdict;
  risk_level: Severity;
  score: number;
  threshold: number;
  score_pct: number;
  threshold_pct: number;
  onchain_status: string | null;
  summary_title: string;
  summary_message: string;
  alerts: RiskAlert[];
  account_features_imputed: boolean;
  disclaimer: string;
}

export interface ShapContribution {
  feature: string;
  value: string;
  feature_value?: string;
  shap_value: string;
}

export interface InterceptTargetPreview {
  name: string;
  subjectAddress?: string;
  sampleId?: string;
  depositEth: number;
}

export interface AnalysisSummary {
  sample_id: string;
  dataset_id: string;
  source_chain_id: number;
  subject_address: string;
  code_hash: string;
  bytecode_len_bytes: number;
  score: number;
  threshold: number;
  predicted_label: number;
  ground_truth_label: number | null;
  model_version_hash: string;
  feature_schema_hash: string;
  shap_base_value: number;
  shap_top_k: ShapContribution[];
  gsem_features: Record<string, number>;
  account_features_imputed: boolean;
  notes: string;
  created_at_utc: string;
}

export interface CfgInstruction {
  pc: number;
  pc_hex: string;
  opcode: string;
  mnemonic: string;
  immediate: string | null;
  truncated: boolean;
}

export interface CfgNode {
  id: string;
  block_id: number;
  start_pc: number;
  end_pc: number;
  start_pc_hex: string;
  end_pc_hex: string;
  terminator: string;
  has_call: boolean;
  has_callvalue: boolean;
  has_sstore: boolean;
  has_selfdestruct: boolean;
  in_cycle: boolean;
  in_call_cycle: boolean;
  reachable_from_entry: boolean;
  level: number;
  risk_role: string;
  instruction_count: number;
  instructions_truncated: boolean;
  instructions: CfgInstruction[];
}

export interface CfgEdge {
  source: number;
  target: number;
  edge_type: "jump" | "fallthrough" | "both";
  conditional: boolean;
  in_cycle: boolean;
}

export interface CfgGraph {
  nodes: CfgNode[];
  edges: CfgEdge[];
  summary: {
    total_blocks: number;
    total_edges: number;
    rendered_blocks: number;
    rendered_edges: number;
    truncated: boolean;
    n_scc_cycles: number;
    n_cycle_blocks: number;
    total_jumps: number;
    unresolved_jumps: number;
    unresolved_jump_ratio: number;
  };
}

export interface TransitionNode {
  id: string;
  opcode: string;
  in_weight: number;
  out_weight: number;
  total_weight: number;
  is_key_opcode: boolean;
}

export interface TransitionEdge {
  source: string;
  target: string;
  weight: number;
  normalized_weight: number;
}

export interface TransitionGraph {
  nodes: TransitionNode[];
  edges: TransitionEdge[];
  summary: {
    total_nodes: number;
    total_edges: number;
    rendered_nodes: number;
    rendered_edges: number;
    truncated: boolean;
  };
}

export interface GraphsPayload {
  cfg: CfgGraph;
  transition_graph: TransitionGraph;
}

export interface InterceptRequest {
  vault_id?: string;
  sample_id?: string;
  subject_address?: string;
  bytecode_hex?: string;
  rpc_url?: string;
  source_chain_id?: number;
  deposit_eth?: number;
  network?: NetworkName;
  network_rpc_url?: string;
  max_cfg_nodes?: number;
  top_transition_edges?: number;
}

export interface InterceptResponse {
  request_meta: {
    deposit_eth: number;
    network: NetworkName;
    source_chain_id: number;
    cache_hit: boolean;
  };
  vault: VaultItem | null;
  analysis: AnalysisSummary;
  firewall: FirewallEvaluation;
  onchain: {
    network: NetworkName;
    rpc_connected: boolean;
    rpc_error: string | null;
    d1_address: string | null;
    badge_status: BadgeStatus;
    case: OnChainCase | null;
    history: CaseHistory | null;
  };
  graphs: GraphsPayload;
  latency_ms: number;
}

export interface PackageEvidenceRequest {
  vault_id?: string;
  sample_id?: string;
  subject_address?: string;
  bytecode_hex?: string;
  rpc_url?: string;
  source_chain_id?: number;
  network?: NetworkName;
  network_rpc_url?: string;
  run_id?: string;
  created_at_utc?: string;
  persist?: boolean;
  allow_overwrite?: boolean;
  pin_remote?: boolean;
}

export interface PackageEvidenceResponse {
  case_id: string;
  evidence_hash: string;
  cid: string;
  evidence_uri: string;
  canonical_json: string;
  evidence: Record<string, unknown>;
  storage_receipt: StorageReceipt | null;
  tx_params: {
    network: NetworkName;
    chain_id: number;
    contract_address: string | null;
    function_name: string;
    case_id: string;
    subject: string;
    subject_chain_id: number;
    evidence_hash: string;
    model_version_hash: string;
    evidence_uri: string;
  };
}

export interface VerifyEvidenceRequest {
  evidence_json: string | Record<string, unknown>;
  case_id?: string;
  expected_evidence_hash?: string;
  network?: NetworkName;
  network_rpc_url?: string;
  check_onchain?: boolean;
}

export interface VerifyEvidenceResponse {
  verified: boolean;
  tampered: boolean;
  offchain_verified: boolean;
  onchain_verified: boolean | null;
  onchain_checked: boolean;
  rpc_connected: boolean;
  rpc_error: string | null;
  case_id: string | null;
  recomputed_hash: string;
  expected_hash: string | null;
  onchain_case: OnChainCase | null;
  diagnostics: Record<string, unknown>;
  summary_message: string;
}

export interface AnvilActRequest {
  action: "register_case" | "attest";
  network: "anvil";
  rpc_url?: string;
  auditor: "auditor_1" | "auditor_2" | "auditor_3";
  case_id: string;
  subject?: string;
  subject_chain_id?: number;
  evidence_hash?: string;
  model_version_hash?: string;
  evidence_uri?: string;
  decision?: 1 | 2 | 3;
  reason?: string;
}

export interface AnvilActResponse {
  ok: boolean;
  action: "register_case" | "attest";
  network: "anvil";
  chain_id: number;
  auditor: string;
  auditor_address: string;
  case_id: string;
  tx: Record<string, unknown>;
  receipt: Record<string, unknown>;
  onchain_case: OnChainCase;
  history: CaseHistory;
}
