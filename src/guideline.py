"""
临床指南加载与结构化模块

实现临床指南的加载、解析和查询功能。
"""

import json
import yaml
from pathlib import Path
from typing import List, Dict, Optional, Any, Union

from .models import GuidelinePath, GuidelineStep


def load_guideline(file_path: Union[str, Path]) -> GuidelinePath:
    """
    从文件加载指南（支持JSON/YAML格式）

    Args:
        file_path: 指南文件路径

    Returns:
        GuidelinePath: 结构化的指南路径对象

    Raises:
        FileNotFoundError: 文件不存在
        ValueError: 文件格式不支持或解析失败
    """
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"指南文件不存在: {file_path}")

    suffix = file_path.suffix.lower()

    if suffix == '.json':
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
    elif suffix in ['.yaml', '.yml']:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
    else:
        raise ValueError(f"不支持的文件格式: {suffix}，仅支持 JSON 和 YAML")

    return parse_guideline_text(data)


def parse_guideline_text(text: Any) -> GuidelinePath:
    """
    从文本/字典解析指南结构

    Args:
        text: 指南数据（可以是JSON字符串、字典或包含guideline数据的字典）

    Returns:
        GuidelinePath: 结构化的指南路径对象
    """
    # 如果是字符串，尝试解析为JSON
    if isinstance(text, str):
        try:
            text = json.loads(text)
        except json.JSONDecodeError:
            raise ValueError("无法解析指南文本为JSON格式")

    # 如果是字典，检查是否包含guideline键
    if isinstance(text, dict):
        # 有些格式将指南包装在顶层键下
        if 'guideline' in text:
            text = text['guideline']
        elif 'disease_name' not in text and 'standard_steps' not in text:
            raise ValueError("指南数据缺少必要字段: disease_name 或 standard_steps")

    if not isinstance(text, dict):
        raise ValueError("指南数据格式无效")

    # 解析标准步骤
    standard_steps = []
    for step_data in text.get('standard_steps', []):
        if isinstance(step_data, dict):
            step = GuidelineStep(
                step_order=step_data.get('step_order', 0),
                step_type=step_data.get('step_type', ''),
                description=step_data.get('description', ''),
                required_evidence=step_data.get('required_evidence', []),
                optional_evidence=step_data.get('optional_evidence', []),
                expected_duration=step_data.get('expected_duration')
            )
        elif isinstance(step_data, str):
            # 简单字符串格式：直接作为描述处理
            step = GuidelineStep(
                step_order=len(standard_steps) + 1,
                step_type='检查',
                description=step_data,
                required_evidence=[],
                optional_evidence=[]
            )
        else:
            continue
        standard_steps.append(step)

    # 解析日期
    effective_date = text.get('effective_date')
    if effective_date and isinstance(effective_date, str):
        from datetime import datetime
        try:
            effective_date = datetime.fromisoformat(effective_date.replace('Z', '+00:00'))
        except ValueError:
            effective_date = None

    guideline = GuidelinePath(
        guideline_id=text.get('guideline_id', ''),
        disease_name=text.get('disease_name', ''),
        standard_steps=standard_steps,
        required_evidence=text.get('required_evidence', []),
        disease_code=text.get('disease_code'),
        source=text.get('source'),
        version=text.get('version'),
        effective_date=effective_date
    )

    return guideline


def load_guidelines_from_directory(directory: Union[str, Path]) -> List[GuidelinePath]:
    """
    从目录加载所有指南文件

    Args:
        directory: 指南目录路径

    Returns:
        List[GuidelinePath]: 指南列表
    """
    directory = Path(directory)
    guidelines = []

    if not directory.exists():
        return guidelines

    for file_path in directory.glob('*.json'):
        try:
            guideline = load_guideline(file_path)
            guidelines.append(guideline)
        except Exception:
            continue

    for file_path in directory.glob('*.yaml'):
        try:
            guideline = load_guideline(file_path)
            guidelines.append(guideline)
        except Exception:
            continue

    for file_path in directory.glob('*.yml'):
        try:
            guideline = load_guideline(file_path)
            guidelines.append(guideline)
        except Exception:
            continue

    return guidelines


def search_guideline(
    diagnosis: str,
    guidelines: List[GuidelinePath],
    exact_match: bool = False
) -> Optional[GuidelinePath]:
    """
    根据诊断查找相关指南

    Args:
        diagnosis: 诊断名称或疾病编码
        guidelines: 指南列表
        exact_match: 是否精确匹配（True=精确匹配，False=包含匹配）

    Returns:
        Optional[GuidelinePath]: 匹配的指南，若无匹配返回None
    """
    diagnosis_lower = diagnosis.lower().strip()

    for guideline in guidelines:
        # 精确匹配疾病名称
        if guideline.disease_name.lower().strip() == diagnosis_lower:
            return guideline

        # 精确匹配疾病编码
        if guideline.disease_code and guideline.disease_code.lower().strip() == diagnosis_lower:
            return guideline

    if exact_match:
        return None

    # 包含匹配
    for guideline in guidelines:
        # 匹配疾病名称
        if diagnosis_lower in guideline.disease_name.lower():
            return guideline

        # 匹配疾病编码
        if guideline.disease_code and diagnosis_lower in guideline.disease_code.lower():
            return guideline

    return None


def search_guidelines_by_keyword(
    keyword: str,
    guidelines: List[GuidelinePath]
) -> List[GuidelinePath]:
    """
    根据关键词搜索指南

    Args:
        keyword: 搜索关键词
        guidelines: 指南列表

    Returns:
        List[GuidelinePath]: 匹配的指南列表
    """
    keyword_lower = keyword.lower().strip()
    results = []

    for guideline in guidelines:
        # 搜索疾病名称
        if keyword_lower in guideline.disease_name.lower():
            results.append(guideline)
            continue

        # 搜索疾病编码
        if guideline.disease_code and keyword_lower in guideline.disease_code.lower():
            results.append(guideline)
            continue

        # 搜索步骤描述
        for step in guideline.standard_steps:
            if keyword_lower in step.description.lower():
                results.append(guideline)
                break

    return results


def normalize_guideline_steps(steps: List[Dict[str, Any]]) -> List[GuidelineStep]:
    """
    标准化指南步骤格式

    Args:
        steps: 原始步骤数据列表

    Returns:
        List[GuidelineStep]: 标准化的步骤列表
    """
    normalized = []
    step_order = 1

    for step_data in steps:
        if isinstance(step_data, str):
            # 字符串格式：转换为GuidelineStep
            normalized_step = GuidelineStep(
                step_order=step_order,
                step_type='检查',
                description=step_data,
                required_evidence=[],
                optional_evidence=[]
            )
        elif isinstance(step_data, dict):
            # 字典格式：验证并补充必要字段
            normalized_step = GuidelineStep(
                step_order=step_data.get('step_order', step_order),
                step_type=step_data.get('step_type', '检查'),
                description=step_data.get('description', ''),
                required_evidence=step_data.get('required_evidence', []),
                optional_evidence=step_data.get('optional_evidence', []),
                expected_duration=step_data.get('expected_duration')
            )
        else:
            continue

        normalized.append(normalized_step)
        step_order += 1

    # 按step_order排序
    normalized.sort(key=lambda x: x.step_order)

    # 重新编号确保连续
    for i, step in enumerate(normalized):
        step.step_order = i + 1

    return normalized


def validate_guideline(guideline: GuidelinePath) -> List[str]:
    """
    验证指南数据的完整性和有效性

    Args:
        guideline: 指南对象

    Returns:
        List[str]: 验证错误列表，若为空则验证通过
    """
    errors = []

    if not guideline.guideline_id:
        errors.append("指南缺少ID")

    if not guideline.disease_name:
        errors.append("指南缺少疾病名称")

    if not guideline.standard_steps:
        errors.append("指南缺少标准诊疗步骤")

    # 检查步骤顺序是否连续
    step_orders = [s.step_order for s in guideline.standard_steps]
    if step_orders:
        expected_orders = list(range(1, len(step_orders) + 1))
        if sorted(step_orders) != expected_orders:
            errors.append("指南步骤顺序不连续")

    # 检查每个步骤是否有描述
    for i, step in enumerate(guideline.standard_steps):
        if not step.description:
            errors.append(f"第{i+1}步缺少描述")

    return errors


def merge_guidelines(guidelines: List[GuidelinePath], priority: str = 'newest') -> GuidelinePath:
    """
    合并多个版本的同疾病指南

    Args:
        guidelines: 同一疾病的多版本指南列表
        priority: 优先级策略
            - 'newest': 保留最新版本
            - 'oldest': 保留最旧版本
            - 'most_complete': 保留步骤最完整的

    Returns:
        GuidelinePath: 合并后的指南
    """
    from datetime import datetime as dt
    if not guidelines:
        raise ValueError("指南列表为空")

    if len(guidelines) == 1:
        return guidelines[0]

    # 按版本日期排序
    def get_date(g):
        return g.effective_date or dt.min

    sorted_guidelines = sorted(guidelines, key=get_date)

    if priority == 'newest':
        return sorted_guidelines[-1]
    elif priority == 'oldest':
        return sorted_guidelines[0]
    elif priority == 'most_complete':
        return max(guidelines, key=lambda g: len(g.standard_steps))
    else:
        return guidelines[0]


def get_guideline_summary(guideline: GuidelinePath) -> str:
    """
    获取指南的简要摘要

    Args:
        guideline: 指南对象

    Returns:
        str: 指南摘要信息
    """
    lines = [
        f"指南ID: {guideline.guideline_id}",
        f"疾病名称: {guideline.disease_name}",
    ]

    if guideline.disease_code:
        lines.append(f"疾病编码: {guideline.disease_code}")

    if guideline.source:
        lines.append(f"来源: {guideline.source}")

    if guideline.version:
        lines.append(f"版本: {guideline.version}")

    lines.append(f"标准步骤数: {len(guideline.standard_steps)}")

    if guideline.standard_steps:
        step_types = [s.step_type for s in guideline.standard_steps]
        lines.append(f"步骤类型: {' → '.join(set(step_types))}")

    return '\n'.join(lines)
