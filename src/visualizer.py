"""
推理链可视化模块 - 诊断推理链逆向重建与偏离检测系统

生成推理链的文字版流程图可视化，支持标注偏离。
"""

from typing import List, Dict, Optional, Set
from .models import (
    ReasoningChain,
    ReasoningNode,
    GuidelinePath,
    GuidelineStep,
    Deviation,
    NodeType,
    DeviationType,
    Severity
)


def visualize_chain(chain: ReasoningChain) -> str:
    """
    生成文字版推理链流程图

    Args:
        chain: 推理链

    Returns:
        str: 文字版推理链图
    """
    if not chain.nodes:
        return "推理链为空，无可视化内容"

    lines = []
    lines.append("┌" + "─" * 58 + "┐")
    lines.append("│" + " " * 10 + "诊断推理链流程图" + " " * 27 + "│")
    lines.append("└" + "─" * 58 + "┘")
    lines.append("")

    # 按拓扑顺序排列节点
    sorted_nodes = _topological_sort(chain)

    # 节点类型映射到符号
    type_symbols = {
        NodeType.SYMPTOM: "🩺",
        NodeType.EXAM: "🔬",
        NodeType.DIFFERENTIAL: "⚖️",
        NodeType.DIAGNOSIS: "📋",
    }

    type_names = {
        NodeType.SYMPTOM: "症状",
        NodeType.EXAM: "检查",
        NodeType.DIFFERENTIAL: "鉴别",
        NodeType.DIAGNOSIS: "诊断",
    }

    # 构建节点ID到索引的映射
    node_index_map: Dict[str, int] = {}
    for i, node in enumerate(sorted_nodes):
        node_index_map[node.node_id] = i

    # 渲染每个节点
    for i, node in enumerate(sorted_nodes):
        symbol = type_symbols.get(node.node_type, "📌")
        type_name = type_names.get(node.node_type, "未知")

        # 节点框
        node_line = f"{symbol} [{type_name}] {node.description[:40]}"
        if len(node.description) > 40:
            node_line += "..."

        # 绘制节点
        lines.append(f"  ┌─ {node_line}")

        # 证据
        if node.evidence:
            evidence_preview = "; ".join(node.evidence[:2])
            if len(evidence_preview) > 35:
                evidence_preview = evidence_preview[:35] + "..."
            lines.append(f"  │   📎 证据: {evidence_preview}")

        # 子节点连线
        if node.child_nodes:
            child_count = len(node.child_nodes)
            lines.append(f"  │   ↓ 共 {child_count} 个后续步骤")

        lines.append("  │")

        # 连接到下一个节点
        if i < len(sorted_nodes) - 1:
            # 检查是否有直接连线
            next_node = sorted_nodes[i + 1]
            has_direct_edge = (node.node_id, next_node.node_id) in chain.edges
            if has_direct_edge:
                lines.append(f"  ↓")
            else:
                lines.append(f"  ↓ (间接关联)")
            lines.append("")

    # 尾节点（结论）
    if chain.conclusion:
        lines.append("─" * 40)
        lines.append(f"  📌 最终结论: {chain.conclusion}")

    lines.append("")
    lines.append(f"  共 {len(chain.nodes)} 个节点")

    return "\n".join(lines)


def visualize_chain_with_deviations(
    chain: ReasoningChain,
    deviations: List[Deviation]
) -> str:
    """
    生成标注偏离的推理链可视化

    Args:
        chain: 推理链
        deviations: 偏离列表

    Returns:
        str: 标注偏离的推理链图
    """
    if not chain.nodes:
        return "推理链为空，无可视化内容"

    lines = []
    lines.append("┌" + "─" * 58 + "┐")
    lines.append("│" + " " * 6 + "推理链偏离标注图" + " " * 30 + "│")
    lines.append("└" + "─" * 58 + "┘")
    lines.append("")

    # 构建偏离位置映射
    deviation_map: Dict[str, List[Deviation]] = {}
    for dev in deviations:
        if dev.location and dev.location.startswith("DEV-"):
            # 位置可能是节点ID
            deviation_map[dev.location] = deviation_map.get(dev.location, [])
            deviation_map[dev.location].append(dev)
        elif "节点" in dev.location or any(
            node.node_id in dev.location for node in chain.nodes
        ):
            # 从位置字符串中提取节点ID
            for node in chain.nodes:
                if node.node_id in dev.location:
                    deviation_map[node.node_id] = deviation_map.get(node.node_id, [])
                    deviation_map[node.node_id].append(dev)
                    break

    # 按拓扑顺序排列节点
    sorted_nodes = _topological_sort(chain)

    # 节点类型映射
    type_symbols = {
        NodeType.SYMPTOM: "🩺",
        NodeType.EXAM: "🔬",
        NodeType.DIFFERENTIAL: "⚖️",
        NodeType.DIAGNOSIS: "📋",
    }

    type_names = {
        NodeType.SYMPTOM: "症状",
        NodeType.EXAM: "检查",
        NodeType.DIFFERENTIAL: "鉴别",
        NodeType.DIAGNOSIS: "诊断",
    }

    severity_icons = {
        Severity.LOW: "🟢",
        Severity.MEDIUM: "🟡",
        Severity.HIGH: "🟠",
        Severity.CRITICAL: "🔴",
    }

    # 渲染每个节点
    for i, node in enumerate(sorted_nodes):
        symbol = type_symbols.get(node.node_type, "📌")
        type_name = type_names.get(node.node_type, "未知")

        # 检查该节点是否有偏离
        node_deviations = deviation_map.get(node.node_id, [])

        if node_deviations:
            # 有偏离的节点用特殊边框
            max_severity = max(node_deviations, key=lambda d: _severity_rank(d.severity))
            sev_icon = severity_icons.get(max_severity.severity, "⚠️")

            node_line = f"{symbol} [{type_name}] {node.description[:35]}"
            if len(node.description) > 35:
                node_line += "..."

            lines.append(f"  ┌─ {sev_icon} {node_line} ┐")

            # 标注偏离
            for dev in node_deviations:
                dev_type_icon = {
                    DeviationType.SKIP_STEP: "⚠️",
                    DeviationType.EVIDENCE_GAP: "🔍",
                    DeviationType.LOGICAL_ERROR: "❌",
                }.get(dev.deviation_type, "📋")

                sev_icon_small = severity_icons.get(dev.severity, "⚪")
                lines.append(f"  │   {dev_type_icon}{sev_icon_small} {dev.deviation_type.value}: {dev.description[:30]}")

            # 证据
            if node.evidence:
                evidence_preview = "; ".join(node.evidence[:2])
                if len(evidence_preview) > 30:
                    evidence_preview = evidence_preview[:30] + "..."
                lines.append(f"  │   📎 证据: {evidence_preview}")
        else:
            # 正常节点
            node_line = f"{symbol} [{type_name}] {node.description[:40]}"
            if len(node.description) > 40:
                node_line += "..."

            lines.append(f"  ┌─ {node_line}")
            if node.evidence:
                evidence_preview = "; ".join(node.evidence[:2])
                if len(evidence_preview) > 35:
                    evidence_preview = evidence_preview[:35] + "..."
                lines.append(f"  │   📎 证据: {evidence_preview}")

        # 子节点连线
        if node.child_nodes:
            child_count = len(node.child_nodes)
            lines.append(f"  │   ↓ {child_count} 个后续步骤")

        lines.append("  │")

        # 连接到下一个节点
        if i < len(sorted_nodes) - 1:
            lines.append(f"  ↓")
            lines.append("")

    # 汇总偏离信息
    lines.append("─" * 50)
    lines.append("偏离汇总:")
    lines.append(f"  总数: {len(deviations)}")

    by_severity: Dict[Severity, int] = {}
    for dev in deviations:
        by_severity[dev.severity] = by_severity.get(dev.severity, 0) + 1

    for sev in [Severity.LOW, Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL]:
        if sev in by_severity:
            sev_icon = severity_icons.get(sev, "⚪")
            lines.append(f"  {sev_icon} {sev.value}: {by_severity[sev]}个")

    if chain.conclusion:
        lines.append("")
        lines.append(f"📌 最终结论: {chain.conclusion}")

    return "\n".join(lines)


def visualize_comparison(
    chain: ReasoningChain,
    guideline: GuidelinePath
) -> str:
    """
    生成推理链与指南的对比可视化

    Args:
        chain: 推理链
        guideline: 标准指南路径

    Returns:
        str: 对比可视化图
    """
    lines = []

    # 标题
    lines.append("┌" + "─" * 58 + "┐")
    lines.append("│" + " " * 5 + "推理链 vs 指南路径 对比图" + " " * 19 + "│")
    lines.append("└" + "─" * 58 + "┘")
    lines.append("")

    # 基本信息
    lines.append(f"📋 疾病: {guideline.disease_name}")
    lines.append(f"📖 指南: {guideline.guideline_id}")
    if guideline.version:
        lines.append(f"   版本: {guideline.version}")
    lines.append("")

    # 左右对比布局
    lines.append("  ┌─────────────────────┬─────────────────────┐")
    lines.append("  │       实际推理链       │      标准指南        │")
    lines.append("  ├─────────────────────┼─────────────────────┤")

    # 获取节点和步骤
    sorted_nodes = _topological_sort(chain)

    # 节点类型映射
    type_symbols = {
        NodeType.SYMPTOM: "🩺",
        NodeType.EXAM: "🔬",
        NodeType.DIFFERENTIAL: "⚖️",
        NodeType.DIAGNOSIS: "📋",
    }

    # 渲染对比行
    max_rows = max(len(sorted_nodes), len(guideline.standard_steps))

    for i in range(max_rows):
        left_content = ""
        right_content = ""

        # 左侧：推理链节点
        if i < len(sorted_nodes):
            node = sorted_nodes[i]
            symbol = type_symbols.get(node.node_type, "📌")
            desc = node.description[:18]
            if len(node.description) > 18:
                desc += ".."
            left_content = f"{symbol} {desc}"
        else:
            left_content = ""

        # 右侧：指南步骤
        if i < len(guideline.standard_steps):
            step = guideline.standard_steps[i]
            step_symbol = _get_step_symbol(step.step_type)
            desc = step.description[:18]
            if len(step.description) > 18:
                desc += ".."
            right_content = f"{step_symbol} {desc}"
        else:
            right_content = ""

        # 渲染行
        left_padded = left_content.ljust(19)
        right_padded = right_content.ljust(19)
        separator = "│" if i < max_rows - 1 else "│"
        lines.append(f"  │ {left_padded} │ {right_padded} │{separator}")

    lines.append("  └─────────────────────┴─────────────────────┘")
    lines.append("")

    # 节点类型统计对比
    lines.append("─── 节点类型统计 ───")
    lines.append("")

    # 推理链统计
    chain_type_counts: Dict[str, int] = {}
    for node in chain.nodes:
        type_name = node.node_type.value
        chain_type_counts[type_name] = chain_type_counts.get(type_name, 0) + 1

    lines.append("实际推理链:")
    if chain_type_counts:
        for t, c in chain_type_counts.items():
            lines.append(f"  🩺 {t}: {c}个")
    else:
        lines.append("  (无节点)")

    # 指南统计
    guideline_type_counts: Dict[str, int] = {}
    for step in guideline.standard_steps:
        guideline_type_counts[step.step_type] = guideline_type_counts.get(step.step_type, 0) + 1

    lines.append("")
    lines.append("标准指南:")
    if guideline_type_counts:
        for t, c in guideline_type_counts.items():
            lines.append(f"  📖 {t}: {c}步")
    else:
        lines.append("  (无步骤)")

    # 检测到的差异总结
    lines.append("")
    lines.append("─── 差异检测 ───")

    missing_types = []
    for gtype in guideline_type_counts:
        if gtype not in chain_type_counts or chain_type_counts.get(gtype, 0) == 0:
            missing_types.append(gtype)

    if missing_types:
        lines.append(f"⚠️  缺少环节: {', '.join(missing_types)}")
    else:
        lines.append("✅ 环节完整")

    # 数量差异
    if len(sorted_nodes) != len(guideline.standard_steps):
        lines.append(f"⚠️  步骤数量: 推理链{len(sorted_nodes)}步 vs 指南{len(guideline.standard_steps)}步")
    else:
        lines.append(f"✅ 步骤数量一致: {len(sorted_nodes)}步")

    return "\n".join(lines)


def visualize_chain_ascii(chain: ReasoningChain) -> str:
    """
    生成纯ASCII版本的推理链图（无emoji）

    Args:
        chain: 推理链

    Returns:
        str: 纯ASCII推理链图
    """
    if not chain.nodes:
        return "Reasoning chain is empty."

    lines = []
    lines.append("+" + "=" * 58 + "+")
    lines.append("|" + " " * 18 + "DIAGNOSTIC REASONING CHAIN" + " " * 16 + "|")
    lines.append("+" + "=" * 58 + "+")
    lines.append("")

    sorted_nodes = _topological_sort(chain)

    type_names = {
        NodeType.SYMPTOM: "SYMPTOM",
        NodeType.EXAM: "EXAM",
        NodeType.DIFFERENTIAL: "DIFF",
        NodeType.DIAGNOSIS: "DIAG",
    }

    for i, node in enumerate(sorted_nodes):
        type_name = type_names.get(node.node_type, "UNKNOWN")
        desc = node.description[:45]
        if len(node.description) > 45:
            desc += "..."

        lines.append(f"    +-- [{type_name}] {desc}")

        if node.evidence:
            ev = "; ".join(node.evidence[:2])
            if len(ev) > 40:
                ev = ev[:40] + "..."
            lines.append(f"    |   Evidence: {ev}")

        if i < len(sorted_nodes) - 1:
            lines.append("    |")
            lines.append("    v")

    if chain.conclusion:
        lines.append("")
        lines.append(f"    ==> CONCLUSION: {chain.conclusion}")

    return "\n".join(lines)


def get_visualization_summary(chain: ReasoningChain) -> Dict[str, any]:
    """
    获取可视化摘要信息

    Args:
        chain: 推理链

    Returns:
        Dict: 摘要信息
    """
    if not chain.nodes:
        return {"node_count": 0, "types": {}}

    type_counts: Dict[str, int] = {}
    for node in chain.nodes:
        type_name = node.node_type.value
        type_counts[type_name] = type_counts.get(type_name, 0) + 1

    return {
        "node_count": len(chain.nodes),
        "edge_count": len(chain.edges),
        "types": type_counts,
        "has_conclusion": bool(chain.conclusion),
        "entry_point": chain.entry_point,
    }


# ==================== 辅助函数 ====================

def _topological_sort(chain: ReasoningChain) -> List[ReasoningNode]:
    """
    对推理链节点进行拓扑排序

    Args:
        chain: 推理链

    Returns:
        List[ReasoningNode]: 排序后的节点列表
    """
    if not chain.nodes:
        return []

    # 构建入度映射
    in_degree: Dict[str, int] = {node.node_id: 0 for node in chain.nodes}
    for node in chain.nodes:
        for child_id in node.child_nodes:
            if child_id in in_degree:
                in_degree[child_id] += 1

    # 构建节点映射
    node_map: Dict[str, ReasoningNode] = {
        node.node_id: node for node in chain.nodes
    }

    # 找到所有入度为0的节点
    queue = [node_id for node_id, degree in in_degree.items() if degree == 0]
    sorted_list: List[ReasoningNode] = []

    while queue:
        node_id = queue.pop(0)
        if node_id in node_map:
            sorted_list.append(node_map[node_id])

        # 将所有子节点的入度减1
        node = node_map[node_id]
        for child_id in node.child_nodes:
            if child_id in in_degree:
                in_degree[child_id] -= 1
                if in_degree[child_id] == 0:
                    queue.append(child_id)

    # 如果排序后的节点数不等于总节点数，说明有环，返回原始顺序
    if len(sorted_list) != len(chain.nodes):
        return chain.nodes

    return sorted_list


def _get_step_symbol(step_type: str) -> str:
    """
    获取步骤类型的符号

    Args:
        step_type: 步骤类型

    Returns:
        str: 符号
    """
    symbols = {
        "问诊": "🩺",
        "检查": "🔬",
        "鉴别": "⚖️",
        "诊断": "📋",
        "治疗": "💊",
        "随访": "📅",
    }
    return symbols.get(step_type, "📌")


def _severity_rank(severity: Severity) -> int:
    """
    获取严重程度排名

    Args:
        severity: 严重程度

    Returns:
        int: 排名（越高越严重）
    """
    ranks = {
        Severity.LOW: 0,
        Severity.MEDIUM: 1,
        Severity.HIGH: 2,
        Severity.CRITICAL: 3,
    }
    return ranks.get(severity, 0)
