import { useMemo, useState } from "react";
import { ChevronDown, Code2, Cpu, Loader2, ShieldAlert, ShieldCheck } from "lucide-react";
import type { VaultItem } from "../api/types";
import { ScanMascotSvg } from "./Illustrations";
import { PageTitle } from "./ui";

export interface CustomAddressSubmission {
  mode: "address";
  subjectAddress: string;
  rpcUrl?: string;
  sourceChainId: number;
  depositEth: number;
}

export interface CustomBytecodeSubmission {
  mode: "bytecode";
  bytecodeHex: string;
  subjectAddress?: string;
  sourceChainId: number;
  depositEth: number;
}

export type CustomContractSubmission = CustomAddressSubmission | CustomBytecodeSubmission;

interface CustomContractPanelProps {
  vaults: VaultItem[];
  firewallEnabled: boolean;
  submitting: boolean;
  onSubmit: (submission: CustomContractSubmission) => void;
}

const ADDRESS_RE = /^0x[0-9a-fA-F]{40}$/;

function validateBytecodeHex(raw: string): { valid: boolean; byteLen: number; error: string | null } {
  const cleaned = raw.trim().replace(/^0x/i, "");
  if (!cleaned) {
    return { valid: false, byteLen: 0, error: null };
  }
  if (!/^[0-9a-fA-F]+$/.test(cleaned)) {
    return { valid: false, byteLen: 0, error: "Mã bytecode chỉ được chứa ký tự thập lục phân (0-9, a-f)." };
  }
  if (cleaned.length % 2 !== 0) {
    return { valid: false, byteLen: 0, error: "Chuỗi hex phải có độ dài chẵn." };
  }
  return { valid: true, byteLen: cleaned.length / 2, error: null };
}

export function CustomContractPanel({
  vaults,
  firewallEnabled,
  submitting,
  onSubmit,
}: CustomContractPanelProps) {
  const [mode, setMode] = useState<"address" | "bytecode">("address");
  const [subjectAddress, setSubjectAddress] = useState("");
  const [rpcUrl, setRpcUrl] = useState("");
  const [bytecodeHex, setBytecodeHex] = useState("");
  const [optionalBytecodeAddress, setOptionalBytecodeAddress] = useState("");
  const [sourceChainId, setSourceChainId] = useState<number>(1);
  const [depositEthStr, setDepositEthStr] = useState("1.0");

  const depositEth = Number(depositEthStr);
  const validDeposit = Number.isFinite(depositEth) && depositEth > 0;
  const trimmedAddress = subjectAddress.trim();
  const validAddress = ADDRESS_RE.test(trimmedAddress);
  const trimmedOptAddr = optionalBytecodeAddress.trim();
  const validOptAddr = !trimmedOptAddr || ADDRESS_RE.test(trimmedOptAddr);
  const bytecodeCheck = useMemo(() => validateBytecodeHex(bytecodeHex), [bytecodeHex]);

  const canSubmit =
    validDeposit &&
    !submitting &&
    (mode === "address"
      ? validAddress
      : bytecodeCheck.valid && validOptAddr && (firewallEnabled || ADDRESS_RE.test(trimmedOptAddr)));

  const quickExamples = useMemo(() => {
    const ponzi = vaults.find((v) => v.sample_id === "xspide_00439");
    const safe = vaults.find((v) => v.sample_id === "xspide_03506");
    return [
      ponzi
        ? { label: "Thử mẫu Ponzi (HyperYield)", address: ponzi.subject_address, tone: "bg-blush" }
        : null,
      safe
        ? { label: "Thử mẫu An toàn (CoreETH)", address: safe.subject_address, tone: "bg-lime-soft" }
        : null,
    ].filter((x): x is { label: string; address: string; tone: string } => x !== null);
  }, [vaults]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!canSubmit) return;

    if (mode === "address") {
      onSubmit({
        mode: "address",
        subjectAddress: trimmedAddress,
        rpcUrl: rpcUrl.trim() || undefined,
        sourceChainId,
        depositEth,
      });
    } else {
      onSubmit({
        mode: "bytecode",
        bytecodeHex: bytecodeHex.trim(),
        subjectAddress: trimmedOptAddr || undefined,
        sourceChainId,
        depositEth,
      });
    }
  };

  return (
    <section className="space-y-6">
      <PageTitle
        illustration={<ScanMascotSvg className="h-20 w-20 sm:h-24 sm:w-24" />}
        title="Quét hợp đồng bất kỳ"
        note="Dán địa chỉ 0x hoặc mã bytecode để kiểm tra rủi ro Ponzi ngay lập tức."
      />

      <div className="kt-sticker rounded-[28px] bg-white p-5 sm:p-8">
        {/* Mode Switcher */}
        <div className="flex flex-wrap items-center gap-2 border-b-2 border-ink/15 pb-5">
          <button
            type="button"
            onClick={() => setMode("address")}
            className={`kt-sticker-sm inline-flex items-center gap-2 rounded-full px-4 py-2 text-sm font-extrabold transition ${
              mode === "address" ? "bg-butter text-ink" : "bg-paper text-ink hover:bg-lime-soft"
            }`}
          >
            <Cpu className="h-4 w-4" />
            Địa chỉ hợp đồng 0x
          </button>
          <button
            type="button"
            onClick={() => setMode("bytecode")}
            className={`kt-sticker-sm inline-flex items-center gap-2 rounded-full px-4 py-2 text-sm font-extrabold transition ${
              mode === "bytecode" ? "bg-butter text-ink" : "bg-paper text-ink hover:bg-lime-soft"
            }`}
          >
            <Code2 className="h-4 w-4" />
            Mã Bytecode Hex
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-6 space-y-5">
          {mode === "address" ? (
            <div className="space-y-3">
              <label htmlFor="custom-address" className="block text-base font-extrabold text-ink">
                Địa chỉ hợp đồng (0x...)
              </label>
              <input
                id="custom-address"
                type="text"
                value={subjectAddress}
                onChange={(e) => setSubjectAddress(e.target.value)}
                placeholder="0x2c2e3baa2191cf325a28a01ff42340f2ae677572"
                className="w-full rounded-2xl border-2 border-ink bg-paper px-4 py-3.5 font-mono text-sm font-bold text-ink outline-none focus:bg-white"
              />
              {trimmedAddress && !validAddress && (
                <p className="text-xs font-extrabold text-danger">
                  Địa chỉ EVM phải bắt đầu bằng 0x và dài đúng 40 ký tự hex.
                </p>
              )}

              {quickExamples.length > 0 && (
                <div data-guide="scan-examples" className="flex flex-wrap items-center gap-2 pt-1">
                  <span className="text-xs font-extrabold uppercase tracking-wider text-muted">
                    Gợi ý nhanh:
                  </span>
                  {quickExamples.map((ex) => (
                    <button
                      key={ex.address}
                      type="button"
                      onClick={() => setSubjectAddress(ex.address)}
                      className={`kt-sticker-sm rounded-full px-3.5 py-1.5 text-xs font-extrabold text-ink transition hover:-translate-y-0.5 ${ex.tone}`}
                    >
                      {ex.label}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className="space-y-3">
              <div className="flex items-center justify-between gap-2">
                <label htmlFor="custom-bytecode" className="text-base font-extrabold text-ink">
                  Mã Bytecode EVM (Hex)
                </label>
                <span className="rounded-full border border-ink/30 bg-lime-soft px-2.5 py-0.5 font-mono text-xs font-extrabold text-ink tabular-nums">
                  {bytecodeCheck.byteLen} bytes
                </span>
              </div>
              <textarea
                id="custom-bytecode"
                rows={5}
                value={bytecodeHex}
                onChange={(e) => setBytecodeHex(e.target.value)}
                placeholder="0x608060405234801561001057600080fd5b50..."
                className="w-full rounded-2xl border-2 border-ink bg-paper p-4 font-mono text-xs font-bold text-ink outline-none focus:bg-white"
              />
              {bytecodeCheck.error && (
                <p className="text-xs font-extrabold text-danger">{bytecodeCheck.error}</p>
              )}
            </div>
          )}

          {/* Collapsible Advanced Options */}
          <details className="group rounded-2xl border-2 border-ink/25 bg-paper px-4 py-3">
            <summary className="flex list-none items-center justify-between gap-2 text-sm font-extrabold text-ink">
              <span>Tùy chọn nâng cao (RPC, Chain ID, số ETH)</span>
              <ChevronDown className="h-4 w-4 text-muted transition-transform group-open:rotate-180" />
            </summary>

            <div className="mt-4 grid grid-cols-1 gap-4 border-t-2 border-ink/15 pt-4 sm:grid-cols-2 lg:grid-cols-3">
              <div className="space-y-1.5">
                <label htmlFor="custom-deposit-eth" className="block text-xs font-extrabold text-muted">
                  Số tiền thử gửi (ETH)
                </label>
                <div className="relative">
                  <input
                    id="custom-deposit-eth"
                    type="number"
                    min="0.001"
                    step="0.1"
                    value={depositEthStr}
                    onChange={(e) => setDepositEthStr(e.target.value)}
                    className="w-full rounded-xl border-2 border-ink bg-white py-2 pl-3 pr-11 font-mono text-xs font-extrabold text-ink tabular-nums"
                  />
                  <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 font-mono text-[11px] font-extrabold text-muted">
                    ETH
                  </span>
                </div>
              </div>

              <div className="space-y-1.5">
                <label htmlFor="custom-source-chain" className="block text-xs font-extrabold text-muted">
                  Source Chain ID
                </label>
                <select
                  id="custom-source-chain"
                  value={sourceChainId}
                  onChange={(e) => setSourceChainId(Number(e.target.value))}
                  className="w-full rounded-xl border-2 border-ink bg-white px-3 py-2 text-xs font-bold text-ink"
                >
                  <option value={1}>1 (Ethereum Mainnet)</option>
                  <option value={11155111}>11155111 (Sepolia)</option>
                  <option value={421614}>421614 (Arbitrum Sepolia)</option>
                  <option value={31337}>31337 (Anvil Local)</option>
                </select>
              </div>

              {mode === "address" ? (
                <div className="space-y-1.5 sm:col-span-2 lg:col-span-1">
                  <label htmlFor="custom-rpc-url" className="block text-xs font-extrabold text-muted">
                    Source RPC URL (tùy chọn)
                  </label>
                  <input
                    id="custom-rpc-url"
                    type="url"
                    value={rpcUrl}
                    onChange={(e) => setRpcUrl(e.target.value)}
                    placeholder="http://127.0.0.1:8545"
                    className="w-full rounded-xl border-2 border-ink bg-white px-3 py-2 font-mono text-xs font-bold text-ink"
                  />
                </div>
              ) : (
                <div className="space-y-1.5 sm:col-span-2 lg:col-span-1">
                  <label htmlFor="bytecode-subject" className="block text-xs font-extrabold text-muted">
                    Địa chỉ tham chiếu {firewallEnabled ? "(tùy chọn)" : "(bắt buộc khi tắt khiên)"}
                  </label>
                  <input
                    id="bytecode-subject"
                    type="text"
                    value={optionalBytecodeAddress}
                    onChange={(e) => setOptionalBytecodeAddress(e.target.value)}
                    placeholder="0x0000...dead"
                    className="w-full rounded-xl border-2 border-ink bg-white px-3 py-2 font-mono text-xs font-bold text-ink"
                  />
                  {trimmedOptAddr && !validOptAddr && (
                    <p className="text-[11px] font-bold text-danger">Địa chỉ 0x không hợp lệ.</p>
                  )}
                </div>
              )}
            </div>
          </details>

          <div className="flex justify-end pt-1">
            <button
              type="submit"
              data-guide="scan-submit"
              disabled={!canSubmit}
              className={`kt-btn inline-flex items-center gap-2 rounded-full px-7 py-3.5 text-base font-black ${
                firewallEnabled ? "bg-lime-brand text-ink" : "bg-blush text-danger"
              }`}
            >
              {submitting ? (
                <>
                  <Loader2 className="h-5 w-5 animate-spin" />
                  Đang kiểm tra...
                </>
              ) : firewallEnabled ? (
                <>
                  <ShieldCheck className="h-5 w-5" />
                  Kiểm tra ngay
                </>
              ) : (
                <>
                  <ShieldAlert className="h-5 w-5" />
                  Gửi trực tiếp (không bảo vệ)
                </>
              )}
            </button>
          </div>
        </form>
      </div>
    </section>
  );
}
