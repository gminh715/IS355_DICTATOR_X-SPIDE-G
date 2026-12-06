import type { InterceptResponse, StatusResponse } from "../api/types";
import type { ForensicTabKey } from "./ForensicDrawer";
import type { PageKey } from "./Navbar";

export interface GuideRuntimeContext {
  activePage: PageKey;
  firewallEnabled: boolean;
  modalOpen: boolean;
  bypassedOpen: boolean;
  interceptResult: InterceptResponse | null;
  drawerOpen: boolean;
  drawerTab: ForensicTabKey;
  status: StatusResponse | null;
  vaultCount: number;
}

export interface TourStep {
  id: string;
  kind: "action" | "read";
  targetId: string;
  title: string;
  body: (ctx: GuideRuntimeContext) => string;
  actionHint?: string;
  isCompleted?: (ctx: GuideRuntimeContext) => boolean;
}

export const TOUR_STEPS: TourStep[] = [
  {
    id: "welcome-shield",
    kind: "read",
    targetId: "nav-shield",
    title: "Nút Khiên bảo vệ tiền giao dịch",
    body: (ctx) =>
      ctx.firewallEnabled
        ? "Khiên đang BẬT: mọi giao dịch gửi ETH sẽ bị giữ lại để quét AI và kiểm tra sổ on-chain trước khi mở ví MetaMask."
        : "Khiên đang TẮT: giao dịch sẽ bỏ qua tường lửa và mở thẳng MetaMask (bạn có thể bật lại bất kỳ lúc nào).",
  },
  {
    id: "go-vaults",
    kind: "action",
    targetId: "nav-vaults",
    title: "Bước 1: Mở Sàn Vault DeFi",
    body: () =>
      "Hãy bấm trực tiếp vào mục 'Sàn Vault' đang sáng để xem danh sách các gói lãi suất DeFi dùng cho thử nghiệm.",
    actionHint: "👆 Bấm vào 'Sàn Vault' để tiếp tục",
    isCompleted: (ctx) => ctx.activePage === "vaults",
  },
  {
    id: "explain-vault-apy",
    kind: "read",
    targetId: "vault-hyperyield-apy",
    title: "Nhận diện lãi suất mồi nhử (APY)",
    body: () =>
      "Gói này hứa hẹn 380% APY và 1,420.5 ETH tổng quỹ — mức lãi cao bất thường so với Staking chuẩn (3.8%–5.1% APY), thường dùng để thu hút người nạp mới.",
  },
  {
    id: "click-deposit",
    kind: "action",
    targetId: "vault-hyperyield-btn",
    title: "Thử gửi ETH qua tường lửa",
    body: () =>
      "Bấm trực tiếp nút 'Gửi ETH' đang sáng. Đừng lo — Khiên X-SPIDE-G sẽ tạm giữ lệnh off-chain để kiểm tra chứ chưa trừ tiền ví.",
    actionHint: "👆 Bấm 'Gửi ETH' để Khiên quét hợp đồng",
    isCompleted: (ctx) => Boolean(ctx.modalOpen && ctx.interceptResult),
  },
  {
    id: "explain-verdict",
    kind: "read",
    targetId: "modal-risk-gauge",
    title: "Đọc đồng hồ Điểm rủi ro & Ngưỡng τ*",
    body: (ctx) => {
      const res = ctx.interceptResult;
      if (!res) {
        return "Đồng hồ đo xác suất Ponzi do mô hình AI LightGBM tính toán và so sánh với ngưỡng τ* chuẩn.";
      }
      const fw = res.firewall;
      const verdictText =
        fw.verdict === "BLOCK" ? "CHẶN" : fw.verdict === "WARN" ? "CẢNH BÁO" : "AN TOÀN";
      return `Xác suất Ponzi đạt ${fw.score_pct.toFixed(1)}% so với Ngưỡng chuẩn ${fw.threshold_pct.toFixed(1)}%. Vì vượt ngưỡng nên Khiên đã ${verdictText} và giữ an toàn ${res.request_meta.deposit_eth} ETH.`;
    },
  },
  {
    id: "explain-alerts",
    kind: "read",
    targetId: "modal-alerts",
    title: "Lý do tường lửa cảnh báo",
    body: () =>
      "Hệ thống dịch các phát hiện kỹ thuật (vòng lặp chi trả, luồng tiền nạp đi thẳng ra lệnh CALL, hành vi ghi sổ) thành các lý do tiếng Việt ngắn gọn ngay tại đây.",
  },
  {
    id: "click-forensic",
    kind: "action",
    targetId: "modal-forensic-btn",
    title: "Mở Ngăn bằng chứng kỹ thuật",
    body: () =>
      "Bấm vào nút 'Xem bằng chứng kỹ thuật' đang sáng để tự mình kiểm chứng biểu đồ AI, sơ đồ luồng code và bỏ phiếu on-chain.",
    actionHint: "👆 Bấm 'Xem bằng chứng kỹ thuật'",
    isCompleted: (ctx) => ctx.drawerOpen,
  },
  {
    id: "explain-shap",
    kind: "read",
    targetId: "shap-section",
    title: "Giải thích AI bằng biểu đồ SHAP",
    body: (ctx) => {
      const top = ctx.interceptResult?.analysis.shap_top_k[0];
      const driverNote = top
        ? `Đặc trưng ảnh hưởng mạnh nhất hiện tại là '${top.feature}' (${Number(top.shap_value) >= 0 ? "+" : ""}${Number(top.shap_value).toFixed(3)}).`
        : "Mỗi thanh cho biết mức đóng góp của từng đặc trưng.";
      return `Thanh đỏ bên phải đẩy hợp đồng về phía Ponzi; thanh xanh lá bên trái kéo về phía an toàn. ${driverNote}`;
    },
  },
  {
    id: "click-cfg-tab",
    kind: "action",
    targetId: "drawer-tab-cfg",
    title: "Chuyển sang Đồ thị CFG",
    body: () =>
      "Bấm vào tab 'Đồ thị CFG' đang sáng để xem cấu trúc các khối lệnh EVM bên trong hợp đồng này.",
    actionHint: "👆 Bấm tab 'Đồ thị CFG'",
    isCompleted: (ctx) => ctx.drawerOpen && ctx.drawerTab === "cfg",
  },
  {
    id: "explain-cfg",
    kind: "read",
    targetId: "cfg-summary-bar",
    title: "Chỉ số Đồ thị luồng điều khiển (CFG)",
    body: (ctx) => {
      const cfg = ctx.interceptResult?.graphs.cfg.summary;
      if (!cfg) {
        return "Đồ thị CFG cho thấy số khối lệnh, số chu trình vòng lặp SCC và tỉ lệ nhảy động bên trong bytecode.";
      }
      return `Hợp đồng có ${cfg.total_blocks} khối cơ bản, ${cfg.n_scc_cycles} cụm vòng lặp SCC và ${(cfg.unresolved_jump_ratio * 100).toFixed(1)}% lệnh nhảy động. Các khối hồng Loop+CALL là nơi lặp chia tiền.`;
    },
  },
  {
    id: "click-quorum-tab",
    kind: "action",
    targetId: "drawer-tab-quorum",
    title: "Mở Hội đồng đồng thuận On-Chain",
    body: () =>
      "Bấm vào tab 'Đồng thuận On-Chain' đang sáng để xem cơ chế bỏ phiếu phi tập trung của các kiểm toán viên.",
    actionHint: "👆 Bấm tab 'Đồng thuận On-Chain'",
    isCompleted: (ctx) => ctx.drawerOpen && ctx.drawerTab === "quorum",
  },
  {
    id: "explain-quorum",
    kind: "read",
    targetId: "quorum-status-box",
    title: "Cơ chế đồng thuận 2-of-3 trên Blockchain",
    body: (ctx) => {
      const c = ctx.interceptResult?.onchain.case;
      const reqK = c?.required_threshold ?? ctx.status?.active_contract?.threshold ?? 2;
      const votes = c?.exists ? `${c.approve_count}/${reqK} phiếu xác nhận` : `0/${reqK} phiếu`;
      return `Không một cá nhân nào tự ý khóa được hợp đồng. Phải có ít nhất ${reqK}/3 kiểm toán viên đồng ý (${votes}) thì cảnh báo mới chốt vĩnh viễn trên chuỗi.`;
    },
  },
  {
    id: "click-tamper-tab",
    kind: "action",
    targetId: "drawer-tab-tamper",
    title: "Kiểm tra tính chống giả mạo",
    body: () =>
      "Bấm vào tab 'Kiểm tra giả mạo' đang sáng để thử sửa dữ liệu bằng chứng và xem smart contract phản ứng.",
    actionHint: "👆 Bấm tab 'Kiểm tra giả mạo'",
    isCompleted: (ctx) => ctx.drawerOpen && ctx.drawerTab === "tamper",
  },
  {
    id: "explain-tamper-finish",
    kind: "read",
    targetId: "tamper-hash-box",
    title: "Kiểm chứng keccak256 (chống sửa 1 byte)",
    body: () =>
      "Hợp đồng D1 chỉ lưu mã băm 32-byte của gói bằng chứng. Nếu ai đó sửa dù chỉ 1 ký tự, mã băm tính lại sẽ lệch ngay và bị smart contract từ chối.",
  },
];

export function getInitialStepIndex(ctx: GuideRuntimeContext): number {
  if (ctx.modalOpen && ctx.interceptResult) {
    if (ctx.drawerOpen) {
      if (ctx.drawerTab === "cfg") return 9;
      if (ctx.drawerTab === "quorum") return 11;
      if (ctx.drawerTab === "tamper") return 13;
      if (ctx.drawerTab === "shap") return 7;
    }
    return 4;
  }
  if (ctx.activePage === "vaults") return 2;
  if (ctx.activePage === "scan") return 1;
  return 0;
}
