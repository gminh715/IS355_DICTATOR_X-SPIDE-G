"""End-to-end Phase 1 pipeline: manifest, schema audit, bytecode recovery, CBOR strip, clones, splits."""

from __future__ import annotations

import argparse
import io
import json
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from src.data.audit import audit_clone_groups, check_cross_dataset_overlap, compute_ks_bias_table, render_data_audit_md
from src.data.bytecode import parse_hex_bytecode, strip_cbor_metadata
from src.data.clones import cluster_clones
from src.data.download import run_download, verify_manifest
from src.data.parquet_io import read_parquet, write_parquet
from src.data.recovery import batch_eth_get_code, has_bigquery_credentials
from src.data.splits import (
    DEFAULT_SEEDS,
    generate_e0_random_splits,
    generate_grouped_cv_splits,
    generate_random_cv_splits,
    generate_temporal_holdout,
)

ADDR_RE = re.compile(r"^0x[0-9a-f]{40}$")


def _load_xspide_deployed_bytecodes(xspide_ds_dir: Path) -> dict[str, str]:
    depl_map: dict[str, str] = {}
    with zipfile.ZipFile(xspide_ds_dir / "depl_bytecode_list.zip") as zf:
        with zf.open("depl_bytecode_list.csv") as f:
            df_bc = pd.read_csv(f, dtype=str).fillna("")
    for addr, bc in zip(df_bc["address"], df_bc["depl_bytecode"]):
        norm = str(addr).strip().lower()
        val = str(bc).strip()
        if val and val.lower() not in {"0x", "nan", "none", "null"}:
            depl_map[norm] = val if val.startswith("0x") else "0x" + val
    return depl_map


def _summarize_csv_schema(path: Path, *, sep: str = ",", addr_col: str = "address", target_col: str = "target") -> dict[str, Any]:
    df = pd.read_csv(path, sep=sep)
    addrs = df[addr_col].astype(str).str.strip().str.lower()
    valid_addrs = addrs[addrs.str.match(ADDR_RE, na=False)]
    conflicts = 0
    ponzi = 0
    non_ponzi = 0
    if target_col in df.columns:
        lbl = pd.to_numeric(df[target_col], errors="coerce")
        ponzi = int((lbl == 1).sum())
        non_ponzi = int((lbl == 0).sum())
        conflicts = int((pd.DataFrame({"a": addrs, "y": lbl}).groupby("a")["y"].nunique() > 1).sum())
    return {
        "file": path.name,
        "rows": int(len(df)),
        "cols": int(df.shape[1]),
        "ponzi": ponzi,
        "non_ponzi": non_ponzi,
        "unique_valid_addrs": int(valid_addrs.nunique()),
        "label_conflicts": conflicts,
    }


def _load_creation_blocks_cache(raw_dir: Path) -> dict[str, int]:
    """Load address -> block_number from creation_blocks_cache.json if present."""
    cache_path = raw_dir / "creation_blocks_cache.json"
    if not cache_path.exists():
        return {}
    raw = json.loads(cache_path.read_text(encoding="utf-8"))
    out: dict[str, int] = {}
    if isinstance(raw, dict):
        for addr, rec in raw.items():
            if isinstance(rec, dict) and rec.get("status") == "ok" and rec.get("block_number") is not None:
                out[str(addr).strip().lower()] = int(rec["block_number"])
    return out


def _load_or_update_rpc_cache(cache_path: Path, addresses: list[str], *, skip_rpc: bool) -> dict[str, str]:
    cache: dict[str, str] = {}
    if cache_path.exists():
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
    if skip_rpc:
        return cache
    todo = [a for a in addresses if a not in cache]
    if todo:
        fetched = batch_eth_get_code(todo)
        cache.update(fetched)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, sort_keys=True), encoding="utf-8")
    return cache


def run_phase1(repo_root: Path, *, skip_rpc: bool = False) -> None:
    """Execute Phase 1 end-to-end and write manifest, Parquet, splits, and data_audit.md."""
    raw_dir = repo_root / "data" / "raw"
    xspide_dir = raw_dir / "x-spide"
    xspide_ds_dir = xspide_dir / "dataset"

    if not (repo_root / "data" / "manifest.json").exists():
        run_download(repo_root, force=False)
    verify_manifest(repo_root)

    import subprocess

    xspide_commit = subprocess.run(
        ["git", "-C", str(xspide_dir), "rev-parse", "HEAD"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()

    # 1.2 Schema & label audit
    schema_summary = [
        _summarize_csv_schema(xspide_ds_dir / "DS_deployed_bytecode.csv"),
        _summarize_csv_schema(xspide_ds_dir / "DS_full_bytecode.csv"),
        _summarize_csv_schema(xspide_ds_dir / "bytecode_opcode_8k.csv", sep=";"),
        _summarize_csv_schema(xspide_ds_dir / "address_without_byt.csv", target_col="__none__"),
    ]

    raw_df = pd.read_csv(xspide_ds_dir / "DS_deployed_bytecode.csv")
    addresses = raw_df["address"].astype(str).str.strip().str.lower()
    if not addresses.str.match(ADDR_RE).all():
        raise ValueError("Invalid Ethereum address format in DS_deployed_bytecode.csv")
    if addresses.duplicated().any():
        raise ValueError("Duplicate addresses found in DS_deployed_bytecode.csv")

    labels = pd.to_numeric(raw_df["target"], errors="raise").astype("int64")
    feature_df = raw_df.drop(columns=["address", "target"])
    sample_ids = pd.Series(
        [f"xspide_{i:05d}" for i in range(len(raw_df))],
        index=raw_df.index,
        name="sample_id",
    )
    df = pd.concat(
        [sample_ids, addresses.rename("address"), labels.rename("label"), feature_df],
        axis=1,
    )

    # 1.3 Priority bytecode recovery
    depl_map = _load_xspide_deployed_bytecodes(xspide_ds_dir)
    missing_from_repo = [a for a in df["address"] if a not in depl_map]

    rpc_cache_path = raw_dir / "rpc_cache.json"
    df_8k = pd.read_csv(xspide_ds_dir / "bytecode_opcode_8k.csv", sep=";")
    df_8k["address"] = df_8k["address"].astype(str).str.strip().str.lower()
    df_8k["label"] = pd.to_numeric(df_8k["target"], errors="raise").astype("int64")

    # Also gather Unica disjoint addresses + Ponzi sample + 8k missing for RPC check
    ponzi_addrs = df.loc[df["label"] == 1, "address"].tolist()
    nonponzi_sample = df.loc[df["label"] == 0, "address"].sample(n=len(ponzi_addrs), random_state=42).tolist()
    missing_8k_addrs = [a for a in df_8k["address"] if a not in depl_map]

    unica_addrs: list[str] = []
    with (raw_dir / "unica" / "ponzi-addresses.csv").open("r", encoding="utf-8", errors="replace") as f:
        for line in f:
            part = line.split(",")[0].strip().lower()
            if part.startswith("0x") and len(part) == 42:
                unica_addrs.append(part)
    x_addr_set = set(df["address"])
    unica_disjoint = [a for a in sorted(set(unica_addrs)) if a not in x_addr_set]

    rpc_targets = sorted(set(missing_from_repo + ponzi_addrs + nonponzi_sample + missing_8k_addrs + unica_disjoint))
    rpc_cache = _load_or_update_rpc_cache(rpc_cache_path, rpc_targets, skip_rpc=skip_rpc)

    bq_available = has_bigquery_credentials()
    bytecode_hex_list: list[str] = []
    bytecode_source_list: list[str] = []
    for addr in df["address"]:
        if addr in depl_map:
            bytecode_hex_list.append(depl_map[addr])
            bytecode_source_list.append("xspide_repo")
        elif addr in rpc_cache and rpc_cache[addr] not in ("", "0x", "rpc_error"):
            bytecode_hex_list.append(rpc_cache[addr])
            bytecode_source_list.append("rpc_latest")
        else:
            bytecode_hex_list.append("")
            bytecode_source_list.append("missing")

    # 1.4 CBOR metadata stripping & keccak256
    stripped_hex_list: list[str] = []
    stripped_bytes_list: list[bytes] = []
    meta_status_list: list[str] = []
    code_hash_list: list[str | None] = []
    for hx in bytecode_hex_list:
        raw = parse_hex_bytecode(hx)
        st = strip_cbor_metadata(raw)
        stripped_bytes_list.append(st.stripped_bytes)
        stripped_hex_list.append("0x" + st.stripped_bytes.hex() if st.stripped_bytes else "")
        meta_status_list.append(st.metadata_stripped)
        code_hash_list.append(st.code_hash)

    # 1.5 Two-level clone clustering
    clones = cluster_clones(code_hash_list, stripped_bytes_list)

    block_map = _load_creation_blocks_cache(raw_dir)
    block_series = pd.Series(
        [block_map.get(str(addr).strip().lower(), pd.NA) for addr in df["address"]],
        dtype="Int64",
    )

    extra_df = pd.DataFrame(
        {
            "bytecode_hex": pd.Series(bytecode_hex_list, dtype="object"),
            "stripped_bytecode_hex": pd.Series(stripped_hex_list, dtype="object"),
            "bytecode_source": pd.Series(bytecode_source_list, dtype="object"),
            "metadata_stripped": pd.Series(meta_status_list, dtype="object"),
            "code_hash": pd.Series(code_hash_list, dtype="object"),
            "group_exact": pd.Series(clones.group_exact, dtype="object"),
            "group_near": pd.Series(clones.group_near, dtype="object"),
            "block_number": block_series,
        },
        index=df.index,
    )
    df = pd.concat([df, extra_df], axis=1)

    # Save contracts.parquet (S_full / S_code)
    processed_path = repo_root / "data" / "processed" / "contracts.parquet"
    write_parquet(df, processed_path, index=False)

    # S_code subset
    df_code = df[df["bytecode_source"] != "missing"].copy().reset_index(drop=True)
    s_code_ponzi = int((df_code["label"] == 1).sum())
    r1_triggered = s_code_ponzi < 400

    # 1.7 Frozen splits
    splits_dir = repo_root / "splits"
    near_files = generate_grouped_cv_splits(
        df_code,
        group_col="group_near",
        split_prefix="S_code_group_near",
        out_dir=splits_dir,
        n_splits=5,
        seeds=DEFAULT_SEEDS,
    )
    exact_files = generate_grouped_cv_splits(
        df_code,
        group_col="group_exact",
        split_prefix="S_code_group_exact",
        out_dir=splits_dir,
        n_splits=5,
        seeds=DEFAULT_SEEDS,
    )
    random_5x5_files = generate_random_cv_splits(
        df_code,
        split_prefix="S_code_random",
        out_dir=splits_dir,
        n_splits=5,
        seeds=DEFAULT_SEEDS,
    )
    e0_files = generate_e0_random_splits(df, out_dir=splits_dir, n_splits=5, seed=42)
    temporal_fp = generate_temporal_holdout(df_code, out_dir=splits_dir)

    splits_summary = [
        f"`S_code_group_near_seed{{42..46}}_fold{{0..4}}.json`: **{len(near_files)}** files (`StratifiedGroupKFold(5)` × 5 repeats on `group_near`, `|S_code|={len(df_code)}`).",
        f"`S_code_group_exact_seed{{42..46}}_fold{{0..4}}.json`: **{len(exact_files)}** files (for sensitivity analysis `S1`).",
        f"`S_code_random_seed{{42..46}}_fold{{0..4}}.json`: **{len(random_5x5_files)}** files (`StratifiedKFold(5)` × 5 repeats for matched-budget random baseline `E1_S0_random_5x5`).",
        f"`S_full_E0_random_seed42_fold{{0..4}}.json`: **{len(e0_files)}** files (for `E0` paper-style random baseline reference only, `|S_full|={len(df)}`).",
        (
            f"`{temporal_fp.name}` generated for `S3`."
            if temporal_fp
            else f"`S_code_temporal_holdout.json` (`S3`): **not generated** — `block_number` is absent in X-SPIDE CSV/archives and Google BigQuery credentials (`bq_available={bq_available}`) are not configured locally."
        ),
    ]

    # Audit aggregations
    coverage_table = []
    for lbl, name in ((1, "Ponzi (`1`)"), (0, "non-Ponzi (`0`)")):
        sub_full = df[df["label"] == lbl]
        sub_code = df_code[df_code["label"] == lbl]
        coverage_table.append(
            {
                "class_name": name,
                "s_full": int(len(sub_full)),
                "s_code": int(len(sub_code)),
                "coverage_pct": (len(sub_code) / len(sub_full) * 100.0) if len(sub_full) else 0.0,
                "xspide_repo": int((sub_full["bytecode_source"] == "xspide_repo").sum()),
                "rpc_latest": int((sub_full["bytecode_source"] == "rpc_latest").sum()),
                "missing": int((sub_full["bytecode_source"] == "missing").sum()),
            }
        )

    live_rpc_audit = None
    if rpc_cache:
        p_checked = [a for a in ponzi_addrs if a in rpc_cache]
        np_checked = [a for a in nonponzi_sample if a in rpc_cache]
        p_0x = sum(1 for a in p_checked if rpc_cache[a] == "0x")
        np_0x = sum(1 for a in np_checked if rpc_cache[a] == "0x")
        m8k_df = df_8k[df_8k["address"].isin(missing_8k_addrs)]
        m8k_alive = sum(
            1
            for a in missing_8k_addrs
            if rpc_cache.get(a, "0x") not in ("0x", "rpc_error", "")
        )
        live_rpc_audit = {
            "ponzi_checked": len(p_checked),
            "ponzi_alive": len(p_checked) - p_0x,
            "ponzi_0x_pct": (p_0x / len(p_checked) * 100.0) if p_checked else 0.0,
            "nonponzi_checked": len(np_checked),
            "nonponzi_alive": len(np_checked) - np_0x,
            "nonponzi_0x_pct": (np_0x / len(np_checked) * 100.0) if np_checked else 0.0,
            "missing_8k_total": int(len(m8k_df)),
            "missing_8k_ponzi": int((m8k_df["label"] == 1).sum()),
            "missing_8k_nonponzi": int((m8k_df["label"] == 0).sum()),
            "missing_8k_rpc_alive": m8k_alive,
        }

    kept_mask = df_8k["address"].isin(x_addr_set)
    ks_8k = compute_ks_bias_table(df_8k, kept_mask, ~kept_mask)

    metadata_counts: dict[str, dict[str, int]] = {}
    for status in ("true", "false", "none"):
        sub = df[df["metadata_stripped"] == status]
        metadata_counts[status] = {
            "total": int(len(sub)),
            "ponzi": int((sub["label"] == 1).sum()),
            "non_ponzi": int((sub["label"] == 0).sum()),
        }

    clones_exact = audit_clone_groups(df_code, "group_exact")
    clones_near = audit_clone_groups(df_code, "group_near")
    overlap = check_cross_dataset_overlap(df_code, raw_dir, rpc_code_map=rpc_cache)

    audit_payload = {
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "xspide_commit": xspide_commit,
        "s_code_ponzi": s_code_ponzi,
        "r1_triggered": r1_triggered,
        "schema_summary": schema_summary,
        "coverage_table": coverage_table,
        "live_rpc_audit": live_rpc_audit,
        "ks_8k_kept_vs_dropped": ks_8k,
        "metadata_counts": metadata_counts,
        "clones_exact": clones_exact,
        "clones_near": clones_near,
        "overlap": overlap,
        "splits_summary": splits_summary,
    }

    report_path = repo_root / "doc" / "reports" / "data_audit.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(render_data_audit_md(audit_payload, df_code), encoding="utf-8")

    # Save the machine-readable audit JSON with empirical outputs for traceability
    (repo_root / "results" / "data_audit_summary.json").write_text(
        json.dumps(audit_payload, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Phase 1 pipeline completed: |S_code|={len(df_code)} (Ponzi={s_code_ponzi}), report={report_path}")


def run_temporal_only(repo_root: Path) -> Path:
    """Update only block_number in contracts.parquet and freeze S_code_temporal_holdout.json without touching CV splits."""
    processed_path = repo_root / "data" / "processed" / "contracts.parquet"
    if not processed_path.exists():
        raise FileNotFoundError(f"Missing processed contracts parquet: {processed_path}")
    cache_path = repo_root / "data" / "raw" / "creation_blocks_cache.json"
    if not cache_path.exists():
        raise FileNotFoundError(f"Missing creation blocks cache: {cache_path}")

    block_map = _load_creation_blocks_cache(repo_root / "data" / "raw")
    df = read_parquet(processed_path)
    df["block_number"] = pd.Series(
        [block_map.get(str(addr).strip().lower(), pd.NA) for addr in df["address"]],
        index=df.index,
        dtype="Int64",
    )
    write_parquet(df, processed_path, index=False)

    df_code = df[df["bytecode_source"] != "missing"].copy().reset_index(drop=True)
    temporal_fp = generate_temporal_holdout(df_code, out_dir=repo_root / "splits")
    if temporal_fp is None:
        raise RuntimeError("Failed to generate S_code_temporal_holdout.json (insufficient block_number coverage or positives).")

    payload = json.loads(temporal_fp.read_text(encoding="utf-8"))
    print(
        f"Temporal holdout generated: {temporal_fp.name} | coverage={payload['coverage_rows']}/{payload['total_rows']} | "
        f"cutoff_block={payload['cutoff_block']} | n_train={payload['n_train']} (pos={payload['train_pos']}) | "
        f"n_test={payload['n_test']} (pos={payload['test_pos']}, rate={payload['test_pos_rate']:.4f}) | "
        f"near_overlap={payload['test_near_overlap_count']} | near_isolated={payload['test_near_isolated_count']} "
        f"(pos={payload['test_near_isolated_pos']})",
        flush=True,
    )
    return temporal_fp


def refresh_data_audit(repo_root: Path) -> None:
    """Refresh results/data_audit_summary.json and doc/reports/data_audit.md without touching parquet or splits."""
    processed_path = repo_root / "data" / "processed" / "contracts.parquet"
    audit_json_path = repo_root / "results" / "data_audit_summary.json"
    if not processed_path.exists():
        raise FileNotFoundError(f"Missing processed contracts parquet: {processed_path}")
    if not audit_json_path.exists():
        raise FileNotFoundError(f"Missing existing audit summary: {audit_json_path}")

    audit_payload = json.loads(audit_json_path.read_text(encoding="utf-8"))
    df = read_parquet(processed_path)
    df_code = df[df["bytecode_source"] != "missing"].copy().reset_index(drop=True)

    audit_payload["clones_exact"] = audit_clone_groups(df_code, "group_exact")
    audit_payload["clones_near"] = audit_clone_groups(df_code, "group_near")

    blocks_audit_path = repo_root / "results" / "logs" / "creation_blocks_audit.json"
    if blocks_audit_path.exists():
        bnc = json.loads(blocks_audit_path.read_text(encoding="utf-8"))
        audit_payload["block_number_coverage"] = {
            "total_contracts": int(bnc["total_contracts"]),
            "covered_count": int(bnc["covered_count"]),
            "missing_count": int(bnc["missing_count"]),
            "coverage_pct": float(bnc["coverage_pct"]),
            "block_number_min": int(bnc["block_number_min"]),
            "block_number_max": int(bnc["block_number_max"]),
            "timestamp_min_utc": str(bnc["timestamp_min_utc"]),
            "timestamp_max_utc": str(bnc["timestamp_max_utc"]),
            "rpc_cross_check": bnc.get("rpc_cross_check", {}),
        }

    splits_dir = repo_root / "splits"
    near_count = len(list(splits_dir.glob("S_code_group_near_seed*_fold*.json")))
    exact_count = len(list(splits_dir.glob("S_code_group_exact_seed*_fold*.json")))
    random_count = len(list(splits_dir.glob("S_code_random_seed*_fold*.json")))
    e0_count = len(list(splits_dir.glob("S_full_E0_random_seed*_fold*.json")))

    temporal_path = splits_dir / "S_code_temporal_holdout.json"
    if temporal_path.exists():
        th = json.loads(temporal_path.read_text(encoding="utf-8"))
        audit_payload["temporal_holdout"] = {
            "split_name": str(th["split_name"]),
            "cutoff_block": int(th["cutoff_block"]),
            "coverage_rows": int(th["coverage_rows"]),
            "total_rows": int(th["total_rows"]),
            "n_train": int(th["n_train"]),
            "train_pos": int(th["train_pos"]),
            "n_test": int(th["n_test"]),
            "test_pos": int(th["test_pos"]),
            "test_pos_rate": float(th["test_pos_rate"]),
            "train_block_min": int(th["train_block_min"]),
            "train_block_max": int(th["train_block_max"]),
            "test_block_min": int(th["test_block_min"]),
            "test_block_max": int(th["test_block_max"]),
            "test_near_overlap_count": int(th["test_near_overlap_count"]),
            "test_near_overlap_pos": int(th["test_near_overlap_pos"]),
            "test_near_isolated_count": int(th["test_near_isolated_count"]),
            "test_near_isolated_pos": int(th["test_near_isolated_pos"]),
        }
        s3_line = (
            f"`S_code_temporal_holdout.json` (`S3`): **generated** (`{th['coverage_rows']}/{th['total_rows']}` "
            f"= `{100.0 * th['coverage_rows'] / th['total_rows']:.1f}%` coverage, `cutoff_block={th['cutoff_block']:,}`, "
            f"`n_train={th['n_train']:,}` [`{th['train_pos']}` Ponzi], `n_test={th['n_test']:,}` "
            f"[`{th['test_pos']}` Ponzi, `{100.0 * th['test_pos_rate']:.2f}%`]; `{th['test_near_overlap_count']}` "
            f"cross-time `group_near` overlap / `{th['test_near_isolated_count']:,}` near-isolated [`{th['test_near_isolated_pos']}` Ponzi])."
        )
    else:
        s3_line = "`S_code_temporal_holdout.json` (`S3`): **not generated**."

    audit_payload["splits_summary"] = [
        f"`S_code_group_near_seed{{42..46}}_fold{{0..4}}.json`: **{near_count}** files (`StratifiedGroupKFold(5)` × 5 repeats on `group_near`, `|S_code|={len(df_code)}`).",
        f"`S_code_group_exact_seed{{42..46}}_fold{{0..4}}.json`: **{exact_count}** files (for sensitivity analysis `S1`).",
        f"`S_code_random_seed{{42..46}}_fold{{0..4}}.json`: **{random_count}** files (`StratifiedKFold(5)` × 5 repeats for matched-budget random baseline `E1_S0_random_5x5`).",
        f"`S_full_E0_random_seed42_fold{{0..4}}.json`: **{e0_count}** files (for `E0` paper-style random baseline reference only, `|S_full|={len(df)}`).",
        s3_line,
    ]
    audit_payload["generated_at_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    report_path = repo_root / "doc" / "reports" / "data_audit.md"
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(render_data_audit_md(audit_payload, df_code), encoding="utf-8")
    audit_json_path.write_text(json.dumps(audit_payload, indent=2) + "\n", encoding="utf-8")
    print(
        f"Refreshed data audit: exact_mixed={audit_payload['clones_exact']['mixed_label_groups_count']} "
        f"(exported={len(audit_payload['clones_exact']['mixed_label_groups'])}), "
        f"near_mixed={audit_payload['clones_near']['mixed_label_groups_count']} "
        f"(exported={len(audit_payload['clones_near']['mixed_label_groups'])})"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 1 data audit, clone grouping, and splitting.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--skip-rpc", action="store_true", help="Use cached RPC results only.")
    parser.add_argument(
        "--temporal-only",
        action="store_true",
        help="Update block_number in contracts.parquet and write S_code_temporal_holdout.json without touching 80 CV splits.",
    )
    parser.add_argument(
        "--audit-only",
        action="store_true",
        help="Refresh data_audit_summary.json and data_audit.md without modifying parquet or splits.",
    )
    args = parser.parse_args()
    if args.audit_only:
        refresh_data_audit(args.root)
        return
    if args.temporal_only:
        run_temporal_only(args.root)
        return
    run_phase1(args.root, skip_rpc=args.skip_rpc)


if __name__ == "__main__":
    main()
