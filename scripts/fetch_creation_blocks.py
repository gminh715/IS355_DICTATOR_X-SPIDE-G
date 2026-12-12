"""Fetch contract creation block numbers & timestamps via Etherscan API V2 (+ Blockscout & RPC fallback)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.data.parquet_io import read_parquet  # noqa: E402

ETHERSCAN_V2_URL = "https://api.etherscan.io/v2/api"
BLOCKSCOUT_V1_URL = "https://eth.blockscout.com/api"
BLOCKSCOUT_V2_ADDR_URL = "https://eth.blockscout.com/api/v2/addresses/{address}"
MAINNET_RPCS: tuple[str, ...] = (
    "https://ethereum-rpc.publicnode.com",
    "https://1rpc.io/eth",
    "https://eth.llamarpc.com",
)
ETHERSCAN_BATCH_SIZE = 5
CHECKPOINT_EVERY_BATCHES = 50


def _parse_int_field(value: Any) -> int | None:
    """Parse decimal or 0x-hex integer fields safely."""
    if value is None:
        return None
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    s = str(value).strip()
    if not s or s.lower() in {"none", "null", "nan", "0x"}:
        return None
    try:
        if s.lower().startswith("0x"):
            return int(s, 16)
        return int(s)
    except ValueError:
        return None


def _clean_str(value: Any) -> str | None:
    if value is None:
        return None
    s = str(value).strip()
    if not s or s.lower() in {"none", "null", "nan"}:
        return None
    return s


def _atomic_write_json(path: Path, payload: Any, *, indent: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    text = json.dumps(payload, indent=indent, sort_keys=True) + ("\n" if indent is not None else "")
    tmp_path.write_text(text, encoding="utf-8")
    os.replace(tmp_path, path)


def _load_cache(cache_path: Path) -> dict[str, dict[str, Any]]:
    if not cache_path.exists():
        return {}
    data = json.loads(cache_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        return {}
    return {str(k).strip().lower(): v for k, v in data.items() if isinstance(v, dict)}


def _rpc_batch_call(
    session: requests.Session,
    requests_payload: list[dict[str, Any]],
    *,
    rpcs: tuple[str, ...] = MAINNET_RPCS,
    timeout: float = 15.0,
) -> dict[int, Any]:
    """Execute a JSON-RPC batch call with fallback across public Mainnet RPCs."""
    for rpc_url in rpcs:
        for attempt in range(3):
            try:
                resp = session.post(
                    rpc_url,
                    json=requests_payload,
                    headers={"Content-Type": "application/json", "User-Agent": "x-spide-g/2.0"},
                    timeout=timeout,
                )
                if resp.status_code in (429, 500, 502, 503, 504):
                    time.sleep(1.0 * (2**attempt))
                    continue
                resp.raise_for_status()
                items = resp.json()
                if isinstance(items, list):
                    out: dict[int, Any] = {}
                    for item in items:
                        if isinstance(item, dict) and "id" in item and "result" in item:
                            out[int(item["id"])] = item["result"]
                    if out:
                        return out
            except (requests.RequestException, ValueError):
                time.sleep(1.0 * (2**attempt))
    return {}


def _resolve_receipts_and_timestamps(
    session: requests.Session,
    tx_hashes: list[str],
    *,
    need_timestamp: bool = True,
) -> dict[str, tuple[int | None, int | None]]:
    """Resolve tx_hash -> (block_number, timestamp) via public Ethereum JSON-RPC."""
    unique_hashes = sorted({h.strip().lower() for h in tx_hashes if h and h.strip().lower().startswith("0x")})
    if not unique_hashes:
        return {}

    tx_to_block: dict[str, int] = {}
    for start in range(0, len(unique_hashes), 15):
        chunk = unique_hashes[start : start + 15]
        payload = [
            {"jsonrpc": "2.0", "method": "eth_getTransactionReceipt", "params": [txh], "id": idx}
            for idx, txh in enumerate(chunk)
        ]
        res = _rpc_batch_call(session, payload)
        for idx, txh in enumerate(chunk):
            rec = res.get(idx)
            if isinstance(rec, dict):
                bn = _parse_int_field(rec.get("blockNumber"))
                if bn is not None:
                    tx_to_block[txh] = bn

    block_to_ts: dict[int, int] = {}
    if need_timestamp and tx_to_block:
        unique_blocks = sorted(set(tx_to_block.values()))
        for start in range(0, len(unique_blocks), 15):
            chunk = unique_blocks[start : start + 15]
            payload = [
                {"jsonrpc": "2.0", "method": "eth_getBlockByNumber", "params": [hex(bn), False], "id": idx}
                for idx, bn in enumerate(chunk)
            ]
            res = _rpc_batch_call(session, payload)
            for idx, bn in enumerate(chunk):
                blk = res.get(idx)
                if isinstance(blk, dict):
                    ts = _parse_int_field(blk.get("timestamp"))
                    if ts is not None:
                        block_to_ts[bn] = ts

    resolved: dict[str, tuple[int | None, int | None]] = {}
    for txh, bn in tx_to_block.items():
        resolved[txh] = (bn, block_to_ts.get(bn))
    return resolved


def _is_rate_limit_message(msg: str) -> bool:
    low = msg.lower()
    return any(tok in low for tok in ("rate limit", "max calls", "busy", "too many requests", "throttle"))


def _is_auth_or_plan_error(msg: str) -> bool:
    low = msg.lower()
    return any(tok in low for tok in ("invalid api key", "missing/invalid api key", "upgrade your plan", "pro"))


def _fetch_etherscan_batch(
    session: requests.Session,
    batch: list[str],
    api_key: str,
    *,
    last_req_ts: list[float],
    min_delay: float,
    max_retries: int = 5,
) -> tuple[dict[str, dict[str, Any]], str | None]:
    """Query Etherscan API V2 getcontractcreation for up to 5 addresses."""
    params = {
        "chainid": "1",
        "module": "contract",
        "action": "getcontractcreation",
        "contractaddresses": ",".join(batch),
        "apikey": api_key,
    }
    backoff_delays = (1.5, 3.0, 6.0, 12.0, 24.0)

    for attempt in range(max_retries + 1):
        elapsed = time.monotonic() - last_req_ts[0]
        if elapsed < min_delay:
            time.sleep(min_delay - elapsed)
        last_req_ts[0] = time.monotonic()

        try:
            resp = session.get(ETHERSCAN_V2_URL, params=params, timeout=15)
            if resp.status_code in (429, 500, 502, 503, 504):
                if attempt < max_retries:
                    time.sleep(backoff_delays[min(attempt, len(backoff_delays) - 1)])
                    continue
                return {}, f"HTTP {resp.status_code}"
            resp.raise_for_status()
            body = resp.json()
        except requests.RequestException as exc:
            # Never expose params/URL containing api_key in error messages.
            if attempt < max_retries:
                time.sleep(backoff_delays[min(attempt, len(backoff_delays) - 1)])
                continue
            return {}, f"Network error: {type(exc).__name__}"
        except ValueError:
            if attempt < max_retries:
                time.sleep(backoff_delays[min(attempt, len(backoff_delays) - 1)])
                continue
            return {}, "Invalid JSON response"

        status = str(body.get("status", ""))
        message = str(body.get("message", ""))
        result = body.get("result")

        if isinstance(result, str) and _is_rate_limit_message(result):
            if attempt < max_retries:
                time.sleep(backoff_delays[min(attempt, len(backoff_delays) - 1)])
                continue
            return {}, f"Etherscan rate limit: {result}"

        if status == "0":
            err_text = result if isinstance(result, str) else message
            if _is_rate_limit_message(err_text):
                if attempt < max_retries:
                    time.sleep(backoff_delays[min(attempt, len(backoff_delays) - 1)])
                    continue
                return {}, f"Etherscan rate limit: {err_text}"
            if _is_auth_or_plan_error(err_text):
                return {}, f"AUTH_OR_PLAN_ERROR: {err_text}"
            if "no data found" in err_text.lower() or "not found" in err_text.lower():
                return {}, None
            return {}, f"Etherscan status=0: {err_text}"

        if not isinstance(result, list):
            return {}, f"Unexpected result type: {type(result).__name__}"

        parsed: dict[str, dict[str, Any]] = {}
        for item in result:
            if not isinstance(item, dict):
                continue
            addr = _clean_str(item.get("contractAddress"))
            if not addr:
                continue
            addr_l = addr.lower()
            tx_hash = _clean_str(item.get("txHash"))
            block_num = _parse_int_field(item.get("blockNumber"))
            ts = _parse_int_field(item.get("timestamp"))
            creator = _clean_str(item.get("contractCreator"))
            factory = _clean_str(item.get("contractFactory"))
            parsed[addr_l] = {
                "block_number": block_num,
                "timestamp": ts,
                "creator": creator.lower() if creator else None,
                "factory": factory.lower() if factory else None,
                "tx_hash": tx_hash.lower() if tx_hash else None,
                "source": "etherscan_v2",
                "status": "ok" if block_num is not None else "needs_receipt",
            }
        return parsed, None

    return {}, "Exceeded max retries"


def _fetch_blockscout_fallback(
    session: requests.Session,
    addresses: list[str],
    *,
    delay: float = 0.45,
) -> dict[str, dict[str, Any]]:
    """Fallback to Blockscout (batch getcontractcreation, then v2 address lookup + RPC receipt)."""
    out: dict[str, dict[str, Any]] = {}
    remaining = list(addresses)

    # 1) Blockscout Etherscan-compatible batch endpoint
    still_missing: list[str] = []
    for start in range(0, len(remaining), ETHERSCAN_BATCH_SIZE):
        batch = remaining[start : start + ETHERSCAN_BATCH_SIZE]
        time.sleep(delay)
        matched_batch: set[str] = set()
        try:
            resp = session.get(
                BLOCKSCOUT_V1_URL,
                params={
                    "module": "contract",
                    "action": "getcontractcreation",
                    "contractaddresses": ",".join(batch),
                },
                timeout=15,
            )
            if resp.status_code == 200:
                body = resp.json()
                res = body.get("result")
                if isinstance(res, list):
                    for item in res:
                        if not isinstance(item, dict):
                            continue
                        addr = _clean_str(item.get("contractAddress"))
                        if not addr:
                            continue
                        addr_l = addr.lower()
                        tx_hash = _clean_str(item.get("txHash"))
                        bn = _parse_int_field(item.get("blockNumber"))
                        ts = _parse_int_field(item.get("timestamp"))
                        creator = _clean_str(item.get("contractCreator"))
                        factory = _clean_str(item.get("contractFactory"))
                        if bn is not None or tx_hash is not None:
                            out[addr_l] = {
                                "block_number": bn,
                                "timestamp": ts,
                                "creator": creator.lower() if creator else None,
                                "factory": factory.lower() if factory else None,
                                "tx_hash": tx_hash.lower() if tx_hash else None,
                                "source": "blockscout_v1",
                                "status": "ok" if bn is not None else "needs_receipt",
                            }
                            matched_batch.add(addr_l)
        except (requests.RequestException, ValueError):
            pass
        for addr in batch:
            if addr not in matched_batch:
                still_missing.append(addr)

    # 2) Blockscout REST v2 per-address lookup for any remaining misses
    for addr in still_missing:
        time.sleep(delay)
        try:
            resp = session.get(BLOCKSCOUT_V2_ADDR_URL.format(address=addr), timeout=15)
            if resp.status_code != 200:
                continue
            body = resp.json()
            if not isinstance(body, dict):
                continue
            tx_hash = _clean_str(body.get("creation_transaction_hash"))
            creator_obj = body.get("creator_address_hash")
            creator = _clean_str(creator_obj)
            bn = _parse_int_field(body.get("block_number_balance_updated_at")) if False else None
            if tx_hash:
                out[addr] = {
                    "block_number": bn,
                    "timestamp": None,
                    "creator": creator.lower() if creator else None,
                    "factory": None,
                    "tx_hash": tx_hash.lower(),
                    "source": "blockscout_v2",
                    "status": "needs_receipt",
                }
        except (requests.RequestException, ValueError):
            continue

    # 3) Resolve any missing block_number / timestamp via Ethereum RPC receipts
    need_rpc_txs = [
        rec["tx_hash"]
        for rec in out.values()
        if rec.get("tx_hash") and rec.get("block_number") is None
    ]
    if need_rpc_txs:
        resolved = _resolve_receipts_and_timestamps(session, need_rpc_txs, need_timestamp=True)
        for rec in out.values():
            txh = rec.get("tx_hash")
            if rec.get("block_number") is None and txh in resolved:
                bn, ts = resolved[txh]
                if bn is not None:
                    rec["block_number"] = bn
                    if rec.get("timestamp") is None and ts is not None:
                        rec["timestamp"] = ts
                    rec["status"] = "ok"

    return out


def verify_sample_via_rpc(
    session: requests.Session,
    cache: dict[str, dict[str, Any]],
    sample_size: int,
    *,
    seed: int = 42,
) -> dict[str, Any]:
    """Cross-check a deterministic sample of cached contracts against Ethereum Mainnet eth_getTransactionReceipt."""
    if sample_size <= 0:
        return {"requested": 0, "checked": 0, "matched": 0, "mismatched": 0, "rpc_unavailable": 0}

    candidates = sorted(
        addr
        for addr, rec in cache.items()
        if rec.get("status") == "ok" and rec.get("block_number") is not None and rec.get("tx_hash")
    )
    if not candidates:
        return {"requested": sample_size, "checked": 0, "matched": 0, "mismatched": 0, "rpc_unavailable": 0}

    rng = random.Random(seed)
    chosen = rng.sample(candidates, k=min(sample_size, len(candidates)))
    tx_hashes = [str(cache[a]["tx_hash"]) for a in chosen]
    resolved = _resolve_receipts_and_timestamps(session, tx_hashes, need_timestamp=False)

    matched = 0
    mismatched = 0
    rpc_unavailable = 0
    mismatch_examples: list[dict[str, Any]] = []
    for addr in chosen:
        txh = str(cache[addr]["tx_hash"]).lower()
        cached_bn = int(cache[addr]["block_number"])
        if txh not in resolved or resolved[txh][0] is None:
            rpc_unavailable += 1
            continue
        rpc_bn = int(resolved[txh][0])
        if rpc_bn == cached_bn:
            matched += 1
        else:
            mismatched += 1
            if len(mismatch_examples) < 10:
                mismatch_examples.append(
                    {"address": addr, "tx_hash": txh, "cached_block": cached_bn, "rpc_block": rpc_bn}
                )

    checked = matched + mismatched
    return {
        "requested": int(sample_size),
        "seed": int(seed),
        "checked": int(checked),
        "matched": int(matched),
        "mismatched": int(mismatched),
        "rpc_unavailable": int(rpc_unavailable),
        "match_rate_pct": (100.0 * matched / checked) if checked else 0.0,
        "mismatch_examples": mismatch_examples,
    }


def build_audit_summary(
    df_contracts: Any,
    cache: dict[str, dict[str, Any]],
    cache_path: Path,
    *,
    rpc_cross_check: dict[str, Any],
    is_partial_pilot: bool,
) -> dict[str, Any]:
    """Compute coverage, temporal range, yearly/quarterly Ponzi breakdown, and cache SHA-256."""
    total = int(len(df_contracts))
    source_counts: Counter[str] = Counter()
    missing_records: list[dict[str, Any]] = []
    block_numbers: list[int] = []
    timestamps: list[int] = []
    by_year: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "ponzi": 0, "non_ponzi": 0})
    ponzi_by_quarter: Counter[str] = Counter()

    for addr_raw, lbl_raw, sid in zip(df_contracts["address"], df_contracts["label"], df_contracts["sample_id"]):
        addr = str(addr_raw).strip().lower()
        lbl = int(lbl_raw)
        rec = cache.get(addr)
        if rec and rec.get("status") == "ok" and rec.get("block_number") is not None:
            bn = int(rec["block_number"])
            block_numbers.append(bn)
            source_counts[str(rec.get("source", "unknown"))] += 1
            ts = _parse_int_field(rec.get("timestamp"))
            if ts is not None and ts > 0:
                timestamps.append(ts)
                dt = datetime.fromtimestamp(ts, tz=timezone.utc)
                yr_key = str(dt.year)
                q_key = f"{dt.year}-Q{((dt.month - 1) // 3) + 1}"
                by_year[yr_key]["total"] += 1
                if lbl == 1:
                    by_year[yr_key]["ponzi"] += 1
                    ponzi_by_quarter[q_key] += 1
                else:
                    by_year[yr_key]["non_ponzi"] += 1
        else:
            source_counts["missing"] += 1
            missing_records.append({"sample_id": str(sid), "address": addr, "label": lbl})

    covered = len(block_numbers)
    cache_sha256 = hashlib.sha256(cache_path.read_bytes()).hexdigest() if cache_path.exists() else None
    ts_min = min(timestamps) if timestamps else None
    ts_max = max(timestamps) if timestamps else None

    return {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "is_partial_pilot": bool(is_partial_pilot),
        "total_contracts": total,
        "covered_count": int(covered),
        "missing_count": int(total - covered),
        "coverage_pct": (100.0 * covered / total) if total else 0.0,
        "source_breakdown": dict(sorted(source_counts.items())),
        "block_number_min": min(block_numbers) if block_numbers else None,
        "block_number_max": max(block_numbers) if block_numbers else None,
        "timestamp_min": ts_min,
        "timestamp_max": ts_max,
        "timestamp_min_utc": datetime.fromtimestamp(ts_min, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if ts_min
        else None,
        "timestamp_max_utc": datetime.fromtimestamp(ts_max, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        if ts_max
        else None,
        "contracts_by_year": dict(sorted(by_year.items())),
        "ponzi_by_quarter": dict(sorted(ponzi_by_quarter.items())),
        "missing_addresses": missing_records[:100],
        "missing_addresses_truncated": len(missing_records) > 100,
        "rpc_cross_check": rpc_cross_check,
        "cache_path": str(cache_path.relative_to(REPO_ROOT)).replace("\\", "/"),
        "cache_sha256": cache_sha256,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch contract creation blocks via Etherscan API V2.")
    parser.add_argument("--limit", type=int, default=None, help="Fetch at most N uncached addresses (pilot mode).")
    parser.add_argument(
        "--verify-sample",
        type=int,
        default=0,
        help="Cross-check K cached contracts against Mainnet JSON-RPC eth_getTransactionReceipt.",
    )
    parser.add_argument("--delay", type=float, default=0.42, help="Minimum delay in seconds between Etherscan calls.")
    parser.add_argument("--retry-missing", action="store_true", help="Retry addresses previously marked missing.")
    parser.add_argument("--skip-fetch", action="store_true", help="Only run verification/audit on existing cache.")
    parser.add_argument(
        "--cache-path",
        type=Path,
        default=REPO_ROOT / "data" / "raw" / "creation_blocks_cache.json",
    )
    parser.add_argument(
        "--audit-path",
        type=Path,
        default=REPO_ROOT / "results" / "logs" / "creation_blocks_audit.json",
    )
    args = parser.parse_args()

    load_dotenv(REPO_ROOT / ".env", override=False)
    api_key = os.environ.get("ETHERSCAN_API_KEY", "").strip()

    df_contracts = read_parquet(REPO_ROOT / "data" / "processed" / "contracts.parquet")
    all_addrs = [str(a).strip().lower() for a in df_contracts["address"]]

    cache_path = args.cache_path.resolve()
    cache = _load_cache(cache_path)

    if not args.skip_fetch and not api_key:
        raise RuntimeError("ETHERSCAN_API_KEY is missing from environment / .env.")

    session = requests.Session()
    session.headers.update({"User-Agent": "x-spide-g-course-project/2.0"})

    todo = [
        a
        for a in all_addrs
        if a not in cache
        or cache[a].get("status") not in ("ok", "missing")
        or (args.retry_missing and cache[a].get("status") == "missing")
    ]
    if args.limit is not None:
        todo = todo[: max(0, int(args.limit))]

    print(
        f"Creation-block cache loaded: {len(cache)}/{len(all_addrs)} entries; "
        f"pending fetch={len(todo)} (limit={args.limit})",
        flush=True,
    )

    last_req_ts = [0.0]
    fallback_candidates: list[str] = []
    auth_abort_reason: str | None = None

    try:
        if not args.skip_fetch and todo:
            total_batches = (len(todo) + ETHERSCAN_BATCH_SIZE - 1) // ETHERSCAN_BATCH_SIZE
            for b_idx, start in enumerate(range(0, len(todo), ETHERSCAN_BATCH_SIZE), start=1):
                batch = todo[start : start + ETHERSCAN_BATCH_SIZE]
                parsed, err = _fetch_etherscan_batch(
                    session,
                    batch,
                    api_key,
                    last_req_ts=last_req_ts,
                    min_delay=max(0.40, float(args.delay)),
                )
                if err and err.startswith("AUTH_OR_PLAN_ERROR"):
                    auth_abort_reason = err
                    print(f"[ABORT] Etherscan API V2 rejected request: {err}", flush=True)
                    fallback_candidates.extend(todo[start:])
                    break
                if err:
                    print(f"[WARN] Batch {b_idx}/{total_batches}: {err}", flush=True)

                # If Etherscan returned tx_hash without block_number, resolve via Mainnet RPC.
                need_rpc = [
                    rec["tx_hash"]
                    for rec in parsed.values()
                    if rec.get("block_number") is None and rec.get("tx_hash")
                ]
                if need_rpc:
                    resolved = _resolve_receipts_and_timestamps(session, need_rpc, need_timestamp=True)
                    for rec in parsed.values():
                        txh = rec.get("tx_hash")
                        if rec.get("block_number") is None and txh in resolved:
                            bn, ts = resolved[txh]
                            if bn is not None:
                                rec["block_number"] = bn
                                if rec.get("timestamp") is None and ts is not None:
                                    rec["timestamp"] = ts
                                rec["status"] = "ok"

                for addr in batch:
                    rec = parsed.get(addr)
                    if rec and rec.get("block_number") is not None:
                        cache[addr] = rec
                    else:
                        fallback_candidates.append(addr)

                if b_idx % CHECKPOINT_EVERY_BATCHES == 0 or b_idx == total_batches:
                    _atomic_write_json(cache_path, cache)
                    ok_now = sum(1 for a in all_addrs if cache.get(a, {}).get("status") == "ok")
                    print(
                        f"[Checkpoint] batch {b_idx}/{total_batches} | cached ok={ok_now}/{len(all_addrs)} | "
                        f"pending_fallback={len(fallback_candidates)}",
                        flush=True,
                    )

            # Resolve any Etherscan misses via Blockscout fallback (skip mass fallback if auth aborted)
            if fallback_candidates and not auth_abort_reason:
                print(
                    f"Running Blockscout fallback for {len(fallback_candidates)} unresolved addresses...",
                    flush=True,
                )
                bs_found = _fetch_blockscout_fallback(session, fallback_candidates)
                for addr in fallback_candidates:
                    rec = bs_found.get(addr)
                    if rec and rec.get("block_number") is not None:
                        cache[addr] = rec
                    else:
                        cache[addr] = {
                            "block_number": None,
                            "timestamp": None,
                            "creator": None,
                            "factory": None,
                            "tx_hash": None,
                            "source": "none",
                            "status": "missing",
                        }
                _atomic_write_json(cache_path, cache)

            # Fill missing timestamps for any ok records via RPC if needed
            missing_ts_hashes = [
                rec["tx_hash"]
                for a in todo
                if (rec := cache.get(a)) is not None
                and rec.get("status") == "ok"
                and rec.get("timestamp") is None
                and rec.get("tx_hash")
            ]
            if missing_ts_hashes:
                resolved_ts = _resolve_receipts_and_timestamps(session, missing_ts_hashes, need_timestamp=True)
                for a in todo:
                    rec = cache.get(a)
                    if rec and rec.get("status") == "ok" and rec.get("timestamp") is None:
                        txh = rec.get("tx_hash")
                        if txh in resolved_ts and resolved_ts[txh][1] is not None:
                            rec["timestamp"] = resolved_ts[txh][1]
                _atomic_write_json(cache_path, cache)
    finally:
        if cache:
            _atomic_write_json(cache_path, cache)

    if auth_abort_reason:
        raise SystemExit(2)

    rpc_check = verify_sample_via_rpc(session, cache, int(args.verify_sample))
    audit = build_audit_summary(
        df_contracts,
        cache,
        cache_path,
        rpc_cross_check=rpc_check,
        is_partial_pilot=(args.limit is not None),
    )
    _atomic_write_json(args.audit_path.resolve(), audit, indent=2)

    print(
        f"Summary: covered={audit['covered_count']}/{audit['total_contracts']} "
        f"({audit['coverage_pct']:.2f}%), blocks=[{audit['block_number_min']}, {audit['block_number_max']}], "
        f"sources={audit['source_breakdown']}, rpc_check={rpc_check}",
        flush=True,
    )


if __name__ == "__main__":
    main()
