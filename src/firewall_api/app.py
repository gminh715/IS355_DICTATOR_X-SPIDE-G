"""Starlette ASGI backend for the X-SPIDE-G DeFi Pre-Transaction Firewall."""

from __future__ import annotations

import json
import os
import secrets
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd
from eth_utils import keccak, to_checksum_address
from pydantic import ValidationError
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import FileResponse, JSONResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from src.evidence.canonical import (
    build_evidence_bundle,
    canonical_bytes,
    case_id_hex,
    evidence_hash_hex,
    normalize_address,
    normalize_bytes32_hex,
    normalize_utc_timestamp,
    validate_evidence_bundle,
    verify_evidence_payload,
)
from src.evidence.inference import (
    DEFAULT_PARQUET_PATH,
    REPO_ROOT,
    AnalysisResult,
    LoadedBaselineModel,
    analyze_custom_bytecode,
    analyze_dataset_sample,
    fetch_bytecode_from_rpc,
    load_baseline_model,
    load_s_code_catalog,
)
from src.evidence.storage import (
    EVIDENCE_DIR,
    compute_ipfs_cid_v1,
    load_cid_index,
    persist_evidence_bundle,
)
from src.firewall_api.graph_json import serialize_analysis_graphs
from src.firewall_api.schemas import (
    AnvilActRequest,
    AnvilActResponse,
    CaseDetailResponse,
    InterceptRequest,
    InterceptResponse,
    NetworkConfigInfo,
    NetworkName,
    PackageEvidenceRequest,
    PackageEvidenceResponse,
    StatusResponse,
    VaultsResponse,
    VerifyEvidenceRequest,
    VerifyEvidenceResponse,
)
from src.firewall_api.translator import evaluate_firewall_decision
from src.firewall_api.vault_catalog import VaultEntry, build_vault_catalog, get_vault_by_id

DEPLOYMENTS_PATH = REPO_ROOT / "deployments.json"
ARTIFACTS_DIR = REPO_ROOT / "contracts" / "artifacts"
DEFAULT_STATIC_DIST_DIR = REPO_ROOT / "web" / "dist"

NETWORK_CHAIN_IDS: dict[str, int] = {
    "anvil": 31337,
    "sepolia": 11155111,
    "arbitrum-sepolia": 421614,
}

EXPLORER_TX_URLS: dict[str, str] = {
    "sepolia": "https://sepolia.etherscan.io/tx/",
    "arbitrum-sepolia": "https://sepolia.arbiscan.io/tx/",
}

ALLOWED_CORS_ORIGINS: tuple[str, ...] = (
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "http://127.0.0.1:8000",
    "http://localhost:8000",
)

ANVIL_AUDITOR_PUBLIC_DIRECTORY: tuple[dict[str, str], ...] = (
    {
        "label": "auditor_1",
        "display_name": "Auditor #1",
        "address": "0x70997970C51812dc3A010C7d01b50e0d17dc79C8",
    },
    {
        "label": "auditor_2",
        "display_name": "Auditor #2",
        "address": "0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC",
    },
    {
        "label": "auditor_3",
        "display_name": "Auditor #3",
        "address": "0x90F79bf6EB2c4f870365E785982E1f101E93b906",
    },
)


def _import_chain_client() -> Any:
    from src.evidence import chain_client

    return chain_client


def _get_web3_class() -> Any:
    from web3 import Web3

    return Web3


def _load_d1_abi(artifacts_dir: Path = ARTIFACTS_DIR) -> list[dict[str, Any]]:
    path = artifacts_dir / "RiskAttestationRegistry.json"
    if not path.is_file():
        raise FileNotFoundError(f"Contract artifact not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))["abi"]


@dataclass
class FirewallAppState:
    """In-memory singleton resources loaded once at ASGI startup."""

    model: LoadedBaselineModel
    s_code_df: pd.DataFrame
    vault_catalog: list[VaultEntry]
    d1_abi: list[dict[str, Any]]
    deployments_path: Path
    evidence_dir: Path
    repo_root: Path
    rpc_url_overrides: dict[str, str] = field(default_factory=dict)
    analysis_cache: dict[str, AnalysisResult] = field(default_factory=dict)
    graph_cache: dict[tuple[str, int, int], dict[str, Any]] = field(default_factory=dict)


def _json_error(status_code: int, error: str, *, detail: Any = None) -> JSONResponse:
    payload: dict[str, Any] = {"error": error}
    if detail is not None:
        payload["detail"] = detail
    return JSONResponse(payload, status_code=status_code)


async def _parse_json_model(request: Request, model_cls: type[Any]) -> tuple[Any | None, JSONResponse | None]:
    try:
        raw = await request.json()
    except Exception as exc:
        return None, _json_error(400, "Invalid JSON request body", detail=str(exc))
    try:
        return model_cls.model_validate(raw), None
    except ValidationError as exc:
        return None, _json_error(422, "Validation failed", detail=json.loads(exc.json()))


def _resolve_network(raw: str | None) -> NetworkName:
    val = (raw or "anvil").strip().lower()
    if val not in ("anvil", "sepolia", "arbitrum-sepolia"):
        raise ValueError(f"Unsupported network: {raw!r}")
    return val  # type: ignore[return-value]


def _resolve_rpc_url(state: FirewallAppState, network: str, override: str | None = None) -> str:
    if override and override.strip():
        return override.strip()
    if network in state.rpc_url_overrides and state.rpc_url_overrides[network].strip():
        return state.rpc_url_overrides[network].strip()
    try:
        cc = _import_chain_client()
        return str(cc.get_network_rpc_url(network))
    except ImportError:
        if network == "anvil":
            return os.environ.get("ANVIL_RPC_URL", "http://127.0.0.1:8545").strip()
        raise


def _load_deployments_safe(deployments_path: Path) -> dict[str, Any]:
    try:
        if not deployments_path.is_file():
            return {"networks": {}}
        return json.loads(deployments_path.read_text(encoding="utf-8"))
    except Exception:
        return {"networks": {}}


def _d1_info_for_network(deployments: dict[str, Any], network: str) -> dict[str, Any]:
    return (
        deployments.get("networks", {})
        .get(network, {})
        .get("contracts", {})
        .get("D1", {})
    )


def _connect_registry_optional(
    state: FirewallAppState,
    network: NetworkName,
    rpc_url_override: str | None = None,
) -> tuple[Any | None, Any | None, dict[str, Any], bool, str | None]:
    deployments = _load_deployments_safe(state.deployments_path)
    d1_info = _d1_info_for_network(deployments, network)
    try:
        cc = _import_chain_client()
        rpc_url = _resolve_rpc_url(state, network, rpc_url_override)
        w3 = cc.connect_web3(network, rpc_url=rpc_url)
        contract, bound_info = cc.get_registry_contract(
            w3,
            network,
            variant="D1",
            deployments_path=state.deployments_path,
        )
        return w3, contract, bound_info or d1_info, True, None
    except Exception as exc:
        return None, None, d1_info, False, str(exc)


def _from_block_for_network(network: str, d1_info: dict[str, Any]) -> int:
    if network == "anvil":
        return 0
    return max(0, int(d1_info.get("block_number", 0) or 0))


def _scan_subject_cases(
    w3: Any,
    contract: Any,
    network: str,
    d1_info: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    """Index active D1 cases by lowercased subject address, prioritizing Approved cases."""
    cc = _import_chain_client()
    from_block = _from_block_for_network(network, d1_info)
    registered = cc.list_registered_cases(w3, contract, from_block=from_block)
    by_subject: dict[str, dict[str, Any]] = {}

    for item in registered:
        subj = str(item["subject"]).lower()
        cid = str(item["case_id"])
        try:
            case_data = cc.read_case(contract, cid)
        except Exception:
            continue
        if not case_data.get("exists"):
            continue
        case_data["evidence_uri"] = item.get("evidence_uri")
        case_data["registered_block_number"] = item.get("block_number")
        case_data["registered_tx_hash"] = item.get("tx_hash")

        prev = by_subject.get(subj)
        if prev is None:
            by_subject[subj] = case_data
        elif prev.get("status_label") != "Approved" and case_data.get("status_label") == "Approved":
            # Never let a newer Open/Rejected case mask an Approved quorum verdict.
            by_subject[subj] = case_data

    return by_subject


def _vault_badge_status(onchain_case: dict[str, Any] | None) -> str:
    if not onchain_case or not onchain_case.get("exists", True):
        return "Unverified"
    label = onchain_case.get("status_label")
    if label == "Approved":
        return "Flagged by Quorum"
    if label == "Open":
        return "Under Review"
    if label == "Disputed":
        return "Disputed"
    if label == "Rejected":
        return "Rejected"
    return "Unverified"


def _resolve_vault_match(state: FirewallAppState, identifier: str | None) -> VaultEntry | None:
    if not identifier:
        return None
    try:
        return get_vault_by_id(state.vault_catalog, identifier)
    except KeyError:
        return None


def _analyze_s_code_cached(state: FirewallAppState, identifier: str) -> tuple[AnalysisResult, bool]:
    key = identifier.strip().lower()
    if key in state.analysis_cache:
        return state.analysis_cache[key], True

    result = analyze_dataset_sample(state.s_code_df, state.model, identifier)
    state.analysis_cache[result.sample_id.lower()] = result
    state.analysis_cache[result.subject_address.lower()] = result
    state.analysis_cache[key] = result
    return result, False


def _resolve_and_analyze(
    state: FirewallAppState,
    *,
    vault_id: str | None = None,
    sample_id: str | None = None,
    subject_address: str | None = None,
    bytecode_hex: str | None = None,
    rpc_url: str | None = None,
    source_chain_id: int = 1,
) -> tuple[AnalysisResult, VaultEntry | None, str | None, bool]:
    """Resolve contract target and return (AnalysisResult, VaultEntry|None, cache_key|None, cache_hit)."""
    if vault_id:
        vault = get_vault_by_id(state.vault_catalog, vault_id)
        analysis, cache_hit = _analyze_s_code_cached(state, vault.sample_id)
        return analysis, vault, analysis.sample_id.lower(), cache_hit

    if sample_id:
        vault = _resolve_vault_match(state, sample_id)
        analysis, cache_hit = _analyze_s_code_cached(state, sample_id)
        return analysis, vault, analysis.sample_id.lower(), cache_hit

    if bytecode_hex:
        addr = subject_address or "0x000000000000000000000000000000000000dead"
        analysis = analyze_custom_bytecode(
            addr,
            bytecode_hex,
            state.model,
            source_chain_id=source_chain_id,
        )
        return analysis, None, None, False

    if subject_address:
        vault = _resolve_vault_match(state, subject_address)
        if rpc_url:
            fetched_hex = fetch_bytecode_from_rpc(subject_address, rpc_url)
            analysis = analyze_custom_bytecode(
                subject_address,
                fetched_hex,
                state.model,
                source_chain_id=source_chain_id,
            )
            return analysis, vault, None, False

        try:
            analysis, cache_hit = _analyze_s_code_cached(state, subject_address)
            return analysis, vault, analysis.sample_id.lower(), cache_hit
        except KeyError as exc:
            raise ValueError(
                f"Address {subject_address} is not in S_code; provide bytecode_hex or rpc_url to inspect it."
            ) from exc

    raise ValueError("No contract identifier or bytecode provided.")


def _serialize_analysis_summary(analysis: AnalysisResult) -> dict[str, Any]:
    return {
        "sample_id": analysis.sample_id,
        "dataset_id": analysis.dataset_id,
        "source_chain_id": analysis.source_chain_id,
        "subject_address": analysis.subject_address,
        "code_hash": analysis.code_hash,
        "bytecode_len_bytes": max(0, (len(analysis.stripped_bytecode_hex) - 2) // 2),
        "score": round(float(analysis.score), 6),
        "threshold": round(float(analysis.threshold), 6),
        "predicted_label": int(analysis.predicted_label),
        "ground_truth_label": analysis.ground_truth_label,
        "model_version_hash": analysis.model_version_hash,
        "feature_schema_hash": analysis.feature_schema_hash,
        "shap_base_value": round(float(analysis.shap_base_value), 6),
        "shap_top_k": list(analysis.shap_top_k),
        "gsem_features": {
            k: round(float(v), 6) for k, v in analysis.gsem_features.items()
        },
        "account_features_imputed": bool(analysis.account_features_imputed),
        "notes": analysis.notes,
        "created_at_utc": analysis.created_at_utc,
    }


def _get_graphs_cached(
    state: FirewallAppState,
    analysis: AnalysisResult,
    cache_key: str | None,
    *,
    max_cfg_nodes: int,
    top_transition_edges: int,
) -> dict[str, Any]:
    if cache_key is not None:
        gkey = (cache_key, int(max_cfg_nodes), int(top_transition_edges))
        cached = state.graph_cache.get(gkey)
        if cached is not None:
            return cached
        graphs = serialize_analysis_graphs(
            analysis,
            max_cfg_nodes=max_cfg_nodes,
            top_transition_edges=top_transition_edges,
        )
        state.graph_cache[gkey] = graphs
        return graphs

    return serialize_analysis_graphs(
        analysis,
        max_cfg_nodes=max_cfg_nodes,
        top_transition_edges=top_transition_edges,
    )


def _lookup_local_evidence(
    state: FirewallAppState, case_id_norm: str
) -> tuple[str | None, dict[str, Any] | None, dict[str, Any] | None]:
    cid_index = load_cid_index(state.evidence_dir / "cid_index.json")
    entry = cid_index.get("entries", {}).get(case_id_norm)

    candidate_paths: list[Path] = []
    if entry and entry.get("git_rel_path"):
        rel = Path(str(entry["git_rel_path"]))
        candidate_paths.append(rel if rel.is_absolute() else (state.repo_root / rel))
    candidate_paths.append(state.evidence_dir / f"{case_id_norm}.json")

    for path in candidate_paths:
        if path.is_file():
            try:
                raw_text = path.read_text(encoding="utf-8")
                return raw_text, json.loads(raw_text), entry
            except Exception:
                return None, None, entry
    return None, None, entry


def _build_state(
    *,
    deployments_path: Path,
    evidence_dir: Path,
    repo_root: Path,
    rpc_url_overrides: dict[str, str] | None,
    prewarm_curated: bool,
    model: LoadedBaselineModel | None,
    s_code_df: pd.DataFrame | None,
) -> FirewallAppState:
    loaded_model = model or load_baseline_model()
    loaded_df = s_code_df if s_code_df is not None else load_s_code_catalog(DEFAULT_PARQUET_PATH)
    catalog = build_vault_catalog(loaded_df)
    d1_abi = _load_d1_abi()
    state = FirewallAppState(
        model=loaded_model,
        s_code_df=loaded_df,
        vault_catalog=catalog,
        d1_abi=d1_abi,
        deployments_path=deployments_path,
        evidence_dir=evidence_dir,
        repo_root=repo_root,
        rpc_url_overrides=dict(rpc_url_overrides or {}),
    )
    if prewarm_curated:
        for vault in catalog:
            analysis, _ = _analyze_s_code_cached(state, vault.sample_id)
            _get_graphs_cached(
                state,
                analysis,
                vault.sample_id.lower(),
                max_cfg_nodes=120,
                top_transition_edges=35,
            )
    return state


def _get_state(request: Request) -> FirewallAppState:
    return request.app.state.firewall


async def api_status(request: Request) -> JSONResponse:
    state = _get_state(request)
    try:
        network = _resolve_network(request.query_params.get("network"))
    except ValueError as exc:
        return _json_error(400, str(exc))
    rpc_override = request.query_params.get("rpc_url")

    deployments = _load_deployments_safe(state.deployments_path)
    networks_out: dict[str, NetworkConfigInfo] = {}
    for net_name, chain_id in NETWORK_CHAIN_IDS.items():
        d1 = _d1_info_for_network(deployments, net_name)
        networks_out[net_name] = NetworkConfigInfo(
            network=net_name,
            chain_id=chain_id,
            d1_address=d1.get("address"),
            threshold=d1.get("threshold"),
            auditor_count=d1.get("auditor_count"),
            auditors=list(d1.get("auditors", [])),
            block_number=d1.get("block_number"),
            verified_explorer=bool(d1.get("verified_explorer", False)),
            explorer_tx_base_url=EXPLORER_TX_URLS.get(net_name),
        )

    w3, contract, d1_info, rpc_connected, rpc_error = _connect_registry_optional(
        state, network, rpc_override
    )
    live_chain_id: int | None = None
    latest_block: int | None = None
    active_contract: dict[str, Any] = {
        "address": d1_info.get("address"),
        "owner": d1_info.get("owner"),
        "threshold": d1_info.get("threshold"),
        "auditor_count": d1_info.get("auditor_count"),
        "auditors": list(d1_info.get("auditors", [])),
        "auditor_status": {},
    }

    if rpc_connected and w3 is not None and contract is not None:
        try:
            cc = _import_chain_client()
            live_chain_id = int(w3.eth.chain_id)
            latest_block = int(w3.eth.block_number)
            known_auditors = list(d1_info.get("auditors", []))
            if network == "anvil":
                for item in ANVIL_AUDITOR_PUBLIC_DIRECTORY:
                    if item["address"] not in known_auditors:
                        known_auditors.append(item["address"])
            meta = cc.read_registry_meta(contract, known_auditors=known_auditors)
            active_contract = {
                "address": meta["address"],
                "owner": meta["owner"],
                "threshold": meta["threshold"],
                "auditor_count": meta["auditor_count"],
                "auditors": [addr for addr, active in meta["auditor_status"].items() if active],
                "auditor_status": meta["auditor_status"],
            }
        except Exception as exc:
            rpc_connected = False
            rpc_error = str(exc)

    resp = StatusResponse(
        active_network=network,
        expected_chain_id=NETWORK_CHAIN_IDS[network],
        rpc_connected=rpc_connected,
        rpc_error=rpc_error,
        live_chain_id=live_chain_id,
        latest_block_number=latest_block,
        active_contract=active_contract,
        anvil_auditors=[dict(item) for item in ANVIL_AUDITOR_PUBLIC_DIRECTORY],
        networks=networks_out,
        model_info={
            "name": "LightGBM E1 Baseline",
            "threshold": round(float(state.model.threshold), 6),
            "model_version_hash": state.model.model_version_hash,
            "feature_schema_hash": state.model.feature_schema_hash,
            "n_features": len(state.model.feature_order),
            "n_account_features": len(state.model.account_features),
            "n_opcode_features": len(state.model.opcode_features),
        },
        d1_abi=state.d1_abi,
    )
    return JSONResponse(resp.model_dump())


async def api_vaults(request: Request) -> JSONResponse:
    state = _get_state(request)
    try:
        network = _resolve_network(request.query_params.get("network"))
    except ValueError as exc:
        return _json_error(400, str(exc))
    rpc_override = request.query_params.get("rpc_url")

    w3, contract, d1_info, rpc_connected, rpc_error = _connect_registry_optional(
        state, network, rpc_override
    )
    subject_cases: dict[str, dict[str, Any]] = {}
    if rpc_connected and w3 is not None and contract is not None:
        try:
            subject_cases = _scan_subject_cases(w3, contract, network, d1_info)
        except Exception as exc:
            rpc_error = f"Case scan failed: {exc}"

    vaults_out: list[dict[str, Any]] = []
    for vault in state.vault_catalog:
        item = vault.to_public_dict(include_bytecode=False)
        case_data = subject_cases.get(vault.subject_address.lower())
        item["onchain_case"] = case_data
        item["onchain_status"] = case_data.get("status_label") if case_data else None
        item["badge_status"] = _vault_badge_status(case_data)
        vaults_out.append(item)

    resp = VaultsResponse(
        network=network,
        rpc_connected=rpc_connected,
        rpc_error=rpc_error,
        d1_address=d1_info.get("address"),
        vaults=vaults_out,
    )
    return JSONResponse(resp.model_dump())


async def api_firewall_intercept(request: Request) -> JSONResponse:
    state = _get_state(request)
    req, err = await _parse_json_model(request, InterceptRequest)
    if err is not None:
        return err

    t0 = time.perf_counter()
    try:
        analysis, vault, cache_key, cache_hit = _resolve_and_analyze(
            state,
            vault_id=req.vault_id,
            sample_id=req.sample_id,
            subject_address=req.subject_address,
            bytecode_hex=req.bytecode_hex,
            rpc_url=req.rpc_url,
            source_chain_id=req.source_chain_id,
        )
    except KeyError as exc:
        return _json_error(404, str(exc))
    except (ConnectionError, ImportError) as exc:
        return _json_error(502, str(exc))
    except ValueError as exc:
        return _json_error(400, str(exc))

    w3, contract, d1_info, rpc_connected, rpc_error = _connect_registry_optional(
        state, req.network, req.network_rpc_url
    )
    onchain_case: dict[str, Any] | None = None
    history: dict[str, Any] | None = None
    if rpc_connected and w3 is not None and contract is not None:
        try:
            cc = _import_chain_client()
            subject_cases = _scan_subject_cases(w3, contract, req.network, d1_info)
            onchain_case = subject_cases.get(analysis.subject_address.lower())
            if onchain_case and onchain_case.get("case_id"):
                history = cc.fetch_case_history(
                    w3,
                    contract,
                    onchain_case["case_id"],
                    from_block=_from_block_for_network(req.network, d1_info),
                )
        except Exception as exc:
            rpc_error = f"On-chain lookup failed: {exc}"

    evaluation = evaluate_firewall_decision(analysis, onchain_case=onchain_case)
    graphs = _get_graphs_cached(
        state,
        analysis,
        cache_key,
        max_cfg_nodes=req.max_cfg_nodes,
        top_transition_edges=req.top_transition_edges,
    )
    latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    resp = InterceptResponse(
        request_meta={
            "deposit_eth": req.deposit_eth,
            "network": req.network,
            "source_chain_id": req.source_chain_id,
            "cache_hit": cache_hit,
        },
        vault=vault.to_public_dict(include_bytecode=False) if vault else None,
        analysis=_serialize_analysis_summary(analysis),
        firewall=evaluation.to_dict(),
        onchain={
            "network": req.network,
            "rpc_connected": rpc_connected,
            "rpc_error": rpc_error,
            "d1_address": d1_info.get("address"),
            "badge_status": _vault_badge_status(onchain_case),
            "case": onchain_case,
            "history": history,
        },
        graphs=graphs,
        latency_ms=latency_ms,
    )
    return JSONResponse(resp.model_dump())


async def api_evidence_package(request: Request) -> JSONResponse:
    state = _get_state(request)
    req, err = await _parse_json_model(request, PackageEvidenceRequest)
    if err is not None:
        return err

    try:
        analysis, _, _, _ = _resolve_and_analyze(
            state,
            vault_id=req.vault_id,
            sample_id=req.sample_id,
            subject_address=req.subject_address,
            bytecode_hex=req.bytecode_hex,
            rpc_url=req.rpc_url,
            source_chain_id=req.source_chain_id,
        )
    except KeyError as exc:
        return _json_error(404, str(exc))
    except (ConnectionError, ImportError) as exc:
        return _json_error(502, str(exc))
    except ValueError as exc:
        return _json_error(400, str(exc))

    run_id = req.run_id or ("0x" + secrets.token_hex(32))
    created_at = req.created_at_utc or analysis.created_at_utc or normalize_utc_timestamp()
    try:
        evidence = build_evidence_bundle(
            source_chain_id=analysis.source_chain_id,
            subject_address=analysis.subject_address,
            code_hash=analysis.code_hash,
            dataset_id=analysis.dataset_id,
            sample_id=analysis.sample_id,
            feature_schema_hash=analysis.feature_schema_hash,
            model_version_hash=analysis.model_version_hash,
            score=analysis.score,
            threshold=analysis.threshold,
            predicted_label=analysis.predicted_label,
            shap_top_k=analysis.shap_top_k,
            run_id=run_id,
            created_at_utc=created_at,
        )
    except ValueError as exc:
        return _json_error(400, str(exc))

    cid_case = case_id_hex(
        int(evidence["source_chain_id"]),
        str(evidence["subject_address"]),
        str(evidence["model_version_hash"]),
        str(evidence["run_id"]),
    )
    ev_hash = evidence_hash_hex(evidence)
    raw_bytes = canonical_bytes(evidence)
    canonical_json = raw_bytes.decode("utf-8")

    receipt_dict: dict[str, Any] | None = None
    if req.persist:
        try:
            receipt = persist_evidence_bundle(
                evidence,
                cid_case,
                evidence_dir=state.evidence_dir,
                repo_root=state.repo_root,
                ipfs_api_url=None if req.pin_remote else "",
                pinata_jwt=None if req.pin_remote else "",
                allow_overwrite=req.allow_overwrite,
            )
        except FileExistsError as exc:
            return _json_error(409, str(exc))
        cid = receipt.cid
        evidence_uri = receipt.evidence_uri
        receipt_dict = {
            "case_id": receipt.case_id,
            "evidence_hash": receipt.evidence_hash,
            "cid": receipt.cid,
            "evidence_uri": receipt.evidence_uri,
            "git_rel_path": receipt.git_rel_path,
            "git_commit": receipt.git_commit,
            "backup_uri": receipt.backup_uri,
            "pin_status": receipt.pin_status,
            "pin_detail": receipt.pin_detail,
            "byte_length": receipt.byte_length,
        }
    else:
        cid = compute_ipfs_cid_v1(raw_bytes)
        evidence_uri = f"ipfs://{cid}"

    deployments = _load_deployments_safe(state.deployments_path)
    d1_info = _d1_info_for_network(deployments, req.network)
    tx_params = {
        "network": req.network,
        "chain_id": NETWORK_CHAIN_IDS[req.network],
        "contract_address": d1_info.get("address"),
        "function_name": "register_case",
        "case_id": cid_case,
        "subject": to_checksum_address(normalize_address(evidence["subject_address"])),
        "subject_chain_id": int(evidence["source_chain_id"]),
        "evidence_hash": ev_hash,
        "model_version_hash": evidence["model_version_hash"],
        "evidence_uri": evidence_uri,
    }

    resp = PackageEvidenceResponse(
        case_id=cid_case,
        evidence_hash=ev_hash,
        cid=cid,
        evidence_uri=evidence_uri,
        canonical_json=canonical_json,
        evidence=evidence,
        storage_receipt=receipt_dict,
        tx_params=tx_params,
    )
    return JSONResponse(resp.model_dump())


def _extract_raw_evidence_bytes(evidence_json: str | dict[str, Any]) -> tuple[bytes, dict[str, Any] | None]:
    if isinstance(evidence_json, str):
        raw_bytes = evidence_json.encode("utf-8")
        try:
            parsed = json.loads(evidence_json)
            return raw_bytes, parsed if isinstance(parsed, dict) else None
        except Exception:
            return raw_bytes, None
    raw_bytes = json.dumps(
        evidence_json,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")
    return raw_bytes, evidence_json


def _derive_case_id_best_effort(parsed: dict[str, Any] | None) -> str | None:
    if not parsed:
        return None
    try:
        return case_id_hex(
            int(parsed["source_chain_id"]),
            str(parsed["subject_address"]),
            str(parsed["model_version_hash"]),
            str(parsed["run_id"]),
        )
    except Exception:
        return None


async def api_evidence_verify(request: Request) -> JSONResponse:
    state = _get_state(request)
    req, err = await _parse_json_model(request, VerifyEvidenceRequest)
    if err is not None:
        return err

    raw_bytes, parsed_preview = _extract_raw_evidence_bytes(req.evidence_json)
    derived_case_id = _derive_case_id_best_effort(parsed_preview)
    target_case_id = req.case_id or derived_case_id
    recomputed_hash = "0x" + keccak(raw_bytes).hex()

    rpc_connected = False
    rpc_error: str | None = None
    onchain_case: dict[str, Any] | None = None
    onchain_verified: bool | None = None
    contract: Any | None = None

    if req.check_onchain:
        _, contract, _, rpc_connected, rpc_error = _connect_registry_optional(
            state, req.network, req.network_rpc_url
        )
        if rpc_connected and contract is not None and target_case_id:
            try:
                cc = _import_chain_client()
                onchain_case = cc.read_case(contract, target_case_id)
            except Exception as exc:
                rpc_error = f"read_case failed: {exc}"

    if onchain_case and onchain_case.get("exists"):
        expected_hash = req.expected_evidence_hash or str(onchain_case["evidence_hash"])
        offchain_verified, diag = verify_evidence_payload(
            raw_bytes,
            expected_hash,
            expected_case_id_hex=target_case_id,
            expected_subject=onchain_case.get("subject"),
            expected_subject_chain_id=onchain_case.get("subject_chain_id"),
            expected_model_version_hash_hex=onchain_case.get("model_version_hash"),
        )
        if req.check_onchain and rpc_connected and contract is not None and target_case_id:
            try:
                cc = _import_chain_client()
                onchain_verified = cc.verify_evidence_onchain(contract, target_case_id, recomputed_hash)
            except Exception as exc:
                onchain_verified = False
                rpc_error = f"verify_evidence failed: {exc}"
        verified = bool(offchain_verified and (onchain_verified is not False))
    elif req.expected_evidence_hash:
        expected_hash = req.expected_evidence_hash
        offchain_verified, diag = verify_evidence_payload(
            raw_bytes,
            expected_hash,
            expected_case_id_hex=target_case_id,
        )
        if req.check_onchain and onchain_case is not None and not onchain_case.get("exists"):
            onchain_verified = False
        verified = bool(offchain_verified and (not req.check_onchain or onchain_verified is True))
    else:
        schema_errors = (
            validate_evidence_bundle(parsed_preview)
            if parsed_preview is not None
            else ["Invalid JSON payload"]
        )
        expected_hash = None
        offchain_verified = False
        if req.check_onchain and onchain_case is not None and not onchain_case.get("exists"):
            onchain_verified = False
        diag = {
            "expected_hash": None,
            "recomputed_hash": recomputed_hash,
            "raw_hash_matches": False,
            "canonical_match": False,
            "identity_match": False,
            "derived_case_id": derived_case_id,
            "schema_errors": schema_errors,
            "identity_errors": (
                ["Case is not registered on-chain and expected_evidence_hash was not provided."]
            ),
        }
        verified = False

    tampered = not verified
    if verified:
        summary_message = "VERIFIED — Canonical JSON & keccak256 match on-chain RiskAttestationRegistry record."
    elif onchain_case and not onchain_case.get("exists") and not req.expected_evidence_hash:
        summary_message = "NOT REGISTERED — Case was not found on-chain for verification."
    else:
        summary_message = "TAMPERED / REJECTED — Evidence bytes do not match anchored keccak256 hash or schema."

    resp = VerifyEvidenceResponse(
        verified=verified,
        tampered=tampered,
        offchain_verified=offchain_verified,
        onchain_verified=onchain_verified,
        onchain_checked=req.check_onchain,
        rpc_connected=rpc_connected,
        rpc_error=rpc_error,
        case_id=target_case_id,
        recomputed_hash=recomputed_hash,
        expected_hash=expected_hash,
        onchain_case=onchain_case,
        diagnostics=diag,
        summary_message=summary_message,
    )
    return JSONResponse(resp.model_dump())


async def api_case_detail(request: Request) -> JSONResponse:
    state = _get_state(request)
    try:
        network = _resolve_network(request.query_params.get("network"))
        case_id_norm = normalize_bytes32_hex(request.path_params["case_id"])
    except ValueError as exc:
        return _json_error(400, str(exc))
    rpc_override = request.query_params.get("rpc_url")

    w3, contract, d1_info, rpc_connected, rpc_error = _connect_registry_optional(
        state, network, rpc_override
    )
    onchain_case: dict[str, Any] | None = None
    history: dict[str, Any] | None = None
    if rpc_connected and w3 is not None and contract is not None:
        try:
            cc = _import_chain_client()
            onchain_case = cc.read_case(contract, case_id_norm)
            if onchain_case.get("exists"):
                history = cc.fetch_case_history(
                    w3,
                    contract,
                    case_id_norm,
                    from_block=_from_block_for_network(network, d1_info),
                )
        except Exception as exc:
            rpc_error = f"Case lookup failed: {exc}"

    canonical_json, evidence_obj, cid_entry = _lookup_local_evidence(state, case_id_norm)
    resp = CaseDetailResponse(
        network=network,
        case_id=case_id_norm,
        rpc_connected=rpc_connected,
        rpc_error=rpc_error,
        onchain_case=onchain_case,
        history=history,
        canonical_json=canonical_json,
        evidence=evidence_obj,
        cid_index_entry=cid_entry,
    )
    return JSONResponse(resp.model_dump())


async def api_anvil_act(request: Request) -> JSONResponse:
    state = _get_state(request)
    req, err = await _parse_json_model(request, AnvilActRequest)
    if err is not None:
        return err

    # Guard 1: strictly reject any non-Anvil network selector before importing Web3.
    if req.network.strip().lower() != "anvil":
        return _json_error(
            403,
            f"SECURITY GUARD: /api/anvil/act is restricted to 'anvil' (chain_id=31337), got {req.network!r}.",
        )

    target_rpc = _resolve_rpc_url(state, "anvil", req.rpc_url)
    try:
        web3_cls = _get_web3_class()
    except ImportError as exc:
        return _json_error(503, f"Web3 provider unavailable: {exc}")

    w3 = web3_cls(web3_cls.HTTPProvider(target_rpc, request_kwargs={"timeout": 8}))
    if not w3.is_connected():
        return _json_error(503, f"Unable to connect to Anvil RPC at {target_rpc}")

    # Guard 2: verify live RPC chain_id == 31337 before touching any test private key.
    live_chain_id = int(w3.eth.chain_id)
    if live_chain_id != 31337:
        return _json_error(
            403,
            f"SECURITY GUARD: /api/anvil/act requires chain_id == 31337, got {live_chain_id}.",
        )

    try:
        cc = _import_chain_client()
    except ImportError as exc:
        return _json_error(503, f"Chain client unavailable: {exc}")

    accounts = cc.get_anvil_test_accounts(w3)
    auditor_info = accounts[req.auditor]
    private_key = auditor_info["private_key"]

    try:
        contract, d1_info = cc.get_registry_contract(
            w3,
            "anvil",
            variant="D1",
            deployments_path=state.deployments_path,
        )
    except Exception as exc:
        return _json_error(500, f"Failed to load D1 contract for Anvil: {exc}")

    try:
        if req.action == "register_case":
            tx_info = cc.send_anvil_register_case(
                w3,
                contract,
                private_key,
                case_id_hex=req.case_id,
                subject=str(req.subject),
                subject_chain_id=req.subject_chain_id,
                evidence_hash_hex=str(req.evidence_hash),
                model_version_hash_hex=str(req.model_version_hash),
                evidence_uri=str(req.evidence_uri),
            )
        else:
            reason_hash = cc.compute_reason_hash(req.reason)
            tx_info = cc.send_anvil_attest(
                w3,
                contract,
                private_key,
                case_id_hex=req.case_id,
                decision=int(req.decision),  # type: ignore[arg-type]
                reason_text_or_hash=reason_hash,
            )
    except Exception as exc:
        return _json_error(400, f"Anvil transaction failed: {exc}")

    receipt = cc.inspect_tx_receipt(w3, contract, tx_info["tx_hash"])
    onchain_case = cc.read_case(contract, req.case_id)
    history = cc.fetch_case_history(
        w3,
        contract,
        req.case_id,
        from_block=_from_block_for_network("anvil", d1_info),
    )

    resp = AnvilActResponse(
        action=req.action,
        auditor=req.auditor,
        auditor_address=auditor_info["address"],
        case_id=req.case_id,
        tx=tx_info,
        receipt=receipt,
        onchain_case=onchain_case,
        history=history,
    )
    return JSONResponse(resp.model_dump())


def create_app(
    *,
    deployments_path: Path = DEPLOYMENTS_PATH,
    evidence_dir: Path = EVIDENCE_DIR,
    repo_root: Path = REPO_ROOT,
    static_dist_dir: Path = DEFAULT_STATIC_DIST_DIR,
    rpc_url_overrides: dict[str, str] | None = None,
    prewarm_curated: bool = False,
    model: LoadedBaselineModel | None = None,
    s_code_df: pd.DataFrame | None = None,
) -> Starlette:
    """Create the X-SPIDE-G Pre-Transaction Firewall Starlette ASGI application."""

    @asynccontextmanager
    async def lifespan(starlette_app: Starlette):
        starlette_app.state.firewall = _build_state(
            deployments_path=deployments_path,
            evidence_dir=evidence_dir,
            repo_root=repo_root,
            rpc_url_overrides=rpc_url_overrides,
            prewarm_curated=prewarm_curated,
            model=model,
            s_code_df=s_code_df,
        )
        yield

    routes: list[Route | Mount] = [
        Route("/api/status", api_status, methods=["GET"]),
        Route("/api/vaults", api_vaults, methods=["GET"]),
        Route("/api/firewall/intercept", api_firewall_intercept, methods=["POST"]),
        Route("/api/evidence/package", api_evidence_package, methods=["POST"]),
        Route("/api/evidence/verify", api_evidence_verify, methods=["POST"]),
        Route("/api/cases/{case_id}", api_case_detail, methods=["GET"]),
        Route("/api/anvil/act", api_anvil_act, methods=["POST"]),
    ]

    index_html = static_dist_dir / "index.html"
    if index_html.is_file():
        assets_dir = static_dist_dir / "assets"
        if assets_dir.is_dir():
            routes.append(Mount("/assets", app=StaticFiles(directory=assets_dir), name="assets"))

        async def spa_fallback(request: Request) -> Response:
            rel_path = request.path_params.get("full_path", "").lstrip("/")
            if rel_path.startswith("api/") or rel_path == "api":
                return _json_error(404, f"Unknown API route: /{rel_path}")
            if rel_path:
                candidate = (static_dist_dir / rel_path).resolve()
                dist_root = static_dist_dir.resolve()
                if dist_root in candidate.parents and candidate.is_file():
                    return FileResponse(candidate)
            return FileResponse(index_html)

        routes.append(Route("/", spa_fallback, methods=["GET"]))
        routes.append(Route("/{full_path:path}", spa_fallback, methods=["GET"]))
    else:

        async def api_root(_: Request) -> JSONResponse:
            return JSONResponse(
                {
                    "service": "xspide-g-defi-firewall",
                    "status": "ok",
                    "spa_built": False,
                    "endpoints": [
                        "/api/status",
                        "/api/vaults",
                        "/api/firewall/intercept",
                        "/api/evidence/package",
                        "/api/evidence/verify",
                        "/api/cases/{case_id}",
                        "/api/anvil/act",
                    ],
                }
            )

        routes.append(Route("/", api_root, methods=["GET"]))

    middleware = [
        Middleware(
            CORSMiddleware,
            allow_origins=list(ALLOWED_CORS_ORIGINS),
            allow_methods=["GET", "POST", "OPTIONS"],
            allow_headers=["*"],
        )
    ]

    return Starlette(
        debug=False,
        routes=routes,
        middleware=middleware,
        lifespan=lifespan,
    )


app = create_app()
