"""
批量处理模块 - 诊断推理链逆向重建与偏离检测系统

实现批量病历处理、偏离汇总和科室级报告生成功能。
"""

import json
from typing import List, Dict, Any, Optional
from collections import Counter
from datetime import datetime

from .models import (
    AnalysisReport,
    Deviation,
    DeviationType,
    Severity
)


def process_batch(input_dir: str) -> List[AnalysisReport]:
    """
    批量处理目录中的所有病历文件

    Args:
        input_dir: 包含病历JSON文件的目录路径

    Returns:
        List[AnalysisReport]: 分析报告列表
    """
    import os
    from .cli import load_input_file, process_single_case

    json_files = []
    for root, _, files in os.walk(input_dir):
        for file in files:
            if file.endswith('.json'):
                json_files.append(os.path.join(root, file))

    reports = []
    for file_path in sorted(json_files):
        try:
            # 使用 cli.py 中的处理逻辑
            report = process_single_case(
                file_path,
                guideline_id=None,
                guideline_dir="data",
                skip_llm=False,
                verbose=False
            )
            if report:
                reports.append(report)
        except Exception:
            continue

    return reports


def aggregate_deviations(reports: List[AnalysisReport]) -> Dict[str, Any]:
    """
    汇总多个报告中的偏离信息

    Args:
        reports: 分析报告列表

    Returns:
        Dict: 汇总的偏离信息，包含：
            - total_cases: 总病历数
            - total_deviations: 总偏离数
            - avg_deviation_score: 平均偏离评分
            - deviations_by_type: 按类型统计
            - deviations_by_severity: 按严重程度统计
            - most_common_deviations: 最常见偏离排行
            - deviations_by_disease: 按疾病统计偏离
    """
    if not reports:
        return {
            "total_cases": 0,
            "total_deviations": 0,
            "avg_deviation_score": 0.0,
            "deviations_by_type": {},
            "deviations_by_severity": {},
            "most_common_deviations": [],
            "deviations_by_disease": {}
        }

    total_cases = len(reports)
    all_deviations = []
    deviation_scores = []
    deviations_by_type: Dict[str, int] = {}
    deviations_by_severity: Dict[str, int] = {}
    disease_deviations: Dict[str, List[Deviation]] = {}

    for report in reports:
        # 收集偏离评分
        if report.deviation_score > 0:
            deviation_scores.append(report.deviation_score)

        # 收集偏离
        for deviation in report.deviations:
            all_deviations.append(deviation)

            # 按类型统计
            dtype_value = deviation.deviation_type.value
            deviations_by_type[dtype_value] = deviations_by_type.get(dtype_value, 0) + 1

            # 按严重程度统计
            severity_value = deviation.severity.value
            deviations_by_severity[severity_value] = deviations_by_severity.get(severity_value, 0) + 1

            # 按疾病统计
            if report.guideline:
                disease = report.guideline.disease_name
                if disease not in disease_deviations:
                    disease_deviations[disease] = []
                disease_deviations[disease].append(deviation)

    # 计算平均偏离评分
    avg_deviation_score = sum(deviation_scores) / len(deviation_scores) if deviation_scores else 0.0

    # 分析最常见偏离（按类型+位置组合）
    deviation_counter = Counter()
    for dev in all_deviations:
        key = f"{dev.deviation_type.value}|{dev.location}"
        deviation_counter[key] += 1

    most_common = []
    for (dtype_loc), count in deviation_counter.most_common(10):
        dtype, location = dtype_loc.split("|")
        most_common.append({
            "deviation_type": dtype,
            "location": location,
            "count": count
        })

    # 按疾病统计偏离
    deviations_by_disease = {}
    for disease, devs in disease_deviations.items():
        disease_dev_type_counts: Dict[str, int] = {}
        for dev in devs:
            dtype = dev.deviation_type.value
            disease_dev_type_counts[dtype] = disease_dev_type_counts.get(dtype, 0) + 1
        deviations_by_disease[disease] = {
            "total": len(devs),
            "by_type": disease_dev_type_counts
        }

    return {
        "total_cases": total_cases,
        "total_deviations": len(all_deviations),
        "avg_deviation_score": round(avg_deviation_score, 2),
        "deviations_by_type": deviations_by_type,
        "deviations_by_severity": deviations_by_severity,
        "most_common_deviations": most_common,
        "deviations_by_disease": deviations_by_disease,
        "cases_with_deviations": len([r for r in reports if r.deviations]),
        "cases_without_deviations": len([r for r in reports if not r.deviations])
    }


def generate_department_report(aggregated: Dict[str, Any]) -> Dict[str, Any]:
    """
    生成科室级推理质量报告

    Args:
        aggregated: aggregate_deviations 返回的汇总数据

    Returns:
        Dict: 科室级报告，包含统计数据和结论
    """
    total_cases = aggregated.get("total_cases", 0)
    if total_cases == 0:
        return {
            "report_title": "科室诊断推理质量报告",
            "generated_at": datetime.now().isoformat(),
            "summary": "暂无数据",
            "statistics": {},
            "conclusions": [],
            "recommendations": []
        }

    total_deviations = aggregated.get("total_deviations", 0)
    avg_score = aggregated.get("avg_deviation_score", 0)
    deviations_by_type = aggregated.get("deviations_by_type", {})
    deviations_by_severity = aggregated.get("deviations_by_severity", {})
    deviations_by_disease = aggregated.get("deviations_by_disease", {})
    most_common = aggregated.get("most_common_deviations", [])
    cases_with_dev = aggregated.get("cases_with_deviations", 0)
    cases_without_dev = aggregated.get("cases_without_deviations", 0)

    # 计算合格率
    qualification_rate = (cases_without_dev / total_cases * 100) if total_cases > 0 else 0

    # 严重偏离占比
    severe_count = deviations_by_severity.get("重度", 0) + deviations_by_severity.get("危重", 0)
    severe_rate = (severe_count / total_deviations * 100) if total_deviations > 0 else 0

    # 找出问题最多的疾病
    problem_diseases = []
    for disease, stats in deviations_by_disease.items():
        if stats["total"] > 0:
            problem_diseases.append((disease, stats["total"]))
    problem_diseases.sort(key=lambda x: x[1], reverse=True)

    # 生成结论
    conclusions = []
    if qualification_rate >= 80:
        conclusions.append(f"科室整体推理质量良好，合格率{qualification_rate:.1f}%")
    elif qualification_rate >= 60:
        conclusions.append(f"科室推理质量中等，合格率{qualification_rate:.1f}%，需关注改进")
    else:
        conclusions.append(f"科室推理质量问题较多，合格率仅{qualification_rate:.1f}%，建议重点改进")

    if severe_rate > 20:
        conclusions.append(f"严重偏离占比较高({severe_rate:.1f}%)，需加强质控")

    if problem_diseases:
        top_problem = problem_diseases[0]
        conclusions.append(f"{top_problem[0]}相关病例偏离最多({top_problem[1]}处)，需重点培训")

    # 生成建议
    recommendations = []

    # 基于偏离类型建议
    if "跳步" in deviations_by_type:
        recommendations.append("加强临床路径教育，确保遵循「症状→检查→鉴别→诊断」的规范流程")
    if "证据缺失" in deviations_by_type:
        recommendations.append("完善辅助检查意识，确保诊断前完成必要检查项目")
    if "逻辑错误" in deviations_by_type:
        recommendations.append("强化临床思维训练，提高证据与结论的一致性")

    # 基于严重程度建议
    if "危重" in deviations_by_severity:
        recommendations.append("存在危重级别偏离，需立即回顾相关病例，加强关键环节审核")
    if "重度" in deviations_by_severity:
        recommendations.append("加强重症病例的诊断推理规范性")

    # 通用建议
    recommendations.append("定期组织典型偏离案例讨论会，促进经验分享")
    recommendations.append("建议将推理链规范纳入科室绩效考核指标")

    return {
        "report_title": "科室诊断推理质量报告",
        "generated_at": datetime.now().isoformat(),
        "summary": f"共分析{total_cases}份病历，发现{total_deviations}处偏离，平均偏离评分{avg_score}分",
        "statistics": {
            "total_cases": total_cases,
            "total_deviations": total_deviations,
            "avg_deviation_score": avg_score,
            "qualification_rate": round(qualification_rate, 1),
            "cases_with_deviations": cases_with_dev,
            "cases_without_deviations": cases_without_dev,
            "severe_count": severe_count,
            "severe_rate": round(severe_rate, 1)
        },
        "deviations_by_type": deviations_by_type,
        "deviations_by_severity": deviations_by_severity,
        "problem_diseases": [{"disease": d, "count": c} for d, c in problem_diseases[:5]],
        "most_common_deviations": most_common[:5],
        "conclusions": conclusions,
        "recommendations": recommendations
    }


def rank_doctors_by_quality(reports: List[AnalysisReport]) -> List[Dict[str, Any]]:
    """
    根据偏离情况生成医生推理质量排行

    Args:
        reports: 分析报告列表（需包含医生信息）

    Returns:
        List[Dict]: 医生质量排行
    """
    # 按医生统计（如果病历中包含医生信息）
    doctor_stats: Dict[str, Dict[str, Any]] = {}

    for report in reports:
        # 尝试从临床记录中获取医生信息
        doctor_id = "未知医生"
        if report.clinical_record:
            # 尝试从patient_id或其他字段推断
            doctor_id = getattr(report.clinical_record, 'doctor_id', None) or \
                       getattr(report.clinical_record, 'attending_doctor', None) or \
                       "未知医生"

        if doctor_id not in doctor_stats:
            doctor_stats[doctor_id] = {
                "doctor_id": doctor_id,
                "total_cases": 0,
                "total_deviations": 0,
                "avg_score": 0.0,
                "scores": []
            }

        doctor_stats[doctor_id]["total_cases"] += 1
        doctor_stats[doctor_id]["total_deviations"] += len(report.deviations)
        if report.deviation_score > 0:
            doctor_stats[doctor_id]["scores"].append(report.deviation_score)

    # 计算平均分并排行
    doctor_list = []
    for doctor_id, stats in doctor_stats.items():
        if stats["scores"]:
            avg_score = sum(stats["scores"]) / len(stats["scores"])
        else:
            avg_score = 0.0
        doctor_list.append({
            "doctor_id": doctor_id,
            "total_cases": stats["total_cases"],
            "total_deviations": stats["total_deviations"],
            "avg_deviation_score": round(avg_score, 2),
            "deviation_rate": round(stats["total_deviations"] / stats["total_cases"] * 100, 1) if stats["total_cases"] > 0 else 0
        })

    # 按平均偏离评分排序（低分优先）
    doctor_list.sort(key=lambda x: x["avg_deviation_score"])

    return doctor_list


def find_common_deviations(reports: List[AnalysisReport]) -> List[Dict[str, Any]]:
    """
    发现常见的偏离模式

    Args:
        reports: 分析报告列表

    Returns:
        List[Dict]: 常见偏离模式列表
    """
    deviation_patterns: Dict[str, Dict[str, Any]] = {}

    for report in reports:
        for deviation in report.deviations:
            key = f"{deviation.deviation_type.value}|{deviation.location}"
            if key not in deviation_patterns:
                deviation_patterns[key] = {
                    "deviation_type": deviation.deviation_type.value,
                    "location": deviation.location,
                    "count": 0,
                    "severities": [],
                    "total_severity_score": 0
                }

            deviation_patterns[key]["count"] += 1
            deviation_patterns[key]["severities"].append(deviation.severity.value)
            # 计算严重度分数
            severity_scores = {"轻度": 1, "中度": 2, "重度": 3, "危重": 4}
            deviation_patterns[key]["total_severity_score"] += severity_scores.get(deviation.severity.value, 0)

    # 转换为列表并排序
    patterns = list(deviation_patterns.values())
    patterns.sort(key=lambda x: (x["count"], x["total_severity_score"]), reverse=True)

    # 简化返回
    return [
        {
            "deviation_type": p["deviation_type"],
            "location": p["location"],
            "count": p["count"],
            "severity_distribution": dict(Counter(p["severities"])),
            "severity_score": p["total_severity_score"]
        }
        for p in patterns[:10]
    ]


def export_department_report_json(report: Dict[str, Any]) -> str:
    """
    将科室报告导出为JSON字符串

    Args:
        report: 科室报告字典

    Returns:
        str: JSON格式字符串
    """
    return json.dumps(report, ensure_ascii=False, indent=2)


def export_department_report_markdown(report: Dict[str, Any]) -> str:
    """
    将科室报告导出为Markdown格式

    Args:
        report: 科室报告字典

    Returns:
        str: Markdown格式字符串
    """
    lines = []
    lines.append("# 科室诊断推理质量报告")
    lines.append("")
    lines.append(f"**生成时间**: {report.get('generated_at', '')}")
    lines.append("")
    lines.append(f"## 概览")
    lines.append("")
    lines.append(report.get("summary", ""))
    lines.append("")

    stats = report.get("statistics", {})
    if stats:
        lines.append("## 统计数据")
        lines.append("")
        lines.append(f"| 指标 | 数值 |")
        lines.append(f"|------|------|")
        lines.append(f"| 分析病历数 | {stats.get('total_cases', 0)} |")
        lines.append(f"| 偏离总数 | {stats.get('total_deviations', 0)} |")
        lines.append(f"| 平均偏离评分 | {stats.get('avg_deviation_score', 0)} |")
        lines.append(f"| 合格率 | {stats.get('qualification_rate', 0)}% |")
        lines.append(f"| 严重偏离数 | {stats.get('severe_count', 0)} |")
        lines.append("")

    # 偏离类型分布
    by_type = report.get("deviations_by_type", {})
    if by_type:
        lines.append("## 偏离类型分布")
        lines.append("")
        for dtype, count in by_type.items():
            lines.append(f"- **{dtype}**: {count}处")
        lines.append("")

    # 严重程度分布
    by_severity = report.get("deviations_by_severity", {})
    if by_severity:
        lines.append("## 严重程度分布")
        lines.append("")
        severity_emoji = {"轻度": "🟢", "中度": "🟡", "重度": "🟠", "危重": "🔴"}
        for severity in ["轻度", "中度", "重度", "危重"]:
            if severity in by_severity:
                emoji = severity_emoji.get(severity, "⚪")
                lines.append(f"- {emoji} **{severity}**: {by_severity[severity]}处")
        lines.append("")

    # 常见偏离
    common = report.get("most_common_deviations", [])
    if common:
        lines.append("## 常见偏离排行")
        lines.append("")
        for i, item in enumerate(common, 1):
            lines.append(f"{i}. **{item['deviation_type']}** @ {item['location']} ({item['count']}次)")
        lines.append("")

    # 问题疾病
    problem = report.get("problem_diseases", [])
    if problem:
        lines.append("## 问题高发疾病")
        lines.append("")
        for item in problem:
            lines.append(f"- **{item['disease']}**: {item['count']}处偏离")
        lines.append("")

    # 结论
    conclusions = report.get("conclusions", [])
    if conclusions:
        lines.append("## 结论")
        lines.append("")
        for c in conclusions:
            lines.append(f"- {c}")
        lines.append("")

    # 建议
    recommendations = report.get("recommendations", [])
    if recommendations:
        lines.append("## 改进建议")
        lines.append("")
        for i, r in enumerate(recommendations, 1):
            lines.append(f"{i}. {r}")
        lines.append("")

    return "\n".join(lines)


def calculate_department_stats(reports: List[AnalysisReport]) -> Dict[str, Any]:
    """
    计算科室统计数据（简化的统计接口）

    Args:
        reports: 分析报告列表

    Returns:
        Dict: 科室统计数据
    """
    aggregated = aggregate_deviations(reports)
    return {
        "total_cases": aggregated["total_cases"],
        "total_deviations": aggregated["total_deviations"],
        "avg_deviation_score": aggregated["avg_deviation_score"],
        "cases_with_deviations": aggregated["cases_with_deviations"],
        "cases_without_deviations": aggregated["cases_without_deviations"]
    }
