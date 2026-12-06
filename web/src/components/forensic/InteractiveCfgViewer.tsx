import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  Compass,
  Crosshair,
  GitBranch,
  Layers,
  Maximize2,
  RotateCcw,
  Terminal,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import type { CfgEdge, CfgGraph, CfgNode, TransitionGraph } from "../../api/types";

interface InteractiveCfgViewerProps {
  cfg: CfgGraph;
  transitionGraph: TransitionGraph;
}

type RoleFilter =
  | "all"
  | "loop_call"
  | "selfdestruct"
  | "call"
  | "callvalue"
  | "sstore"
  | "loop";

interface NodePos {
  x: number;
  y: number;
}

interface Viewport {
  x: number;
  y: number;
  scale: number;
}

const NODE_W = 148;
const NODE_H = 58;
const GAP_X = 34;
const GAP_Y = 56;
const MAX_PER_ROW = 7;
const PADDING_X = 48;
const PADDING_Y = 44;
const CANVAS_W = 860;
const CANVAS_H = 440;

interface RoleStyle {
  badge: string;
  stroke: string;
  fill: string;
  badgeColor: string;
  pillClass: string;
}

function getRoleStyle(role: string): RoleStyle {
  switch (role) {
    case "loop_call":
      return {
        badge: "LOOP+CALL",
        stroke: "#c92a2a",
        fill: "#ffd9d2",
        badgeColor: "#c92a2a",
        pillClass: "border-ink bg-blush text-danger",
      };
    case "selfdestruct":
      return {
        badge: "SELFDESTRUCT",
        stroke: "#c92a2a",
        fill: "#ffd9d2",
        badgeColor: "#c92a2a",
        pillClass: "border-ink bg-blush text-danger",
      };
    case "call":
      return {
        badge: "CALL",
        stroke: "#13231b",
        fill: "#ffe27a",
        badgeColor: "#9a3412",
        pillClass: "border-ink bg-butter text-ink",
      };
    case "callvalue":
      return {
        badge: "CALLVALUE",
        stroke: "#13231b",
        fill: "#ffe27a",
        badgeColor: "#92400e",
        pillClass: "border-ink bg-butter text-ink",
      };
    case "sstore":
      return {
        badge: "SSTORE",
        stroke: "#13231b",
        fill: "#edf8d9",
        badgeColor: "#075e38",
        pillClass: "border-ink bg-lime-soft text-forest",
      };
    case "loop":
      return {
        badge: "CYCLE",
        stroke: "#13231b",
        fill: "#cfe8ff",
        badgeColor: "#0369a1",
        pillClass: "border-ink bg-sky-soft text-ink",
      };
    default:
      return {
        badge: "BLOCK",
        stroke: "#13231b",
        fill: "#ffffff",
        badgeColor: "#55655c",
        pillClass: "border-ink/40 bg-paper text-muted",
      };
  }
}

function mnemonicColorClass(mnemonic: string): string {
  if (mnemonic === "SELFDESTRUCT") return "text-blush font-bold";
  if (
    mnemonic === "CALL" ||
    mnemonic === "DELEGATECALL" ||
    mnemonic === "CALLCODE" ||
    mnemonic === "STATICCALL"
  ) {
    return "text-butter font-bold";
  }
  if (mnemonic === "CALLVALUE" || mnemonic === "CALLDATALOAD") {
    return "text-gold font-semibold";
  }
  if (mnemonic === "SSTORE" || mnemonic === "SLOAD") {
    return "text-lime-brand font-semibold";
  }
  if (mnemonic === "JUMP" || mnemonic === "JUMPI" || mnemonic === "JUMPDEST") {
    return "text-sky-soft font-semibold";
  }
  return "text-paper/90";
}

function pickInitialBlockId(nodes: CfgNode[]): number | null {
  if (nodes.length === 0) return null;
  const priorities: Array<(n: CfgNode) => boolean> = [
    (n) => n.risk_role === "loop_call",
    (n) => n.risk_role === "selfdestruct",
    (n) => n.risk_role === "call",
    (n) => n.risk_role === "callvalue",
    (n) => n.risk_role === "loop",
    (n) => n.block_id === 0,
  ];
  for (const pred of priorities) {
    const match = nodes.find(pred);
    if (match) return match.block_id;
  }
  return nodes[0].block_id;
}

function computeLayeredLayout(nodes: CfgNode[], edges: CfgEdge[]) {
  const positions: Record<number, NodePos> = {};
  if (nodes.length === 0) {
    return {
      positions,
      bounds: { minX: 0, minY: 0, maxX: CANVAS_W, maxY: CANVAS_H },
      unreachableBandY: null as number | null,
    };
  }

  const incoming = new Map<number, number[]>();
  for (const e of edges) {
    if (e.source === e.target) continue;
    const list = incoming.get(e.target) ?? [];
    list.push(e.source);
    incoming.set(e.target, list);
  }

  const levelMap = new Map<number, CfgNode[]>();
  const unreachable: CfgNode[] = [];

  for (const node of nodes) {
    if (node.level < 0) {
      unreachable.push(node);
    } else {
      const bucket = levelMap.get(node.level) ?? [];
      bucket.push(node);
      levelMap.set(node.level, bucket);
    }
  }

  const sortedLevels = Array.from(levelMap.keys()).sort((a, b) => a - b);
  const maxColsInReachable = Math.min(
    MAX_PER_ROW,
    Math.max(1, ...sortedLevels.map((lvl) => Math.min(MAX_PER_ROW, levelMap.get(lvl)?.length ?? 1))),
  );
  const targetRowSpan =
    maxColsInReachable * NODE_W + Math.max(0, maxColsInReachable - 1) * GAP_X;

  let cursorY = PADDING_Y;

  for (const lvl of sortedLevels) {
    const bucket = [...(levelMap.get(lvl) ?? [])];
    bucket.sort((a, b) => {
      const parentsA = (incoming.get(a.block_id) ?? []).filter((pid) => positions[pid] !== undefined);
      const parentsB = (incoming.get(b.block_id) ?? []).filter((pid) => positions[pid] !== undefined);
      const avgA =
        parentsA.length > 0
          ? parentsA.reduce((acc, pid) => acc + positions[pid].x, 0) / parentsA.length
          : Number.MAX_SAFE_INTEGER;
      const avgB =
        parentsB.length > 0
          ? parentsB.reduce((acc, pid) => acc + positions[pid].x, 0) / parentsB.length
          : Number.MAX_SAFE_INTEGER;
      if (avgA !== avgB) return avgA - avgB;
      return a.block_id - b.block_id;
    });

    for (let i = 0; i < bucket.length; i += MAX_PER_ROW) {
      const slice = bucket.slice(i, i + MAX_PER_ROW);
      const rowWidth = slice.length * NODE_W + Math.max(0, slice.length - 1) * GAP_X;
      const startX = PADDING_X + Math.max(0, (targetRowSpan - rowWidth) / 2);
      slice.forEach((node, colIdx) => {
        positions[node.block_id] = {
          x: startX + colIdx * (NODE_W + GAP_X),
          y: cursorY,
        };
      });
      cursorY += NODE_H + GAP_Y;
    }
  }

  let unreachableBandY: number | null = null;
  if (unreachable.length > 0) {
    if (sortedLevels.length > 0) {
      cursorY += 28;
    }
    unreachableBandY = cursorY - 22;
    const sortedUnreachable = [...unreachable].sort((a, b) => a.block_id - b.block_id);
    for (let i = 0; i < sortedUnreachable.length; i += MAX_PER_ROW) {
      const slice = sortedUnreachable.slice(i, i + MAX_PER_ROW);
      slice.forEach((node, colIdx) => {
        positions[node.block_id] = {
          x: PADDING_X + colIdx * (NODE_W + GAP_X),
          y: cursorY,
        };
      });
      cursorY += NODE_H + GAP_Y;
    }
  }

  let minX = Infinity;
  let minY = Infinity;
  let maxX = -Infinity;
  let maxY = -Infinity;
  for (const pos of Object.values(positions)) {
    if (pos.x < minX) minX = pos.x;
    if (pos.y < minY) minY = pos.y;
    if (pos.x + NODE_W > maxX) maxX = pos.x + NODE_W;
    if (pos.y + NODE_H > maxY) maxY = pos.y + NODE_H;
  }

  if (!Number.isFinite(minX)) {
    return {
      positions,
      bounds: { minX: 0, minY: 0, maxX: CANVAS_W, maxY: CANVAS_H },
      unreachableBandY,
    };
  }

  return {
    positions,
    bounds: {
      minX: minX - PADDING_X,
      minY: minY - PADDING_Y,
      maxX: maxX + PADDING_X,
      maxY: maxY + PADDING_Y,
    },
    unreachableBandY,
  };
}

function buildEdgePath(src: NodePos, dst: NodePos, isSelfLoop: boolean): string {
  if (isSelfLoop) {
    const x1 = src.x + NODE_W;
    const y1 = src.y + 16;
    const x2 = src.x + NODE_W;
    const y2 = src.y + NODE_H - 16;
    return `M ${x1} ${y1} C ${x1 + 38} ${y1 - 24}, ${x2 + 38} ${y2 + 24}, ${x2} ${y2}`;
  }

  const sx = src.x + NODE_W / 2;
  const sy = src.y + NODE_H;
  const dx = dst.x + NODE_W / 2;
  const dy = dst.y;

  if (dst.y <= src.y) {
    const startX = src.x + NODE_W;
    const startY = src.y + NODE_H / 2;
    const endX = dst.x + NODE_W;
    const endY = dst.y + NODE_H / 2;
    const offset = Math.max(48, Math.abs(src.y - dst.y) * 0.25 + 42);
    const ctrlX = Math.max(startX, endX) + offset;
    return `M ${startX} ${startY} C ${ctrlX} ${startY}, ${ctrlX} ${endY}, ${endX} ${endY}`;
  }

  const midY = Math.max(36, Math.abs(dy - sy) * 0.48);
  return `M ${sx} ${sy} C ${sx} ${sy + midY}, ${dx} ${dy - midY}, ${dx} ${dy}`;
}

export function InteractiveCfgViewer({ cfg, transitionGraph }: InteractiveCfgViewerProps) {
  const [subView, setSubView] = useState<"cfg" | "transitions">("cfg");
  const [roleFilter, setRoleFilter] = useState<RoleFilter>("all");
  const [selectedBlockId, setSelectedBlockId] = useState<number | null>(() =>
    pickInitialBlockId(cfg.nodes),
  );
  const [nodeOffsets, setNodeOffsets] = useState<Record<number, { dx: number; dy: number }>>({});
  const [viewport, setViewport] = useState<Viewport>({ x: 24, y: 20, scale: 0.85 });

  const containerRef = useRef<HTMLDivElement | null>(null);
  const dragStateRef = useRef<{
    kind: "pan" | "node";
    blockId?: number;
    startClientX: number;
    startClientY: number;
    origVpX: number;
    origVpY: number;
    origDx: number;
    origDy: number;
    moved: boolean;
  } | null>(null);
  const suppressNextClickRef = useRef(false);

  const layout = useMemo(() => computeLayeredLayout(cfg.nodes, cfg.edges), [cfg.nodes, cfg.edges]);

  const getFitViewport = useCallback((): Viewport => {
    const bw = Math.max(100, layout.bounds.maxX - layout.bounds.minX);
    const bh = Math.max(100, layout.bounds.maxY - layout.bounds.minY);
    const scale = Math.max(0.22, Math.min(1.15, Math.min(CANVAS_W / bw, CANVAS_H / bh) * 0.94));
    const x = (CANVAS_W - bw * scale) / 2 - layout.bounds.minX * scale;
    const y = (CANVAS_H - bh * scale) / 2 - layout.bounds.minY * scale;
    return { x, y, scale };
  }, [layout.bounds]);

  useEffect(() => {
    setNodeOffsets({});
    setRoleFilter("all");
    const initialId = pickInitialBlockId(cfg.nodes);
    setSelectedBlockId(initialId);
    setViewport(getFitViewport());
  }, [cfg, getFitViewport]);

  const effectivePositions = useMemo(() => {
    const out: Record<number, NodePos> = {};
    for (const node of cfg.nodes) {
      const base = layout.positions[node.block_id] ?? { x: 0, y: 0 };
      const off = nodeOffsets[node.block_id];
      out[node.block_id] = off ? { x: base.x + off.dx, y: base.y + off.dy } : base;
    }
    return out;
  }, [cfg.nodes, layout.positions, nodeOffsets]);

  const nodeMap = useMemo(() => {
    const map = new Map<number, CfgNode>();
    for (const n of cfg.nodes) map.set(n.block_id, n);
    return map;
  }, [cfg.nodes]);

  const adjacency = useMemo(() => {
    const preds = new Map<number, number[]>();
    const succs = new Map<number, number[]>();
    for (const e of cfg.edges) {
      const sList = succs.get(e.source) ?? [];
      if (!sList.includes(e.target)) sList.push(e.target);
      succs.set(e.source, sList);

      const pList = preds.get(e.target) ?? [];
      if (!pList.includes(e.source)) pList.push(e.source);
      preds.set(e.target, pList);
    }
    return { preds, succs };
  }, [cfg.edges]);

  const roleCounts = useMemo(() => {
    const counts: Record<RoleFilter, number> = {
      all: cfg.nodes.length,
      loop_call: 0,
      selfdestruct: 0,
      call: 0,
      callvalue: 0,
      sstore: 0,
      loop: 0,
    };
    for (const n of cfg.nodes) {
      if (n.in_call_cycle || n.risk_role === "loop_call") counts.loop_call += 1;
      if (n.has_selfdestruct) counts.selfdestruct += 1;
      if (n.has_call) counts.call += 1;
      if (n.has_callvalue) counts.callvalue += 1;
      if (n.has_sstore) counts.sstore += 1;
      if (n.in_cycle) counts.loop += 1;
    }
    return counts;
  }, [cfg.nodes]);

  const riskyBlocks = useMemo(
    () =>
      cfg.nodes.filter(
        (n) =>
          n.risk_role === "loop_call" ||
          n.risk_role === "selfdestruct" ||
          n.risk_role === "call" ||
          n.risk_role === "callvalue",
      ),
    [cfg.nodes],
  );

  const nodeMatchesFilter = useCallback(
    (node: CfgNode) => {
      switch (roleFilter) {
        case "loop_call":
          return node.risk_role === "loop_call" || node.in_call_cycle;
        case "selfdestruct":
          return node.has_selfdestruct;
        case "call":
          return node.has_call;
        case "callvalue":
          return node.has_callvalue;
        case "sstore":
          return node.has_sstore;
        case "loop":
          return node.in_cycle;
        default:
          return true;
      }
    },
    [roleFilter],
  );

  const centerOnNode = useCallback(
    (blockId: number, targetScale = 1.0) => {
      const pos = effectivePositions[blockId];
      if (!pos) return;
      const scale = Math.max(0.25, Math.min(2.0, targetScale));
      setViewport({
        scale,
        x: CANVAS_W / 2 - (pos.x + NODE_W / 2) * scale,
        y: CANVAS_H / 2 - (pos.y + NODE_H / 2) * scale,
      });
    },
    [effectivePositions],
  );

  const handleSelectAndPanIfNeeded = useCallback(
    (blockId: number, recenter = false) => {
      setSelectedBlockId(blockId);
      if (recenter) {
        centerOnNode(blockId, Math.max(viewport.scale, 0.95));
      }
    },
    [centerOnNode, viewport.scale],
  );

  const handleFocusRisky = () => {
    if (riskyBlocks.length === 0) {
      setViewport(getFitViewport());
      return;
    }
    const target = riskyBlocks[0];
    setSelectedBlockId(target.block_id);
    centerOnNode(target.block_id, 1.0);
  };

  const handleJumpNextRisky = () => {
    if (riskyBlocks.length === 0) return;
    const currentIdx = riskyBlocks.findIndex((n) => n.block_id === selectedBlockId);
    const next = riskyBlocks[(currentIdx + 1) % riskyBlocks.length];
    setSelectedBlockId(next.block_id);
    centerOnNode(next.block_id, Math.max(viewport.scale, 0.95));
  };

  const handleZoomBy = (factor: number) => {
    setViewport((prev) => {
      const nextScale = Math.max(0.2, Math.min(2.5, prev.scale * factor));
      const ratio = nextScale / prev.scale;
      const cx = CANVAS_W / 2;
      const cy = CANVAS_H / 2;
      return {
        scale: nextScale,
        x: cx - (cx - prev.x) * ratio,
        y: cy - (cy - prev.y) * ratio,
      };
    });
  };

  useEffect(() => {
    const el = containerRef.current;
    if (!el || subView !== "cfg") return;

    const onWheel = (e: WheelEvent) => {
      e.preventDefault();
      const rect = el.getBoundingClientRect();
      if (rect.width <= 0 || rect.height <= 0) return;
      const svgX = ((e.clientX - rect.left) / rect.width) * CANVAS_W;
      const svgY = ((e.clientY - rect.top) / rect.height) * CANVAS_H;
      const factor = e.deltaY < 0 ? 1.14 : 0.88;

      setViewport((prev) => {
        const nextScale = Math.max(0.2, Math.min(2.5, prev.scale * factor));
        const ratio = nextScale / prev.scale;
        return {
          scale: nextScale,
          x: svgX - (svgX - prev.x) * ratio,
          y: svgY - (svgY - prev.y) * ratio,
        };
      });
    };

    el.addEventListener("wheel", onWheel, { passive: false });
    return () => el.removeEventListener("wheel", onWheel);
  }, [subView]);

  const handleCanvasPointerDown = (e: React.PointerEvent<SVGSVGElement>) => {
    if (e.button !== 0) return;
    e.currentTarget.setPointerCapture(e.pointerId);
    dragStateRef.current = {
      kind: "pan",
      startClientX: e.clientX,
      startClientY: e.clientY,
      origVpX: viewport.x,
      origVpY: viewport.y,
      origDx: 0,
      origDy: 0,
      moved: false,
    };
  };

  const handleNodePointerDown = (e: React.PointerEvent<SVGGElement>, blockId: number) => {
    if (e.button !== 0) return;
    e.stopPropagation();
    const svgEl = e.currentTarget.ownerSVGElement;
    if (svgEl) svgEl.setPointerCapture(e.pointerId);
    const off = nodeOffsets[blockId] ?? { dx: 0, dy: 0 };
    dragStateRef.current = {
      kind: "node",
      blockId,
      startClientX: e.clientX,
      startClientY: e.clientY,
      origVpX: viewport.x,
      origVpY: viewport.y,
      origDx: off.dx,
      origDy: off.dy,
      moved: false,
    };
  };

  const handleCanvasPointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    const drag = dragStateRef.current;
    if (!drag) return;
    const dxScreen = e.clientX - drag.startClientX;
    const dyScreen = e.clientY - drag.startClientY;
    if (Math.hypot(dxScreen, dyScreen) > 4) {
      drag.moved = true;
    }
    if (!drag.moved) return;

    const rect = containerRef.current?.getBoundingClientRect();
    const scaleX = rect && rect.width > 0 ? CANVAS_W / rect.width : 1;
    const scaleY = rect && rect.height > 0 ? CANVAS_H / rect.height : 1;
    const dxSvg = dxScreen * scaleX;
    const dySvg = dyScreen * scaleY;

    if (drag.kind === "pan") {
      setViewport((prev) => ({
        ...prev,
        x: drag.origVpX + dxSvg,
        y: drag.origVpY + dySvg,
      }));
    } else if (drag.kind === "node" && drag.blockId !== undefined) {
      const bid = drag.blockId;
      setNodeOffsets((prev) => ({
        ...prev,
        [bid]: {
          dx: drag.origDx + dxSvg / viewport.scale,
          dy: drag.origDy + dySvg / viewport.scale,
        },
      }));
    }
  };

  const handleCanvasPointerUp = (e: React.PointerEvent<SVGSVGElement>) => {
    const drag = dragStateRef.current;
    if (!drag) return;
    if (e.currentTarget.hasPointerCapture(e.pointerId)) {
      e.currentTarget.releasePointerCapture(e.pointerId);
    }
    if (drag.moved) {
      suppressNextClickRef.current = true;
    }
    dragStateRef.current = null;
  };

  const selectedNode = selectedBlockId !== null ? nodeMap.get(selectedBlockId) ?? null : null;
  const selectedPreds = selectedNode ? adjacency.preds.get(selectedNode.block_id) ?? [] : [];
  const selectedSuccs = selectedNode ? adjacency.succs.get(selectedNode.block_id) ?? [] : [];

  return (
    <div className="space-y-3.5">
      {/* Sub-view Switcher & Summary */}
      <div className="flex flex-wrap items-center justify-between gap-2.5">
        <div className="inline-flex rounded-full border-2 border-ink bg-paper p-0.5 text-xs">
          <button
            type="button"
            onClick={() => setSubView("cfg")}
            className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 font-extrabold transition ${
              subView === "cfg" ? "bg-butter text-ink" : "text-muted hover:text-ink"
            }`}
          >
            <GitBranch className="h-3.5 w-3.5" />
            Đồ thị khối (CFG)
          </button>
          <button
            type="button"
            onClick={() => setSubView("transitions")}
            className={`inline-flex items-center gap-1.5 rounded-full px-3.5 py-1.5 font-extrabold transition ${
              subView === "transitions" ? "bg-butter text-ink" : "text-muted hover:text-ink"
            }`}
          >
            <Layers className="h-3.5 w-3.5" />
            Chuyển tiếp Opcode ({transitionGraph.summary.rendered_edges})
          </button>
        </div>

        <div
          data-guide="cfg-summary-bar"
          className="flex flex-wrap items-center gap-2 font-mono text-[11px] font-bold text-ink tabular-nums"
        >
          <span className="rounded-full border border-ink/30 bg-paper px-3 py-1">
            Khối: <strong>{cfg.summary.rendered_blocks}</strong>/{cfg.summary.total_blocks}
          </span>
          <span className="rounded-full border border-ink/30 bg-sky-soft/60 px-3 py-1">
            Vòng lặp SCC: <strong>{cfg.summary.n_scc_cycles}</strong>
          </span>
          <span className="rounded-full border border-ink/30 bg-butter/70 px-3 py-1">
            Nhảy động: <strong>{(cfg.summary.unresolved_jump_ratio * 100).toFixed(1)}%</strong>
          </span>
        </div>
      </div>

      {subView === "transitions" ? (
        <div className="space-y-3 rounded-2xl border-2 border-ink bg-paper p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b-2 border-ink/15 pb-3">
            <div>
              <h4 className="text-xs font-black uppercase tracking-wider text-ink">
                Các cặp chuyển tiếp Opcode nổi bật
              </h4>
              <p className="mt-0.5 text-[11px] font-semibold text-muted">
                Hiển thị top {transitionGraph.summary.rendered_edges} /{" "}
                {transitionGraph.summary.total_edges} cạnh chuyển tiếp có hướng.
              </p>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {transitionGraph.nodes
                .filter((n) => n.is_key_opcode)
                .map((n) => (
                  <span
                    key={n.id}
                    className="rounded-full border border-ink bg-butter px-2.5 py-0.5 font-mono text-[10px] font-black text-ink"
                  >
                    {n.opcode}
                  </span>
                ))}
            </div>
          </div>

          {transitionGraph.edges.length === 0 ? (
            <div className="py-6 text-center text-xs font-bold text-muted">
              Không có cạnh chuyển tiếp opcode nào.
            </div>
          ) : (
            <div className="max-h-96 space-y-1.5 overflow-y-auto pr-1">
              {transitionGraph.edges.map((edge, idx) => (
                <div
                  key={`${edge.source}-${edge.target}-${idx}`}
                  className="grid grid-cols-[175px_1fr_72px] items-center gap-3 rounded-xl border border-ink/20 bg-white px-3 py-2 text-xs"
                >
                  <div className="flex items-center gap-1.5 font-mono font-bold text-ink">
                    <span className="truncate">{edge.source}</span>
                    <ArrowRight className="h-3 w-3 shrink-0 text-forest" />
                    <span className="truncate">{edge.target}</span>
                  </div>
                  <div className="h-2.5 overflow-hidden rounded-full border border-ink/20 bg-paper">
                    <div
                      className="h-full rounded-full bg-forest"
                      style={{ width: `${Math.max(4, edge.normalized_weight * 100)}%` }}
                    />
                  </div>
                  <div className="text-right font-mono text-[11px] font-bold text-ink tabular-nums">
                    {edge.weight.toFixed(4)}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      ) : (
        <>
          {cfg.summary.truncated && (
            <div className="flex items-center gap-2 rounded-2xl border-2 border-ink bg-butter px-3.5 py-2 text-xs font-bold text-ink">
              <AlertTriangle className="h-4 w-4 shrink-0" />
              <span>
                Hiển thị <strong>{cfg.summary.rendered_blocks}</strong> /{" "}
                <strong>{cfg.summary.total_blocks}</strong> khối cơ bản (ưu tiên các khối chứa{" "}
                <code className="font-mono">LOOP+CALL</code>,{" "}
                <code className="font-mono">SELFDESTRUCT</code> và vòng lặp).
              </span>
            </div>
          )}

          {/* Role Filter Pills */}
          <div className="flex flex-wrap items-center gap-1.5">
            {(
              [
                { key: "all", label: "Tất cả", count: roleCounts.all },
                { key: "loop_call", label: "Loop+CALL", count: roleCounts.loop_call },
                { key: "selfdestruct", label: "SELFDESTRUCT", count: roleCounts.selfdestruct },
                { key: "call", label: "CALL", count: roleCounts.call },
                { key: "callvalue", label: "CALLVALUE", count: roleCounts.callvalue },
                { key: "sstore", label: "SSTORE", count: roleCounts.sstore },
                { key: "loop", label: "Cycle", count: roleCounts.loop },
              ] as const
            ).map((pill) => {
              const active = roleFilter === pill.key;
              return (
                <button
                  key={pill.key}
                  type="button"
                  disabled={pill.count === 0 && pill.key !== "all"}
                  onClick={() => setRoleFilter(pill.key)}
                  className={`inline-flex items-center gap-1.5 rounded-full border-2 border-ink px-3 py-1 text-[11px] font-extrabold transition disabled:opacity-35 ${
                    active ? "bg-butter text-ink" : "bg-paper text-ink hover:bg-lime-soft"
                  }`}
                >
                  <span>{pill.label}</span>
                  <span className="font-mono text-[10px] text-muted tabular-nums">{pill.count}</span>
                </button>
              );
            })}
          </div>

          {/* Split Light Canvas + Dark Terminal Opcode Inspector */}
          <div className="grid grid-cols-1 gap-3.5 lg:grid-cols-[1.45fr_1fr]">
            {/* Left: Interactive Light SVG CFG */}
            <div className="flex flex-col overflow-hidden rounded-2xl border-2 border-ink bg-paper">
              {/* Toolbar */}
              <div className="flex flex-wrap items-center justify-between gap-2 border-b-2 border-ink/15 bg-white px-3 py-2">
                <div className="flex flex-wrap items-center gap-1">
                  <button
                    type="button"
                    onClick={() => handleZoomBy(1.2)}
                    title="Phóng to"
                    className="rounded-lg border-2 border-ink/30 bg-paper p-1.5 text-ink hover:border-ink hover:bg-butter"
                  >
                    <ZoomIn className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => handleZoomBy(0.82)}
                    title="Thu nhỏ"
                    className="rounded-lg border-2 border-ink/30 bg-paper p-1.5 text-ink hover:border-ink hover:bg-butter"
                  >
                    <ZoomOut className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setViewport(getFitViewport())}
                    title="Vừa khung hình"
                    className="inline-flex items-center gap-1 rounded-lg border-2 border-ink/30 bg-paper px-2 py-1 text-[11px] font-extrabold text-ink hover:border-ink hover:bg-butter"
                  >
                    <Maximize2 className="h-3 w-3" />
                    Vừa khung
                  </button>
                  <button
                    type="button"
                    onClick={handleFocusRisky}
                    disabled={riskyBlocks.length === 0}
                    className="inline-flex items-center gap-1 rounded-lg border-2 border-ink bg-blush px-2.5 py-1 text-[11px] font-extrabold text-danger hover:brightness-95 disabled:opacity-40"
                  >
                    <Crosshair className="h-3 w-3" />
                    Tới khối rủi ro
                  </button>
                  {riskyBlocks.length > 1 && (
                    <button
                      type="button"
                      onClick={handleJumpNextRisky}
                      className="inline-flex items-center gap-1 rounded-lg border-2 border-ink/30 bg-paper px-2 py-1 text-[11px] font-extrabold text-ink hover:border-ink hover:bg-butter"
                    >
                      <Compass className="h-3 w-3" />
                      Khối kế
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      setNodeOffsets({});
                      setViewport(getFitViewport());
                    }}
                    title="Đặt lại vị trí"
                    className="rounded-lg border-2 border-ink/30 bg-paper p-1.5 text-ink hover:border-ink hover:bg-butter"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                  </button>
                </div>

                <span className="font-mono text-[10px] font-bold text-muted tabular-nums">
                  {Math.round(viewport.scale * 100)}% · Kéo thả hoặc bấm vào khối
                </span>
              </div>

              {/* SVG Interactive Viewport */}
              <div ref={containerRef} className="kt-dots relative h-[380px] w-full select-none overflow-hidden bg-paper">
                {cfg.nodes.length === 0 ? (
                  <div className="flex h-full items-center justify-center text-xs font-bold text-muted">
                    Không giải mã được khối cơ bản nào từ bytecode.
                  </div>
                ) : (
                  <svg
                    viewBox={`0 0 ${CANVAS_W} ${CANVAS_H}`}
                    className="h-full w-full touch-none cursor-grab active:cursor-grabbing"
                    onPointerDown={handleCanvasPointerDown}
                    onPointerMove={handleCanvasPointerMove}
                    onPointerUp={handleCanvasPointerUp}
                    onPointerCancel={handleCanvasPointerUp}
                  >
                    <defs>
                      <marker
                        id="cfg-arrow-normal"
                        viewBox="0 0 10 10"
                        refX="8.5"
                        refY="5"
                        markerWidth="6"
                        markerHeight="6"
                        orient="auto-start-reverse"
                      >
                        <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#55655c" />
                      </marker>
                      <marker
                        id="cfg-arrow-cycle"
                        viewBox="0 0 10 10"
                        refX="8.5"
                        refY="5"
                        markerWidth="6"
                        markerHeight="6"
                        orient="auto-start-reverse"
                      >
                        <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#075e38" />
                      </marker>
                      <marker
                        id="cfg-arrow-loopcall"
                        viewBox="0 0 10 10"
                        refX="8.5"
                        refY="5"
                        markerWidth="6.5"
                        markerHeight="6.5"
                        orient="auto-start-reverse"
                      >
                        <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#c92a2a" />
                      </marker>
                      <marker
                        id="cfg-arrow-active"
                        viewBox="0 0 10 10"
                        refX="8.5"
                        refY="5"
                        markerWidth="6.5"
                        markerHeight="6.5"
                        orient="auto-start-reverse"
                      >
                        <path d="M 0 1.5 L 9 5 L 0 8.5 z" fill="#13231b" />
                      </marker>
                    </defs>

                    <g transform={`translate(${viewport.x} ${viewport.y}) scale(${viewport.scale})`}>
                      {layout.unreachableBandY !== null && (
                        <g>
                          <line
                            x1={PADDING_X - 10}
                            y1={layout.unreachableBandY}
                            x2={layout.bounds.maxX - PADDING_X + 10}
                            y2={layout.unreachableBandY}
                            stroke="#55655c"
                            strokeDasharray="6 6"
                            strokeWidth="1.5"
                          />
                          <text
                            x={PADDING_X}
                            y={layout.unreachableBandY - 8}
                            className="fill-muted font-mono text-[11px] font-bold"
                          >
                            Nhánh nhảy động / chưa phân giải (level = -1)
                          </text>
                        </g>
                      )}

                      {cfg.edges.map((edge, idx) => {
                        const srcPos = effectivePositions[edge.source];
                        const dstPos = effectivePositions[edge.target];
                        if (!srcPos || !dstPos) return null;

                        const srcNode = nodeMap.get(edge.source);
                        const dstNode = nodeMap.get(edge.target);
                        const isSelfLoop = edge.source === edge.target;
                        const touchesSelected =
                          selectedBlockId !== null &&
                          (edge.source === selectedBlockId || edge.target === selectedBlockId);
                        const isCallCycleEdge =
                          edge.in_cycle &&
                          Boolean(srcNode?.in_call_cycle || dstNode?.in_call_cycle);

                        const stroke = touchesSelected
                          ? "#13231b"
                          : isCallCycleEdge
                            ? "#c92a2a"
                            : edge.in_cycle
                              ? "#075e38"
                              : "#55655c";

                        const markerEnd = touchesSelected
                          ? "url(#cfg-arrow-active)"
                          : isCallCycleEdge
                            ? "url(#cfg-arrow-loopcall)"
                            : edge.in_cycle
                              ? "url(#cfg-arrow-cycle)"
                              : "url(#cfg-arrow-normal)";

                        const opacity =
                          selectedBlockId !== null
                            ? touchesSelected
                              ? 0.96
                              : 0.28
                            : edge.in_cycle
                              ? 0.9
                              : 0.6;

                        return (
                          <path
                            key={`${edge.source}-${edge.target}-${idx}`}
                            d={buildEdgePath(srcPos, dstPos, isSelfLoop)}
                            fill="none"
                            stroke={stroke}
                            strokeWidth={touchesSelected || isCallCycleEdge ? 2.4 : 1.5}
                            strokeDasharray={edge.edge_type === "jump" ? "5 4" : undefined}
                            opacity={opacity}
                            markerEnd={markerEnd}
                          />
                        );
                      })}

                      {cfg.nodes.map((node) => {
                        const pos = effectivePositions[node.block_id];
                        if (!pos) return null;
                        const style = getRoleStyle(node.risk_role);
                        const isSelected = selectedBlockId === node.block_id;
                        const matches = nodeMatchesFilter(node);

                        return (
                          <g
                            key={node.id}
                            transform={`translate(${pos.x} ${pos.y})`}
                            onPointerDown={(e) => handleNodePointerDown(e, node.block_id)}
                            onClick={(e) => {
                              e.stopPropagation();
                              if (suppressNextClickRef.current) {
                                suppressNextClickRef.current = false;
                                return;
                              }
                              setSelectedBlockId(node.block_id);
                            }}
                            style={{ cursor: "pointer" }}
                            opacity={matches ? 1 : 0.25}
                            data-testid={`cfg-node-${node.id}`}
                          >
                            {isSelected && (
                              <rect
                                x={-4}
                                y={-4}
                                width={NODE_W + 8}
                                height={NODE_H + 8}
                                rx={13}
                                fill="none"
                                stroke="#13231b"
                                strokeWidth={3}
                              />
                            )}
                            <rect
                              x={0}
                              y={0}
                              width={NODE_W}
                              height={NODE_H}
                              rx={10}
                              fill={style.fill}
                              stroke={style.stroke}
                              strokeWidth={node.risk_role === "loop_call" || isSelected ? 2.5 : 1.8}
                            />

                            <text
                              x={10}
                              y={18}
                              fill="#13231b"
                              className="font-mono text-[12px] font-black"
                            >
                              {node.id}
                            </text>
                            <text
                              x={NODE_W - 10}
                              y={17}
                              textAnchor="end"
                              fill={style.badgeColor}
                              className="font-mono text-[9px] font-black"
                            >
                              {style.badge}
                            </text>

                            <text
                              x={10}
                              y={35}
                              fill="#13231b"
                              className="font-mono text-[10px] font-bold"
                            >
                              {node.start_pc_hex}–{node.end_pc_hex}
                            </text>

                            <text
                              x={10}
                              y={50}
                              fill="#55655c"
                              className="font-mono text-[9.5px] font-bold"
                            >
                              {node.instruction_count} ops · {node.terminator}
                            </text>
                          </g>
                        );
                      })}
                    </g>
                  </svg>
                )}
              </div>

              {/* Legend */}
              <div className="flex flex-wrap items-center gap-3 border-t-2 border-ink/15 bg-white px-3 py-2 text-[10px] font-extrabold text-ink">
                <span className="inline-flex items-center gap-1">
                  <span className="h-3 w-3 rounded-sm border border-ink bg-blush" />
                  Loop + CALL
                </span>
                <span className="inline-flex items-center gap-1">
                  <span className="h-3 w-3 rounded-sm border border-ink bg-butter" />
                  CALL / CALLVALUE
                </span>
                <span className="inline-flex items-center gap-1">
                  <span className="h-3 w-3 rounded-sm border border-ink bg-lime-soft" />
                  SSTORE
                </span>
                <span className="inline-flex items-center gap-1">
                  <span className="h-3 w-3 rounded-sm border border-ink bg-sky-soft" />
                  Vòng lặp SCC
                </span>
                <span className="ml-auto font-mono text-[10px] text-muted">
                  Nét đứt = JUMP/JUMPI
                </span>
              </div>
            </div>

            {/* Right: Dark Terminal EVM Instruction Inspector (kept dark for crisp code contrast) */}
            <div className="flex h-[452px] flex-col overflow-hidden rounded-2xl border-2 border-ink bg-ink text-paper">
              {selectedNode ? (
                <>
                  <div className="border-b border-paper/15 bg-ink p-3">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <Terminal className="h-4 w-4 text-lime-brand" />
                        <span className="font-mono text-sm font-bold text-paper">
                          Khối {selectedNode.id}
                        </span>
                        <span
                          className={`rounded-full border px-2 py-0.5 font-mono text-[10px] font-black ${getRoleStyle(selectedNode.risk_role).pillClass}`}
                        >
                          {getRoleStyle(selectedNode.risk_role).badge}
                        </span>
                      </div>
                      <span className="font-mono text-[11px] text-paper/70 tabular-nums">
                        {selectedNode.start_pc_hex} → {selectedNode.end_pc_hex}
                      </span>
                    </div>

                    <div className="mt-2 flex flex-wrap gap-1 text-[10px]">
                      <span className="rounded border border-paper/20 bg-paper/10 px-1.5 py-0.5 font-mono text-paper/90">
                        Kết thúc: {selectedNode.terminator}
                      </span>
                      <span className="rounded border border-paper/20 bg-paper/10 px-1.5 py-0.5 font-mono text-paper/90">
                        {selectedNode.reachable_from_entry
                          ? `Tầng L${selectedNode.level}`
                          : "Nhánh động"}
                      </span>
                      {selectedNode.in_cycle && (
                        <span className="rounded border border-sky-soft/40 bg-sky-soft/15 px-1.5 py-0.5 font-mono text-sky-soft">
                          Trong chu trình SCC
                        </span>
                      )}
                      {selectedNode.in_call_cycle && (
                        <span className="rounded border border-blush/50 bg-blush/20 px-1.5 py-0.5 font-mono text-blush">
                          Vòng lặp CALL
                        </span>
                      )}
                    </div>

                    {(selectedPreds.length > 0 || selectedSuccs.length > 0) && (
                      <div className="mt-2.5 flex flex-wrap items-center gap-1.5 text-[10px]">
                        {selectedPreds.length > 0 && (
                          <div className="flex flex-wrap items-center gap-1">
                            <span className="text-paper/60">Vào:</span>
                            {selectedPreds.slice(0, 4).map((pid) => (
                              <button
                                key={`in-${pid}`}
                                type="button"
                                onClick={() => handleSelectAndPanIfNeeded(pid, true)}
                                className="rounded border border-paper/25 bg-paper/10 px-1.5 py-0.5 font-mono text-lime-brand hover:bg-paper/20"
                              >
                                B{pid}
                              </button>
                            ))}
                          </div>
                        )}
                        {selectedSuccs.length > 0 && (
                          <div className="flex flex-wrap items-center gap-1">
                            <span className="text-paper/60">Ra:</span>
                            {selectedSuccs.slice(0, 4).map((sid) => (
                              <button
                                key={`out-${sid}`}
                                type="button"
                                onClick={() => handleSelectAndPanIfNeeded(sid, true)}
                                className="rounded border border-paper/25 bg-paper/10 px-1.5 py-0.5 font-mono text-lime-brand hover:bg-paper/20"
                              >
                                B{sid}
                              </button>
                            ))}
                          </div>
                        )}
                      </div>
                    )}
                  </div>

                  <div className="flex-1 overflow-y-auto p-2">
                    <table className="w-full border-collapse font-mono text-[11px]">
                      <thead>
                        <tr className="border-b border-paper/15 text-left text-[10px] uppercase tracking-wider text-paper/60">
                          <th className="px-2 py-1">PC</th>
                          <th className="px-2 py-1">Op</th>
                          <th className="px-2 py-1">Lệnh</th>
                          <th className="px-2 py-1 text-right">Tham số</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-paper/10">
                        {selectedNode.instructions.map((inst) => (
                          <tr key={inst.pc} className="hover:bg-paper/5">
                            <td className="px-2 py-1 text-paper/70 tabular-nums">{inst.pc_hex}</td>
                            <td className="px-2 py-1 text-paper/50 tabular-nums">{inst.opcode}</td>
                            <td className={`px-2 py-1 ${mnemonicColorClass(inst.mnemonic)}`}>
                              {inst.mnemonic}
                            </td>
                            <td className="max-w-[115px] truncate px-2 py-1 text-right text-paper/70">
                              {inst.immediate ?? "—"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  {selectedNode.instructions_truncated && (
                    <div className="border-t border-paper/15 bg-paper/5 px-3 py-1.5 text-[10px] text-butter">
                      Hiển thị {selectedNode.instructions.length} / {selectedNode.instruction_count} lệnh trong {selectedNode.id}.
                    </div>
                  )}
                </>
              ) : (
                <div className="flex h-full items-center justify-center p-6 text-center text-xs text-paper/70">
                  Bấm vào một khối trên đồ thị CFG để xem mã lệnh EVM tương ứng.
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
