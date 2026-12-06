"""Unit tests for Phase 1: curated DeFi vault catalog and deterministic risk translator."""

from __future__ import annotations

import pytest

from src.evidence.inference import (
    analyze_custom_bytecode,
    analyze_dataset_sample,
    load_baseline_model,
    load_s_code_catalog,
)
from src.firewall_api import (
    LEDGER_OPCODES,
    build_vault_catalog,
    decide_verdict,
    evaluate_firewall_decision,
    get_vault_by_id,
    normalize_onchain_status,
)


@pytest.fixture(scope="module")
def baseline_model():
    return load_baseline_model()


@pytest.fixture(scope="module")
def s_code_df():
    return load_s_code_catalog()


@pytest.fixture(scope="module")
def vault_catalog(s_code_df):
    return build_vault_catalog(s_code_df)


def test_vault_catalog_integrity_and_holdout_mix(vault_catalog) -> None:
    assert len(vault_catalog) == 8
    assert len({v.vault_id for v in vault_catalog}) == 8
    assert len({v.sample_id for v in vault_catalog}) == 8
    assert len({v.subject_address for v in vault_catalog}) == 8
    assert len({v.code_hash for v in vault_catalog}) == 8

    ponzi_count = sum(1 for v in vault_catalog if v.ground_truth_label == 1)
    clean_count = sum(1 for v in vault_catalog if v.ground_truth_label == 0)
    assert ponzi_count == 4
    assert clean_count == 4

    canonical = get_vault_by_id(vault_catalog, "xspide_00439")
    assert canonical.subject_address == "0x2c2e3baa2191cf325a28a01ff42340f2ae677572"
    assert canonical.ground_truth_label == 1
    assert canonical.is_simulated_dapp_skin is True
    assert canonical.bytecode_len_bytes > 0

    holdout_vaults = [v for v in vault_catalog if v.sample_id != "xspide_00439"]
    assert len(holdout_vaults) == 7
    assert all(v.in_holdout_split for v in holdout_vaults)

    by_addr = get_vault_by_id(vault_catalog, canonical.subject_address.upper())
    by_vid = get_vault_by_id(vault_catalog, canonical.vault_id)
    assert by_addr == canonical
    assert by_vid == canonical

    pub_no_hex = canonical.to_public_dict()
    assert "stripped_bytecode_hex" not in pub_no_hex
    pub_with_hex = canonical.to_public_dict(include_bytecode=True)
    assert pub_with_hex["stripped_bytecode_hex"] == canonical.stripped_bytecode_hex

    with pytest.raises(KeyError):
        get_vault_by_id(vault_catalog, "nonexistent-vault-id")


def test_canonical_xspide_00439_block_loop_and_shap_fidelity(baseline_model, s_code_df) -> None:
    analysis = analyze_dataset_sample(s_code_df, baseline_model, "xspide_00439")
    assert abs(analysis.score - 0.998390) < 1e-5
    assert abs(analysis.threshold - 0.256746) < 1e-5
    assert analysis.gsem_features["has_loop_with_call"] == 1.0
    assert analysis.gsem_features["path_callvalue_to_call"] == 1.0

    eval1 = evaluate_firewall_decision(analysis)
    eval2 = evaluate_firewall_decision(analysis)
    assert eval1.to_dict() == eval2.to_dict()

    assert eval1.verdict == "BLOCK"
    assert eval1.risk_level == "CRITICAL"
    assert eval1.account_features_imputed is False

    alerts_by_code = {alert.code: alert for alert in eval1.alerts}
    assert "CFG_LOOP_WITH_CALL" in alerts_by_code
    assert "CFG_CALLVALUE_TO_CALL" in alerts_by_code
    assert "SHAP_LEDGER_OPCODES" in alerts_by_code

    loop_alert = alerts_by_code["CFG_LOOP_WITH_CALL"]
    assert loop_alert.severity == "CRITICAL"
    assert loop_alert.source == "CFG Flow"
    assert "vòng lặp" in loop_alert.message and "CALL" in loop_alert.message

    cv_alert = alerts_by_code["CFG_CALLVALUE_TO_CALL"]
    assert cv_alert.severity == "CRITICAL"
    assert "CALLVALUE" in cv_alert.message and "CALL" in cv_alert.message

    shap_alert = alerts_by_code["SHAP_LEDGER_OPCODES"]
    assert shap_alert.severity == "CRITICAL"
    assert shap_alert.source == "SHAP Driver"
    expected_ledger = sorted(
        (
            item
            for item in analysis.shap_top_k
            if item["feature"] in LEDGER_OPCODES and float(item["shap_value"]) >= 0.25
        ),
        key=lambda item: (-float(item["shap_value"]), item["feature"]),
    )
    assert expected_ledger
    assert shap_alert.evidence["features"] == expected_ledger


def test_holdout_ponzi_and_clean_vault_diversity(baseline_model, s_code_df) -> None:
    sd_ponzi = analyze_dataset_sample(s_code_df, baseline_model, "xspide_07401")
    sd_eval = evaluate_firewall_decision(sd_ponzi)
    assert sd_eval.verdict == "BLOCK"
    sd_codes = {a.code for a in sd_eval.alerts}
    assert "CFG_SELFDESTRUCT" in sd_codes

    loop_ponzi = analyze_dataset_sample(s_code_df, baseline_model, "xspide_05760")
    loop_eval = evaluate_firewall_decision(loop_ponzi)
    assert loop_eval.verdict == "BLOCK"
    assert "CFG_LOOP_WITH_CALL" in {a.code for a in loop_eval.alerts}

    for clean_id in ("xspide_03506", "xspide_01156"):
        clean_res = analyze_dataset_sample(s_code_df, baseline_model, clean_id)
        clean_eval = evaluate_firewall_decision(clean_res)
        assert clean_eval.verdict == "ALLOW"
        assert clean_eval.risk_level == "SAFE"
        assert all(a.severity != "CRITICAL" for a in clean_eval.alerts)
        clean_codes = {a.code for a in clean_eval.alerts}
        assert "ML_LOW_RISK" in clean_codes
        assert "SHAP_BENIGN_PROFILE" in clean_codes


def test_firewall_policy_matrix_and_onchain_overrides(baseline_model, s_code_df) -> None:
    clean_res = analyze_dataset_sample(s_code_df, baseline_model, "xspide_03506")
    assert clean_res.score < clean_res.threshold

    assert evaluate_firewall_decision(clean_res, onchain_status=None).verdict == "ALLOW"
    assert evaluate_firewall_decision(clean_res, onchain_status="Open").verdict == "WARN"
    assert evaluate_firewall_decision(clean_res, onchain_status=0).verdict == "WARN"
    assert evaluate_firewall_decision(clean_res, onchain_status="Disputed").verdict == "WARN"
    assert evaluate_firewall_decision(clean_res, onchain_status=3).verdict == "WARN"
    assert evaluate_firewall_decision(clean_res, onchain_status="Rejected").verdict == "ALLOW"
    assert evaluate_firewall_decision(clean_res, onchain_status=2).verdict == "ALLOW"

    approved_eval = evaluate_firewall_decision(clean_res, onchain_status="Approved")
    assert approved_eval.verdict == "BLOCK"
    assert approved_eval.risk_level == "CRITICAL"
    assert approved_eval.alerts[0].code == "ONCHAIN_APPROVED"

    case_eval = evaluate_firewall_decision(
        clean_res,
        onchain_case={
            "exists": True,
            "case_id": "0x" + ("11" * 32),
            "status": 1,
            "approve_count": 2,
            "required_threshold": 2,
        },
    )
    assert case_eval.verdict == "BLOCK"
    assert case_eval.onchain_status == "Approved"
    assert case_eval.alerts[0].evidence["approve_count"] == 2
    assert case_eval.alerts[0].evidence["required_threshold"] == 2

    nonexistent_case_eval = evaluate_firewall_decision(
        clean_res,
        onchain_case={"exists": False, "status": 1},
    )
    assert nonexistent_case_eval.verdict == "ALLOW"
    assert nonexistent_case_eval.onchain_status is None

    with pytest.raises(ValueError):
        normalize_onchain_status("InvalidStatus")


def test_imputed_custom_bytecode_transparency_and_near_threshold_rules(
    baseline_model, s_code_df
) -> None:
    ponzi_res = analyze_dataset_sample(s_code_df, baseline_model, "xspide_00439")
    custom_res = analyze_custom_bytecode(
        "0x000000000000000000000000000000000000cafe",
        ponzi_res.stripped_bytecode_hex,
        baseline_model,
    )
    assert custom_res.account_features_imputed is True
    custom_eval = evaluate_firewall_decision(custom_res)
    imputed_alerts = [a for a in custom_eval.alerts if a.code == "IMPUTED_ACCOUNT_FEATURES"]
    assert len(imputed_alerts) == 1
    assert imputed_alerts[0].severity == "WARNING"
    assert imputed_alerts[0].source == "Data Transparency"
    assert "23" in imputed_alerts[0].message and "0.0" in imputed_alerts[0].message

    thr = baseline_model.threshold
    assert decide_verdict(0.20, thr, account_features_imputed=True) == "WARN"
    assert decide_verdict(0.20, thr, account_features_imputed=False) == "ALLOW"
    assert decide_verdict(0.05, thr, account_features_imputed=True) == "ALLOW"
    assert decide_verdict(thr, thr, account_features_imputed=False) == "BLOCK"
