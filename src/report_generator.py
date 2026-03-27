"""
偏离报告生成器 - 诊断推理链逆向重建与偏离检测系统

实现生成可读性高的偏离报告，包含LLM叙述性分析。
"""

import json
import uuid
from typing import List, Dict, Optional, Any
from datetime import datetime

from .models import (
    ReasoningChain,
    GuidelinePath,
    Deviation,
    DeviationType,
    Severity,
    AnalysisReport,
    ClinicalRecord
)
from .comparator import calculate_deviation_score
from .prompts import build_narrative_prompt
from .llm_extractor import call_llm, load_llm_provider
from .visualizer import (
    visualize_chain,
    visualize_chain_with_deviations,
    visualize_comparison,
    get_visualization_summary
)


def generate_text_report(
    chain: ReasoningChain,
    guideline: GuidelinePath,
    deviations: List[Deviation]
) -> str:
    """
    生成文本格式的偏离报告

    Args:
        chain: 推理链
        guideline: 标准指南路径
        deviations: 偏离列表

    Returns:
        str: 文本格式报告
    """
    lines = []
    lines.append("=" * 60)
    lines.append("诊断推理链偏离检测报告")
    lines.append("=" * 60)
    lines.append("")

    # 基本信息
    lines.append("【基本信息】")
    lines.append(f"  报告编号: RPT-{datetime.now().strftime('%Y%m%d%H%M%S')}")
    lines.append(f"  患者ID: {chain.patient_id}")
    lines.append(f"  推理链ID: {chain.chain_id}")
    lines.append(f"  对应指南: {guideline.disease_name} ({guideline.guideline_id})")
    if guideline.version:
        lines.append(f"  指南版本: {guideline.version}")
    lines.append("")

    # 推理链概览
    lines.append("【推理链概览】")
    lines.append(f"  节点总数: {len(chain.nodes)}")
    node_type_counts: Dict[str, int] = {}
    for node in chain.nodes:
        type_name = node.node_type.value
        node_type_counts[type_name] = node_type_counts.get(type_name, 0) + 1
    for ntype, count in node_type_counts.items():
        lines.append(f"    - {ntype}: {count}个")
    if chain.conclusion:
        lines.append(f"  最终结论: {chain.conclusion}")
    lines.append("")

    # 偏离概览
    lines.append("【偏离检测结果】")
    deviation_score = calculate_deviation_score(deviations)
    lines.append(f"  偏离评分: {deviation_score}/100")
    lines.append(f"  偏离总数: {len(deviations)}")

    if deviations:
        # 按类型统计
        by_type: Dict[DeviationType, int] = {}
        for d in deviations:
            by_type[d.deviation_type] = by_type.get(d.deviation_type, 0) + 1
        lines.append("  偏离类型分布:")
        for dtype, count in by_type.items():
            lines.append(f"    - {dtype.value}: {count}个")

        # 按严重程度统计
        by_severity: Dict[Severity, int] = {}
        for d in deviations:
            by_severity[d.severity] = by_severity.get(d.severity, 0) + 1
        lines.append("  严重程度分布:")
        for sev, count in sorted(by_severity.items(), key=lambda x: list(Severity).index(x[0])):
            lines.append(f"    - {sev.value}: {count}个")
    lines.append("")

    # 偏离详情
    if deviations:
        lines.append("【偏离详情】")
        for i, dev in enumerate(deviations, 1):
            lines.append(f"  [{i}] {dev.deviation_type.value} - {dev.location}")
            lines.append(f"      描述: {dev.description}")
            lines.append(f"      严重程度: {dev.severity.value}")
            if dev.suggestion:
                lines.append(f"      建议: {dev.suggestion}")
            if dev.guideline_reference:
                lines.append(f"      指南参考: {dev.guideline_reference}")
            lines.append("")

    lines.append("=" * 60)
    lines.append(f"报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append("=" * 60)

    return "\n".join(lines)


def generate_structured_report(
    chain: ReasoningChain,
    guideline: GuidelinePath,
    deviations: List[Deviation],
    clinical_record: Optional[ClinicalRecord] = None,
    llm_narrative: Optional[str] = None,
    learning_suggestions: Optional[List[str]] = None
) -> AnalysisReport:
    """
    生成结构化报告（AnalysisReport对象）

    Args:
        chain: 推理链
        guideline: 标准指南路径
        deviations: 偏离列表
        clinical_record: 原始病历（可选）
        llm_narrative: LLM叙述性分析（可选）
        learning_suggestions: 学习建议列表（可选）

    Returns:
        AnalysisReport: 结构化报告对象
    """
    if learning_suggestions is None:
        learning_suggestions = generate_learning_suggestions(deviations)

    report = AnalysisReport(
        report_id=f"RPT-{uuid.uuid4().hex[:8]}",
        patient_id=chain.patient_id,
        clinical_record=clinical_record,
        reasoning_chain=chain,
        guideline=guideline,
        deviations=deviations,
        deviation_score=calculate_deviation_score(deviations),
        llm_narrative=llm_narrative,
        learning_suggestions=learning_suggestions,
        created_at=datetime.now()
    )

    return report


def generate_llm_narrative(
    chain: ReasoningChain,
    deviations: List[Deviation],
    llm_provider: Optional[Dict[str, Any]] = None
) -> str:
    """
    调用LLM生成叙述性分析

    Args:
        chain: 推理链
        deviations: 偏离列表
        llm_provider: LLM provider配置（可选）

    Returns:
        str: LLM生成的叙述性分析文本
    """
    if not deviations:
        return "本次推理链分析未发现明显偏离，推理过程符合标准指南要求。"

    if llm_provider is None:
        llm_provider = load_llm_provider()

    # 构建prompt
    prompt = build_narrative_prompt(chain, deviations)

    # 系统prompt
    system_prompt = """你是一个经验丰富的临床教育专家，擅长用启发式的教学方式帮助低年资医生理解诊断推理过程。
请用温和、鼓励的语言解释偏离内容，避免使用"错误"、"有问题"等负面词汇。
重点说明改进方向和可以学习的地方。"""

    try:
        narrative = call_llm(llm_provider, prompt, system_prompt)
        return narrative
    except Exception as e:
        # 如果LLM调用失败，返回基于规则的简单叙述
        return _generate_fallback_narrative(chain, deviations)


def _generate_fallback_narrative(
    chain: ReasoningChain,
    deviations: List[Deviation]
) -> str:
    """
    生成备用叙述（当LLM不可用时）

    Args:
        chain: 推理链
        deviations: 偏离列表

    Returns:
        str: 基于规则的叙述性分析
    """
    lines = []

    if not deviations:
        lines.append("本次推理链分析未发现明显偏离，推理过程符合标准指南要求。")
        return "\n".join(lines)

    lines.append("【推理链分析说明】")
    lines.append("")
    lines.append("本次分析共发现{0}处偏离，以下为各偏离的说明：".format(len(deviations)))
    lines.append("")

    for i, dev in enumerate(deviations, 1):
        lines.append("{0}. {1}".format(i, dev.description))

        if dev.suggestion:
            lines.append("   建议：{0}".format(dev.suggestion))
        lines.append("")

    # 生成学习要点
    suggestions = generate_learning_suggestions(deviations)
    if suggestions:
        lines.append("【学习要点】")
        for i, sug in enumerate(suggestions, 1):
            lines.append("{0}. {1}".format(i, sug))

    return "\n".join(lines)


def format_report_as_markdown(
    chain: ReasoningChain,
    guideline: GuidelinePath,
    deviations: List[Deviation],
    clinical_record: Optional[ClinicalRecord] = None,
    llm_narrative: Optional[str] = None,
    include_visualization: bool = True
) -> str:
    """
    将报告格式化为Markdown格式

    Args:
        chain: 推理链
        guideline: 标准指南路径
        deviations: 偏离列表
        clinical_record: 原始病历（可选）
        llm_narrative: LLM叙述性分析（可选）
        include_visualization: 是否包含可视化图（默认True）

    Returns:
        str: Markdown格式的报告
    """
    lines = []
    lines.append("# 诊断推理链偏离检测报告")
    lines.append("")
    lines.append("## 基本信息")
    lines.append("")
    lines.append(f"| 项目 | 内容 |")
    lines.append(f"|------|------|")
    lines.append(f"| 报告编号 | RPT-{datetime.now().strftime('%Y%m%d%H%M%S')} |")
    lines.append(f"| 患者ID | {chain.patient_id} |")
    lines.append(f"| 推理链ID | {chain.chain_id} |")
    lines.append(f"| 对应指南 | {guideline.disease_name} ({guideline.guideline_id}) |")
    if guideline.version:
        lines.append(f"| 指南版本 | {guideline.version} |")
    lines.append(f"| 生成时间 | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} |")
    lines.append("")

    # 推理链概览
    lines.append("## 推理链概览")
    lines.append("")
    lines.append(f"节点总数: {len(chain.nodes)}")
    node_type_counts: Dict[str, int] = {}
    for node in chain.nodes:
        type_name = node.node_type.value
        node_type_counts[type_name] = node_type_counts.get(type_name, 0) + 1
    for ntype, count in node_type_counts.items():
        lines.append(f"- **{ntype}**: {count}个")
    if chain.conclusion:
        lines.append(f"- **最终结论**: {chain.conclusion}")
    lines.append("")

    # 可视化图表（可选）
    if include_visualization and chain.nodes:
        lines.append("## 推理链流程图")
        lines.append("")
        lines.append("```")
        if deviations:
            lines.append(visualize_chain_with_deviations(chain, deviations))
        else:
            lines.append(visualize_chain(chain))
        lines.append("```")
        lines.append("")

        lines.append("## 推理链 vs 指南对比图")
        lines.append("")
        lines.append("```")
        lines.append(visualize_comparison(chain, guideline))
        lines.append("```")
        lines.append("")

    # 偏离概览
    deviation_score = calculate_deviation_score(deviations)
    lines.append("## 偏离检测结果")
    lines.append("")
    lines.append(f"**偏离评分**: {deviation_score}/100")
    lines.append(f"**偏离总数**: {len(deviations)}")
    lines.append("")

    if deviations:
        # 按类型统计
        by_type: Dict[DeviationType, int] = {}
        for d in deviations:
            by_type[d.deviation_type] = by_type.get(d.deviation_type, 0) + 1

        lines.append("### 偏离类型分布")
        lines.append("")
        for dtype, count in by_type.items():
            emoji = {
                DeviationType.SKIP_STEP: "⚠️",
                DeviationType.EVIDENCE_GAP: "🔍",
                DeviationType.LOGICAL_ERROR: "❌"
            }.get(dtype, "📋")
            lines.append(f"- {emoji} **{dtype.value}**: {count}个")
        lines.append("")

        # 按严重程度统计
        by_severity: Dict[Severity, int] = {}
        for d in deviations:
            by_severity[d.severity] = by_severity.get(d.severity, 0) + 1

        lines.append("### 严重程度分布")
        lines.append("")
        severity_order = [Severity.LOW, Severity.MEDIUM, Severity.HIGH, Severity.CRITICAL]
        for sev in severity_order:
            if sev in by_severity:
                count = by_severity[sev]
                color_indicator = {
                    Severity.LOW: "🟢",
                    Severity.MEDIUM: "🟡",
                    Severity.HIGH: "🟠",
                    Severity.CRITICAL: "🔴"
                }.get(sev, "⚪")
                lines.append(f"- {color_indicator} **{sev.value}**: {count}个")
        lines.append("")

    # 偏离详情
    if deviations:
        lines.append("## 偏离详情")
        lines.append("")
        for i, dev in enumerate(deviations, 1):
            severity_badge = {
                Severity.LOW: "🟢轻度",
                Severity.MEDIUM: "🟡中度",
                Severity.HIGH: "🟠重度",
                Severity.CRITICAL: "🔴危重"
            }.get(dev.severity, "")
            lines.append(f"### {i}. {dev.deviation_type.value} {severity_badge}")
            lines.append("")
            lines.append(f"**位置**: {dev.location}")
            lines.append("")
            lines.append(f"**描述**: {dev.description}")
            if dev.suggestion:
                lines.append("")
                lines.append(f"**改进建议**: {dev.suggestion}")
            if dev.guideline_reference:
                lines.append("")
                lines.append(f"**指南参考**: {dev.guideline_reference}")
            lines.append("")

    # LLM叙述性分析
    if llm_narrative:
        lines.append("## LLM分析说明")
        lines.append("")
        lines.append(llm_narrative)
        lines.append("")

    # 学习建议
    suggestions = generate_learning_suggestions(deviations)
    if suggestions:
        lines.append("## 学习建议")
        lines.append("")
        for i, sug in enumerate(suggestions, 1):
            lines.append(f"{i}. {sug}")
        lines.append("")

    # 原始病历（如果有）
    if clinical_record:
        lines.append("## 原始病历信息")
        lines.append("")
        lines.append(f"- **主诉**: {clinical_record.chief_complaint}")
        lines.append(f"- **现病史**: {clinical_record.history}")
        lines.append(f"- **体格检查**: {clinical_record.physical_exam}")
        if clinical_record.diagnosis:
            lines.append(f"- **诊断**: {', '.join(clinical_record.diagnosis)}")
        lines.append("")

    lines.append("---")
    lines.append(f"*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*")

    return "\n".join(lines)


def generate_learning_suggestions(deviations: List[Deviation]) -> List[str]:
    """
    根据偏离生成学习建议列表

    Args:
        deviations: 偏离列表

    Returns:
        List[str]: 学习建议列表
    """
    suggestions: List[str] = []

    if not deviations:
        suggestions.append("继续保持规范的诊断推理流程，确保每一步都有充分的证据支持。")
        return suggestions

    # 按类型分析偏离
    skip_steps = [d for d in deviations if d.deviation_type == DeviationType.SKIP_STEP]
    evidence_gaps = [d for d in deviations if d.deviation_type == DeviationType.EVIDENCE_GAP]
    logical_errors = [d for d in deviations if d.deviation_type == DeviationType.LOGICAL_ERROR]

    # 跳步推理建议
    if skip_steps:
        suggestions.append("注意遵循标准诊疗流程，避免跳步。建议按照「症状→检查→鉴别→诊断」的顺序进行推理。")
        suggestions.append("在进行鉴别诊断时，应考虑多种可能性并逐一排除，这是培养临床思维的重要环节。")

    # 证据缺失建议
    if evidence_gaps:
        suggestions.append("诊断应有充分的检查证据支持。在做出诊断前，确保已完成必要的辅助检查。")
        suggestions.append("注意收集患者的完整病史和体格检查信息，这些是诊断的重要依据。")

    # 逻辑错误建议
    if logical_errors:
        suggestions.append("推理过程应注意逻辑一致性，确保结论与证据相符。")
        suggestions.append("定期回顾自己的诊断思路，检查是否存在逻辑漏洞或先入为主的偏见。")

    # 通用建议
    suggestions.append("在临床实践中，多参考标准临床指南，将指南与具体病例相结合。")
    suggestions.append("遇到复杂病例时，可以向上级医师请教或进行多学科讨论。")

    return suggestions


def export_report_json(report: AnalysisReport) -> str:
    """
    将结构化报告导出为JSON字符串

    Args:
        report: AnalysisReport对象

    Returns:
        str: JSON格式的报告字符串
    """
    return json.dumps(report.to_dict(), ensure_ascii=False, indent=2)


def save_report_to_file(report: AnalysisReport, output_path: str, format: str = "markdown") -> None:
    """
    保存报告到文件

    Args:
        report: AnalysisReport对象
        output_path: 输出文件路径
        format: 输出格式（markdown/json/text）
    """
    if format == "json":
        content = export_report_json(report)
    elif format == "text":
        if not report.reasoning_chain or not report.guideline:
            raise ValueError("reasoning_chain and guideline are required for text format")
        content = generate_text_report(
            report.reasoning_chain,
            report.guideline,
            report.deviations
        )
    else:  # markdown
        if not report.reasoning_chain or not report.guideline:
            raise ValueError("reasoning_chain and guideline are required for markdown format")
        content = format_report_as_markdown(
            report.reasoning_chain,
            report.guideline,
            report.deviations,
            report.clinical_record,
            report.llm_narrative
        )

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
