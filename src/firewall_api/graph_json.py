"""JSON serializers for interactive Basic-Block CFG and Opcode Transition Graph views."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import networkx as nx

from src.evidence.inference import AnalysisResult
from src.features.gsem import (
    BasicBlock,
    CFGResult,
    _is_hard_terminator,
    _resolve_static_jump_target,
)

KEY_TRANSITION_OPCODES: frozenset[str] = frozenset(
    {"CALL", "CALLVALUE", "SSTORE", "SLOAD", "SELFDESTRUCT", "JUMP", "JUMPI", "CALLDATALOAD"}
)


def _classify_risk_role(block: BasicBlock, *, in_cycle: bool, in_call_cycle: bool) -> str:
    if in_call_cycle and block.has_call:
        return "loop_call"
    if block.has_selfdestruct:
        return "selfdestruct"
    if block.has_call:
        return "call"
    if block.has_callvalue:
        return "callvalue"
    if block.has_sstore:
        return "sstore"
    if in_cycle:
        return "loop"
    return "normal"


def _select_cfg_block_ids(
    blocks: tuple[BasicBlock, ...],
    graph: nx.DiGraph,
    *,
    cycle_nodes: set[int],
    call_cycle_nodes: set[int],
    max_nodes: int | None,
) -> tuple[list[int], bool]:
    total = len(blocks)
    if max_nodes is None or total <= max_nodes:
        return [b.block_id for b in blocks], False

    security_ids = (
        call_cycle_nodes
        | {
            b.block_id
            for b in blocks
            if b.has_selfdestruct or b.has_call or b.has_callvalue or b.has_sstore
        }
    )
    neighbor_ids: set[int] = set()
    for bid in sorted(security_ids):
        if bid in graph:
            neighbor_ids.update(graph.predecessors(bid))
            neighbor_ids.update(graph.successors(bid))

    buckets: tuple[list[int], ...] = (
        [0] if total > 0 else [],
        sorted(call_cycle_nodes),
        sorted(b.block_id for b in blocks if b.has_selfdestruct),
        sorted(b.block_id for b in blocks if b.has_call),
        sorted(b.block_id for b in blocks if b.has_callvalue),
        sorted(cycle_nodes),
        sorted(b.block_id for b in blocks if b.has_sstore),
        sorted(neighbor_ids),
        [b.block_id for b in blocks],
    )

    selected: list[int] = []
    seen: set[int] = set()
    for bucket in buckets:
        for bid in bucket:
            if bid not in seen:
                seen.add(bid)
                selected.append(bid)
                if len(selected) >= max_nodes:
                    return sorted(selected), True
    return sorted(selected), len(selected) < total


def serialize_cfg(
    cfg_result: CFGResult,
    *,
    max_nodes: int | None = 120,
    max_instructions_per_block: int = 64,
) -> dict[str, Any]:
    """Serialize recovered Basic-Block CFG and instruction metadata to JSON."""
    blocks = cfg_result.blocks
    graph = cfg_result.graph
    if not blocks:
        return {
            "nodes": [],
            "edges": [],
            "summary": {
                "total_blocks": 0,
                "total_edges": 0,
                "rendered_blocks": 0,
                "rendered_edges": 0,
                "truncated": False,
                "n_scc_cycles": 0,
                "n_cycle_blocks": 0,
                "total_jumps": int(cfg_result.total_jumps),
                "unresolved_jumps": int(cfg_result.unresolved_jumps),
                "unresolved_jump_ratio": round(float(cfg_result.unresolved_jump_ratio), 6),
            },
        }

    cycle_nodes: set[int] = set()
    call_cycle_nodes: set[int] = set()
    scc_index: dict[int, int] = {}
    n_scc_cycles = 0

    for scc in nx.strongly_connected_components(graph):
        is_cycle = len(scc) > 1 or (len(scc) == 1 and graph.has_edge(next(iter(scc)), next(iter(scc))))
        if not is_cycle:
            continue
        scc_id = n_scc_cycles
        n_scc_cycles += 1
        has_call_in_scc = any(blocks[bid].has_call for bid in scc)
        for bid in scc:
            cycle_nodes.add(bid)
            scc_index[bid] = scc_id
            if has_call_in_scc:
                call_cycle_nodes.add(bid)

    levels: dict[int, int] = (
        dict(nx.single_source_shortest_path_length(graph, 0)) if 0 in graph else {}
    )

    selected_ids, truncated = _select_cfg_block_ids(
        blocks,
        graph,
        cycle_nodes=cycle_nodes,
        call_cycle_nodes=call_cycle_nodes,
        max_nodes=max_nodes,
    )
    selected_set = set(selected_ids)

    nodes: list[dict[str, Any]] = []
    for bid in selected_ids:
        b = blocks[bid]
        in_cycle = bid in cycle_nodes
        in_call_cycle = bid in call_cycle_nodes
        level = levels.get(bid, -1)
        inst_slice = b.instructions[:max_instructions_per_block]
        nodes.append(
            {
                "id": f"B{b.block_id}",
                "block_id": b.block_id,
                "start_pc": b.start_pc,
                "end_pc": b.end_pc,
                "start_pc_hex": f"0x{b.start_pc:04x}",
                "end_pc_hex": f"0x{b.end_pc:04x}",
                "terminator": b.terminator,
                "has_call": b.has_call,
                "has_callvalue": b.has_callvalue,
                "has_sstore": b.has_sstore,
                "has_selfdestruct": b.has_selfdestruct,
                "in_cycle": in_cycle,
                "in_call_cycle": in_call_cycle,
                "reachable_from_entry": level >= 0,
                "level": level,
                "risk_role": _classify_risk_role(
                    b, in_cycle=in_cycle, in_call_cycle=in_call_cycle
                ),
                "instruction_count": len(b.instructions),
                "instructions_truncated": len(b.instructions) > max_instructions_per_block,
                "instructions": [
                    {
                        "pc": inst.pc,
                        "pc_hex": f"0x{inst.pc:04x}",
                        "opcode": f"0x{inst.opcode:02x}",
                        "mnemonic": inst.mnemonic,
                        "immediate": ("0x" + inst.immediate.hex()) if inst.immediate else None,
                        "truncated": inst.truncated,
                    }
                    for inst in inst_slice
                ],
            }
        )

    edges: list[dict[str, Any]] = []
    for u, v in sorted(graph.edges()):
        if u not in selected_set or v not in selected_set:
            continue
        b_u = blocks[u]
        last_m = b_u.instructions[-1].mnemonic
        has_fallthrough = (v == u + 1) and not _is_hard_terminator(last_m)
        target_pc = _resolve_static_jump_target(b_u) if last_m in {"JUMP", "JUMPI"} else None
        has_jump = bool(
            last_m in {"JUMP", "JUMPI"}
            and target_pc is not None
            and target_pc in cfg_result.valid_jumpdest_pcs
            and cfg_result.pc_to_block_id.get(target_pc) == v
        )
        if has_fallthrough and has_jump:
            edge_type = "both"
        elif has_jump:
            edge_type = "jump"
        else:
            edge_type = "fallthrough"

        edges.append(
            {
                "source": u,
                "target": v,
                "edge_type": edge_type,
                "conditional": bool(has_jump and last_m == "JUMPI"),
                "in_cycle": bool(
                    u in cycle_nodes and v in cycle_nodes and scc_index.get(u) == scc_index.get(v)
                ),
            }
        )

    return {
        "nodes": nodes,
        "edges": edges,
        "summary": {
            "total_blocks": len(blocks),
            "total_edges": graph.number_of_edges(),
            "rendered_blocks": len(nodes),
            "rendered_edges": len(edges),
            "truncated": truncated,
            "n_scc_cycles": n_scc_cycles,
            "n_cycle_blocks": len(cycle_nodes),
            "total_jumps": int(cfg_result.total_jumps),
            "unresolved_jumps": int(cfg_result.unresolved_jumps),
            "unresolved_jump_ratio": round(float(cfg_result.unresolved_jump_ratio), 6),
        },
    }


def serialize_transition_graph(
    transition_graph: nx.DiGraph,
    *,
    top_edges: int = 35,
) -> dict[str, Any]:
    """Serialize top-weighted normalized opcode transition edges to JSON."""
    total_nodes = transition_graph.number_of_nodes()
    total_edges = transition_graph.number_of_edges()
    if total_edges == 0:
        return {
            "nodes": [],
            "edges": [],
            "summary": {
                "total_nodes": total_nodes,
                "total_edges": 0,
                "rendered_nodes": 0,
                "rendered_edges": 0,
                "truncated": False,
            },
        }

    sorted_edges = sorted(
        transition_graph.edges(data=True),
        key=lambda e: (-float(e[2].get("weight", 0.0)), str(e[0]), str(e[1])),
    )
    selected = sorted_edges[:top_edges]
    max_weight = max((float(d.get("weight", 0.0)) for _, _, d in selected), default=1.0)
    if max_weight <= 0.0:
        max_weight = 1.0

    in_weights: dict[str, float] = defaultdict(float)
    out_weights: dict[str, float] = defaultdict(float)
    edges: list[dict[str, Any]] = []
    opcodes: set[str] = set()

    for u, v, data in selected:
        src = str(u)
        dst = str(v)
        w = float(data.get("weight", 0.0))
        opcodes.add(src)
        opcodes.add(dst)
        out_weights[src] += w
        in_weights[dst] += w
        edges.append(
            {
                "source": src,
                "target": dst,
                "weight": round(w, 6),
                "normalized_weight": round(w / max_weight, 6),
            }
        )

    nodes = [
        {
            "id": op,
            "opcode": op,
            "in_weight": round(in_weights[op], 6),
            "out_weight": round(out_weights[op], 6),
            "total_weight": round(in_weights[op] + out_weights[op], 6),
            "is_key_opcode": op in KEY_TRANSITION_OPCODES,
        }
        for op in sorted(opcodes)
    ]

    return {
        "nodes": nodes,
        "edges": edges,
        "summary": {
            "total_nodes": total_nodes,
            "total_edges": total_edges,
            "rendered_nodes": len(nodes),
            "rendered_edges": len(edges),
            "truncated": total_edges > len(edges),
        },
    }


def serialize_analysis_graphs(
    analysis: AnalysisResult,
    *,
    max_cfg_nodes: int | None = 120,
    max_instructions_per_block: int = 64,
    top_transition_edges: int = 35,
) -> dict[str, Any]:
    """Serialize both interactive CFG and Opcode Transition Graph for an AnalysisResult."""
    return {
        "cfg": serialize_cfg(
            analysis.cfg_result,
            max_nodes=max_cfg_nodes,
            max_instructions_per_block=max_instructions_per_block,
        ),
        "transition_graph": serialize_transition_graph(
            analysis.transition_graph,
            top_edges=top_transition_edges,
        ),
    }
