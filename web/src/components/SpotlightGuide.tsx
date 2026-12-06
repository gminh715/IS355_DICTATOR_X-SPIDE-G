import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import { ArrowLeft, ArrowRight, Check, Compass, X } from "lucide-react";
import { useGuide } from "./GuideContext";
import { TOUR_STEPS, getInitialStepIndex, type GuideRuntimeContext } from "./guideData";

interface SpotlightGuideProps {
  ctx: GuideRuntimeContext;
}

interface CutoutRect {
  left: number;
  top: number;
  right: number;
  bottom: number;
  width: number;
  height: number;
}

type ArrowSide = "top" | "bottom" | "left" | "right" | null;

interface PopoverLayout {
  left: number;
  top: number;
  arrowSide: ArrowSide;
  arrowOffset: number;
}

function findVisibleGuideTarget(targetId: string): HTMLElement | null {
  const candidates = document.querySelectorAll<HTMLElement>(`[data-guide="${targetId}"]`);
  for (const el of candidates) {
    const rect = el.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) continue;
    const style = window.getComputedStyle(el);
    if (style.visibility === "hidden" || style.display === "none") continue;
    return el;
  }
  return null;
}

function computePopoverLayout(
  cut: CutoutRect,
  vw: number,
  vh: number,
  cardW: number,
  cardH: number,
): PopoverLayout {
  const margin = 12;
  const gap = 14;
  const safeBottom = vw < 768 ? vh - 74 : vh - margin;
  const clampX = (x: number) => Math.max(margin, Math.min(vw - cardW - margin, x));
  const clampY = (y: number) => Math.max(margin, Math.min(safeBottom - cardH, y));

  const cutCenterX = (cut.left + cut.right) / 2;
  const cutCenterY = (cut.top + cut.bottom) / 2;

  // 1. Below cutout
  if (cut.bottom + gap + cardH <= safeBottom) {
    const left = clampX(cutCenterX - cardW / 2);
    return {
      left,
      top: cut.bottom + gap,
      arrowSide: "top",
      arrowOffset: Math.max(20, Math.min(cardW - 20, cutCenterX - left)),
    };
  }

  // 2. Above cutout
  if (cut.top - gap - cardH >= margin) {
    const left = clampX(cutCenterX - cardW / 2);
    return {
      left,
      top: cut.top - gap - cardH,
      arrowSide: "bottom",
      arrowOffset: Math.max(20, Math.min(cardW - 20, cutCenterX - left)),
    };
  }

  // 3. Right of cutout
  if (cut.right + gap + cardW <= vw - margin) {
    const top = clampY(cutCenterY - cardH / 2);
    return {
      left: cut.right + gap,
      top,
      arrowSide: "left",
      arrowOffset: Math.max(20, Math.min(cardH - 20, cutCenterY - top)),
    };
  }

  // 4. Left of cutout
  if (cut.left - gap - cardW >= margin) {
    const top = clampY(cutCenterY - cardH / 2);
    return {
      left: cut.left - gap - cardW,
      top,
      arrowSide: "right",
      arrowOffset: Math.max(20, Math.min(cardH - 20, cutCenterY - top)),
    };
  }

  // 5. Fallback: place in the roomier vertical half without overflowing viewport
  const spaceBelow = safeBottom - cut.bottom;
  const spaceAbove = cut.top - margin;
  const preferBottom = spaceBelow >= spaceAbove;
  const left = clampX(cutCenterX - cardW / 2);
  const top = preferBottom
    ? Math.max(margin, safeBottom - cardH)
    : margin;

  return {
    left,
    top,
    arrowSide: null,
    arrowOffset: 0,
  };
}

export function SpotlightGuide({ ctx }: SpotlightGuideProps) {
  const { guideEnabled, setGuideEnabled, restartCount, restartGuide } = useGuide();
  const [stepIdx, setStepIdx] = useState<number>(() => getInitialStepIndex(ctx));
  const [targetRect, setTargetRect] = useState<DOMRect | null>(null);
  const [viewport, setViewport] = useState<{ vw: number; vh: number }>({
    vw: typeof window !== "undefined" ? window.innerWidth : 1280,
    vh: typeof window !== "undefined" ? window.innerHeight : 800,
  });
  const [cardSize, setCardSize] = useState<{ w: number; h: number }>({ w: 350, h: 220 });
  const [nudgeMsg, setNudgeMsg] = useState<string | null>(null);

  const cardRef = useRef<HTMLDivElement | null>(null);
  const nudgeTimerRef = useRef<number | null>(null);
  const blockAutoAdvanceRef = useRef<boolean>(false);
  const lastStepIdRef = useRef<string>("");

  const step = TOUR_STEPS[stepIdx] ?? TOUR_STEPS[0];

  // Reset starting step whenever Guide Mode is turned ON / restarted
  useEffect(() => {
    if (!guideEnabled) {
      setTargetRect(null);
      setNudgeMsg(null);
      lastStepIdRef.current = "";
      blockAutoAdvanceRef.current = false;
      return;
    }
    setStepIdx(getInitialStepIndex(ctx));
  }, [guideEnabled, restartCount]);

  // Auto-advance action steps when user completes the real UI action,
  // and gracefully re-sync if user closed the modal/drawer prematurely.
  useEffect(() => {
    if (!guideEnabled) return;

    if (stepIdx >= 4 && !ctx.modalOpen) {
      setStepIdx(getInitialStepIndex(ctx));
      return;
    }
    if (stepIdx >= 7 && !ctx.drawerOpen) {
      setStepIdx(6);
      return;
    }

    const doneNow = Boolean(step.kind === "action" && step.isCompleted?.(ctx));
    if (lastStepIdRef.current !== step.id) {
      lastStepIdRef.current = step.id;
      blockAutoAdvanceRef.current = doneNow;
      return;
    }

    if (!doneNow) {
      blockAutoAdvanceRef.current = false;
      return;
    }

    if (!blockAutoAdvanceRef.current && step.kind === "action" && doneNow) {
      setNudgeMsg(null);
      setStepIdx((prev) => Math.min(TOUR_STEPS.length - 1, prev + 1));
    }
  }, [guideEnabled, stepIdx, step, ctx]);

  // Escape key turns off Guide Mode cleanly
  useEffect(() => {
    if (!guideEnabled) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setGuideEnabled(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [guideEnabled, setGuideEnabled]);

  const measureTarget = useCallback(() => {
    if (!guideEnabled) return;
    setViewport({ vw: window.innerWidth, vh: window.innerHeight });
    const el = findVisibleGuideTarget(step.targetId);
    if (!el) {
      setTargetRect(null);
      return;
    }
    const r = el.getBoundingClientRect();
    setTargetRect((prev) => {
      if (
        prev &&
        Math.abs(prev.left - r.left) < 0.5 &&
        Math.abs(prev.top - r.top) < 0.5 &&
        Math.abs(prev.width - r.width) < 0.5 &&
        Math.abs(prev.height - r.height) < 0.5
      ) {
        return prev;
      }
      return r;
    });
  }, [guideEnabled, step.targetId]);

  // Scroll target smoothly into view on step change
  useEffect(() => {
    if (!guideEnabled) return;
    setNudgeMsg(null);
    let attempts = 0;
    let rafId = 0;

    const tryScroll = () => {
      const el = findVisibleGuideTarget(step.targetId);
      if (el) {
        el.scrollIntoView({ behavior: "smooth", block: "center", inline: "nearest" });
        measureTarget();
        return;
      }
      attempts += 1;
      if (attempts < 12) {
        rafId = window.requestAnimationFrame(tryScroll);
      }
    };

    tryScroll();
    return () => {
      if (rafId) window.cancelAnimationFrame(rafId);
    };
  }, [guideEnabled, stepIdx, step.targetId, measureTarget]);

  // Track layout changes, scrolling (including inner modal scroll), resize, and DOM mutations
  useEffect(() => {
    if (!guideEnabled) return;
    measureTarget();

    const onSync = () => measureTarget();
    window.addEventListener("scroll", onSync, true);
    window.addEventListener("scrollend", onSync, true);
    window.addEventListener("resize", onSync);

    const observer = new MutationObserver(() => {
      measureTarget();
    });
    observer.observe(document.body, {
      childList: true,
      subtree: true,
      attributes: true,
    });

    const el = findVisibleGuideTarget(step.targetId);
    const resizeObs =
      el && typeof ResizeObserver !== "undefined"
        ? new ResizeObserver(() => measureTarget())
        : null;
    if (el && resizeObs) {
      resizeObs.observe(el);
    }

    // Settle loop (~1200ms) so smooth scrolling inside modals & heavy SVG layouts (CFG) converge
    let frames = 0;
    let rafId = 0;
    const tick = () => {
      measureTarget();
      frames += 1;
      if (frames < 75) {
        rafId = window.requestAnimationFrame(tick);
      }
    };
    rafId = window.requestAnimationFrame(tick);
    const settleInterval = window.setInterval(measureTarget, 120);
    const stopIntervalTimer = window.setTimeout(() => window.clearInterval(settleInterval), 1400);

    return () => {
      window.removeEventListener("scroll", onSync, true);
      window.removeEventListener("scrollend", onSync, true);
      window.removeEventListener("resize", onSync);
      observer.disconnect();
      resizeObs?.disconnect();
      if (rafId) window.cancelAnimationFrame(rafId);
      window.clearInterval(settleInterval);
      window.clearTimeout(stopIntervalTimer);
    };
  }, [guideEnabled, stepIdx, ctx.activePage, ctx.modalOpen, ctx.drawerOpen, ctx.drawerTab, measureTarget]);

  // Measure actual Coachmark card dimensions after render
  useLayoutEffect(() => {
    if (!guideEnabled || !cardRef.current) return;
    const rect = cardRef.current.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {
      setCardSize((prev) =>
        Math.abs(prev.w - rect.width) < 1 && Math.abs(prev.h - rect.height) < 1
          ? prev
          : { w: rect.width, h: rect.height },
      );
    }
  }, [guideEnabled, stepIdx, nudgeMsg, ctx]);

  const triggerNudge = () => {
    setNudgeMsg(
      step.kind === "action"
        ? "Hãy bấm trực tiếp vào vùng đang sáng nhé!"
        : "Bấm 'Tiếp theo →' trên thẻ hướng dẫn để sang bước kế.",
    );
    if (nudgeTimerRef.current) window.clearTimeout(nudgeTimerRef.current);
    nudgeTimerRef.current = window.setTimeout(() => setNudgeMsg(null), 2400);
  };

  useEffect(() => {
    return () => {
      if (nudgeTimerRef.current) window.clearTimeout(nudgeTimerRef.current);
    };
  }, []);

  // OFF state: compact floating launcher pill
  if (!guideEnabled) {
    return (
      <div className="fixed bottom-20 right-3 z-[60] md:bottom-5 md:right-5">
        <button
          type="button"
          onClick={restartGuide}
          className="kt-btn inline-flex items-center gap-2 rounded-full bg-butter px-3.5 py-2 text-xs font-black text-ink"
        >
          <Compass className="h-4 w-4 text-ink" />
          <span>Bật hướng dẫn</span>
        </button>
      </div>
    );
  }

  // Target not mounted yet (e.g. during 520ms scan animation or loading): non-blocking top pill
  if (!targetRect) {
    return (
      <div className="fixed left-1/2 top-4 z-[70] -translate-x-1/2">
        <div className="kt-sticker-sm flex items-center gap-3 rounded-full bg-butter px-4 py-2 text-xs font-black text-ink">
          <span>
            Bước {stepIdx + 1}/{TOUR_STEPS.length} · Đang tải vùng hướng dẫn...
          </span>
          <button
            type="button"
            onClick={() => setGuideEnabled(false)}
            className="rounded-full border border-ink bg-paper px-2.5 py-0.5 text-[11px] font-black hover:bg-blush"
          >
            Tắt
          </button>
        </div>
      </div>
    );
  }

  const pad = 8;
  const { vw, vh } = viewport;
  const cut: CutoutRect = {
    left: Math.max(0, targetRect.left - pad),
    top: Math.max(0, targetRect.top - pad),
    right: Math.min(vw, targetRect.right + pad),
    bottom: Math.min(vh, targetRect.bottom + pad),
    width: 0,
    height: 0,
  };
  cut.width = Math.max(0, cut.right - cut.left);
  cut.height = Math.max(0, cut.bottom - cut.top);

  const effectiveCardW = Math.min(350, vw - 24);
  const pop = computePopoverLayout(cut, vw, vh, effectiveCardW, cardSize.h);
  const progressPct = Math.round(((stepIdx + 1) / TOUR_STEPS.length) * 100);
  const isLastStep = stepIdx >= TOUR_STEPS.length - 1;

  return (
    <>
      {/* 4-Panel Dimmed Spotlight Cutout (allows clicks ONLY inside the bright cutout hole) */}
      <div
        aria-hidden="true"
        onClick={triggerNudge}
        className="fixed left-0 top-0 z-[65] bg-ink/60"
        style={{ width: vw, height: cut.top }}
      />
      <div
        aria-hidden="true"
        onClick={triggerNudge}
        className="fixed left-0 z-[65] bg-ink/60"
        style={{ top: cut.bottom, width: vw, height: Math.max(0, vh - cut.bottom) }}
      />
      <div
        aria-hidden="true"
        onClick={triggerNudge}
        className="fixed left-0 z-[65] bg-ink/60"
        style={{ top: cut.top, width: cut.left, height: cut.height }}
      />
      <div
        aria-hidden="true"
        onClick={triggerNudge}
        className="fixed z-[65] bg-ink/60"
        style={{
          top: cut.top,
          left: cut.right,
          width: Math.max(0, vw - cut.right),
          height: cut.height,
        }}
      />

      {/* Glowing Cutout Frame */}
      <div
        aria-hidden="true"
        className="kt-guide-ring pointer-events-none fixed z-[66] rounded-2xl border-[3px] border-lime-brand"
        style={{
          left: cut.left,
          top: cut.top,
          width: cut.width,
          height: cut.height,
        }}
      />

      {/* Anchored Directional Coachmark Popover */}
      <div
        key={step.id}
        ref={cardRef}
        role="dialog"
        aria-label={`Hướng dẫn bước ${stepIdx + 1}`}
        className={`kt-sticker fixed z-[70] rounded-[24px] bg-paper ${
          nudgeMsg ? "kt-nudge" : "kt-fade-up"
        }`}
        style={{
          left: pop.left,
          top: pop.top,
          width: effectiveCardW,
        }}
      >
        {/* Directional Pointer Triangle */}
        {pop.arrowSide === "top" && (
          <span
            aria-hidden="true"
            className="absolute -top-2.5 h-4 w-4 -translate-x-1/2 rotate-45 border-l-[2.5px] border-t-[2.5px] border-ink bg-butter"
            style={{ left: pop.arrowOffset }}
          />
        )}
        {pop.arrowSide === "bottom" && (
          <span
            aria-hidden="true"
            className="absolute -bottom-2.5 h-4 w-4 -translate-x-1/2 rotate-45 border-b-[2.5px] border-r-[2.5px] border-ink bg-paper"
            style={{ left: pop.arrowOffset }}
          />
        )}
        {pop.arrowSide === "left" && (
          <span
            aria-hidden="true"
            className="absolute -left-2.5 h-4 w-4 -translate-y-1/2 rotate-45 border-b-[2.5px] border-l-[2.5px] border-ink bg-paper"
            style={{ top: pop.arrowOffset }}
          />
        )}
        {pop.arrowSide === "right" && (
          <span
            aria-hidden="true"
            className="absolute -right-2.5 h-4 w-4 -translate-y-1/2 rotate-45 border-r-[2.5px] border-t-[2.5px] border-ink bg-paper"
            style={{ top: pop.arrowOffset }}
          />
        )}

        {/* Header Bar */}
        <div className="relative overflow-hidden rounded-t-[21px] border-b-2 border-ink bg-butter px-4 py-2.5">
          <div className="flex items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-black uppercase tracking-wider text-ink">
              <Compass className="h-3.5 w-3.5" />
              Bước {stepIdx + 1} / {TOUR_STEPS.length}
            </span>
            <button
              type="button"
              onClick={() => setGuideEnabled(false)}
              aria-label="Tắt chế độ hướng dẫn"
              title="Tắt hướng dẫn"
              className="inline-flex items-center gap-1 rounded-full border-2 border-ink bg-paper px-2.5 py-0.5 text-[11px] font-black text-ink hover:bg-blush hover:text-danger"
            >
              <span>Tắt</span>
              <X className="h-3 w-3" />
            </button>
          </div>
          <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full border border-ink bg-paper">
            <div
              className="h-full rounded-full bg-forest transition-all duration-300"
              style={{ width: `${progressPct}%` }}
            />
          </div>
        </div>

        {/* Body */}
        <div className="space-y-3 p-4">
          <div>
            <h3 className="kt-display text-base leading-snug text-ink">{step.title}</h3>
            <p className="mt-1.5 text-xs font-bold leading-relaxed text-ink/85 sm:text-[13px]">
              {step.body(ctx)}
            </p>
          </div>

          {nudgeMsg && (
            <p className="rounded-xl border-2 border-ink bg-butter px-3 py-1.5 text-xs font-black text-ink">
              {nudgeMsg}
            </p>
          )}

          {/* Action / Read Controls */}
          {step.kind === "action" ? (
            <div className="space-y-2.5 pt-0.5">
              <div className="rounded-2xl border-2 border-ink bg-lime-soft px-3 py-2 text-center text-xs font-black text-forest">
                {step.actionHint ?? "👆 Bấm trực tiếp vào vùng sáng để tiếp tục"}
              </div>
              <div className="flex items-center justify-between gap-2">
                {stepIdx > 0 ? (
                  <button
                    type="button"
                    onClick={() => setStepIdx((i) => Math.max(0, i - 1))}
                    className="inline-flex items-center gap-1 rounded-full border-2 border-ink bg-white px-3 py-1 text-xs font-extrabold text-ink hover:bg-butter"
                  >
                    <ArrowLeft className="h-3.5 w-3.5" />
                    Quay lại
                  </button>
                ) : (
                  <span />
                )}
                <button
                  type="button"
                  onClick={() => setStepIdx((i) => Math.min(TOUR_STEPS.length - 1, i + 1))}
                  className="text-xs font-extrabold text-muted underline hover:text-ink"
                >
                  Bỏ qua bước này
                </button>
              </div>
            </div>
          ) : (
            <div className="flex items-center justify-between gap-2 pt-1">
              {stepIdx > 0 ? (
                <button
                  type="button"
                  onClick={() => setStepIdx((i) => Math.max(0, i - 1))}
                  className="inline-flex items-center gap-1 rounded-full border-2 border-ink bg-white px-3.5 py-2 text-xs font-extrabold text-ink hover:bg-butter"
                >
                  <ArrowLeft className="h-3.5 w-3.5" />
                  Quay lại
                </button>
              ) : (
                <span />
              )}

              {isLastStep ? (
                <button
                  type="button"
                  onClick={() => setGuideEnabled(false)}
                  className="kt-btn inline-flex items-center gap-1.5 rounded-full bg-lime-brand px-5 py-2 text-xs font-black text-ink"
                >
                  <Check className="h-4 w-4" />
                  Hoàn thành
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => setStepIdx((i) => Math.min(TOUR_STEPS.length - 1, i + 1))}
                  className="kt-btn inline-flex items-center gap-1.5 rounded-full bg-lime-brand px-5 py-2 text-xs font-black text-ink"
                >
                  Tiếp theo
                  <ArrowRight className="h-3.5 w-3.5" />
                </button>
              )}
            </div>
          )}
        </div>
      </div>
    </>
  );
}
