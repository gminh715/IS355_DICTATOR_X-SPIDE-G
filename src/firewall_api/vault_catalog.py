"""Curated DeFi Vault catalog mapping simulated DApp skins to real S_code contracts."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from src.data.bytecode import parse_hex_bytecode
from src.evidence.inference import DEFAULT_PARQUET_PATH, REPO_ROOT, load_s_code_catalog

DEFAULT_HOLDOUT_SPLIT_PATH = REPO_ROOT / "splits" / "S_code_group_near_seed42_fold0.json"


@dataclass(frozen=True)
class VaultEntry:
    """Simulated DeFi Yield Vault backed by a verified real S_code contract."""

    vault_id: str
    name: str
    protocol_tagline: str
    advertised_apy: str
    simulated_tvl_eth: float
    category: str
    is_simulated_dapp_skin: bool
    demo_seed_hint: str
    in_holdout_split: bool
    sample_id: str
    subject_address: str
    code_hash: str
    stripped_bytecode_hex: str
    ground_truth_label: int
    bytecode_len_bytes: int

    def to_public_dict(self, *, include_bytecode: bool = False) -> dict[str, Any]:
        """Return a JSON-serializable representation, optionally omitting raw bytecode."""
        payload: dict[str, Any] = {
            "vault_id": self.vault_id,
            "name": self.name,
            "protocol_tagline": self.protocol_tagline,
            "advertised_apy": self.advertised_apy,
            "simulated_tvl_eth": self.simulated_tvl_eth,
            "category": self.category,
            "is_simulated_dapp_skin": self.is_simulated_dapp_skin,
            "demo_seed_hint": self.demo_seed_hint,
            "in_holdout_split": self.in_holdout_split,
            "sample_id": self.sample_id,
            "subject_address": self.subject_address,
            "code_hash": self.code_hash,
            "ground_truth_label": self.ground_truth_label,
            "bytecode_len_bytes": self.bytecode_len_bytes,
        }
        if include_bytecode:
            payload["stripped_bytecode_hex"] = self.stripped_bytecode_hex
        return payload


CURATED_VAULT_BLUEPRINTS: tuple[dict[str, Any], ...] = (
    {
        "sample_id": "xspide_00439",
        "vault_id": "hyperyield-eth-multiplier",
        "name": "HyperYield ETH Multiplier Vault",
        "protocol_tagline": "Simulated DeFi DApp — Auto-compounding queue-based ETH payout pool",
        "advertised_apy": "380% APY",
        "simulated_tvl_eth": 1420.5,
        "category": "High-Yield Pool",
        "demo_seed_hint": "live_demo",
    },
    {
        "sample_id": "xspide_05760",
        "vault_id": "turbopayout-2x-doubler",
        "name": "TurboPayout 2x Doubler Pool",
        "protocol_tagline": "Simulated DeFi DApp — Instant deposit redistribution smart pool",
        "advertised_apy": "240% APY",
        "simulated_tvl_eth": 618.0,
        "category": "High-Yield Pool",
        "demo_seed_hint": "seed_approved",
    },
    {
        "sample_id": "xspide_07401",
        "vault_id": "phoenix-flash-farm",
        "name": "Phoenix Flash Yield Farm",
        "protocol_tagline": "Simulated DeFi DApp — Limited-epoch high-yield ETH staking farm",
        "advertised_apy": "420% APY",
        "simulated_tvl_eth": 390.2,
        "category": "Flash Farm",
        "demo_seed_hint": "seed_open",
    },
    {
        "sample_id": "xspide_07112",
        "vault_id": "apex-matrix-staking",
        "name": "Apex Matrix Staking Protocol",
        "protocol_tagline": "Simulated DeFi DApp — Multi-tier referral ETH staking vault",
        "advertised_apy": "195% APY",
        "simulated_tvl_eth": 905.0,
        "category": "Referral Staking",
        "demo_seed_hint": "none",
    },
    {
        "sample_id": "xspide_01430",
        "vault_id": "omega-experimental-vault",
        "name": "Omega Experimental Yield Vault",
        "protocol_tagline": "Simulated DeFi DApp — Unaudited experimental automated yield vault",
        "advertised_apy": "28.5% APY",
        "simulated_tvl_eth": 275.4,
        "category": "Experimental Strategy",
        "demo_seed_hint": "none",
    },
    {
        "sample_id": "xspide_03506",
        "vault_id": "coreeth-liquid-staking",
        "name": "CoreETH Liquid Staking Vault",
        "protocol_tagline": "Simulated DeFi DApp — Standard ETH staking & validator delegation",
        "advertised_apy": "4.2% APY",
        "simulated_tvl_eth": 18450.0,
        "category": "Liquid Staking",
        "demo_seed_hint": "none",
    },
    {
        "sample_id": "xspide_01156",
        "vault_id": "aegis-treasury-reserve",
        "name": "Aegis Treasury Reserve Vault",
        "protocol_tagline": "Simulated DeFi DApp — Conservative DAO treasury liquidity reserve",
        "advertised_apy": "3.8% APY",
        "simulated_tvl_eth": 9240.0,
        "category": "Treasury Vault",
        "demo_seed_hint": "none",
    },
    {
        "sample_id": "xspide_06696",
        "vault_id": "relayswap-eth-router",
        "name": "RelaySwap ETH Router Pool",
        "protocol_tagline": "Simulated DeFi DApp — Automated ETH liquidity routing & fee sharing",
        "advertised_apy": "5.1% APY",
        "simulated_tvl_eth": 6120.0,
        "category": "Liquidity Router",
        "demo_seed_hint": "none",
    },
)


def load_holdout_sample_ids(split_path: Path = DEFAULT_HOLDOUT_SPLIT_PATH) -> frozenset[str]:
    """Load test/holdout sample_id set from a split JSON file."""
    data = json.loads(split_path.read_text(encoding="utf-8"))
    return frozenset(str(sid).strip().lower() for sid in data["test_sample_ids"])


def build_vault_catalog(
    df_s_code: pd.DataFrame | None = None,
    *,
    parquet_path: Path = DEFAULT_PARQUET_PATH,
    split_path: Path = DEFAULT_HOLDOUT_SPLIT_PATH,
) -> list[VaultEntry]:
    """Hydrate curated DeFi Vault entries from real S_code contracts and holdout metadata."""
    df = df_s_code if df_s_code is not None else load_s_code_catalog(parquet_path)
    holdout_ids = load_holdout_sample_ids(split_path)

    sid_series = df["sample_id"].astype(str).str.strip().str.lower()
    catalog: list[VaultEntry] = []
    seen_vault_ids: set[str] = set()
    seen_sample_ids: set[str] = set()
    seen_addresses: set[str] = set()
    seen_code_hashes: set[str] = set()

    for bp in CURATED_VAULT_BLUEPRINTS:
        target_sid = str(bp["sample_id"]).strip().lower()
        matches = df[sid_series == target_sid]
        if matches.empty:
            raise KeyError(f"Curated sample_id not found in S_code catalog: {bp['sample_id']!r}")

        row = matches.iloc[0]
        sample_id = str(row["sample_id"]).strip()
        subject_address = str(row["address"]).strip().lower()
        code_hash = str(row["code_hash"]).strip().lower()
        stripped_hex = str(row["stripped_bytecode_hex"]).strip()
        raw_bytes = parse_hex_bytecode(stripped_hex)

        vault_id = str(bp["vault_id"]).strip()
        if vault_id in seen_vault_ids:
            raise ValueError(f"Duplicate vault_id in catalog: {vault_id!r}")
        if sample_id.lower() in seen_sample_ids:
            raise ValueError(f"Duplicate sample_id in catalog: {sample_id!r}")
        if subject_address in seen_addresses:
            raise ValueError(f"Duplicate subject_address in catalog: {subject_address!r}")
        if code_hash in seen_code_hashes:
            raise ValueError(f"Duplicate code_hash in catalog: {code_hash!r}")

        seen_vault_ids.add(vault_id)
        seen_sample_ids.add(sample_id.lower())
        seen_addresses.add(subject_address)
        seen_code_hashes.add(code_hash)

        catalog.append(
            VaultEntry(
                vault_id=vault_id,
                name=str(bp["name"]),
                protocol_tagline=str(bp["protocol_tagline"]),
                advertised_apy=str(bp["advertised_apy"]),
                simulated_tvl_eth=float(bp["simulated_tvl_eth"]),
                category=str(bp["category"]),
                is_simulated_dapp_skin=True,
                demo_seed_hint=str(bp["demo_seed_hint"]),
                in_holdout_split=(sample_id.lower() in holdout_ids),
                sample_id=sample_id,
                subject_address=subject_address,
                code_hash=code_hash,
                stripped_bytecode_hex=stripped_hex,
                ground_truth_label=int(row["label"]),
                bytecode_len_bytes=len(raw_bytes),
            )
        )

    return catalog


def get_vault_by_id(catalog: Sequence[VaultEntry], identifier: str) -> VaultEntry:
    """Look up a VaultEntry case-insensitively by vault_id, sample_id, or subject_address."""
    ident = identifier.strip().lower()
    if not ident:
        raise KeyError("Vault identifier cannot be empty")
    for entry in catalog:
        if ident in (
            entry.vault_id.lower(),
            entry.sample_id.lower(),
            entry.subject_address.lower(),
        ):
            return entry
    raise KeyError(f"Vault not found for identifier: {identifier!r}")
