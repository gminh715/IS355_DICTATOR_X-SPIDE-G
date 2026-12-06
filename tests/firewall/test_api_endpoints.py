"""Automated Phase 2 tests: CFG/Transition JSON serializers and Starlette ASGI API endpoints."""

from __future__ import annotations

import asyncio
import json
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import networkx as nx
import pytest
from starlette.types import ASGIApp

from src.evidence.inference import (
    analyze_dataset_sample,
    load_baseline_model,
    load_s_code_catalog,
)
from src.features.disasm import disassemble
from src.features.gsem import build_cfg
from src.firewall_api import (
    create_app,
    serialize_cfg,
    serialize_transition_graph,
)


@dataclass
class ASGIResponse:
    status_code: int
    headers: dict[str, str]
    content: bytes

    @property
    def text(self) -> str:
        return self.content.decode("utf-8")

    def json(self) -> Any:
        return json.loads(self.text)


class ASGITestClient:
    """Minimal pure-asyncio ASGI client with persistent lifespan (no httpx required)."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self._runner: asyncio.Runner | None = None
        self._in_q: asyncio.Queue[dict[str, Any]] | None = None
        self._out_q: asyncio.Queue[dict[str, Any]] | None = None
        self._lifespan_task: asyncio.Task[None] | None = None

    def __enter__(self) -> ASGITestClient:
        self._runner = asyncio.Runner()
        self._runner.__enter__()
        self._runner.run(self._startup())
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        try:
            if self._runner is not None:
                self._runner.run(self._shutdown())
        finally:
            if self._runner is not None:
                self._runner.__exit__(exc_type, exc, tb)
            self._runner = None

    async def _startup(self) -> None:
        self._in_q = asyncio.Queue()
        self._out_q = asyncio.Queue()
        in_q = self._in_q
        out_q = self._out_q

        async def ls_receive() -> dict[str, Any]:
            return await in_q.get()

        async def ls_send(msg: dict[str, Any]) -> None:
            await out_q.put(msg)

        lifespan_scope = {"type": "lifespan", "asgi": {"version": "3.0", "spec_version": "2.0"}}
        self._lifespan_task = asyncio.create_task(self.app(lifespan_scope, ls_receive, ls_send))
        await in_q.put({"type": "lifespan.startup"})
        startup_msg = await out_q.get()
        if startup_msg["type"] != "lifespan.startup.complete":
            raise RuntimeError(f"ASGI startup failed: {startup_msg}")

    async def _shutdown(self) -> None:
        if self._in_q is None or self._out_q is None or self._lifespan_task is None:
            return
        await self._in_q.put({"type": "lifespan.shutdown"})
        shutdown_msg = await self._out_q.get()
        if shutdown_msg["type"] != "lifespan.shutdown.complete":
            self._lifespan_task.cancel()
        else:
            await self._lifespan_task

    async def _do_http(
        self,
        method: str,
        path: str,
        *,
        json_body: Any = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> ASGIResponse:
        body_bytes = b""
        req_headers: list[tuple[bytes, bytes]] = []
        if headers:
            for k, v in headers.items():
                req_headers.append((k.lower().encode("latin-1"), v.encode("latin-1")))
        if json_body is not None:
            body_bytes = (
                json_body.encode("utf-8")
                if isinstance(json_body, str)
                else json.dumps(json_body).encode("utf-8")
            )
            req_headers.append((b"content-type", b"application/json"))
            req_headers.append((b"content-length", str(len(body_bytes)).encode("latin-1")))

        query_bytes = urlencode(params or {}).encode("latin-1")
        http_scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.0"},
            "http_version": "1.1",
            "method": method.upper(),
            "scheme": "http",
            "path": path,
            "raw_path": path.encode("latin-1"),
            "query_string": query_bytes,
            "headers": req_headers,
            "client": ("127.0.0.1", 50000),
            "server": ("127.0.0.1", 8000),
        }

        sent = False

        async def http_receive() -> dict[str, Any]:
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": body_bytes, "more_body": False}
            return {"type": "http.disconnect"}

        status_code = 500
        resp_headers: dict[str, str] = {}
        chunks: list[bytes] = []

        async def http_send(msg: dict[str, Any]) -> None:
            nonlocal status_code, resp_headers
            if msg["type"] == "http.response.start":
                status_code = int(msg["status"])
                resp_headers = {
                    k.decode("latin-1").lower(): v.decode("latin-1")
                    for k, v in msg.get("headers", [])
                }
            elif msg["type"] == "http.response.body":
                chunks.append(msg.get("body", b""))

        await self.app(http_scope, http_receive, http_send)
        return ASGIResponse(
            status_code=status_code,
            headers=resp_headers,
            content=b"".join(chunks),
        )

    def request(
        self,
        method: str,
        path: str,
        *,
        json_body: Any = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> ASGIResponse:
        if self._runner is not None:
            return self._runner.run(
                self._do_http(method, path, json_body=json_body, params=params, headers=headers)
            )

        async def _oneshot() -> ASGIResponse:
            await self._startup()
            try:
                return await self._do_http(
                    method, path, json_body=json_body, params=params, headers=headers
                )
            finally:
                await self._shutdown()

        return asyncio.run(_oneshot())

    def get(
        self,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> ASGIResponse:
        return self.request("GET", path, params=params, headers=headers)

    def post(
        self,
        path: str,
        *,
        json_body: Any = None,
        params: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> ASGIResponse:
        return self.request("POST", path, json_body=json_body, params=params, headers=headers)


@pytest.fixture(scope="module")
def baseline_model():
    return load_baseline_model()


@pytest.fixture(scope="module")
def s_code_df():
    return load_s_code_catalog()


@pytest.fixture()
def offline_client(tmp_path: Path, baseline_model, s_code_df):
    app = create_app(
        evidence_dir=tmp_path / "evidence",
        repo_root=tmp_path,
        static_dist_dir=tmp_path / "no_dist",
        rpc_url_overrides={"anvil": "http://127.0.0.1:1"},
        model=baseline_model,
        s_code_df=s_code_df,
    )
    with ASGITestClient(app) as client:
        yield client


@pytest.fixture(scope="module")
def anvil_rpc_server():
    try:
        from scripts.local_rpc_server import start_rpc_server
    except ImportError as exc:
        pytest.skip(f"Live PyEVM RPC unavailable ({exc})")

    server, bridge = start_rpc_server("127.0.0.1", 0, deploy_on_start=True)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}", bridge
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture()
def live_api_client(tmp_path: Path, anvil_rpc_server, baseline_model, s_code_df):
    rpc_url, _ = anvil_rpc_server
    app = create_app(
        evidence_dir=tmp_path / "evidence",
        repo_root=tmp_path,
        static_dist_dir=tmp_path / "no_dist",
        rpc_url_overrides={"anvil": rpc_url},
        model=baseline_model,
        s_code_df=s_code_df,
    )
    with ASGITestClient(app) as client:
        yield client


def test_graph_json_serializer_cfg_and_transition(baseline_model, s_code_df) -> None:
    analysis = analyze_dataset_sample(s_code_df, baseline_model, "xspide_00439")

    # Full CFG export
    cfg_full = serialize_cfg(analysis.cfg_result, max_nodes=None, max_instructions_per_block=64)
    assert cfg_full["summary"]["total_blocks"] == len(analysis.cfg_result.blocks)
    assert cfg_full["summary"]["rendered_blocks"] == len(analysis.cfg_result.blocks)
    assert cfg_full["summary"]["truncated"] is False
    assert cfg_full["summary"]["n_scc_cycles"] >= 1

    # Truncated CFG preserves entry and loop-call blocks
    cfg_capped = serialize_cfg(analysis.cfg_result, max_nodes=120, max_instructions_per_block=40)
    assert cfg_capped["summary"]["truncated"] is True
    assert cfg_capped["summary"]["rendered_blocks"] == 120
    rendered_ids = {node["block_id"] for node in cfg_capped["nodes"]}
    assert 0 in rendered_ids
    assert any(node["in_call_cycle"] and node["has_call"] for node in cfg_capped["nodes"])
    for node in cfg_capped["nodes"]:
        assert node["id"] == f"B{node['block_id']}"
        assert node["start_pc_hex"].startswith("0x")
        assert len(node["instructions"]) <= 40
        assert all("pc" in ins and "mnemonic" in ins for ins in node["instructions"])

    valid_edge_types = {"jump", "fallthrough", "both"}
    for edge in cfg_capped["edges"]:
        assert edge["source"] in rendered_ids and edge["target"] in rendered_ids
        assert edge["edge_type"] in valid_edge_types

    # Transition graph top-edge ordering
    tg_json = serialize_transition_graph(analysis.transition_graph, top_edges=25)
    assert tg_json["summary"]["rendered_edges"] == 25
    assert tg_json["summary"]["truncated"] is True
    weights = [e["weight"] for e in tg_json["edges"]]
    assert weights == sorted(weights, reverse=True)
    assert all(0.0 <= e["normalized_weight"] <= 1.0 for e in tg_json["edges"])
    assert any(n["is_key_opcode"] for n in tg_json["nodes"])

    # Empty CFG & transition graph edge cases
    empty_cfg = serialize_cfg(build_cfg(disassemble(b"")))
    assert empty_cfg["nodes"] == []
    assert empty_cfg["edges"] == []
    assert empty_cfg["summary"]["total_blocks"] == 0

    empty_tg = serialize_transition_graph(nx.DiGraph())
    assert empty_tg["nodes"] == []
    assert empty_tg["edges"] == []
    assert empty_tg["summary"]["total_edges"] == 0


def test_offline_status_vaults_intercept_and_cached_latency(offline_client: ASGITestClient) -> None:
    root_resp = offline_client.get("/")
    assert root_resp.status_code == 200
    assert root_resp.json()["service"] == "xspide-g-defi-firewall"

    status_resp = offline_client.get("/api/status", params={"network": "anvil"})
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["active_network"] == "anvil"
    assert status_data["expected_chain_id"] == 31337
    assert status_data["rpc_connected"] is False
    assert len(status_data["anvil_auditors"]) == 3
    assert "private_key" not in status_resp.text
    assert any(item.get("name") == "register_case" for item in status_data["d1_abi"])

    vaults_resp = offline_client.get("/api/vaults", params={"network": "anvil"})
    assert vaults_resp.status_code == 200
    vaults_data = vaults_resp.json()
    assert vaults_data["rpc_connected"] is False
    assert len(vaults_data["vaults"]) == 8
    for v in vaults_data["vaults"]:
        assert "stripped_bytecode_hex" not in v
        assert v["badge_status"] == "Unverified"

    # 1. Canonical Ponzi xspide_00439 via vault_id (first call warms cache, second call < 100 ms)
    r1 = offline_client.post(
        "/api/firewall/intercept",
        json_body={"vault_id": "hyperyield-eth-multiplier", "deposit_eth": 1.5, "network": "anvil"},
    )
    assert r1.status_code == 200
    d1 = r1.json()
    assert d1["request_meta"]["cache_hit"] is False
    assert d1["firewall"]["verdict"] == "BLOCK"
    assert d1["analysis"]["sample_id"] == "xspide_00439"
    assert abs(d1["analysis"]["score"] - 0.998390) < 1e-5
    assert d1["request_meta"]["deposit_eth"] == 1.5
    assert len(d1["graphs"]["cfg"]["nodes"]) > 0
    assert len(d1["graphs"]["transition_graph"]["edges"]) > 0

    r2 = offline_client.post(
        "/api/firewall/intercept",
        json_body={"sample_id": "xspide_00439", "deposit_eth": 2.0, "network": "anvil"},
    )
    assert r2.status_code == 200
    d2 = r2.json()
    assert d2["request_meta"]["cache_hit"] is True
    assert d2["latency_ms"] < 100.0

    # 2. Clean holdout vault -> ALLOW
    clean_resp = offline_client.post(
        "/api/firewall/intercept",
        json_body={"vault_id": "coreeth-liquid-staking", "deposit_eth": 0.5, "network": "anvil"},
    )
    assert clean_resp.status_code == 200
    assert clean_resp.json()["firewall"]["verdict"] == "ALLOW"

    # 3. Custom bytecode -> account_features_imputed == True
    custom_resp = offline_client.post(
        "/api/firewall/intercept",
        json_body={
            "subject_address": "0x000000000000000000000000000000000000cafe",
            "bytecode_hex": "0x6080604052600080fd",
            "network": "anvil",
        },
    )
    assert custom_resp.status_code == 200
    cd = custom_resp.json()
    assert cd["analysis"]["account_features_imputed"] is True
    assert cd["vault"] is None

    # 4. Error handling: unknown sample -> 404, missing target -> 422
    assert (
        offline_client.post("/api/firewall/intercept", json_body={"sample_id": "xspide_99999"}).status_code
        == 404
    )
    assert offline_client.post("/api/firewall/intercept", json_body={"deposit_eth": 1.0}).status_code == 422


def test_evidence_package_case_lookup_and_offchain_tamper_verify(
    offline_client: ASGITestClient, tmp_path: Path
) -> None:
    pkg_resp = offline_client.post(
        "/api/evidence/package",
        json_body={
            "sample_id": "xspide_00439",
            "network": "anvil",
            "run_id": "0x" + ("cd" * 32),
            "persist": True,
        },
    )
    assert pkg_resp.status_code == 200
    pkg = pkg_resp.json()
    case_id = pkg["case_id"]
    ev_hash = pkg["evidence_hash"]
    canonical_json = pkg["canonical_json"]
    assert pkg["evidence_uri"].startswith("ipfs://b")
    assert (tmp_path / "evidence" / f"{case_id}.json").is_file()
    assert pkg["tx_params"]["function_name"] == "register_case"

    case_resp = offline_client.get(f"/api/cases/{case_id}", params={"network": "anvil"})
    assert case_resp.status_code == 200
    case_detail = case_resp.json()
    assert case_detail["canonical_json"] == canonical_json
    assert case_detail["cid_index_entry"]["evidence_hash"] == ev_hash

    ok_verify = offline_client.post(
        "/api/evidence/verify",
        json_body={
            "evidence_json": canonical_json,
            "case_id": case_id,
            "expected_evidence_hash": ev_hash,
            "check_onchain": False,
        },
    )
    assert ok_verify.status_code == 200
    ok_data = ok_verify.json()
    assert ok_data["verified"] is True
    assert ok_data["tampered"] is False
    assert ok_data["offchain_verified"] is True

    tampered_json = canonical_json.replace('"threshold":"0.256746"', '"threshold":"0.256747"', 1)
    assert tampered_json != canonical_json
    bad_verify = offline_client.post(
        "/api/evidence/verify",
        json_body={
            "evidence_json": tampered_json,
            "case_id": case_id,
            "expected_evidence_hash": ev_hash,
            "check_onchain": False,
        },
    )
    assert bad_verify.status_code == 200
    bad_data = bad_verify.json()
    assert bad_data["verified"] is False
    assert bad_data["tampered"] is True
    assert bad_data["offchain_verified"] is False


def test_anvil_act_hard_security_guard_403(
    offline_client: ASGITestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    base_payload = {
        "action": "attest",
        "auditor": "auditor_1",
        "case_id": "0x" + ("11" * 32),
        "decision": 1,
    }

    for forbidden_net in ("sepolia", "arbitrum-sepolia", "mainnet"):
        resp = offline_client.post("/api/anvil/act", json_body={**base_payload, "network": forbidden_net})
        assert resp.status_code == 403
        assert "SECURITY GUARD" in resp.json()["error"]

    class FakeEth:
        chain_id = 11155111

    class FakeWeb3:
        class HTTPProvider:
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                pass

        def __init__(self, *args: Any, **kwargs: Any) -> None:
            self.eth = FakeEth()

        def is_connected(self) -> bool:
            return True

    monkeypatch.setattr("src.firewall_api.app._get_web3_class", lambda: FakeWeb3)
    mismatch_resp = offline_client.post("/api/anvil/act", json_body={**base_payload, "network": "anvil"})
    assert mismatch_resp.status_code == 403
    assert "31337" in mismatch_resp.json()["error"]


def test_live_pyevm_rpc_fetch_quorum_vault_update_and_onchain_tamper_verify(
    live_api_client: ASGITestClient, anvil_rpc_server, tmp_path: Path
) -> None:
    rpc_url, bridge = anvil_rpc_server
    d1_addr = bridge.deployment_record["contracts"]["D1"]

    status_resp = live_api_client.get("/api/status", params={"network": "anvil"})
    assert status_resp.status_code == 200
    status_data = status_resp.json()
    assert status_data["rpc_connected"] is True
    assert status_data["live_chain_id"] == 31337
    assert status_data["active_contract"]["address"].lower() == d1_addr.lower()
    assert status_data["active_contract"]["threshold"] == 2
    assert status_data["active_contract"]["auditor_count"] == 3

    rpc_fetch_resp = live_api_client.post(
        "/api/firewall/intercept",
        json_body={
            "subject_address": d1_addr,
            "rpc_url": rpc_url,
            "network": "anvil",
        },
    )
    assert rpc_fetch_resp.status_code == 200
    assert rpc_fetch_resp.json()["analysis"]["bytecode_len_bytes"] > 0

    pkg = live_api_client.post(
        "/api/evidence/package",
        json_body={
            "sample_id": "xspide_00439",
            "network": "anvil",
            "run_id": "0x" + ("ef" * 32),
            "persist": True,
        },
    ).json()
    case_id = pkg["case_id"]
    canonical_json = pkg["canonical_json"]
    assert (tmp_path / "evidence" / f"{case_id}.json").is_file()

    reg_resp = live_api_client.post(
        "/api/anvil/act",
        json_body={
            "action": "register_case",
            "network": "anvil",
            "auditor": "auditor_1",
            "case_id": case_id,
            "subject": pkg["tx_params"]["subject"],
            "subject_chain_id": pkg["tx_params"]["subject_chain_id"],
            "evidence_hash": pkg["evidence_hash"],
            "model_version_hash": pkg["tx_params"]["model_version_hash"],
            "evidence_uri": pkg["evidence_uri"],
        },
    )
    assert reg_resp.status_code == 200
    assert reg_resp.json()["onchain_case"]["status_label"] == "Open"
    assert "private_key" not in reg_resp.text

    att1 = live_api_client.post(
        "/api/anvil/act",
        json_body={
            "action": "attest",
            "network": "anvil",
            "auditor": "auditor_1",
            "case_id": case_id,
            "decision": 1,
            "reason": "Loop with CALL and CALLVALUE->CALL detected",
        },
    )
    assert att1.status_code == 200
    assert att1.json()["onchain_case"]["approve_count"] == 1
    assert att1.json()["onchain_case"]["status_label"] == "Open"

    att2 = live_api_client.post(
        "/api/anvil/act",
        json_body={
            "action": "attest",
            "network": "anvil",
            "auditor": "auditor_2",
            "case_id": case_id,
            "decision": 1,
            "reason": "Confirmed Ponzi payout loop",
        },
    )
    assert att2.status_code == 200
    att2_data = att2.json()
    assert att2_data["onchain_case"]["approve_count"] == 2
    assert att2_data["onchain_case"]["status_label"] == "Approved"
    assert len(att2_data["history"]["attestations"]) == 2
    assert len(att2_data["history"]["status_changes"]) >= 1

    vaults_after = live_api_client.get("/api/vaults", params={"network": "anvil"}).json()
    hyper_vault = next(v for v in vaults_after["vaults"] if v["sample_id"] == "xspide_00439")
    assert hyper_vault["onchain_status"] == "Approved"
    assert hyper_vault["badge_status"] == "Flagged by Quorum"

    case_detail = live_api_client.get(f"/api/cases/{case_id}", params={"network": "anvil"}).json()
    assert case_detail["onchain_case"]["status_label"] == "Approved"
    assert case_detail["canonical_json"] == canonical_json
    assert len(case_detail["history"]["attestations"]) == 2

    ok_verify = live_api_client.post(
        "/api/evidence/verify",
        json_body={"evidence_json": canonical_json, "case_id": case_id, "network": "anvil"},
    ).json()
    assert ok_verify["verified"] is True
    assert ok_verify["tampered"] is False
    assert ok_verify["offchain_verified"] is True
    assert ok_verify["onchain_verified"] is True

    tampered_json = canonical_json.replace('"threshold":"0.256746"', '"threshold":"0.256747"', 1)
    bad_verify = live_api_client.post(
        "/api/evidence/verify",
        json_body={"evidence_json": tampered_json, "case_id": case_id, "network": "anvil"},
    ).json()
    assert bad_verify["verified"] is False
    assert bad_verify["tampered"] is True
    assert bad_verify["offchain_verified"] is False
    assert bad_verify["onchain_verified"] is False
