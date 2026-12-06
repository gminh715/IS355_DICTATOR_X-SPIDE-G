"""Pydantic v2 request and response schemas for the X-SPIDE-G Firewall ASGI API."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

NetworkName = Literal["anvil", "sepolia", "arbitrum-sepolia"]

_ADDRESS_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")
_BYTES32_RE = re.compile(r"^0x[0-9a-fA-F]{64}$")


def _clean_opt_str(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


class _BaseSchema(BaseModel):
    model_config = ConfigDict(extra="ignore")


class InterceptRequest(_BaseSchema):
    vault_id: str | None = None
    sample_id: str | None = None
    subject_address: str | None = None
    bytecode_hex: str | None = None
    rpc_url: str | None = None
    source_chain_id: int = Field(default=1, ge=1)
    deposit_eth: float = Field(default=1.0, gt=0.0)
    network: NetworkName = "anvil"
    network_rpc_url: str | None = None
    max_cfg_nodes: int = Field(default=120, ge=10, le=500)
    top_transition_edges: int = Field(default=35, ge=5, le=200)

    @field_validator("vault_id", "sample_id", "subject_address", "bytecode_hex", "rpc_url", "network_rpc_url")
    @classmethod
    def _strip_optional_strings(cls, v: str | None) -> str | None:
        return _clean_opt_str(v)

    @field_validator("subject_address")
    @classmethod
    def _validate_subject_address(cls, v: str | None) -> str | None:
        if v is not None and not _ADDRESS_RE.match(v):
            raise ValueError("subject_address must be a valid 0x-prefixed 40-hex EVM address")
        return v.lower() if v is not None else None

    @model_validator(mode="after")
    def _require_target(self) -> InterceptRequest:
        if not any((self.vault_id, self.sample_id, self.subject_address, self.bytecode_hex)):
            raise ValueError(
                "At least one of vault_id, sample_id, subject_address, or bytecode_hex must be provided."
            )
        return self


class PackageEvidenceRequest(_BaseSchema):
    vault_id: str | None = None
    sample_id: str | None = None
    subject_address: str | None = None
    bytecode_hex: str | None = None
    rpc_url: str | None = None
    source_chain_id: int = Field(default=1, ge=1)
    network: NetworkName = "anvil"
    network_rpc_url: str | None = None
    run_id: str | None = None
    created_at_utc: str | None = None
    persist: bool = True
    allow_overwrite: bool = False
    pin_remote: bool = False

    @field_validator(
        "vault_id",
        "sample_id",
        "subject_address",
        "bytecode_hex",
        "rpc_url",
        "network_rpc_url",
        "run_id",
        "created_at_utc",
    )
    @classmethod
    def _strip_optional_strings(cls, v: str | None) -> str | None:
        return _clean_opt_str(v)

    @field_validator("subject_address")
    @classmethod
    def _validate_subject_address(cls, v: str | None) -> str | None:
        if v is not None and not _ADDRESS_RE.match(v):
            raise ValueError("subject_address must be a valid 0x-prefixed 40-hex EVM address")
        return v.lower() if v is not None else None

    @field_validator("run_id")
    @classmethod
    def _validate_run_id(cls, v: str | None) -> str | None:
        if v is not None and not _BYTES32_RE.match(v):
            raise ValueError("run_id must be a 0x-prefixed 64-hex bytes32 value")
        return v.lower() if v is not None else None

    @model_validator(mode="after")
    def _require_target(self) -> PackageEvidenceRequest:
        if not any((self.vault_id, self.sample_id, self.subject_address, self.bytecode_hex)):
            raise ValueError(
                "At least one of vault_id, sample_id, subject_address, or bytecode_hex must be provided."
            )
        return self


class VerifyEvidenceRequest(_BaseSchema):
    evidence_json: str | dict[str, Any]
    case_id: str | None = None
    expected_evidence_hash: str | None = None
    network: NetworkName = "anvil"
    network_rpc_url: str | None = None
    check_onchain: bool = True

    @field_validator("case_id", "expected_evidence_hash", "network_rpc_url")
    @classmethod
    def _strip_optional_strings(cls, v: str | None) -> str | None:
        return _clean_opt_str(v)

    @field_validator("case_id", "expected_evidence_hash")
    @classmethod
    def _validate_bytes32_fields(cls, v: str | None) -> str | None:
        if v is not None and not _BYTES32_RE.match(v):
            raise ValueError("Expected 0x-prefixed 64-hex bytes32 string")
        return v.lower() if v is not None else None


class AnvilActRequest(_BaseSchema):
    action: Literal["register_case", "attest"]
    # Keep network as str so non-anvil calls reach the explicit HTTP 403 security guard.
    network: str = "anvil"
    rpc_url: str | None = None
    auditor: Literal["auditor_1", "auditor_2", "auditor_3"] = "auditor_1"
    case_id: str
    subject: str | None = None
    subject_chain_id: int = Field(default=1, ge=1)
    evidence_hash: str | None = None
    model_version_hash: str | None = None
    evidence_uri: str | None = None
    decision: int | None = None
    reason: str = ""

    @field_validator(
        "network",
        "rpc_url",
        "case_id",
        "subject",
        "evidence_hash",
        "model_version_hash",
        "evidence_uri",
    )
    @classmethod
    def _strip_strings(cls, v: str | None) -> str | None:
        return _clean_opt_str(v)

    @field_validator("case_id", "evidence_hash", "model_version_hash")
    @classmethod
    def _validate_bytes32(cls, v: str | None) -> str | None:
        if v is not None and not _BYTES32_RE.match(v):
            raise ValueError("Expected 0x-prefixed 64-hex bytes32 string")
        return v.lower() if v is not None else None

    @field_validator("subject")
    @classmethod
    def _validate_subject(cls, v: str | None) -> str | None:
        if v is not None and not _ADDRESS_RE.match(v):
            raise ValueError("subject must be a valid 0x-prefixed 40-hex EVM address")
        return v.lower() if v is not None else None

    @model_validator(mode="after")
    def _validate_action_fields(self) -> AnvilActRequest:
        if self.action == "register_case":
            missing = [
                name
                for name in ("subject", "evidence_hash", "model_version_hash", "evidence_uri")
                if getattr(self, name) is None
            ]
            if missing:
                raise ValueError(f"register_case requires fields: {', '.join(missing)}")
            if self.evidence_uri is not None and len(self.evidence_uri) > 128:
                raise ValueError("evidence_uri exceeds String[128] contract limit")
        elif self.action == "attest":
            if self.decision not in (1, 2, 3):
                raise ValueError("attest requires decision in {1 (Approve), 2 (Reject), 3 (NeedsReview)}")
        return self


class NetworkConfigInfo(_BaseSchema):
    network: str
    chain_id: int
    d1_address: str | None = None
    threshold: int | None = None
    auditor_count: int | None = None
    auditors: list[str] = Field(default_factory=list)
    block_number: int | None = None
    verified_explorer: bool = False
    explorer_tx_base_url: str | None = None


class StatusResponse(_BaseSchema):
    status: str = "ok"
    active_network: NetworkName
    expected_chain_id: int
    rpc_connected: bool
    rpc_error: str | None = None
    live_chain_id: int | None = None
    latest_block_number: int | None = None
    active_contract: dict[str, Any] = Field(default_factory=dict)
    anvil_auditors: list[dict[str, str]] = Field(default_factory=list)
    networks: dict[str, NetworkConfigInfo] = Field(default_factory=dict)
    model_info: dict[str, Any] = Field(default_factory=dict)
    d1_abi: list[dict[str, Any]] = Field(default_factory=list)


class VaultsResponse(_BaseSchema):
    network: NetworkName
    rpc_connected: bool
    rpc_error: str | None = None
    d1_address: str | None = None
    vaults: list[dict[str, Any]] = Field(default_factory=list)


class InterceptResponse(_BaseSchema):
    request_meta: dict[str, Any]
    vault: dict[str, Any] | None = None
    analysis: dict[str, Any]
    firewall: dict[str, Any]
    onchain: dict[str, Any]
    graphs: dict[str, Any]
    latency_ms: float


class PackageEvidenceResponse(_BaseSchema):
    case_id: str
    evidence_hash: str
    cid: str
    evidence_uri: str
    canonical_json: str
    evidence: dict[str, Any]
    storage_receipt: dict[str, Any] | None = None
    tx_params: dict[str, Any]


class VerifyEvidenceResponse(_BaseSchema):
    verified: bool
    tampered: bool
    offchain_verified: bool
    onchain_verified: bool | None = None
    onchain_checked: bool
    rpc_connected: bool
    rpc_error: str | None = None
    case_id: str | None = None
    recomputed_hash: str
    expected_hash: str | None = None
    onchain_case: dict[str, Any] | None = None
    diagnostics: dict[str, Any]
    summary_message: str


class CaseDetailResponse(_BaseSchema):
    network: NetworkName
    case_id: str
    rpc_connected: bool
    rpc_error: str | None = None
    onchain_case: dict[str, Any] | None = None
    history: dict[str, Any] | None = None
    canonical_json: str | None = None
    evidence: dict[str, Any] | None = None
    cid_index_entry: dict[str, Any] | None = None


class AnvilActResponse(_BaseSchema):
    ok: bool = True
    action: Literal["register_case", "attest"]
    network: Literal["anvil"] = "anvil"
    chain_id: int = 31337
    auditor: str
    auditor_address: str
    case_id: str
    tx: dict[str, Any]
    receipt: dict[str, Any]
    onchain_case: dict[str, Any]
    history: dict[str, Any]
