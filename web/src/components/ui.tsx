import type { ReactNode } from "react";
import type { BadgeStatus, RiskAlert, VaultItem, Verdict } from "../api/types";
import { ScanMascotSvg, ShieldFooterSvg } from "./Illustrations";

export const BRAND = "X-SPIDE-G";

export function Eyebrow({ children }: { children: string }) {
  return (
    <p className="kt-sticker-sm mb-4 inline-block rounded-full bg-paper px-4 py-1.5 text-xs font-extrabold uppercase tracking-[0.12em] text-ink">
      {children}
    </p>
  );
}

export function PageTitle({
  title,
  note,
  illustration,
}: {
  title: string;
  note: string;
  illustration: ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-center gap-4 py-7 sm:flex-nowrap">
      <div className="kt-bob shrink-0">{illustration}</div>
      <div>
        <h1 className="kt-display text-3xl leading-tight text-ink sm:text-5xl">{title}</h1>
        <p className="mt-1.5 max-w-2xl text-base font-semibold text-muted sm:text-lg">{note}</p>
      </div>
    </div>
  );
}

export function Notice({
  children,
  tone = "warn",
  className = "",
}: {
  children: ReactNode;
  tone?: "warn" | "error" | "info" | "ok";
  className?: string;
}) {
  const bg =
    tone === "error"
      ? "bg-blush text-ink"
      : tone === "info"
        ? "bg-sky-soft text-ink"
        : tone === "ok"
          ? "bg-lime-soft text-ink"
          : "bg-butter text-ink";
  return (
    <div
      role={tone === "error" ? "alert" : "note"}
      className={`rounded-2xl border-2 border-ink px-4 py-2.5 text-sm font-bold ${bg} ${className}`}
    >
      {children}
    </div>
  );
}

export function Loading({ label }: { label: string }) {
  return (
    <div role="status" className="flex items-center gap-3 py-6">
      <ScanMascotSvg className="kt-bob h-14 w-14 shrink-0" />
      <span className="text-base font-extrabold text-ink">{label}</span>
    </div>
  );
}

export function Footer() {
  return (
    <footer className="mt-20 rounded-t-[40px] bg-ink px-5 py-10 text-paper sm:px-8">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-6 text-sm font-semibold">
        <div className="max-w-2xl">
          <p className="text-base font-black text-lime-brand">
            Đồ án môn học IS355.R11.CTTT.2 · Công nghệ Blockchain
          </p>
          <p className="mt-1 text-paper/90">
            Nhóm 4 – DICTATOR · Trường Đại học Công nghệ Thông tin, ĐHQG TP.HCM
          </p>
          <p className="mt-3 text-xs text-paper/70">
            X-SPIDE-G · Phát hiện hợp đồng Ponzi bằng AI giải thích được (LightGBM + SHAP + CFG) kết hợp sổ đăng ký đồng thuận k-of-n trên EVM.
          </p>
        </div>
        <ShieldFooterSvg className="h-24 w-24 shrink-0" />
      </div>
    </footer>
  );
}

export function cleanVaultTagline(raw: string): string {
  return raw.replace(/^Simulated DeFi DApp\s*[—–-]\s*/i, "").trim();
}

export function translateBadgeStatus(
  badgeStatus: BadgeStatus,
  vault?: VaultItem,
): {
  label: string;
  toneClass: string;
} {
  const c = vault?.onchain_case;
  const voteRatio =
    c && c.required_threshold !== undefined ? ` (${c.approve_count}/${c.required_threshold})` : "";

  switch (badgeStatus) {
    case "Flagged by Quorum":
      return {
        label: `Đã chặn on-chain${voteRatio}`,
        toneClass: "bg-blush text-danger border-ink",
      };
    case "Under Review":
      return {
        label: `Đang kiểm tra${voteRatio}`,
        toneClass: "bg-butter text-ink border-ink",
      };
    case "Disputed":
      return {
        label: "Đang tranh chấp",
        toneClass: "bg-butter text-ink border-ink",
      };
    case "Rejected":
      return {
        label: "Đã bác bỏ cảnh báo",
        toneClass: "bg-lime-soft text-forest border-ink",
      };
    default:
      return {
        label: "Chưa gắn cờ",
        toneClass: "bg-paper text-muted border-ink/40",
      };
  }
}

export function translateVerdict(verdict: Verdict): {
  badge: string;
  headline: string;
  summaryFallback: string;
} {
  switch (verdict) {
    case "BLOCK":
      return {
        badge: "CHẶN GIAO DỊCH",
        headline: "Nguy cơ bẫy Ponzi rất cao",
        summaryFallback:
          "Tường lửa đã giữ lại số ETH của bạn trước khi mở ví. Hợp đồng có dấu hiệu trả thưởng bất thường.",
      };
    case "WARN":
      return {
        badge: "CẢNH BÁO",
        headline: "Cần thận trọng trước khi ký",
        summaryFallback:
          "Hợp đồng đang được cộng đồng kiểm tra hoặc có chỉ số rủi ro tiệm cận ngưỡng cảnh báo.",
      };
    default:
      return {
        badge: "AN TOÀN",
        headline: "Chưa phát hiện dấu hiệu Ponzi",
        summaryFallback:
          "Điểm rủi ro nằm dưới ngưỡng cảnh báo và hợp đồng chưa bị gắn cờ trên sổ kiểm toán.",
      };
  }
}

export function translateAlert(alert: RiskAlert): { title: string; message: string } {
  const ev = alert.evidence ?? {};
  switch (alert.code) {
    case "ONCHAIN_APPROVED":
      return {
        title: "Hội đồng kiểm toán đã xác nhận nguy hiểm",
        message: "Hợp đồng này đã đủ phiếu xác nhận vi phạm trên sổ kiểm toán on-chain.",
      };
    case "ONCHAIN_OPEN":
      return {
        title: "Đang có hồ sơ kiểm toán chờ biểu quyết",
        message: "Một số kiểm toán viên đã báo cáo rủi ro và đang chờ đủ phiếu đồng thuận.",
      };
    case "ONCHAIN_DISPUTED":
      return {
        title: "Phiếu kiểm toán đang có ý kiến trái chiều",
        message: "Các kiểm toán viên chưa thống nhất đánh giá về hợp đồng này.",
      };
    case "ONCHAIN_REJECTED":
      return {
        title: "Báo cáo vi phạm trước đó đã bị bác bỏ",
        message: "Hội đồng kiểm toán đã bác bỏ nghi ngờ rủi ro cho hợp đồng này.",
      };
    case "CFG_LOOP_WITH_CALL": {
      const n = typeof ev.n_loops_with_call === "number" ? ev.n_loops_with_call : null;
      return {
        title: "Phát hiện vòng lặp chia tiền tự động",
        message: n
          ? `Mã hợp đồng có ${n} vòng lặp chứa lệnh chuyển tiền ra ngoài — dấu hiệu đặc trưng của mô hình Ponzi.`
          : "Mã hợp đồng chứa vòng lặp kèm lệnh chuyển tiền ra ngoài, thường dùng để trả thưởng dây chuyền.",
      };
    }
    case "CFG_CALLVALUE_TO_CALL":
      return {
        title: "Tiền nạp mới đi thẳng tới lệnh chi trả",
        message: "Luồng thực thi nối trực tiếp từ bước nhận ETH sang lệnh chuyển tiền cho người khác.",
      };
    case "CFG_SELFDESTRUCT":
      return {
        title: "Có lệnh tự hủy hợp đồng (SELFDESTRUCT)",
        message: "Chủ hợp đồng có thể xóa mã nguồn hoặc rút toàn bộ số dư bất ngờ.",
      };
    case "SHAP_LEDGER_OPCODES":
      return {
        title: "Hành vi ghi sổ và chuyển tiền bất thường",
        message: "AI phát hiện mật độ lệnh lưu trữ danh sách và chuyển ETH cao hơn hợp đồng chuẩn.",
      };
    case "SHAP_POSITIVE_DRIVERS":
      return {
        title: "Nhiều đặc trưng mã nguồn giống mẫu Ponzi",
        message: "Tổ hợp lệnh EVM trong hợp đồng đẩy điểm dự đoán rủi ro vượt ngưỡng an toàn.",
      };
    case "SHAP_BENIGN_PROFILE":
      return {
        title: "Cấu trúc mã nguồn giống hợp đồng thông thường",
        message: "Các đặc trưng chính đều kéo điểm rủi ro xuống mức an toàn.",
      };
    case "IMPUTED_ACCOUNT_FEATURES":
      return {
        title: "Quét nhanh trực tiếp trên bytecode",
        message: "Chưa có lịch sử giao dịch dài hạn nên hệ thống đánh giá hoàn toàn dựa trên mã máy EVM.",
      };
    case "ML_HIGH_RISK":
      return {
        title: "Mô hình AI đánh giá rủi ro vượt ngưỡng",
        message: "Điểm xác suất Ponzi vượt ngưỡng chuẩn của hệ thống X-SPIDE-G.",
      };
    case "ML_LOW_RISK":
      return {
        title: "Điểm AI nằm trong vùng an toàn",
        message: "Chưa ghi nhận mẫu hành vi Ponzi đáng ngại từ bytecode.",
      };
    default:
      return { title: alert.title, message: alert.message };
  }
}
