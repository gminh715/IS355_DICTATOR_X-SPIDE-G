"""One-command launcher for the X-SPIDE-G DeFi Pre-Transaction Firewall demo.

Starts optional PyEVM local Anvil RPC (:8545), optionally seeds curated demo cases
(`seed_approved` = 2/2 Approved, `seed_open` = 1/2 Open while preserving `xspide_00439`
as Unregistered for live presentation), serves both `/api/*` and the built React SPA
(`web/dist/`) on :8000, and optionally launches Vite HMR (:5173) in `--dev` mode.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path
from typing import Any

import pandas as pd
import uvicorn
from starlette.applications import Starlette

from src.evidence.canonical import build_evidence_bundle, case_id_hex, evidence_hash_hex
from src.evidence.inference import (
    DEFAULT_PARQUET_PATH,
    REPO_ROOT,
    LoadedBaselineModel,
    analyze_dataset_sample,
    load_baseline_model,
    load_s_code_catalog,
)
from src.evidence.storage import EVIDENCE_DIR, persist_evidence_bundle
from src.firewall_api.app import DEPLOYMENTS_PATH, create_app
from src.firewall_api.vault_catalog import VaultEntry, build_vault_catalog

DEFAULT_DEMO_EVIDENCE_DIR = REPO_ROOT / "build" / "firewall_demo_evidence"
DEFAULT_WEB_DIR = REPO_ROOT / "web"
DEFAULT_STATIC_DIST_DIR = DEFAULT_WEB_DIR / "dist"

SEED_RUN_IDS: dict[str, str] = {
    "seed_approved": "0x" + ("a1" * 32),
    "seed_open": "0x" + ("b2" * 32),
}
SEED_CREATED_AT_UTC = "2026-12-06T00:00:00Z"


def prepare_demo_evidence_dir(
    target_dir: Path = DEFAULT_DEMO_EVIDENCE_DIR,
    source_dir: Path = EVIDENCE_DIR,
) -> Path:
    """Create isolated demo evidence dir and mirror archived bundles without touching git-tracked evidence/."""
    target_dir.mkdir(parents=True, exist_ok=True)
    if target_dir.resolve() != source_dir.resolve() and source_dir.is_dir():
        for src_file in source_dir.glob("*.json"):
            dst_file = target_dir / src_file.name
            if not dst_file.exists():
                shutil.copy2(src_file, dst_file)
    return target_dir


def start_local_anvil_rpc(host: str = "127.0.0.1", port: int = 8545) -> tuple[Any, Any, str]:
    """Start local PyEVM Anvil RPC bridge (chain_id=31337) with pre-deployed D1/D2/D3."""
    from scripts.local_rpc_server import start_rpc_server

    server, bridge = start_rpc_server(host, port, deploy_on_start=True)
    actual_port = int(server.server_address[1])
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, bridge, f"http://{host}:{actual_port}"


def _resolve_npm_executable() -> str:
    npm_cmd = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm_cmd:
        raise FileNotFoundError("npm executable was not found in PATH.")
    return npm_cmd


def maybe_build_web_dist(web_dir: Path = DEFAULT_WEB_DIR) -> None:
    """Build the React + Vite frontend bundle into `web/dist/`."""
    npm_cmd = _resolve_npm_executable()
    subprocess.run([npm_cmd, "run", "build"], cwd=web_dir, check=True)


def start_vite_dev_server(host: str = "127.0.0.1", port: int = 5173, web_dir: Path = DEFAULT_WEB_DIR) -> subprocess.Popen[Any]:
    """Launch Vite HMR dev server in `web/` proxying `/api` to the Starlette backend."""
    npm_cmd = _resolve_npm_executable()
    return subprocess.Popen(
        [npm_cmd, "run", "dev", "--", "--host", host, "--port", str(port)],
        cwd=web_dir,
    )


def seed_demo_state(
    *,
    rpc_url: str,
    evidence_dir: Path = DEFAULT_DEMO_EVIDENCE_DIR,
    repo_root: Path = REPO_ROOT,
    deployments_path: Path = DEPLOYMENTS_PATH,
    model: LoadedBaselineModel | None = None,
    s_code_df: pd.DataFrame | None = None,
    vault_catalog: list[VaultEntry] | None = None,
    chain_client_mod: Any | None = None,
) -> dict[str, Any]:
    """Seed 1 Approved (2/2) and 1 Open (1/2) demo case on Anvil (31337), keeping live_demo Unregistered."""
    if chain_client_mod is None:
        from src.evidence import chain_client as chain_client_mod

    w3 = chain_client_mod.connect_web3("anvil", rpc_url=rpc_url)
    live_chain_id = int(w3.eth.chain_id)
    if live_chain_id != 31337:
        raise RuntimeError(
            f"SECURITY GUARD: --seed-demo-state is strictly restricted to chain_id == 31337, got {live_chain_id}."
        )

    contract, _ = chain_client_mod.get_registry_contract(
        w3,
        "anvil",
        variant="D1",
        deployments_path=deployments_path,
    )
    accounts = chain_client_mod.get_anvil_test_accounts(w3)

    loaded_model = model or load_baseline_model()
    loaded_df = s_code_df if s_code_df is not None else load_s_code_catalog(DEFAULT_PARQUET_PATH)
    catalog = vault_catalog if vault_catalog is not None else build_vault_catalog(loaded_df)

    prepare_demo_evidence_dir(evidence_dir)

    seeded_cases: list[dict[str, Any]] = []
    live_demo_vaults: list[dict[str, Any]] = []

    for vault in catalog:
        if vault.demo_seed_hint == "live_demo":
            live_demo_vaults.append(
                {
                    "vault_id": vault.vault_id,
                    "sample_id": vault.sample_id,
                    "subject_address": vault.subject_address,
                    "status": "Unregistered (Reserved for Live Demo)",
                }
            )
            continue

        if vault.demo_seed_hint not in SEED_RUN_IDS:
            continue

        analysis = analyze_dataset_sample(loaded_df, loaded_model, vault.sample_id)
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
            run_id=SEED_RUN_IDS[vault.demo_seed_hint],
            created_at_utc=SEED_CREATED_AT_UTC,
        )
        cid_case = case_id_hex(
            int(evidence["source_chain_id"]),
            str(evidence["subject_address"]),
            str(evidence["model_version_hash"]),
            str(evidence["run_id"]),
        )
        ev_hash = evidence_hash_hex(evidence)
        receipt = persist_evidence_bundle(
            evidence,
            cid_case,
            evidence_dir=evidence_dir,
            repo_root=repo_root,
            ipfs_api_url="",
            pinata_jwt="",
            allow_overwrite=True,
        )

        existing = chain_client_mod.read_case(contract, cid_case)
        if not existing.get("exists"):
            chain_client_mod.send_anvil_register_case(
                w3,
                contract,
                accounts["auditor_1"]["private_key"],
                case_id_hex=cid_case,
                subject=str(evidence["subject_address"]),
                subject_chain_id=int(evidence["source_chain_id"]),
                evidence_hash_hex=ev_hash,
                model_version_hash_hex=str(evidence["model_version_hash"]),
                evidence_uri=receipt.evidence_uri,
            )
            existing = chain_client_mod.read_case(contract, cid_case)

        approve_count = int(existing.get("approve_count", 0))
        if vault.demo_seed_hint == "seed_approved":
            if approve_count < 1:
                chain_client_mod.send_anvil_attest(
                    w3,
                    contract,
                    accounts["auditor_1"]["private_key"],
                    case_id_hex=cid_case,
                    decision=1,
                    reason_text_or_hash="Confirmed Ponzi payout loop & high SHAP risk",
                )
            if approve_count < 2:
                chain_client_mod.send_anvil_attest(
                    w3,
                    contract,
                    accounts["auditor_2"]["private_key"],
                    case_id_hex=cid_case,
                    decision=1,
                    reason_text_or_hash="Independent quorum confirmation (2/2)",
                )
        elif vault.demo_seed_hint == "seed_open":
            if approve_count < 1:
                chain_client_mod.send_anvil_attest(
                    w3,
                    contract,
                    accounts["auditor_1"]["private_key"],
                    case_id_hex=cid_case,
                    decision=1,
                    reason_text_or_hash="Initial audit flag — awaiting second quorum vote",
                )

        final_case = chain_client_mod.read_case(contract, cid_case)
        seeded_cases.append(
            {
                "vault_id": vault.vault_id,
                "sample_id": vault.sample_id,
                "subject_address": vault.subject_address,
                "seed_hint": vault.demo_seed_hint,
                "case_id": cid_case,
                "evidence_hash": ev_hash,
                "evidence_uri": receipt.evidence_uri,
                "status_label": final_case.get("status_label"),
                "approve_count": final_case.get("approve_count"),
                "required_threshold": final_case.get("required_threshold", 2),
            }
        )

    return {
        "chain_id": live_chain_id,
        "d1_address": str(contract.address),
        "seeded_cases": seeded_cases,
        "live_demo_vaults": live_demo_vaults,
    }


def create_demo_app(
    *,
    deployments_path: Path = DEPLOYMENTS_PATH,
    evidence_dir: Path = DEFAULT_DEMO_EVIDENCE_DIR,
    repo_root: Path = REPO_ROOT,
    static_dist_dir: Path = DEFAULT_STATIC_DIST_DIR,
    rpc_url_overrides: dict[str, str] | None = None,
    prewarm_curated: bool = True,
    model: LoadedBaselineModel | None = None,
    s_code_df: pd.DataFrame | None = None,
) -> Starlette:
    """Build the Starlette ASGI app configured for the 1-click demo launcher."""
    return create_app(
        deployments_path=deployments_path,
        evidence_dir=evidence_dir,
        repo_root=repo_root,
        static_dist_dir=static_dist_dir,
        rpc_url_overrides=rpc_url_overrides,
        prewarm_curated=prewarm_curated,
        model=model,
        s_code_df=s_code_df,
    )


def build_arg_parser() -> argparse.ArgumentParser:
    """Create CLI argument parser for `scripts/run_firewall_demo.py`."""
    parser = argparse.ArgumentParser(
        description="1-Click Launcher for X-SPIDE-G DeFi Pre-Transaction Firewall Demo."
    )
    parser.add_argument("--host", default="127.0.0.1", help="HTTP bind host for API/Web UI.")
    parser.add_argument("--port", type=int, default=8000, help="HTTP bind port for API/Web UI.")
    parser.add_argument("--rpc-host", default="127.0.0.1", help="Bind host for PyEVM Anvil RPC.")
    parser.add_argument("--rpc-port", type=int, default=8545, help="Bind port for PyEVM Anvil RPC.")
    parser.add_argument(
        "--with-anvil-rpc",
        action="store_true",
        help="Start local PyEVM Anvil bridge (chainId=31337) and deploy D1/D2/D3.",
    )
    parser.add_argument(
        "--rpc-url",
        default=None,
        help="Override Anvil RPC URL (used instead of starting local PyEVM RPC).",
    )
    parser.add_argument(
        "--seed-demo-state",
        action="store_true",
        help="Pre-seed 1 Approved (2/2) and 1 Open (1/2) case on Anvil, leaving xspide_00439 Unregistered.",
    )
    parser.add_argument(
        "--dev",
        action="store_true",
        help="Also launch Vite HMR dev server on --vite-port (default 5173).",
    )
    parser.add_argument("--vite-port", type=int, default=5173, help="Port for Vite HMR server in --dev mode.")
    parser.add_argument("--no-prewarm", action="store_true", help="Skip pre-warming curated vault analyses.")
    parser.add_argument(
        "--evidence-dir",
        type=Path,
        default=DEFAULT_DEMO_EVIDENCE_DIR,
        help="Isolated directory for demo evidence bundles (keeps git-tracked evidence/ clean).",
    )
    parser.add_argument(
        "--build-web",
        action="store_true",
        help="Run `npm run build` in web/ before starting the server.",
    )
    parser.add_argument(
        "--open-browser",
        action="store_true",
        help="Automatically open the demo URL in the default browser once ready.",
    )
    parser.add_argument(
        "--allow-offline-fallback",
        action="store_true",
        help="Continue in Static ML + CFG / MetaMask mode if PyEVM RPC is blocked or unavailable.",
    )
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Initialize RPC/seed/app, print startup summary JSON, and exit without blocking.",
    )
    return parser


def _print_startup_banner(summary: dict[str, Any]) -> None:
    print("=" * 72)
    print(" X-SPIDE-G DeFi Pre-Transaction Firewall — Ready")
    print("=" * 72)
    print(f" Web UI (SPA)    : {summary['web_url']} (dist_built={summary['spa_built']})")
    print(f" Backend API     : {summary['api_url']}")
    if summary.get("vite_url"):
        print(f" Vite HMR (--dev): {summary['vite_url']}")
    if summary.get("anvil_rpc_url"):
        print(f" Anvil RPC       : {summary['anvil_rpc_url']} (chain_id=31337)")
    else:
        print(" Anvil RPC       : Offline (Static ML + CFG + MetaMask Sepolia Ready)")
    if summary.get("rpc_warning"):
        print(f" RPC Notice      : {summary['rpc_warning']}")
    print(f" Evidence Store  : {summary['evidence_dir']}")
    seed_summary = summary.get("seed_summary")
    if seed_summary:
        print(f" D1 Registry     : {seed_summary['d1_address']}")
        for item in seed_summary["seeded_cases"]:
            print(
                f"   - Seeded [{item['status_label']} {item['approve_count']}/{item['required_threshold']}] "
                f"{item['vault_id']} ({item['sample_id']}) -> {item['case_id'][:14]}..."
            )
        for item in seed_summary["live_demo_vaults"]:
            print(f"   - Live Demo [Unregistered] {item['vault_id']} ({item['sample_id']})")
    print(f" Startup Time    : {summary['startup_seconds']:.2f}s")
    print("=" * 72, flush=True)


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for the 1-click X-SPIDE-G DeFi Firewall demo launcher."""
    t_start = time.perf_counter()
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    if args.build_web:
        maybe_build_web_dist(DEFAULT_WEB_DIR)

    evidence_dir = prepare_demo_evidence_dir(args.evidence_dir)
    model = load_baseline_model()
    s_code_df = load_s_code_catalog(DEFAULT_PARQUET_PATH)

    rpc_server = None
    vite_proc: subprocess.Popen[Any] | None = None
    anvil_rpc_url: str | None = args.rpc_url.strip() if args.rpc_url else None
    rpc_warning: str | None = None
    seed_summary: dict[str, Any] | None = None

    try:
        if args.with_anvil_rpc and not anvil_rpc_url:
            try:
                rpc_server, _, anvil_rpc_url = start_local_anvil_rpc(args.rpc_host, args.rpc_port)
            except ImportError as exc:
                msg = (
                    f"Local PyEVM Anvil RPC failed to load ({exc}). "
                    "On Windows systems with Application Control blocking native extensions, "
                    "run without --with-anvil-rpc (or pass --allow-offline-fallback) and use "
                    "Static ML + CFG / MetaMask Sepolia or an external RPC via --rpc-url."
                )
                if not args.allow_offline_fallback:
                    print(f"ERROR: {msg}", file=sys.stderr)
                    return 1
                rpc_warning = msg
                anvil_rpc_url = None
            except OSError as exc:
                msg = f"Failed to bind PyEVM RPC on {args.rpc_host}:{args.rpc_port}: {exc}"
                if not args.allow_offline_fallback:
                    print(f"ERROR: {msg}", file=sys.stderr)
                    return 1
                rpc_warning = msg
                anvil_rpc_url = None

        if args.seed_demo_state:
            seed_target_rpc = anvil_rpc_url or (None if args.with_anvil_rpc else "http://127.0.0.1:8545")
            if seed_target_rpc:
                try:
                    seed_summary = seed_demo_state(
                        rpc_url=seed_target_rpc,
                        evidence_dir=evidence_dir,
                        model=model,
                        s_code_df=s_code_df,
                    )
                    anvil_rpc_url = seed_target_rpc
                except Exception as exc:
                    msg = f"Demo state seeding skipped/failed: {exc}"
                    if not args.allow_offline_fallback:
                        print(f"ERROR: {msg}", file=sys.stderr)
                        return 1
                    rpc_warning = msg if rpc_warning is None else f"{rpc_warning}; {msg}"

        rpc_overrides = {"anvil": anvil_rpc_url} if anvil_rpc_url else None
        app = create_demo_app(
            evidence_dir=evidence_dir,
            static_dist_dir=DEFAULT_STATIC_DIST_DIR,
            rpc_url_overrides=rpc_overrides,
            prewarm_curated=not args.no_prewarm,
            model=model,
            s_code_df=s_code_df,
        )

        # Trigger lifespan startup eagerly when --check-only is requested so prewarm & state are verified.
        if args.check_only:
            import asyncio

            async def _probe_lifespan() -> None:
                async with app.router.lifespan_context(app):
                    pass

            asyncio.run(_probe_lifespan())

        api_url = f"http://{args.host}:{args.port}"
        vite_url = f"http://127.0.0.1:{args.vite_port}" if args.dev else None
        web_url = vite_url or api_url
        summary = {
            "api_url": api_url,
            "web_url": web_url,
            "vite_url": vite_url,
            "spa_built": (DEFAULT_STATIC_DIST_DIR / "index.html").is_file(),
            "anvil_rpc_url": anvil_rpc_url,
            "rpc_warning": rpc_warning,
            "evidence_dir": str(evidence_dir),
            "seed_summary": seed_summary,
            "startup_seconds": round(time.perf_counter() - t_start, 3),
        }
        _print_startup_banner(summary)
        if args.check_only:
            print(json.dumps(summary, indent=2))
            return 0

        if args.dev:
            vite_proc = start_vite_dev_server("127.0.0.1", args.vite_port, DEFAULT_WEB_DIR)

        if args.open_browser:
            threading.Timer(1.2, webbrowser.open, args=(web_url,)).start()

        uvicorn.run(app, host=args.host, port=args.port, log_level="info")
        return 0
    finally:
        if vite_proc is not None and vite_proc.poll() is None:
            vite_proc.terminate()
            try:
                vite_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                vite_proc.kill()
        if rpc_server is not None:
            rpc_server.shutdown()
            rpc_server.server_close()


if __name__ == "__main__":
    raise SystemExit(main())
