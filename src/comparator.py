"""
推理链与指南对比器模块

实现推理链与标准临床指南的对比，识别诊断推理中的偏离。
"""

import uuid
from typing import List, Dict, Optional, Set, Tuple
from datetime import datetime

from .models import (
    ReasoningChain,
    ReasoningNode,
    GuidelinePath,
    GuidelineStep,
    Deviation,
    DeviationType,
    Severity,
    NodeType
)


def compare_chain_to_guideline(
    chain: ReasoningChain,
    guideline: GuidelinePath
) -> List[Deviation]:
    """
    对比推理链与指南，识别所有偏离

    Args:
        chain: 推理链
        guideline: 标准指南路径

    Returns:
        List[Deviation]: 偏离列表
    """
    all_deviations: List[Deviation] = []

    # 1. 检测跳步推理
    skip_deviations = detect_skip_step(chain, guideline)
    all_deviations.extend(skip_deviations)

    # 2. 检测证据缺口
    evidence_gap_deviations = detect_evidence_gap(chain, guideline)
    all_deviations.extend(evidence_gap_deviations)

    # 3. 检测逻辑错误
    logical_error_deviations = detect_logical_error(chain)
    all_deviations.extend(logical_error_deviations)

    return all_deviations


def detect_skip_step(
    chain: ReasoningChain,
    guideline: GuidelinePath
) -> List[Deviation]:
    """
    检测跳步推理（如缺少鉴别诊断）

    Args:
        chain: 推理链
        guideline: 标准指南路径

    Returns:
        List[Deviation]: 跳步偏离列表
    """
    deviations: List[Deviation] = []

    if not chain.nodes:
        return deviations

    # 获取推理链中的节点类型序列
    chain_step_types = [node.node_type for node in chain.nodes]

    # 获取指南中的步骤类型序列
    guideline_step_types = [step.step_type for step in guideline.standard_steps]

    # 检测缺失的关键步骤类型
    # 常见的必须步骤类型
    required_step_types = {"问诊", "检查", "鉴别", "诊断"}

    # 从指南中提取实际要求的步骤类型
    guideline_required_types = set()
    for step in guideline.standard_steps:
        if step.required_evidence:
            guideline_required_types.add(step.step_type)

    # 检查推理链是否包含指南中所有必要的步骤类型
    chain_types_set = set(chain_step_types)

    for required_type in guideline_required_types:
        if required_type not in chain_types_set:
            # 找到该类型在指南中的位置
            guideline_positions = [
                i + 1 for i, st in enumerate(guideline_step_types)
                if st == required_type
            ]

            pos_str = str(guideline_positions[0]) if guideline_positions else "?"
            deviation = Deviation(
                deviation_id=f"DEV-{uuid.uuid4().hex[:8]}",
                deviation_type=DeviationType.SKIP_STEP,
                location=f"推理链缺少 {required_type} 步骤",
                description=f"指南要求进行 {required_type}，但推理链中未发现相关步骤",
                severity=Severity.HIGH,
                suggestion=f"建议补充 {required_type} 步骤，参考指南位置：第 {pos_str} 步",
                evidence=[],
                guideline_reference=f"指南: {guideline.guideline_id}, 位置: 第{pos_str}步"
            )
            deviations.append(deviation)

    # 检测步骤顺序是否合理（基于拓扑排序）
    # 如果诊断节点出现在检查节点之前，认为是跳步
    diagnosis_nodes = [n for n in chain.nodes if n.node_type == NodeType.DIAGNOSIS]
    exam_nodes = [n for n in chain.nodes if n.node_type == NodeType.EXAM]

    for diag_node in diagnosis_nodes:
        # 检查是否有检查节点在诊断之前
        has_prior_exam = False
        for exam_node in exam_nodes:
            # 如果检查节点是诊断节点的祖先节点，说明检查在诊断之前
            if _is_ancestor(chain, exam_node.node_id, diag_node.node_id):
                has_prior_exam = True
                break

        if not has_prior_exam and exam_nodes:
            # 诊断前没有检查，可能是跳步
            deviation = Deviation(
                deviation_id=f"DEV-{uuid.uuid4().hex[:8]}",
                deviation_type=DeviationType.SKIP_STEP,
                location=diag_node.node_id,
                description=f"诊断 '{diag_node.description}' 缺少必要的检查依据",
                severity=Severity.MEDIUM,
                suggestion="建议在诊断前补充必要的辅助检查",
                evidence=diag_node.evidence if diag_node.evidence else [],
                guideline_reference=f"指南: {guideline.guideline_id}"
            )
            deviations.append(deviation)

    # 检测缺少鉴别诊断的情况
    differential_nodes = [n for n in chain.nodes if n.node_type == NodeType.DIFFERENTIAL]

    # 如果指南要求鉴别，但推理链中没有
    if "鉴别" in guideline_required_types and not differential_nodes:
        # 检查是否是多诊断（可能需要鉴别）
        if len(diagnosis_nodes) > 1:
            deviation = Deviation(
                deviation_id=f"DEV-{uuid.uuid4().hex[:8]}",
                deviation_type=DeviationType.SKIP_STEP,
                location="推理链缺少鉴别诊断",
                description="存在多个诊断但未进行鉴别诊断",
                severity=Severity.HIGH,
                suggestion="建议对多个诊断进行鉴别诊断，排除其他可能性",
                evidence=[],
                guideline_reference=f"指南: {guideline.guideline_id}"
            )
            deviations.append(deviation)

    return deviations


def detect_evidence_gap(
    chain: ReasoningChain,
    guideline: GuidelinePath
) -> List[Deviation]:
    """
    检测证据缺口（如没做必要检查）

    Args:
        chain: 推理链
        guideline: 标准指南路径

    Returns:
        List[Deviation]: 证据缺口偏离列表
    """
    deviations: List[Deviation] = []

    # 收集推理链中的所有证据
    chain_evidence: Set[str] = set()
    for node in chain.nodes:
        for evidence in node.evidence:
            chain_evidence.add(evidence.lower())

    # 也收集节点描述作为证据
    for node in chain.nodes:
        chain_evidence.add(node.description.lower())

    # 收集检验结果作为证据
    if hasattr(chain, 'clinical_record') and chain.clinical_record:
        for lr in chain.clinical_record.lab_results:
            chain_evidence.add(lr.test_name.lower())
            if lr.value:
                chain_evidence.add(str(lr.value).lower())

    # 检查指南中每个步骤的必要证据
    for step in guideline.standard_steps:
        if not step.required_evidence:
            continue

        missing_evidence: List[str] = []

        for required in step.required_evidence:
            # 检查是否有匹配的证据
            found = False
            required_lower = required.lower()

            for evidence in chain_evidence:
                # 简单的关键词匹配
                if required_lower in evidence or evidence in required_lower:
                    found = True
                    break

            if not found:
                missing_evidence.append(required)

        if missing_evidence:
            # 根据缺失证据的重要性判断严重程度
            if step.step_type == "检查" and any(
                k in str(missing_evidence).lower()
                for k in ["影像", "心电图", "血常规", "血糖", "肾功能"]
            ):
                severity = Severity.HIGH
            elif step.step_type == "诊断":
                severity = Severity.CRITICAL
            else:
                severity = Severity.MEDIUM

            deviation = Deviation(
                deviation_id=f"DEV-{uuid.uuid4().hex[:8]}",
                deviation_type=DeviationType.EVIDENCE_GAP,
                location=f"第{step.step_order}步: {step.description[:30]}...",
                description=f"步骤 '{step.step_type}' 缺少必要证据: {', '.join(missing_evidence[:3])}"
                           + (f" 等共{len(missing_evidence)}项" if len(missing_evidence) > 3 else ""),
                severity=severity,
                suggestion=f"建议补充以下证据: {', '.join(missing_evidence[:3])}"
                          + (f" 等共{len(missing_evidence)}项" if len(missing_evidence) > 3 else ""),
                evidence=missing_evidence,
                guideline_reference=f"指南: {guideline.guideline_id}, 第{step.step_order}步"
            )
            deviations.append(deviation)

    # 检查整体必要证据
    for required in guideline.required_evidence:
        found = False
        required_lower = required.lower()

        for evidence in chain_evidence:
            if required_lower in evidence or evidence in required_lower:
                found = True
                break

        if not found:
            deviation = Deviation(
                deviation_id=f"DEV-{uuid.uuid4().hex[:8]}",
                deviation_type=DeviationType.EVIDENCE_GAP,
                location="整体评估",
                description=f"指南要求整体证据: '{required}'，但未在病历中发现",
                severity=Severity.MEDIUM,
                suggestion=f"建议补充整体评估所需的必要证据: {required}",
                evidence=[],
                guideline_reference=f"指南: {guideline.guideline_id}"
            )
            deviations.append(deviation)

    return deviations


def detect_logical_error(chain: ReasoningChain) -> List[Deviation]:
    """
    检测逻辑错误（如证据与结论矛盾）

    Args:
        chain: 推理链

    Returns:
        List[Deviation]: 逻辑错误偏离列表
    """
    deviations: List[Deviation] = []

    # 构建节点ID到节点的映射
    node_map: Dict[str, ReasoningNode] = {
        node.node_id: node for node in chain.nodes
    }

    # 检测循环依赖（节点是其自身的祖先）
    for node in chain.nodes:
        if _has_cycle(chain, node.node_id):
            deviation = Deviation(
                deviation_id=f"DEV-{uuid.uuid4().hex[:8]}",
                deviation_type=DeviationType.LOGICAL_ERROR,
                location=node.node_id,
                description=f"推理链存在循环依赖: 节点 '{node.description[:30]}...' 依赖于自身",
                severity=Severity.CRITICAL,
                suggestion="请检查推理链结构，移除循环依赖",
                evidence=[node.node_id],
                guideline_reference=None
            )
            deviations.append(deviation)

    # 检测证据与结论矛盾
    # 例如：诊断为"肺炎"但没有发热、咳嗽等症状
    diagnosis_nodes = [n for n in chain.nodes if n.node_type == NodeType.DIAGNOSIS]
    symptom_nodes = [n for n in chain.nodes if n.node_type == NodeType.SYMPTOM]

    # 建立症状关键词映射
    symptom_keywords: Dict[str, List[str]] = {
        "肺炎": ["发热", "咳嗽", "咳痰", "胸痛", "呼吸困难", "肺部", "炎症"],
        "心肌梗死": ["胸痛", "胸闷", "心悸", "出汗", "恶心", "心电图", "肌钙蛋白"],
        "糖尿病": ["多饮", "多尿", "多食", "消瘦", "血糖", "糖化血红蛋白"],
        "高血压": ["头痛", "头晕", "血压", "心悸"],
        "胃炎": ["腹痛", "腹胀", "恶心", "呕吐", "呕血", "黑便"],
    }

    for diag_node in diagnosis_nodes:
        diag_lower = diag_node.description.lower()

        # 找到相关的症状关键词
        related_symptoms: List[str] = []
        for disease, keywords in symptom_keywords.items():
            if disease in diag_lower:
                related_symptoms.extend(keywords)
                break

        if related_symptoms:
            # 检查是否有相关症状
            found_symptoms: List[str] = []
            for sym_node in symptom_nodes:
                sym_lower = sym_node.description.lower()
                for keyword in related_symptoms:
                    if keyword in sym_lower:
                        found_symptoms.append(keyword)
                        break

            # 如果诊断的疾病有特定症状要求，但几乎没有匹配的症状
            if len(found_symptoms) == 0 and len(symptom_nodes) > 0:
                # 诊断与症状不匹配，可能是逻辑错误
                deviation = Deviation(
                    deviation_id=f"DEV-{uuid.uuid4().hex[:8]}",
                    deviation_type=DeviationType.LOGICAL_ERROR,
                    location=diag_node.node_id,
                    description=f"诊断 '{diag_node.description}' 缺乏相应的症状支持",
                    severity=Severity.HIGH,
                    suggestion="建议核实诊断依据，确保有相应症状支持",
                    evidence=[s.description for s in symptom_nodes[:5]],
                    guideline_reference=None
                )
                deviations.append(deviation)

    # 检测节点时间顺序矛盾
    # 如果子节点的timestamp早于父节点，这是时间逻辑错误
    for node in chain.nodes:
        if not node.timestamp:
            continue

        for child_id in node.child_nodes:
            if child_id not in node_map:
                continue

            child_node = node_map[child_id]
            if child_node.timestamp and child_node.timestamp < node.timestamp:
                deviation = Deviation(
                    deviation_id=f"DEV-{uuid.uuid4().hex[:8]}",
                    deviation_type=DeviationType.LOGICAL_ERROR,
                    location=f"{node.node_id} -> {child_id}",
                    description=f"推理链存在时间顺序矛盾: 子节点时间早于父节点",
                    severity=Severity.HIGH,
                    suggestion="请核实推理链的时间顺序",
                    evidence=[
                        f"父节点 {node.node_id}: {node.timestamp}",
                        f"子节点 {child_id}: {child_node.timestamp}"
                    ],
                    guideline_reference=None
                )
                deviations.append(deviation)

    return deviations


def calculate_deviation_score(deviations: List[Deviation]) -> float:
    """
    计算偏离严重度评分

    Args:
        deviations: 偏离列表

    Returns:
        float: 偏离评分 (0-100)，越高表示偏离越严重
    """
    if not deviations:
        return 0.0

    # 严重程度权重
    severity_weights = {
        Severity.LOW: 10.0,
        Severity.MEDIUM: 25.0,
        Severity.HIGH: 50.0,
        Severity.CRITICAL: 100.0
    }

    # 偏离类型权重
    type_weights = {
        DeviationType.SKIP_STEP: 1.2,
        DeviationType.EVIDENCE_GAP: 1.1,
        DeviationType.LOGICAL_ERROR: 1.5
    }

    total_score = 0.0

    for deviation in deviations:
        base_score = severity_weights.get(deviation.severity, 10.0)
        type_multiplier = type_weights.get(deviation.deviation_type, 1.0)

        # 计算该偏离的得分
        deviation_score = base_score * type_multiplier

        # 如果有具体证据，分数略微降低（说明有据可查）
        if deviation.evidence:
            deviation_score *= 0.9

        total_score += deviation_score

    # 归一化到0-100
    normalized_score = min(100.0, total_score)

    return round(normalized_score, 2)


def _is_ancestor(chain: ReasoningChain, ancestor_id: str, node_id: str) -> bool:
    """
    检查ancestor_id是否是node_id的祖先节点（通过边关系）

    Args:
        chain: 推理链
        ancestor_id: 可能的祖先节点ID
        node_id: 目标节点ID

    Returns:
        bool: ancestor_id是否是node_id的祖先
    """
    if ancestor_id == node_id:
        return False

    visited: Set[str] = set()
    queue: List[str] = [node_id]

    while queue:
        current = queue.pop(0)
        if current in visited:
            continue
        visited.add(current)

        # 找到当前节点的父节点
        for node in chain.nodes:
            if node.node_id == current:
                for parent_id in node.parent_nodes:
                    if parent_id == ancestor_id:
                        return True
                    queue.append(parent_id)
                break

    return False


def _has_cycle(chain: ReasoningChain, start_node_id: str) -> bool:
    """
    检查从start_node_id开始是否存在循环依赖

    Args:
        chain: 推理链
        start_node_id: 起始节点ID

    Returns:
        bool: 是否存在循环
    """
    visited: Set[str] = set()
    rec_stack: Set[str] = set()

    def dfs(node_id: str) -> bool:
        visited.add(node_id)
        rec_stack.add(node_id)

        # 找到该节点的子节点
        for node in chain.nodes:
            if node.node_id == node_id:
                for child_id in node.child_nodes:
                    if child_id not in visited:
                        if dfs(child_id):
                            return True
                    elif child_id in rec_stack:
                        return True
                break

        rec_stack.remove(node_id)
        return False

    return dfs(start_node_id)


def get_comparison_summary(
    chain: ReasoningChain,
    guideline: GuidelinePath,
    deviations: List[Deviation]
) -> str:
    """
    生成对比摘要信息

    Args:
        chain: 推理链
        guideline: 指南路径
        deviations: 偏离列表

    Returns:
        str: 摘要信息
    """
    lines = [
        f"推理链ID: {chain.chain_id}",
        f"患者ID: {chain.patient_id}",
        f"对应指南: {guideline.disease_name} ({guideline.guideline_id})",
        f"推理链节点数: {len(chain.nodes)}",
        f"指南标准步骤数: {len(guideline.standard_steps)}",
        f"偏离总数: {len(deviations)}",
        f"偏离评分: {calculate_deviation_score(deviations)}",
    ]

    if deviations:
        # 按类型统计
        by_type: Dict[DeviationType, int] = {}
        for d in deviations:
            by_type[d.deviation_type] = by_type.get(d.deviation_type, 0) + 1

        type_summary = ", ".join([
            f"{dt.value}: {cnt}" for dt, cnt in by_type.items()
        ])
        lines.append(f"偏离类型分布: {type_summary}")

        # 按严重程度统计
        by_severity: Dict[Severity, int] = {}
        for d in deviations:
            by_severity[d.severity] = by_severity.get(d.severity, 0) + 1

        severity_summary = ", ".join([
            f"{s.value}: {cnt}" for s, cnt in by_severity.items()
        ])
        lines.append(f"严重程度分布: {severity_summary}")

    return "\n".join(lines)


def export_deviations_json(deviations: List[Deviation]) -> List[Dict]:
    """
    导出偏离列表为JSON格式

    Args:
        deviations: 偏离列表

    Returns:
        List[Dict]: JSON格式的偏离列表
    """
    return [d.to_dict() for d in deviations]