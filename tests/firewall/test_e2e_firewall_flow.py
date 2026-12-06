"""Phase 6 end-to-end & regression tests for the 1-click launcher, seeded state, and full firewall lifecycle."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

import pytest
from eth_utils import keccak, to_checksum_address

from scripts.run_firewall_demo import (
    REPO_ROOT,
    build_arg_parser,
    create_demo_app,
    prepare_demo_evidence_dir,
    seed_demo_state,
)
from src.evidence.canonical import normalize_address, normalize_bytes32_hex
from src.evidence.inference import load_baseline_model, load_s_code_catalog
from src.firewall_api.app import ANVIL_AUDITOR_PUBLIC_DIRECTORY, DEPLOYMENTS_PATH
from tests.firewall.test_api_endpoints import ASGITestClient, ASGIResponse
from urllib.parse import urlencode
import asyncio

DECISION_LABELS = {0: "Unset", 1: "Approve", 2: "Reject", 3: "NeedsReview"}
STATUS_LABELS = {0: "Open", 1: "Approved", 2: "Rejected", 3: "Disputed"}


class _SPACapableASGITestClient(ASGITestClient):
    """ASGITestClient using ASGI spec_version 2.4 so Starlette FileResponse streams full static files."""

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
            "asgi": {"version": "3.0", "spec_version": "2.4"},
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
            await asyncio.sleep(0)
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
        return ASGIResponse(status_code=status_code, headers=resp_headers, content=b"".join(chunks))


class _FakeEth:
    def __init__(self, registry: InMemoryD1Registry) -> None:
        self._registry = registry

    @property
    def chain_id(self) -> int:
        return self._registry.chain_id

    @property
    def block_number(self) -> int:
        return self._registry.block_number


class _FakeWeb3:
    class HTTPProvider:
        def __init__(self, endpoint_uri: str, request_kwargs: dict[str, Any] | None = None) -> None:
            self.endpoint_uri = endpoint_uri
            self.request_kwargs = request_kwargs or {}

    def __init__(self, registry: InMemoryD1Registry, provider: Any = None) -> None:
        self._registry = registry
        self.provider = provider
        self.eth = _FakeEth(registry)

    def is_connected(self) -> bool:
        return self._registry.connected


class _FakeContract:
    def __init__(self, address: str) -> None:
        self.address = to_checksum_address(address)


class InMemoryD1Registry:
    """Deterministic in-memory RiskAttestationRegistry.vy state machine for E2E verification."""

    def __init__(self, *, chain_id: int = 31337) -> None:
        self.chain_id = chain_id
        self.connected = True
        self.block_number = 5
        self.tx_counter = 0
        self.owner = "0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266"
        self.threshold = 2
        self.auditors: dict[str, str] = {
            item["label"]: to_checksum_address(item["address"])
            for item in ANVIL_AUDITOR_PUBLIC_DIRECTORY
        }
        self.auditor_addresses_lower = {addr.lower() for addr in self.auditors.values()}
        self.key_to_address: dict[str, str] = {
            f"test_key_{label}": addr for label, addr in self.auditors.items()
        }
        deployments = json.loads(DEPLOYMENTS_PATH.read_text(encoding="utf-8"))
        d1_info = deployments["networks"]["anvil"]["contracts"]["D1"]
        self.d1_address = str(d1_info["address"])
        self.d1_info = dict(d1_info)

        self.cases: dict[str, dict[str, Any]] = {}
        self.attestations: dict[str, dict[str, dict[str, Any]]] = {}
        self.registered_events: list[dict[str, Any]] = []
        self.attested_events: dict[str, list[dict[str, Any]]] = {}
        self.status_events: dict[str, list[dict[str, Any]]] = {}
        self.receipts: dict[str, dict[str, Any]] = {}

    @staticmethod
    def _compute_status(approve_count: int, reject_count: int, req_threshold: int) -> int:
        if approve_count >= req_threshold and reject_count >= req_threshold:
            return 3  # Disputed
        if approve_count >= req_threshold:
            return 1  # Approved
        if reject_count >= req_threshold:
            return 2  # Rejected
        if approve_count >= 1 and reject_count >= 1:
            return 3  # Disputed
        return 0  # Open

    def _next_tx(self, sender: str, events: list[dict[str, Any]]) -> dict[str, Any]:
        self.block_number += 1
        self.tx_counter += 1
        tx_hash = "0x" + keccak(f"tx-{self.tx_counter}-{sender}".encode("utf-8")).hex()
        self.receipts[tx_hash] = {
            "tx_hash": tx_hash,
            "status": 1,
            "block_number": self.block_number,
            "gas_used": 95000,
            "from": sender.lower(),
            "to": self.d1_address.lower(),
            "events": events,
        }
        return {
            "tx_hash": tx_hash,
            "gas_used": 95000,
            "block_number": self.block_number,
            "sender": sender,
        }

    def make_web3_factory(self):
        registry = self

        class _BoundFakeWeb3(_FakeWeb3):
            def __init__(self, provider: Any = None) -> None:
                super().__init__(registry, provider=provider)

        return _BoundFakeWeb3

    def make_chain_client(self) -> Any:
        registry = self

        class _ChainClient:
            @staticmethod
            def get_network_rpc_url(network: str) -> str:
                if network == "anvil":
                    return "http://127.0.0.1:8545"
                raise RuntimeError(f"{network} RPC not configured")

            @staticmethod
            def connect_web3(network: str, *, rpc_url: str | None = None) -> _FakeWeb3:
                if not registry.connected:
                    raise ConnectionError(f"Unable to connect to {network} RPC at {rpc_url}")
                return _FakeWeb3(registry)

            @staticmethod
            def get_registry_contract(
                w3: Any,
                network: str,
                *,
                variant: str = "D1",
                deployments_path: Path = DEPLOYMENTS_PATH,
                contract_address: str | None = None,
            ) -> tuple[_FakeContract, dict[str, Any]]:
                if network != "anvil":
                    raise KeyError(f"Unsupported test network: {network}")
                return _FakeContract(contract_address or registry.d1_address), dict(registry.d1_info)

            @staticmethod
            def read_registry_meta(
                contract: _FakeContract, *, known_auditors: list[str] | None = None
            ) -> dict[str, Any]:
                auditor_status = {
                    to_checksum_address(addr): (addr.lower() in registry.auditor_addresses_lower)
                    for addr in (known_auditors or list(registry.auditors.values()))
                }
                return {
                    "address": contract.address,
                    "owner": registry.owner,
                    "auditor_count": len(registry.auditors),
                    "threshold": registry.threshold,
                    "auditor_status": auditor_status,
                }

            @staticmethod
            def read_case(contract: _FakeContract, case_id_hex: str) -> dict[str, Any]:
                cid = normalize_bytes32_hex(case_id_hex)
                case_obj = registry.cases.get(cid)
                if case_obj is None:
                    return {
                        "exists": False,
                        "case_id": cid,
                        "subject": "0x" + ("00" * 20),
                        "subject_chain_id": 0,
                        "evidence_hash": "0x" + ("00" * 32),
                        "model_version_hash": "0x" + ("00" * 32),
                        "registrant": "0x" + ("00" * 20),
                        "created_at": 0,
                        "approve_count": 0,
                        "reject_count": 0,
                        "review_count": 0,
                        "status": 0,
                        "status_label": "Open",
                        "required_threshold": 0,
                        "created_roster_nonce": 0,
                    }
                return dict(case_obj)

            @staticmethod
            def list_registered_cases(
                w3: Any, contract: _FakeContract, *, from_block: int = 0
            ) -> list[dict[str, Any]]:
                return [
                    dict(ev)
                    for ev in reversed(registry.registered_events)
                    if ev["block_number"] >= from_block
                ]

            @staticmethod
            def fetch_case_history(
                w3: Any, contract: _FakeContract, case_id_hex: str, *, from_block: int = 0
            ) -> dict[str, Any]:
                cid = normalize_bytes32_hex(case_id_hex)
                reg = next((dict(ev) for ev in registry.registered_events if ev["case_id"] == cid), None)
                return {
                    "registered": reg,
                    "attestations": list(registry.attested_events.get(cid, [])),
                    "status_changes": list(registry.status_events.get(cid, [])),
                }

            @staticmethod
            def verify_evidence_onchain(
                contract: _FakeContract, case_id_hex: str, evidence_hash_hex: str
            ) -> bool:
                cid = normalize_bytes32_hex(case_id_hex)
                ev_h = normalize_bytes32_hex(evidence_hash_hex)
                case_obj = registry.cases.get(cid)
                return bool(case_obj and case_obj["evidence_hash"].lower() == ev_h.lower())

            @staticmethod
            def get_anvil_test_accounts(w3: Any) -> dict[str, dict[str, str]]:
                if int(w3.eth.chain_id) != 31337:
                    raise RuntimeError("SECURITY GUARD: chain_id != 31337")
                return {
                    label: {
                        "address": addr,
                        "private_key": f"test_key_{label}",
                        "warning": "TEST KEY - ANVIL ONLY",
                    }
                    for label, addr in registry.auditors.items()
                }

            @staticmethod
            def compute_reason_hash(reason_text: str) -> str:
                clean = reason_text.strip()
                if not clean:
                    return "0x" + ("00" * 32)
                if clean.startswith("0x") and len(clean) == 66:
                    return normalize_bytes32_hex(clean)
                return "0x" + keccak(clean.encode("utf-8")).hex()

            @staticmethod
            def send_anvil_register_case(
                w3: Any,
                contract: _FakeContract,
                private_key: str,
                *,
                case_id_hex: str,
                subject: str,
                subject_chain_id: int,
                evidence_hash_hex: str,
                model_version_hash_hex: str,
                evidence_uri: str,
            ) -> dict[str, Any]:
                sender = registry.key_to_address[private_key]
                cid = normalize_bytes32_hex(case_id_hex)
                if cid in registry.cases:
                    raise RuntimeError("Case already exists")
                ev_h = normalize_bytes32_hex(evidence_hash_hex)
                mv_h = normalize_bytes32_hex(model_version_hash_hex)
                subj = normalize_address(subject)

                registry.cases[cid] = {
                    "exists": True,
                    "case_id": cid,
                    "subject": subj,
                    "subject_chain_id": int(subject_chain_id),
                    "evidence_hash": ev_h,
                    "model_version_hash": mv_h,
                    "registrant": sender.lower(),
                    "created_at": 1765000000 + registry.block_number,
                    "approve_count": 0,
                    "reject_count": 0,
                    "review_count": 0,
                    "status": 0,
                    "status_label": "Open",
                    "required_threshold": registry.threshold,
                    "created_roster_nonce": 3,
                }
                registry.attestations[cid] = {}
                tx_info = registry._next_tx(
                    sender,
                    [
                        {
                            "event": "CaseRegistered",
                            "args": {"case_id": cid, "subject": subj, "evidence_hash": ev_h},
                        }
                    ],
                )
                registry.registered_events.append(
                    {
                        "case_id": cid,
                        "subject": subj,
                        "evidence_hash": ev_h,
                        "model_version_hash": mv_h,
                        "evidence_uri": evidence_uri,
                        "registrant": sender.lower(),
                        "block_number": tx_info["block_number"],
                        "tx_hash": tx_info["tx_hash"],
                    }
                )
                return tx_info

            @staticmethod
            def send_anvil_attest(
                w3: Any,
                contract: _FakeContract,
                private_key: str,
                *,
                case_id_hex: str,
                decision: int,
                reason_text_or_hash: str = "",
            ) -> dict[str, Any]:
                sender = registry.key_to_address[private_key]
                cid = normalize_bytes32_hex(case_id_hex)
                if cid not in registry.cases:
                    raise RuntimeError("Case does not exist")
                case_obj = registry.cases[cid]
                prev = registry.attestations[cid].get(sender.lower(), {"decision": 0, "revision": 0})
                if prev["decision"] == int(decision):
                    raise RuntimeError("Same decision as current")

                if prev["decision"] == 1:
                    case_obj["approve_count"] -= 1
                elif prev["decision"] == 2:
                    case_obj["reject_count"] -= 1
                elif prev["decision"] == 3:
                    case_obj["review_count"] -= 1

                if int(decision) == 1:
                    case_obj["approve_count"] += 1
                elif int(decision) == 2:
                    case_obj["reject_count"] += 1
                else:
                    case_obj["review_count"] += 1

                new_rev = int(prev["revision"]) + 1
                registry.attestations[cid][sender.lower()] = {
                    "decision": int(decision),
                    "revision": new_rev,
                }
                reason_hash = _ChainClient.compute_reason_hash(reason_text_or_hash)

                old_status = int(case_obj["status"])
                new_status = registry._compute_status(
                    case_obj["approve_count"],
                    case_obj["reject_count"],
                    case_obj["required_threshold"],
                )
                events: list[dict[str, Any]] = [
                    {
                        "event": "Attested",
                        "args": {"case_id": cid, "auditor": sender.lower(), "decision": int(decision)},
                    }
                ]
                if new_status != old_status:
                    case_obj["status"] = new_status
                    case_obj["status_label"] = STATUS_LABELS[new_status]
                    events.append(
                        {
                            "event": "StatusChanged",
                            "args": {"case_id": cid, "old_status": old_status, "new_status": new_status},
                        }
                    )

                tx_info = registry._next_tx(sender, events)
                registry.attested_events.setdefault(cid, []).append(
                    {
                        "auditor": sender.lower(),
                        "decision": int(decision),
                        "decision_label": DECISION_LABELS[int(decision)],
                        "revision": new_rev,
                        "reason_hash": reason_hash,
                        "block_number": tx_info["block_number"],
                        "tx_hash": tx_info["tx_hash"],
                    }
                )
                if new_status != old_status:
                    registry.status_events.setdefault(cid, []).append(
                        {
                            "old_status": old_status,
                            "old_status_label": STATUS_LABELS[old_status],
                            "new_status": new_status,
                            "new_status_label": STATUS_LABELS[new_status],
                            "block_number": tx_info["block_number"],
                            "tx_hash": tx_info["tx_hash"],
                        }
                    )
                return tx_info

            @staticmethod
            def inspect_tx_receipt(w3: Any, contract: _FakeContract, tx_hash: str) -> dict[str, Any]:
                return dict(registry.receipts[tx_hash])

        return _ChainClient


@pytest.fixture(scope="module")
def baseline_model():
    return load_baseline_model()


@pytest.fixture(scope="module")
def s_code_df():
    return load_s_code_catalog()


def test_launcher_cli_parser_and_evidence_isolation(tmp_path: Path) -> None:
    parser = build_arg_parser()
    args = parser.parse_args(
        [
            "--with-anvil-rpc",
            "--seed-demo-state",
            "--dev",
            "--port",
            "8010",
            "--rpc-port",
            "8546",
            "--allow-offline-fallback",
        ]
    )
    assert args.with_anvil_rpc is True
    assert args.seed_demo_state is True
    assert args.dev is True
    assert args.port == 8010
    assert args.rpc_port == 8546
    assert args.allow_offline_fallback is True

    isolated_dir = prepare_demo_evidence_dir(tmp_path / "demo_evidence")
    assert isolated_dir.is_dir()
    assert (isolated_dir / "cid_index.json").is_file()


def test_e2e_seeded_demo_flow_full_lifecycle_emulated(
    tmp_path: Path,
    baseline_model,
    s_code_df,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    registry = InMemoryD1Registry(chain_id=31337)
    fake_cc = registry.make_chain_client()
    monkeypatch.setattr("src.firewall_api.app._import_chain_client", lambda: fake_cc)
    monkeypatch.setattr("src.firewall_api.app._get_web3_class", registry.make_web3_factory)

    demo_ev_dir = tmp_path / "demo_evidence"
    seed_summary = seed_demo_state(
        rpc_url="http://127.0.0.1:8545",
        evidence_dir=demo_ev_dir,
        repo_root=tmp_path,
        model=baseline_model,
        s_code_df=s_code_df,
        chain_client_mod=fake_cc,
    )
    assert seed_summary["chain_id"] == 31337
    seeded_by_sample = {item["sample_id"]: item for item in seed_summary["seeded_cases"]}
    assert set(seeded_by_sample) == {"xspide_05760", "xspide_07401"}
    assert seeded_by_sample["xspide_05760"]["status_label"] == "Approved"
    assert seeded_by_sample["xspide_05760"]["approve_count"] == 2
    assert seeded_by_sample["xspide_07401"]["status_label"] == "Open"
    assert seeded_by_sample["xspide_07401"]["approve_count"] == 1
    assert [v["sample_id"] for v in seed_summary["live_demo_vaults"]] == ["xspide_00439"]

    # Idempotency check: seeding a second time leaves existing cases intact without reverting.
    seed_summary_2 = seed_demo_state(
        rpc_url="http://127.0.0.1:8545",
        evidence_dir=demo_ev_dir,
        repo_root=tmp_path,
        model=baseline_model,
        s_code_df=s_code_df,
        chain_client_mod=fake_cc,
    )
    assert len(seed_summary_2["seeded_cases"]) == 2

    app = create_demo_app(
        evidence_dir=demo_ev_dir,
        repo_root=tmp_path,
        static_dist_dir=REPO_ROOT / "web" / "dist",
        prewarm_curated=True,
        model=baseline_model,
        s_code_df=s_code_df,
    )

    with _SPACapableASGITestClient(app) as client:
        # 1. Built React SPA is served cleanly on "/"
        spa_resp = client.get("/")
        assert spa_resp.status_code == 200
        assert "text/html" in spa_resp.headers.get("content-type", "")
        assert "<div id=\"root\">" in spa_resp.text

        # 2. Live status & seeded Vault marketplace badges
        status_resp = client.get("/api/status", params={"network": "anvil"})
        assert status_resp.status_code == 200
        status_data = status_resp.json()
        assert status_data["rpc_connected"] is True
        assert status_data["live_chain_id"] == 31337
        assert status_data["active_contract"]["threshold"] == 2

        vaults_resp = client.get("/api/vaults", params={"network": "anvil"})
        assert vaults_resp.status_code == 200
        vaults_by_id = {v["vault_id"]: v for v in vaults_resp.json()["vaults"]}
        assert len(vaults_by_id) == 8
        assert vaults_by_id["turbopayout-2x-doubler"]["badge_status"] == "Flagged by Quorum"
        assert vaults_by_id["phoenix-flash-farm"]["badge_status"] == "Under Review"
        assert vaults_by_id["hyperyield-eth-multiplier"]["badge_status"] == "Unverified"

        # 3. Clean vault deposit -> ALLOW
        allow_resp = client.post(
            "/api/firewall/intercept",
            json_body={"vault_id": "coreeth-liquid-staking", "deposit_eth": 0.5, "network": "anvil"},
        )
        assert allow_resp.status_code == 200
        assert allow_resp.json()["firewall"]["verdict"] == "ALLOW"

        # 4. Canonical Ponzi xspide_00439 deposit -> BLOCK + SHAP + Interactive CFG
        block_resp = client.post(
            "/api/firewall/intercept",
            json_body={"vault_id": "hyperyield-eth-multiplier", "deposit_eth": 1.0, "network": "anvil"},
        )
        assert block_resp.status_code == 200
        bd = block_resp.json()
        assert bd["request_meta"]["cache_hit"] is True
        assert bd["firewall"]["verdict"] == "BLOCK"
        assert abs(bd["analysis"]["score"] - 0.998390) < 1e-5
        alert_codes = {a["code"] for a in bd["firewall"]["alerts"]}
        assert {"CFG_LOOP_WITH_CALL", "CFG_CALLVALUE_TO_CALL", "SHAP_LEDGER_OPCODES"} <= alert_codes
        assert any(node["in_call_cycle"] and node["instructions"] for node in bd["graphs"]["cfg"]["nodes"])

        # 5. Package IPFS evidence bundle into isolated demo_ev_dir
        pkg_resp = client.post(
            "/api/evidence/package",
            json_body={"vault_id": "hyperyield-eth-multiplier", "network": "anvil", "persist": True},
        )
        assert pkg_resp.status_code == 200
        pkg = pkg_resp.json()
        case_id = pkg["case_id"]
        canonical_json = pkg["canonical_json"]
        assert pkg["evidence_uri"].startswith("ipfs://b")
        assert (demo_ev_dir / f"{case_id}.json").is_file()

        # 6. Register + 2-of-3 Quorum Attestation via /api/anvil/act
        reg = client.post(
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
        assert reg.status_code == 200
        assert reg.json()["onchain_case"]["status_label"] == "Open"

        att1 = client.post(
            "/api/anvil/act",
            json_body={
                "action": "attest",
                "network": "anvil",
                "auditor": "auditor_1",
                "case_id": case_id,
                "decision": 1,
                "reason": "Loop with CALL and CALLVALUE->CALL verified",
            },
        )
        assert att1.status_code == 200
        assert att1.json()["onchain_case"]["approve_count"] == 1
        assert att1.json()["onchain_case"]["status_label"] == "Open"

        att2 = client.post(
            "/api/anvil/act",
            json_body={
                "action": "attest",
                "network": "anvil",
                "auditor": "auditor_2",
                "case_id": case_id,
                "decision": 1,
                "reason": "Quorum 2/2 confirmation",
            },
        )
        assert att2.status_code == 200
        att2_data = att2.json()
        assert att2_data["onchain_case"]["approve_count"] == 2
        assert att2_data["onchain_case"]["status_label"] == "Approved"
        assert len(att2_data["history"]["status_changes"]) == 1

        # 7. Vault marketplace badge flips in real time & re-intercept reflects On-Chain Quorum
        vaults_after = {
            v["vault_id"]: v for v in client.get("/api/vaults", params={"network": "anvil"}).json()["vaults"]
        }
        assert vaults_after["hyperyield-eth-multiplier"]["badge_status"] == "Flagged by Quorum"

        re_intercept = client.post(
            "/api/firewall/intercept",
            json_body={"vault_id": "hyperyield-eth-multiplier", "deposit_eth": 1.0, "network": "anvil"},
        ).json()
        assert re_intercept["onchain"]["case"]["status_label"] == "Approved"
        assert any(a["source"] == "On-Chain Quorum" for a in re_intercept["firewall"]["alerts"])

        # 8. Zero-trust verification: original passes, 1-byte tamper rejected on-chain
        ok_verify = client.post(
            "/api/evidence/verify",
            json_body={"evidence_json": canonical_json, "case_id": case_id, "network": "anvil"},
        ).json()
        assert ok_verify["verified"] is True
        assert ok_verify["tampered"] is False
        assert ok_verify["offchain_verified"] is True
        assert ok_verify["onchain_verified"] is True

        tampered_json = canonical_json.replace('"threshold":"0.256746"', '"threshold":"0.256747"', 1)
        bad_verify = client.post(
            "/api/evidence/verify",
            json_body={"evidence_json": tampered_json, "case_id": case_id, "network": "anvil"},
        ).json()
        assert bad_verify["verified"] is False
        assert bad_verify["tampered"] is True
        assert bad_verify["offchain_verified"] is False
        assert bad_verify["onchain_verified"] is False

        # 9. Seeded case detail & verification check
        seeded_cid = seeded_by_sample["xspide_05760"]["case_id"]
        seeded_detail = client.get(f"/api/cases/{seeded_cid}", params={"network": "anvil"}).json()
        assert seeded_detail["onchain_case"]["status_label"] == "Approved"
        seeded_verify = client.post(
            "/api/evidence/verify",
            json_body={
                "evidence_json": seeded_detail["canonical_json"],
                "case_id": seeded_cid,
                "network": "anvil",
            },
        ).json()
        assert seeded_verify["verified"] is True
        assert seeded_verify["onchain_verified"] is True


def test_e2e_disputed_transition_and_seed_chain_id_guard(
    tmp_path: Path,
    baseline_model,
    s_code_df,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Guard check: seed_demo_state must refuse any chain_id != 31337
    wrong_net_registry = InMemoryD1Registry(chain_id=11155111)
    with pytest.raises(RuntimeError, match="SECURITY GUARD"):
        seed_demo_state(
            rpc_url="http://127.0.0.1:8545",
            evidence_dir=tmp_path / "wrong_net_ev",
            repo_root=tmp_path,
            model=baseline_model,
            s_code_df=s_code_df,
            chain_client_mod=wrong_net_registry.make_chain_client(),
        )

    registry = InMemoryD1Registry(chain_id=31337)
    fake_cc = registry.make_chain_client()
    monkeypatch.setattr("src.firewall_api.app._import_chain_client", lambda: fake_cc)
    monkeypatch.setattr("src.firewall_api.app._get_web3_class", registry.make_web3_factory)

    demo_ev_dir = tmp_path / "demo_evidence_dispute"
    seed_summary = seed_demo_state(
        rpc_url="http://127.0.0.1:8545",
        evidence_dir=demo_ev_dir,
        repo_root=tmp_path,
        model=baseline_model,
        s_code_df=s_code_df,
        chain_client_mod=fake_cc,
    )
    open_case = next(c for c in seed_summary["seeded_cases"] if c["seed_hint"] == "seed_open")

    app = create_demo_app(
        evidence_dir=demo_ev_dir,
        repo_root=tmp_path,
        static_dist_dir=REPO_ROOT / "web" / "dist",
        prewarm_curated=False,
        model=baseline_model,
        s_code_df=s_code_df,
    )
    with _SPACapableASGITestClient(app) as client:
        dispute_resp = client.post(
            "/api/anvil/act",
            json_body={
                "action": "attest",
                "network": "anvil",
                "auditor": "auditor_2",
                "case_id": open_case["case_id"],
                "decision": 2,
                "reason": "Disputing initial flag for manual review",
            },
        )
        assert dispute_resp.status_code == 200
        assert dispute_resp.json()["onchain_case"]["status_label"] == "Disputed"

        vaults = {
            v["vault_id"]: v for v in client.get("/api/vaults", params={"network": "anvil"}).json()["vaults"]
        }
        assert vaults["phoenix-flash-farm"]["badge_status"] == "Disputed"

        # /api/anvil/act rejects non-anvil network with HTTP 403
        blocked = client.post(
            "/api/anvil/act",
            json_body={
                "action": "attest",
                "network": "sepolia",
                "auditor": "auditor_1",
                "case_id": open_case["case_id"],
                "decision": 1,
            },
        )
        assert blocked.status_code == 403


def test_e2e_live_pyevm_anvil_launcher_and_tamper_flow(
    tmp_path: Path,
    baseline_model,
    s_code_df,
) -> None:
    try:
        from scripts.local_rpc_server import start_rpc_server
    except ImportError as exc:
        pytest.skip(f"Live PyEVM RPC unavailable ({exc})")

    server, bridge = start_rpc_server("127.0.0.1", 0, deploy_on_start=True)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    rpc_url = f"http://127.0.0.1:{port}"
    demo_ev_dir = tmp_path / "live_pyevm_evidence"

    try:
        seed_summary = seed_demo_state(
            rpc_url=rpc_url,
            evidence_dir=demo_ev_dir,
            repo_root=tmp_path,
            model=baseline_model,
            s_code_df=s_code_df,
        )
        assert seed_summary["d1_address"].lower() == bridge.deployment_record["contracts"]["D1"].lower()

        app = create_demo_app(
            evidence_dir=demo_ev_dir,
            repo_root=tmp_path,
            static_dist_dir=REPO_ROOT / "web" / "dist",
            rpc_url_overrides={"anvil": rpc_url},
            prewarm_curated=True,
            model=baseline_model,
            s_code_df=s_code_df,
        )
        with _SPACapableASGITestClient(app) as client:
            assert client.get("/").status_code == 200
            vaults = {
                v["vault_id"]: v for v in client.get("/api/vaults", params={"network": "anvil"}).json()["vaults"]
            }
            assert vaults["turbopayout-2x-doubler"]["badge_status"] == "Flagged by Quorum"
            assert vaults["phoenix-flash-farm"]["badge_status"] == "Under Review"
            assert vaults["hyperyield-eth-multiplier"]["badge_status"] == "Unverified"

            inter = client.post(
                "/api/firewall/intercept",
                json_body={"vault_id": "hyperyield-eth-multiplier", "deposit_eth": 1.0, "network": "anvil"},
            ).json()
            assert inter["firewall"]["verdict"] == "BLOCK"

            pkg = client.post(
                "/api/evidence/package",
                json_body={"vault_id": "hyperyield-eth-multiplier", "network": "anvil", "persist": True},
            ).json()
            cid = pkg["case_id"]
            assert (
                client.post(
                    "/api/anvil/act",
                    json_body={
                        "action": "register_case",
                        "network": "anvil",
                        "auditor": "auditor_1",
                        "case_id": cid,
                        "subject": pkg["tx_params"]["subject"],
                        "subject_chain_id": pkg["tx_params"]["subject_chain_id"],
                        "evidence_hash": pkg["evidence_hash"],
                        "model_version_hash": pkg["tx_params"]["model_version_hash"],
                        "evidence_uri": pkg["evidence_uri"],
                    },
                ).status_code
                == 200
            )
            for aud in ("auditor_1", "auditor_2"):
                res = client.post(
                    "/api/anvil/act",
                    json_body={
                        "action": "attest",
                        "network": "anvil",
                        "auditor": aud,
                        "case_id": cid,
                        "decision": 1,
                        "reason": f"Live PyEVM {aud} confirmation",
                    },
                )
                assert res.status_code == 200

            vaults_after = {
                v["vault_id"]: v for v in client.get("/api/vaults", params={"network": "anvil"}).json()["vaults"]
            }
            assert vaults_after["hyperyield-eth-multiplier"]["badge_status"] == "Flagged by Quorum"

            ok = client.post(
                "/api/evidence/verify",
                json_body={"evidence_json": pkg["canonical_json"], "case_id": cid, "network": "anvil"},
            ).json()
            assert ok["verified"] is True and ok["onchain_verified"] is True

            tampered = pkg["canonical_json"].replace('"threshold":"0.256746"', '"threshold":"0.256747"', 1)
            bad = client.post(
                "/api/evidence/verify",
                json_body={"evidence_json": tampered, "case_id": cid, "network": "anvil"},
            ).json()
            assert bad["verified"] is False and bad["onchain_verified"] is False
    finally:
        server.shutdown()
        server.server_close()
