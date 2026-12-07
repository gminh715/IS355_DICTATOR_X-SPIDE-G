# Threat Model & "Why Blockchain?" Justification

**Project:** X-SPIDE-G (`RiskAttestationRegistry` + Off-Chain ML/Evidence Pipeline)  
**Version:** v2.1 (`v1.1` On-Chain Quorum Hardening Sync, 2026-11-21)  
**Companion Specs:** [design_v2.md](design_v2.md) · [preregistration.md](../research/preregistration.md) · [contract_spec.md](contract_spec.md)

---

## 1. Scope & Trust Boundary

X-SPIDE-G separates **probabilistic ML risk scoring** (off-chain) from **cryptographic risk attestation governance** (on-chain).

- **Risk scores are indicators, not legal verdicts.** Neither LightGBM predictions nor on-chain auditor attestations prove mathematical or legal fraud.
- **Trust Boundary:** The current React/Starlette demo and ML pipeline run off-chain under the **Model Operator**'s infrastructure. The earlier four-page Streamlit/MetaMask walkthrough is historical UI evidence for one of five planned flows, not verification of the current interface. Browser signing uses the auditor's wallet (`ethers.js v6` + MetaMask); the Anvil-only convenience route uses explicitly local test accounts. Commitments and event history live in the EVM registry. The [demo guide](../guides/defi_firewall_demo_guide.md) distinguishes local hash checks, RPC-backed verification and remote persistence.

---

## 2. System Actors & Adversarial Capabilities

| Actor | Legitimate Role | Potential Adversarial / Failure Behavior |
|---|---|---|
| **Model Operator** | Runs data/feature pipeline, LightGBM + SHAP, packages canonical JSON, pins to IPFS/Git. | Alters risk scores, thresholds, or SHAP explanations retroactively after a controversial prediction; serves forged JSON to third-party verifiers. |
| **Auditor** ($n$ authorized wallets, default $n=3$) | Reviews off-chain evidence, registers cases (`register_case`), and signs `Approve` / `Reject` / `NeedsReview` via own EVM wallet. | Individual auditor key compromise, bribery, bias, or post-hoc repudiation ("I never signed that approval"). |
| **Owner / Admin** (recorded testnet EOA, `eoa_demo_limit`; Safe multisig is a possible deployment extension) | Manages auditor membership (`add_auditor`, `remove_auditor`) and quorum parameter (`set_threshold`). Cannot be an auditor (`a != owner`). | Compromised or malicious admin tries to delete an embarrassing case, overwrite `evidence_hash`, forge/revoke an auditor's attestation, or remove auditors to bypass quorum. |
| **Public Verifier** | Any third party inspecting contract risk provenance via RPC/block explorer and `evidenceURI`. | Unprivileged external observer; has no write access and refuses to blindly trust the group's backend server. |

---

## 3. Why Blockchain? Comparative Threat Analysis

A common architectural challenge is whether a centralized relational database storing Ed25519/ECDSA signatures achieves the same goals at lower cost. The matrix below defines the concrete threats where a signed database falls short without an external consensus transparency log, and how `RiskAttestationRegistry` mitigates each threat:

| # | Threat Scenario | Signed Centralized Database | $k$-of-$n$ Blockchain Registry (`RiskAttestationRegistry`) | Verification Test |
|---|---|---|---|---|
| 1 | **Operator alters score, threshold, or SHAP evidence post-publication** | Signature mismatch detects tampering if verifier holds the old snapshot, **but** DB admin can replace both row and signature with a newer timestamped payload or drop the old record. | `evidence_hash` (`keccak256` of canonical JSON), `model_version_hash`, and `block.timestamp` are permanently anchored on-chain; `register_case` reverts on duplicate `case_id`. | `T2`, `T8` (1-byte JSON tamper → `verify_evidence == false` / `❌`) |
| 2 | **Auditor repudiates a past decision** | Mitigated if digital signatures are stored and unalterable. | Auditor must sign an EVM transaction from their own MetaMask wallet; every change increments `revision` and emits an append-only `Attested` event. | `T5`, `T9` |
| 3 | **Admin / Owner rewrites, revokes, or deletes audit history** | **Vulnerable:** DB superuser can `UPDATE`/`DELETE` rows, truncate audit tables, or silence records unless an external transparency log is added. | No owner endpoint overwrites/deletes identities, commitments or events. Eligible active auditors can replace their own votes and change status, even after Approved/Rejected (`T5`). Removed-vote cleanup is permissionless only on `Open`/`Disputed` (`T13`); owner removal can affect participation. | `T5`, `T6`, `T7`, `T13` (historical local & Sepolia scopes) |
| 4 | **Single-auditor compromise or unilateral collusion** | Single compromised auditor key or single insider signs and finalizes a biased verdict. | Case reaches `1 Approved` or `2 Rejected` **only** when $\ge k$ distinct authorized auditors agree (`k = 2` of `n = 3` by default); conflicting votes yield `3 Disputed`. | `T4`, `T10` (`auditor_count >= threshold`) |
| 5 | **Third-party verification without trusting project server** | Verifier must rely on the operator's API returning complete, uncensored rows. | Verifier queries public EVM state/events directly, fetches JSON from `evidenceURI` (`ipfs://<CID>` or Git commit mirror), and recomputes `keccak256` locally. | Phase 6 Public Verifier E2E + tamper test |
| 6 | **Server-side private key theft (demo host compromise)** | Server hosting signing keys leaks auditor identities upon host compromise. | Historical Streamlit uses static `signer/index.html`; current React uses browser MetaMask signing. Anvil convenience actions use local test accounts and require chain 31337. These are separate paths, not fresh interactive validation. | Historical signer audit; current source `web/src/web3/useWallet.ts`, `src/firewall_api/app.py` |
| 7 | **Off-chain evidence loss ("hash without data")** | Broken URLs render hashes unverifiable. | URIs are emitted in events. IPFS pinning and a Git mirror reduce availability risk only when actually persisted and retained. CID generation alone proves neither pinning nor retrieval. D3 also needs leaf tuples/proofs. | Historical retrieval checks; current persistence receipt (`pin_status`) and retained mirror required |
| 8 | **Identifier collision / replay across chains or runs** | Weak ID concatenation allows cross-chain or cross-run ambiguity. | `case_id = keccak256(abi.encode(chain_id, subject, model_version_hash, run_id))` uses strict ABI encoding (never `abi.encodePacked`) and includes `subject_chain_id`. | Unit tests in `tests/evidence/` |

---

## 4. Contract Security Invariants (Mapped to `T1`–`T13`)

1. **Authorization Isolation (`T1`, `T6`, `T7`):** Non-auditors (including `owner`) cannot call `register_case` or `attest`. Removed auditors cannot submit new attestations, while their prior attestations remain intact on finalized cases.
2. **Role Disjointness:** `add_auditor(a)` reverts if `a == owner` or `a == 0x0` or `is_auditor[a] == True`.
3. **Quorum Preservation (`T10`):** `set_threshold(k)` reverts if `k == 0` or `k > auditor_count`; `remove_auditor(a)` reverts if `auditor_count - 1 < threshold`.
4. **Immutable Case Binding (`T2`, `T8`):** Duplicate `case_id` reverts; zero hashes revert; `verify_evidence(case_id, h)` returns `true` iff stored `evidence_hash == h`.
5. **State Machine Integrity (`T4`, `T5`, `T11`):** Across arbitrary random sequences of `register_case`, `attest`, and `revoke_removed_auditor_vote`, `approve_count + reject_count + review_count` always equals the count of auditors with `decision != 0` for that case, and `status` strictly matches the deterministic specification (`Open / Approved / Rejected / Disputed`).
6. **Quorum Snapshot, Sybil Isolation, Tie-Safety & Non-Finalized Revocation (`T13`, enforced on-chain in `v1.1`):** Every case/batch snapshots `required_threshold` and `created_roster_nonce` at creation. Subsequent `set_threshold` calls cannot lower quorum for already-open cases; auditors added after `created_roster_nonce` revert with `"Auditor added after case/batch creation"`; ties (`approve_count >= required_threshold and reject_count >= required_threshold`) resolve symmetrically to `STATUS_DISPUTED`; and `revoke_removed_auditor_vote` cleans up a removed auditor's vote strictly on non-finalized cases/batches while reverting on finalized `Approved`/`Rejected` verdicts.
7. **ETH Safety & Minimal Attack Surface:** No `payable` endpoints or `__default__` payable fallback, no `raw_call`, no `selfdestruct`, bounded `String[128]` for `evidence_uri`.

---

## 5. Explicit Non-Goals & Residual Risks

To maintain academic honesty, X-SPIDE-G explicitly documents what the blockchain layer **does not** solve:

1. **Does not certify ML accuracy or ground truth:** A `2-of-3 Approved` on-chain status attests that two authorized reviewers agreed with the recorded ML risk assessment and its canonical evidence bundle—not that the target smart contract is mathematically proven to be a Ponzi scheme.
2. **Does not prevent $\ge k$ auditor collusion:** If $k$ or more of the $n$ auditors collude or lose their private keys simultaneously (e.g., 2 of 3), they can finalize an arbitrary `Approved` or `Rejected` status.
3. **Residual `owner` key risk for *future* cases if EOA is used in demo (`eoa_demo_limit`):** In `v1.1` (`T13`), on-chain threshold snapshotting, `roster_nonce` Sybil isolation, tie-safe `STATUS_DISPUTED`, and permissionless non-finalized vote revocation prevent even a compromised `owner` from altering quorum rules or injecting Sybil auditors into *already-open* or *finalized* cases. However, testnet deployments still use an EOA `owner` (`owner_type = "eoa_demo_limit"`), which retains authority to change rosters or thresholds for *future newly created* cases; production deployments must therefore migrate `owner` to a **Safe multisig + timelock**.
4. **Off-chain data availability dependence:** Ethereum does not store the full JSON evidence payload. D1/D2 store evidence commitments and emit `evidence_uri`; D3 stores root-keyed batch state and emits `batch_uri`. If IPFS/Git copies lose JSON, model artifacts or D3 leaf tuples/proofs, third parties can inspect on-chain history but cannot complete the corresponding content/membership checks. A computed CID does not confirm pinning or durable retrieval.
5. **Ethical & Mainnet Scope Boundary:** Testnet contracts (`Anvil`, `Sepolia`, `L2 testnet`) are used exclusively for evaluation; the group does not publish public Ponzi accusations for live mainnet contracts on Ethereum mainnet.
6. **RPC trust, availability and governance liveness:** RPC failure/censorship or misleading state/history responses affect verification. Cross-check independent endpoints or use a trusted node; receipt inclusion is not L1 economic finality. Snapshotting prevents threshold changes and newly enrolled voters on existing cases, but owner removal of existing auditors can still disrupt participation. Eligible active auditors may revise votes after quorum; “finalized” gas IDs do not imply a terminal-state lock.
7. **Bounded testing:** Historical 58/58 explicit assert guards (D1 20, D2 20, D3 18) cover the reported checks, not all execution paths or absolute system safety. See [coverage history](../reports/contract_coverage.md) and the [D1/D2/D3 comparison](../reports/final_report.md#registry-comparison-attested-unit-verification-and-measurement-scope) for measurement scope. D3 batch-accumulation and full-pipeline latency remain unmeasured.
