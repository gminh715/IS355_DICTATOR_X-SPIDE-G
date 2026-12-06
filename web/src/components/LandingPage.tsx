import { useState } from "react";
import { ArrowRight, Plus, Search, ShieldCheck, Vault } from "lucide-react";
import { HeroGuardSvg, ScanMascotSvg, VaultMascotSvg } from "./Illustrations";
import type { PageKey } from "./Navbar";
import { BRAND, Eyebrow } from "./ui";

interface LandingPageProps {
  onNavigate: (page: PageKey) => void;
}

const STATS = [
  { value: "8", label: "Vault thử nghiệm" },
  { value: "< 100ms", label: "Thời gian quét" },
  { value: "2 / 3", label: "Đồng thuận on-chain" },
  { value: "100%", label: "Hợp đồng thật" },
];

const FEATURES: Array<{
  page?: PageKey;
  href: string;
  tone: string;
  eyebrow: string;
  title: string;
  text: string;
  cta: string;
  renderIcon: () => JSX.Element;
}> = [
  {
    page: "vaults",
    href: "/vaults",
    tone: "bg-butter",
    eyebrow: "Sàn Vault DeFi",
    title: "Thử gửi tiền an toàn",
    text: "Trải nghiệm các gói lãi suất cao bất thường lẫn gói staking chuẩn, xem khiên chặn kèo rủi ro ngay trước khi mở ví.",
    cta: "Mở sàn Vault",
    renderIcon: () => <VaultMascotSvg className="mx-auto h-28 w-28" />,
  },
  {
    page: "scan",
    href: "/scan",
    tone: "bg-sky-soft",
    eyebrow: "Quét hợp đồng",
    title: "Kiểm tra mọi địa chỉ 0x",
    text: "Dán địa chỉ hợp đồng hoặc mã bytecode EVM để AI chấm điểm rủi ro và chỉ ra dấu hiệu chia tiền Ponzi.",
    cta: "Quét ngay",
    renderIcon: () => <ScanMascotSvg className="mx-auto h-28 w-28" />,
  },
  {
    href: "#cach-hoat-dong",
    tone: "bg-blush",
    eyebrow: "Kiểm chứng on-chain",
    title: "Đồng thuận minh bạch",
    text: "Mỗi cảnh báo đều có biểu đồ giải thích SHAP, sơ đồ luồng CFG và cơ chế bỏ phiếu 2/3 kiểm toán viên.",
    cta: "Xem cách hoạt động",
    renderIcon: () => (
      <div className="mx-auto grid h-28 w-28 place-items-center rounded-[28px] border-[2.5px] border-ink bg-paper">
        <ShieldCheck className="h-14 w-14 text-forest" strokeWidth={2.5} />
      </div>
    ),
  },
];

const STEPS = [
  {
    title: "Chọn gói hoặc dán địa chỉ",
    text: "Bấm gửi ETH vào một Vault trên sàn hoặc nhập địa chỉ hợp đồng bạn muốn kiểm tra.",
  },
  {
    title: "Tường lửa quét tức thì",
    text: "Hệ thống giữ tiền lại, chạy AI LightGBM, phân tích vòng lặp mã máy và tra sổ on-chain.",
  },
  {
    title: "An tâm trước khi ký ví",
    text: "Hợp đồng nguy hiểm bị chặn kèm lý do dễ hiểu; bạn luôn giữ quyền kiểm chứng bằng chứng gốc.",
  },
];

const FAQS = [
  {
    q: "X-SPIDE-G hoạt động vào lúc nào?",
    a: "Ngay trước bước mở ví MetaMask. Khi bạn bấm gửi tiền, tường lửa sẽ tạm giữ lệnh off-chain trong chưa tới 100 mili-giây để kiểm tra an toàn.",
  },
  {
    q: "Dữ liệu hợp đồng trên web demo có phải giả lập không?",
    a: "Tên Vault và mức APY được thiết kế như một giao diện DeFi minh họa, còn địa chỉ hợp đồng, mã bytecode EVM, điểm AI và trạng thái on-chain đều là dữ liệu thật.",
  },
  {
    q: "Vì sao cần thêm kiểm toán viên on-chain?",
    a: "AI giúp cảnh báo tức thì ở mức tiền giao dịch, còn hội đồng kiểm toán k-of-n ghi nhận bằng chứng không thể sửa đổi lên blockchain để cộng đồng cùng dùng chung.",
  },
  {
    q: "Nếu muốn tắt tường lửa để thử nghiệm thì sao?",
    a: "Bạn có thể bấm nút Khiên: BẬT/TẮT ngay trên thanh điều hướng để so sánh giữa giao dịch có bảo vệ và giao dịch đi thẳng tới ví.",
  },
];

export function LandingPage({ onNavigate }: LandingPageProps) {
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  return (
    <div>
      {/* Hero Band */}
      <section className="relative isolate overflow-hidden bg-lime-brand px-5 pb-20 pt-10 sm:px-8 lg:pt-16">
        <div aria-hidden="true" className="kt-dots pointer-events-none absolute inset-0 -z-10 opacity-60" />

        <div className="mx-auto grid max-w-6xl items-center gap-12 lg:grid-cols-[1.15fr_1fr]">
          <div>
            <Eyebrow>Tường lửa chống Ponzi cho DeFi</Eyebrow>
            <h1 className="kt-display text-[clamp(2.25rem,5.1vw,4.25rem)] leading-[1.08] text-ink">
              <span className="block">Chặn bẫy Ponzi</span>
              <span className="block">trước khi bạn</span>
              <span className="relative isolate mt-1 inline-block px-2">
                <span
                  aria-hidden="true"
                  className="absolute inset-x-0 bottom-[0.06em] top-[0.12em] -z-10 rounded-[0.22em] bg-butter"
                />
                bấm ký ví
              </span>
            </h1>

            <p className="mt-6 max-w-xl text-lg font-bold text-ink/90 sm:text-xl">
              Thay vì tin vào lời hứa lãi suất trăm phần trăm, {BRAND} quét mã hợp đồng và đưa cảnh báo rõ ràng ngay trước khi tiền rời ví.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3">
              <button
                type="button"
                onClick={() => onNavigate("vaults")}
                className="kt-btn inline-flex items-center gap-2 rounded-full bg-ink px-7 py-4 text-base font-extrabold text-paper sm:text-lg"
              >
                <Vault className="h-5 w-5" />
                Thử gửi tiền vào Vault
              </button>
              <button
                type="button"
                onClick={() => onNavigate("scan")}
                className="kt-btn group inline-flex items-center gap-2 rounded-full bg-paper px-6 py-4 text-base font-extrabold text-ink sm:text-lg"
              >
                <Search className="h-5 w-5" />
                Quét hợp đồng bất kỳ
                <ArrowRight className="h-5 w-5 transition-transform group-hover:translate-x-1" strokeWidth={2.75} />
              </button>
            </div>
          </div>

          {/* Hero Mascot Card + Floating Stickers */}
          <div className="relative mx-auto w-full max-w-[430px] py-8">
            <div className="kt-sticker rounded-[40px] bg-paper p-6 sm:p-8">
              <HeroGuardSvg className="kt-bob mx-auto max-h-[320px] w-full" />
            </div>

            <div className="kt-sticker absolute -left-2 -top-1 -rotate-3 rounded-[20px] bg-paper px-4 py-3 sm:-left-8">
              <span className="block text-xs font-extrabold text-muted">
                HyperYield · AI LightGBM
              </span>
              <span className="block text-lg font-black text-danger">
                94.2% rủi ro · CHẶN
              </span>
            </div>

            <button
              type="button"
              onClick={() => onNavigate("vaults")}
              className="kt-sticker absolute -bottom-2 left-2 rotate-3 rounded-[20px] bg-butter px-4 py-3 text-left transition-transform hover:scale-105 sm:-left-6"
            >
              <span className="block text-xs font-extrabold text-ink/80">Sổ kiểm toán on-chain</span>
              <span className="block text-base font-black text-ink">
                [2/2 xác nhận vi phạm] →
              </span>
            </button>

            <div className="kt-sticker absolute -bottom-8 -right-2 grid h-28 w-28 place-items-center rounded-full bg-sky-soft sm:-right-8">
              <svg viewBox="0 0 120 120" className="kt-spin absolute inset-0" aria-hidden="true">
                <defs>
                  <path
                    id="xspide-badge-ring"
                    d="M60 60 m -43 0 a 43 43 0 1 1 86 0 a 43 43 0 1 1 -86 0"
                  />
                </defs>
                <text className="fill-ink text-[10.5px] font-black uppercase tracking-[0.12em]">
                  <textPath href="#xspide-badge-ring">
                    AI + CFG • 2/3 QUORUM • EVM •{" "}
                  </textPath>
                </text>
              </svg>
              <span className="kt-display text-2xl text-ink">EVM</span>
            </div>
          </div>
        </div>
      </section>

      {/* Dark Ink Stats Strip */}
      <section aria-label="Thông số hệ thống" className="bg-ink px-5 py-10 text-paper sm:px-8">
        <dl className="mx-auto grid max-w-6xl grid-cols-2 gap-6 text-center lg:grid-cols-4">
          {STATS.map((item) => (
            <div key={item.label} className="flex flex-col-reverse">
              <dt className="text-sm font-bold uppercase tracking-wide text-paper/75">
                {item.label}
              </dt>
              <dd className="kt-display text-4xl text-lime-brand sm:text-5xl">{item.value}</dd>
            </div>
          ))}
        </dl>
      </section>

      {/* Features Grid */}
      <section className="px-5 py-20 sm:px-8">
        <div className="mx-auto max-w-6xl">
          <div className="mb-10">
            <Eyebrow>Tính năng</Eyebrow>
            <h2 className="kt-display text-4xl text-ink sm:text-5xl">
              Đọc ít hơn. An toàn hơn.
            </h2>
          </div>

          <div className="grid gap-6 md:grid-cols-3">
            {FEATURES.map((f) => {
              const cardInner = (
                <>
                  <div className="py-2">{f.renderIcon()}</div>
                  <p className="mt-4 text-xs font-extrabold uppercase tracking-[0.12em] text-ink/75">
                    {f.eyebrow}
                  </p>
                  <h3 className="kt-display mt-1 text-2xl leading-tight text-ink">{f.title}</h3>
                  <p className="mt-2 flex-1 font-semibold text-ink/90">{f.text}</p>
                  <span className="mt-5 inline-flex items-center gap-2 font-black text-ink">
                    {f.cta}
                    <ArrowRight className="h-5 w-5 transition-transform group-hover:translate-x-1" />
                  </span>
                </>
              );

              if (f.page) {
                return (
                  <button
                    key={f.href}
                    type="button"
                    onClick={() => onNavigate(f.page!)}
                    className={`kt-sticker group flex h-full flex-col rounded-[32px] p-6 text-left transition-transform hover:-translate-y-1.5 ${f.tone}`}
                  >
                    {cardInner}
                  </button>
                );
              }

              return (
                <a
                  key={f.href}
                  href={f.href}
                  className={`kt-sticker group flex h-full flex-col rounded-[32px] p-6 transition-transform hover:-translate-y-1.5 ${f.tone}`}
                >
                  {cardInner}
                </a>
              );
            })}
          </div>
        </div>
      </section>

      {/* 3 Steps */}
      <section id="cach-hoat-dong" className="bg-lime-soft px-5 py-20 sm:px-8">
        <div className="mx-auto max-w-6xl">
          <div className="mb-10">
            <Eyebrow>Cách hoạt động</Eyebrow>
            <h2 className="kt-display text-4xl text-ink sm:text-5xl">
              3 bước, từ bấm gửi đến an tâm
            </h2>
          </div>

          <ol className="grid gap-6 md:grid-cols-3">
            {STEPS.map((step, idx) => (
              <li key={step.title} className="kt-sticker rounded-[28px] bg-paper p-6">
                <span className="kt-display grid h-12 w-12 place-items-center rounded-full border-2 border-ink bg-butter text-2xl text-ink">
                  {idx + 1}
                </span>
                <h3 className="kt-display mt-4 text-2xl text-ink">{step.title}</h3>
                <p className="mt-2 font-semibold text-muted">{step.text}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* FAQ Accordion */}
      <section className="px-5 pt-20 sm:px-8">
        <div className="mx-auto grid max-w-6xl gap-8 lg:grid-cols-[0.8fr_1.2fr]">
          <div>
            <h2 className="kt-display text-4xl text-ink sm:text-5xl">Câu hỏi thường gặp</h2>
            <p className="mt-3 font-semibold text-muted">
              Giải thích ngắn gọn cách tường lửa bảo vệ giao dịch DeFi của bạn.
            </p>
            <VaultMascotSvg className="mt-6 h-36 w-36" />
          </div>

          <ul className="flex flex-col gap-3">
            {FAQS.map((item, idx) => {
              const isOpen = openFaq === idx;
              return (
                <li
                  key={item.q}
                  className={`kt-sticker-sm overflow-hidden rounded-3xl transition-colors ${
                    isOpen ? "bg-lime-soft" : "bg-white"
                  }`}
                >
                  <button
                    type="button"
                    aria-expanded={isOpen}
                    onClick={() => setOpenFaq(isOpen ? null : idx)}
                    className="flex w-full items-center justify-between gap-4 px-6 py-4 text-left"
                  >
                    <span className="text-lg font-extrabold text-ink sm:text-xl">{item.q}</span>
                    <span className="grid h-10 w-10 shrink-0 place-items-center rounded-full border-2 border-ink bg-paper">
                      <Plus
                        className={`h-5 w-5 transition-transform duration-200 ${
                          isOpen ? "rotate-45" : "rotate-0"
                        }`}
                        strokeWidth={3}
                      />
                    </span>
                  </button>
                  {isOpen && (
                    <p className="px-6 pb-5 text-base font-semibold text-ink/90 sm:text-lg">
                      {item.a}
                    </p>
                  )}
                </li>
              );
            })}
          </ul>
        </div>
      </section>

      {/* Bottom CTA Banner */}
      <section className="px-5 pt-20 sm:px-8">
        <div className="kt-sticker mx-auto flex max-w-6xl flex-col items-center gap-6 rounded-[40px] bg-lime-brand px-6 py-10 text-center md:flex-row md:text-left">
          <HeroGuardSvg className="h-36 w-auto shrink-0" />
          <div className="flex-1">
            <h2 className="kt-display text-3xl text-ink sm:text-4xl">
              Sẵn sàng thử chặn một kèo Ponzi?
            </h2>
            <p className="mt-2 text-lg font-bold text-ink/85">
              Vào sàn Vault và bấm gửi thử vào HyperYield để xem tường lửa phản ứng ra sao.
            </p>
          </div>
          <button
            type="button"
            onClick={() => onNavigate("vaults")}
            className="kt-btn rounded-full bg-ink px-7 py-4 text-lg font-extrabold text-paper"
          >
            Mở sàn Vault ngay
          </button>
        </div>
      </section>
    </div>
  );
}
