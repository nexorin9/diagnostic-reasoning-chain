"""
科室推理质量分析模块 - 诊断推理链逆向重建与偏离检测系统

实现科室级别的诊断推理质量统计分析功能。
"""

from typing import List, Dict, Any

from .models import AnalysisReport


def calculate_department_stats(reports: List[AnalysisReport]) -> Dict[str, Any]:
    """
    计算科室统计数据

    Args:
        reports: 分析报告列表

    Returns:
        Dict: 科室统计数据，包含：
            - total_cases: 总病历数
            - total_deviations: 总偏离数
            - avg_deviation_score: 平均偏离评分
            - cases_with_deviations: 有偏离的病历数
            - cases_without_deviations: 无偏离的病历数
            - qualification_rate: 合格率
    """
    if not reports:
        return {
            "total_cases": 0,
            "total_deviations": 0,
            "avg_deviation_score": 0.0,
            "cases_with_deviations": 0,
            "cases_without_deviations": 0,
            "qualification_rate": 0.0
        }

    total_cases = len(reports)
    total_deviations = sum(len(r.deviations) for r in reports)
    deviation_scores = [r.deviation_score for r in reports if r.deviation_score > 0]
    cases_with_dev = len([r for r in reports if r.deviations])
    cases_without_dev = total_cases - cases_with_dev

    avg_deviation_score = sum(deviation_scores) / len(deviation_scores) if deviation_scores else 0.0
    qualification_rate = (cases_without_dev / total_cases * 100) if total_cases > 0 else 0.0

    return {
        "total_cases": total_cases,
        "total_deviations": total_deviations,
        "avg_deviation_score": round(avg_deviation_score, 2),
        "cases_with_deviations": cases_with_dev,
        "cases_without_deviations": cases_without_dev,
        "qualification_rate": round(qualification_rate, 1)
    }


def find_common_deviations(reports: List[AnalysisReport]) -> List[Dict[str, Any]]:
    """
    发现常见偏离模式

    Args:
        reports: 分析报告列表

    Returns:
        List[Dict]: 常见偏离模式列表，按出现频率排序
    """
    from collections import Counter

    deviation_patterns: Dict[str, Dict[str, Any]] = {}

    for report in reports:
        for deviation in report.deviations:
            key = f"{deviation.deviation_type.value}|{deviation.location}"
            if key not in deviation_patterns:
                deviation_patterns[key] = {
                    "deviation_type": deviation.deviation_type.value,
                    "location": deviation.location,
                    "count": 0,
                    "severities": []
                }

            deviation_patterns[key]["count"] += 1
            deviation_patterns[key]["severities"].append(deviation.severity.value)

    # 转换为列表并排序
    patterns = list(deviation_patterns.values())
    patterns.sort(key=lambda x: x["count"], reverse=True)

    # 返回前10个
    result = []
    for p in patterns[:10]:
        result.append({
            "deviation_type": p["deviation_type"],
            "location": p["location"],
            "count": p["count"],
            "severity_distribution": dict(Counter(p["severities"]))
        })

    return result


def generate_department_summary(stats: Dict[str, Any]) -> str:
    """
    生成科室总结报告（文本格式）

    Args:
        stats: calculate_department_stats 返回的统计数据

    Returns:
        str: 科室总结报告文本
    """
    if stats["total_cases"] == 0:
        return "暂无科室数据"

    lines = []
    lines.append("=" * 50)
    lines.append("科室诊断推理质量统计报告")
    lines.append("=" * 50)
    lines.append("")

    lines.append(f"分析病历数: {stats['total_cases']}")
    lines.append(f"偏离总数: {stats['total_deviations']}")
    lines.append(f"平均偏离评分: {stats['avg_deviation_score']}")
    lines.append(f"合格率: {stats['qualification_rate']}%")
    lines.append(f"有偏离病历: {stats['cases_with_deviations']}")
    lines.append(f"无偏离病历: {stats['cases_without_deviations']}")
    lines.append("")

    # 质量评价
    rate = stats["qualification_rate"]
    if rate >= 80:
        evaluation = "优秀"
    elif rate >= 60:
        evaluation = "良好"
    elif rate >= 40:
        evaluation = "一般"
    else:
        evaluation = "较差"

    lines.append(f"综合评价: {evaluation}")
    lines.append("=" * 50)

    return "\n".join(lines)


def rank_doctors_by_quality(reports: List[AnalysisReport]) -> List[Dict[str, Any]]:
    """
    根据偏离情况生成医生推理质量排行

    Args:
        reports: 分析报告列表（需包含医生信息）

    Returns:
        List[Dict]: 医生质量排行，按偏离评分从低到高排序
    """
    # 按医生统计
    doctor_stats: Dict[str, Dict[str, Any]] = {}

    for report in reports:
        # 尝试从临床记录中获取医生信息
        doctor_id = "未知医生"
        if report.clinical_record:
            doctor_id = getattr(report.clinical_record, 'doctor_id', None) or \
                       getattr(report.clinical_record, 'attending_doctor', None) or \
                       "未知医生"

        if doctor_id not in doctor_stats:
            doctor_stats[doctor_id] = {
                "doctor_id": doctor_id,
                "total_cases": 0,
                "total_deviations": 0,
                "scores": []
            }

        doctor_stats[doctor_id]["total_cases"] += 1
        doctor_stats[doctor_id]["total_deviations"] += len(report.deviations)
        if report.deviation_score > 0:
            doctor_stats[doctor_id]["scores"].append(report.deviation_score)

    # 计算平均分并排行
    doctor_list = []
    for doctor_id, stats in doctor_stats.items():
        avg_score = sum(stats["scores"]) / len(stats["scores"]) if stats["scores"] else 0.0
        doctor_list.append({
            "doctor_id": doctor_id,
            "total_cases": stats["total_cases"],
            "total_deviations": stats["total_deviations"],
            "avg_deviation_score": round(avg_score, 2),
            "deviation_rate": round(stats["total_deviations"] / stats["total_cases"] * 100, 1) if stats["total_cases"] > 0 else 0
        })

    # 按平均偏离评分排序（低分=高质量）
    doctor_list.sort(key=lambda x: x["avg_deviation_score"])

    return doctor_list


def get_department_quality_grade(stats: Dict[str, Any]) -> str:
    """
    根据统计数据计算科室质量等级

    Args:
        stats: calculate_department_stats 返回的统计数据

    Returns:
        str: 质量等级 (A/B/C/D)
    """
    if stats["total_cases"] == 0:
        return "N/A"

    rate = stats["qualification_rate"]

    if rate >= 90:
        return "A"
    elif rate >= 75:
        return "B"
    elif rate >= 60:
        return "C"
    else:
        return "D"


def calculate_improvement_trend(current_stats: Dict[str, Any], previous_stats: Dict[str, Any]) -> Dict[str, Any]:
    """
    计算质量改进趋势

    Args:
        current_stats: 当前统计数据
        previous_stats: 前期统计数据

    Returns:
        Dict: 趋势分析结果
    """
    if not previous_stats or previous_stats["total_cases"] == 0:
        return {"trend": " insufficient_data"}

    current_rate = current_stats["qualification_rate"]
    previous_rate = previous_stats["qualification_rate"]
    rate_change = current_rate - previous_rate

    current_score = current_stats["avg_deviation_score"]
    previous_score = previous_stats["avg_deviation_score"]
    score_change = current_score - previous_score

    # 判断趋势
    if rate_change > 5:
        trend = "improving"
        description = f"合格率上升{rate_change:.1f}%，质量明显改善"
    elif rate_change > 0:
        trend = "slight_improving"
        description = f"合格率上升{rate_change:.1f}%，质量略有改善"
    elif rate_change < -5:
        trend = "declining"
        description = f"合格率下降{abs(rate_change):.1f}%，质量明显下滑"
    elif rate_change < 0:
        trend = "slight_declining"
        description = f"合格率下降{abs(rate_change):.1f}%，质量略有下滑"
    else:
        trend = "stable"
        description = "质量保持稳定"

    return {
        "trend": trend,
        "description": description,
        "rate_change": round(rate_change, 1),
        "score_change": round(score_change, 2),
        "current_rate": current_rate,
        "previous_rate": previous_rate
    }