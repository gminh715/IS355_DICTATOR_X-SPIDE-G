"""Deterministic rule-based risk translator and Firewall Policy engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from src.evidence.inference import RISK_DISCLAIMER, AnalysisResult

Verdict = Literal["BLOCK", "WARN", "ALLOW"]
Severity = Literal["CRITICAL", "WARNING", "SAFE"]
SignalSource = Literal["On-Chain Quorum", "CFG Flow", "SHAP Driver", "Data Transparency", "ML Score"]

NEAR_THRESHOLD_RATIO: float = 0.70
LEDGER_OPCODES: frozenset[str] = frozenset({"SLOAD", "SSTORE", "CALL", "CALLDATALOAD"})
LEDGER_SHAP_MIN: float = 0.25
OTHER_POS_SHAP_MIN: float = 0.35
PROTECTIVE_NEG_SHAP_MAX: float = -0.35

_STATUS_CODE_TO_LABEL: dict[int, str] = {
    0: "Open",
    1: "Approved",
    2: "Rejected",
    3: "Disputed",
}
_STATUS_TEXT_TO_LABEL: dict[str, str | None] = {
    "": None,
    "none": None,
    "unregistered": None,
    "open": "Open",
    "approved": "Approved",
    "rejected": "Rejected",
    "disputed": "Disputed",
}
_SEVERITY_RANK: dict[Severity, int] = {
    "CRITICAL": 0,
    "WARNING": 1,
    "SAFE": 2,
}


@dataclass(frozen=True)
class RiskAlert:
    """Single deterministic, evidence-backed security alert for end users."""

    code: str
    severity: Severity
    source: SignalSource
    title: str
    message: str
    evidence: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        """Serialize alert to a JSON-compatible dictionary."""
        return {
            "code": self.code,
            "severity": self.severity,
            "source": self.source,
            "title": self.title,
            "message": self.message,
            "evidence": self.evidence,
        }


@dataclass(frozen=True)
class FirewallEvaluation:
    """Complete Phase 1 Firewall Policy verdict and translated explanation."""

    verdict: Verdict
    risk_level: Severity
    score: float
    threshold: float
    score_pct: float
    threshold_pct: float
    onchain_status: str | None
    summary_title: str
    summary_message: str
    alerts: tuple[RiskAlert, ...]
    account_features_imputed: bool
    disclaimer: str

    def to_dict(self) -> dict[str, Any]:
        """Serialize full firewall evaluation to a JSON-compatible dictionary."""
        return {
            "verdict": self.verdict,
            "risk_level": self.risk_level,
            "score": self.score,
            "threshold": self.threshold,
            "score_pct": self.score_pct,
            "threshold_pct": self.threshold_pct,
            "onchain_status": self.onchain_status,
            "summary_title": self.summary_title,
            "summary_message": self.summary_message,
            "alerts": [alert.to_dict() for alert in self.alerts],
            "account_features_imputed": self.account_features_imputed,
            "disclaimer": self.disclaimer,
        }


def normalize_onchain_status(
    onchain_status: str | int | None,
    onchain_case: dict[str, Any] | None = None,
) -> str | None:
    """Normalize explicit status or on-chain case struct status into canonical label or None."""
    raw: str | int | None = onchain_status
    if raw is None and onchain_case is not None:
        if not bool(onchain_case.get("exists", True)):
            return None
        raw = onchain_case.get("status_label")
        if raw is None:
            raw = onchain_case.get("status")

    if raw is None:
        return None
    if isinstance(raw, bool):
        raise ValueError(f"Boolean is not a valid on-chain status: {raw!r}")
    if isinstance(raw, int):
        if raw not in _STATUS_CODE_TO_LABEL:
            raise ValueError(f"Unknown on-chain status code: {raw!r}")
        return _STATUS_CODE_TO_LABEL[raw]

    text = str(raw).strip().lower()
    if text in _STATUS_TEXT_TO_LABEL:
        return _STATUS_TEXT_TO_LABEL[text]
    if text.isdigit():
        return normalize_onchain_status(int(text))
    raise ValueError(f"Unknown on-chain status value: {raw!r}")


def decide_verdict(
    score: float,
    threshold: float,
    *,
    onchain_status: str | int | None = None,
    onchain_case: dict[str, Any] | None = None,
    account_features_imputed: bool = False,
    near_threshold_ratio: float = NEAR_THRESHOLD_RATIO,
) -> Verdict:
    """Apply the deterministic X-SPIDE-G Pre-Transaction Firewall Policy matrix."""
    norm_status = normalize_onchain_status(onchain_status, onchain_case)
    score_val = float(score)
    thr_val = float(threshold)

    if score_val >= thr_val or norm_status == "Approved":
        return "BLOCK"
    if norm_status in {"Open", "Disputed"}:
        return "WARN"
    if account_features_imputed and score_val >= thr_val * float(near_threshold_ratio):
        return "WARN"
    return "ALLOW"


def _build_onchain_alert(
    norm_status: str | None,
    score: float,
    threshold: float,
    onchain_case: dict[str, Any] | None,
) -> RiskAlert | None:
    if norm_status is None:
        return None

    evidence: dict[str, Any] = {"status": norm_status}
    if onchain_case:
        for key in ("case_id", "approve_count", "reject_count", "review_count", "required_threshold"):
            if key in onchain_case:
                evidence[key] = onchain_case[key]

    if norm_status == "Approved":
        approve_cnt = evidence.get("approve_count")
        req_thr = evidence.get("required_threshold")
        quorum_note = (
            f" ({approve_cnt}/{req_thr} Auditor xác nhận)"
            if approve_cnt is not None and req_thr is not None
            else ""
        )
        return RiskAlert(
            code="ONCHAIN_APPROVED",
            severity="CRITICAL",
            source="On-Chain Quorum",
            title="Đã bị Hội đồng On-Chain xác nhận rủi ro (Approved)",
            message=(
                f"Hợp đồng đã bị hội đồng k-of-n trên RiskAttestationRegistry xác nhận trạng thái Approved{quorum_note}."
            ),
            evidence=evidence,
        )
    if norm_status == "Open":
        return RiskAlert(
            code="ONCHAIN_OPEN",
            severity="WARNING",
            source="On-Chain Quorum",
            title="Hồ sơ đang chờ kiểm định trên chuỗi (Open)",
            message="Hợp đồng hiện có hồ sơ rủi ro trạng thái Open trên RiskAttestationRegistry và đang chờ đủ phiếu Quorum.",
            evidence=evidence,
        )
    if norm_status == "Disputed":
        return RiskAlert(
            code="ONCHAIN_DISPUTED",
            severity="WARNING",
            source="On-Chain Quorum",
            title="Hồ sơ đang có tranh chấp kiểm định (Disputed)",
            message="Các Auditor trên RiskAttestationRegistry đang có phiếu đánh giá trái chiều (Disputed) cho hợp đồng này.",
            evidence=evidence,
        )
    if norm_status == "Rejected":
        sev: Severity = "SAFE" if score < threshold else "WARNING"
        return RiskAlert(
            code="ONCHAIN_REJECTED",
            severity=sev,
            source="On-Chain Quorum",
            title="Hồ sơ khiếu nại trước đó đã bị bác bỏ (Rejected)",
            message="Hồ sơ rủi ro gần nhất trên RiskAttestationRegistry mang trạng thái Rejected bởi hội đồng Auditor.",
            evidence=evidence,
        )
    return None


def _build_cfg_alerts(gsem: dict[str, float], score: float, threshold: float) -> list[RiskAlert]:
    alerts: list[RiskAlert] = []
    above_thr = score >= threshold

    has_loop_with_call = float(gsem.get("has_loop_with_call", 0.0))
    if has_loop_with_call >= 1.0:
        n_loops_call = int(round(float(gsem.get("n_loops_with_call", 0.0))))
        n_cycles = int(round(float(gsem.get("n_scc_cycles", 0.0))))
        alerts.append(
            RiskAlert(
                code="CFG_LOOP_WITH_CALL",
                severity="CRITICAL",
                source="CFG Flow",
                title="Vòng lặp kèm chuyển tiền ngoại bộ (Loop + CALL)",
                message=(
                    "Phát hiện vòng lặp đi kèm lệnh chuyển tiền ngoại bộ (CALL) — "
                    "cấu trúc điển hình dùng để chia trả tiền nhà đầu tư sau cho người vào trước "
                    f"({n_loops_call} vòng lặp chứa CALL trong {n_cycles} chu trình CFG)."
                ),
                evidence={
                    "has_loop_with_call": 1,
                    "n_loops_with_call": n_loops_call,
                    "n_scc_cycles": n_cycles,
                },
            )
        )

    if float(gsem.get("path_callvalue_to_call", 0.0)) >= 1.0:
        alerts.append(
            RiskAlert(
                code="CFG_CALLVALUE_TO_CALL",
                severity="CRITICAL" if above_thr else "WARNING",
                source="CFG Flow",
                title="Luồng trực tiếp từ nạp tiền sang giải ngân (CALLVALUE → CALL)",
                message=(
                    "Tồn tại luồng điều khiển nối trực tiếp từ tiền nạp vào (CALLVALUE) "
                    "sang lệnh giải ngân (CALL)."
                ),
                evidence={
                    "path_callvalue_to_call": 1,
                    "call_block_ratio": round(float(gsem.get("call_block_ratio", 0.0)), 6),
                },
            )
        )

    if float(gsem.get("has_selfdestruct", 0.0)) >= 1.0:
        sd_reachable = float(gsem.get("selfdestruct_reachable", 0.0)) >= 1.0
        alerts.append(
            RiskAlert(
                code="CFG_SELFDESTRUCT",
                severity="CRITICAL" if (above_thr or sd_reachable) else "WARNING",
                source="CFG Flow",
                title="Chứa lệnh tự hủy hợp đồng (SELFDESTRUCT)",
                message=(
                    "Hợp đồng chứa mã lệnh tự hủy (SELFDESTRUCT), "
                    "có nguy cơ rút cạn thanh khoản và xóa mã nguồn."
                ),
                evidence={
                    "has_selfdestruct": 1,
                    "selfdestruct_reachable": int(sd_reachable),
                },
            )
        )

    return alerts


def _build_shap_alerts(
    shap_top_k: list[dict[str, str]],
    score: float,
    threshold: float,
    near_threshold_ratio: float,
) -> list[RiskAlert]:
    alerts: list[RiskAlert] = []
    above_thr = score >= threshold
    near_thr = score >= threshold * near_threshold_ratio

    ledger_entries = sorted(
        (
            entry
            for entry in shap_top_k
            if entry["feature"] in LEDGER_OPCODES and float(entry["shap_value"]) >= LEDGER_SHAP_MIN
        ),
        key=lambda item: (-float(item["shap_value"]), item["feature"]),
    )
    if ledger_entries:
        op_list = ", ".join(item["feature"] for item in ledger_entries)
        alerts.append(
            RiskAlert(
                code="SHAP_LEDGER_OPCODES",
                severity="CRITICAL" if above_thr else "WARNING",
                source="SHAP Driver",
                title="Mật độ opcode đọc/ghi sổ cái nhà đầu tư bất thường",
                message=(
                    f"Chỉ số SHAP dương lớn trên nhóm opcode lưu trữ/gọi hàm ({op_list}) cho thấy "
                    "mật độ đọc/ghi sổ cái nhà đầu tư và lệnh chuyển tiền bất thường so với hợp đồng chuẩn."
                ),
                evidence={"features": [dict(item) for item in ledger_entries]},
            )
        )

    other_pos_entries = sorted(
        (
            entry
            for entry in shap_top_k
            if entry["feature"] not in LEDGER_OPCODES and float(entry["shap_value"]) >= OTHER_POS_SHAP_MIN
        ),
        key=lambda item: (-float(item["shap_value"]), item["feature"]),
    )[:3]
    if other_pos_entries and (above_thr or near_thr):
        feat_list = ", ".join(item["feature"] for item in other_pos_entries)
        alerts.append(
            RiskAlert(
                code="SHAP_POSITIVE_DRIVERS",
                severity="WARNING",
                source="SHAP Driver",
                title="Các đặc trưng SHAP phụ trợ đẩy điểm rủi ro tăng",
                message=(
                    f"Các đặc trưng {feat_list} đóng góp giá trị SHAP dương đáng kể, "
                    "làm tăng xác suất giống mẫu Ponzi trong mô hình LightGBM."
                ),
                evidence={"features": [dict(item) for item in other_pos_entries]},
            )
        )

    if not above_thr:
        protective_entries = sorted(
            (
                entry
                for entry in shap_top_k
                if float(entry["shap_value"]) <= PROTECTIVE_NEG_SHAP_MAX
            ),
            key=lambda item: (float(item["shap_value"]), item["feature"]),
        )[:3]
        if protective_entries:
            feat_list = ", ".join(item["feature"] for item in protective_entries)
            alerts.append(
                RiskAlert(
                    code="SHAP_BENIGN_PROFILE",
                    severity="SAFE",
                    source="SHAP Driver",
                    title="Các đặc trưng SHAP kéo điểm rủi ro xuống vùng an toàn",
                    message=(
                        f"Các đặc trưng {feat_list} mang đóng góp SHAP âm, "
                        "cho thấy hành vi cấu trúc gần với hợp đồng DeFi chuẩn."
                    ),
                    evidence={"features": [dict(item) for item in protective_entries]},
                )
            )

    return alerts


def translate_analysis_alerts(
    analysis: AnalysisResult,
    *,
    onchain_status: str | int | None = None,
    onchain_case: dict[str, Any] | None = None,
    near_threshold_ratio: float = NEAR_THRESHOLD_RATIO,
) -> list[RiskAlert]:
    """Deterministically translate AnalysisResult + on-chain state into RiskAlert items."""
    norm_status = normalize_onchain_status(onchain_status, onchain_case)
    score = float(analysis.score)
    threshold = float(analysis.threshold)
    alerts: list[RiskAlert] = []

    onchain_alert = _build_onchain_alert(norm_status, score, threshold, onchain_case)
    if onchain_alert is not None:
        alerts.append(onchain_alert)

    alerts.extend(_build_cfg_alerts(analysis.gsem_features, score, threshold))
    alerts.extend(_build_shap_alerts(analysis.shap_top_k, score, threshold, near_threshold_ratio))

    if analysis.account_features_imputed:
        alerts.append(
            RiskAlert(
                code="IMPUTED_ACCOUNT_FEATURES",
                severity="WARNING",
                source="Data Transparency",
                title="Phân tích tĩnh bytecode (23 đặc trưng tài khoản đặt mặc định 0.0)",
                message=(
                    "Hợp đồng được quét trực tiếp từ runtime bytecode chưa có lịch sử giao dịch nên "
                    "23 đặc trưng tài khoản đang đặt mặc định 0.0; chỉ 76 tần suất opcode phản ánh dữ liệu thực tế."
                ),
                evidence={"imputed_feature_count": 23, "default_value": 0.0},
            )
        )

    if score >= threshold and not any(a.severity == "CRITICAL" for a in alerts):
        alerts.append(
            RiskAlert(
                code="ML_HIGH_RISK",
                severity="CRITICAL",
                source="ML Score",
                title="Điểm rủi ro LightGBM vượt ngưỡng chặn",
                message=(
                    f"Xác suất rủi ro đạt {score * 100:.2f}%, vượt ngưỡng quyết định "
                    f"τ* = {threshold * 100:.2f}% của mô hình LightGBM E1."
                ),
                evidence={"score": round(score, 6), "threshold": round(threshold, 6)},
            )
        )
    elif score < threshold and norm_status not in {"Approved", "Open", "Disputed"}:
        alerts.append(
            RiskAlert(
                code="ML_LOW_RISK",
                severity="SAFE",
                source="ML Score",
                title="Điểm rủi ro LightGBM dưới ngưỡng cảnh báo",
                message=(
                    f"Xác suất rủi ro ở mức {score * 100:.2f}%, thấp hơn ngưỡng τ* = {threshold * 100:.2f}% "
                    "và chưa ghi nhận cảnh báo rủi ro trên chuỗi."
                ),
                evidence={"score": round(score, 6), "threshold": round(threshold, 6)},
            )
        )

    indexed = sorted(
        enumerate(alerts),
        key=lambda pair: (_SEVERITY_RANK[pair[1].severity], pair[0]),
    )
    return [item for _, item in indexed]


def evaluate_firewall_decision(
    analysis: AnalysisResult,
    *,
    onchain_status: str | int | None = None,
    onchain_case: dict[str, Any] | None = None,
    near_threshold_ratio: float = NEAR_THRESHOLD_RATIO,
) -> FirewallEvaluation:
    """Evaluate complete Pre-Transaction Firewall verdict, alerts, and summary copy."""
    norm_status = normalize_onchain_status(onchain_status, onchain_case)
    score = float(analysis.score)
    threshold = float(analysis.threshold)
    verdict = decide_verdict(
        score,
        threshold,
        onchain_status=norm_status,
        account_features_imputed=analysis.account_features_imputed,
        near_threshold_ratio=near_threshold_ratio,
    )
    risk_level: Severity = {
        "BLOCK": "CRITICAL",
        "WARN": "WARNING",
        "ALLOW": "SAFE",
    }[verdict]

    alerts = tuple(
        translate_analysis_alerts(
            analysis,
            onchain_status=norm_status,
            onchain_case=onchain_case,
            near_threshold_ratio=near_threshold_ratio,
        )
    )

    score_pct = round(score * 100.0, 2)
    threshold_pct = round(threshold * 100.0, 2)

    if verdict == "BLOCK":
        if score >= threshold and norm_status == "Approved":
            summary_title = "CHẶN GIAO DỊCH — Nguy cơ Ponzi cao & Đã xác nhận On-Chain"
            summary_message = (
                f"X-SPIDE-G phát hiện xác suất Ponzi {score_pct:.2f}% (ngưỡng τ* = {threshold_pct:.2f}%) "
                "và hợp đồng đã bị Hội đồng Auditor đánh dấu Approved trên RiskAttestationRegistry."
            )
        elif norm_status == "Approved":
            summary_title = "CHẶN GIAO DỊCH — Hợp đồng bị Hội đồng On-Chain gắn cờ Approved"
            summary_message = (
                "Dù điểm ML hiện tại dưới ngưỡng, hợp đồng này đã đạt Quorum Approved trên "
                "RiskAttestationRegistry nên lá chắn tự động chặn giao dịch."
            )
        else:
            summary_title = "CHẶN GIAO DỊCH — Phát hiện cấu trúc rủi ro Ponzi cao"
            summary_message = (
                f"X-SPIDE-G đánh giá xác suất rủi ro {score_pct:.2f}% vượt ngưỡng τ* = {threshold_pct:.2f}% "
                "dựa trên dấu hiệu đồ thị luồng điều khiển EVM và phân bổ SHAP."
            )
    elif verdict == "WARN":
        summary_title = "CẢNH BÁO GIAO DỊCH — Cần kiểm tra kỹ trước khi ký"
        if norm_status in {"Open", "Disputed"}:
            summary_message = (
                f"Điểm ML ở mức {score_pct:.2f}% (< τ* = {threshold_pct:.2f}%), nhưng hợp đồng đang có "
                f"hồ sơ trạng thái {norm_status} trên RiskAttestationRegistry."
            )
        else:
            summary_message = (
                f"Bytecode quét tĩnh đạt điểm {score_pct:.2f}% tiệm cận ngưỡng τ* = {threshold_pct:.2f}% "
                "khi 23 đặc trưng tài khoản đang đặt mặc định 0.0."
            )
    else:
        summary_title = "AN TOÀN — Cho phép tiếp tục xác nhận ví"
        summary_message = (
            f"Điểm rủi ro {score_pct:.2f}% nằm dưới ngưỡng τ* = {threshold_pct:.2f}% và "
            "không có cảnh báo rủi ro trên RiskAttestationRegistry."
        )

    return FirewallEvaluation(
        verdict=verdict,
        risk_level=risk_level,
        score=score,
        threshold=threshold,
        score_pct=score_pct,
        threshold_pct=threshold_pct,
        onchain_status=norm_status,
        summary_title=summary_title,
        summary_message=summary_message,
        alerts=alerts,
        account_features_imputed=analysis.account_features_imputed,
        disclaimer=RISK_DISCLAIMER,
    )
