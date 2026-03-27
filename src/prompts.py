"""
Prompt模板 - 诊断推理链逆向重建与偏离检测系统

存放LLM调用所需的各类prompt模板
"""

# 推理链提取prompt模板
REASONING_CHAIN_EXTRACTION_PROMPT = """你是一个临床推理分析专家。请从以下病历记录中提取诊断推理链。

病历信息：
患者ID：{patient_id}
主诉：{chief_complaint}
现病史：{history}
体格检查：{physical_exam}
辅助检查：{lab_results}
诊断：{diagnosis}

请分析病历中医生的诊断推理过程，提取推理链。推理链应包含：
1. 症状识别节点（SYMPTOM）- 从主诉和病史中提取的症状
2. 检查决策节点（EXAM）- 安排的辅助检查及其目的
3. 鉴别诊断节点（DIFFERENTIAL）- 考虑到的鉴别诊断
4. 最终诊断节点（DIAGNOSIS）- 最终诊断结论

请按以下JSON格式输出推理链（注意：只需输出JSON，不要包含其他文字）：
{{
    "chain_id": "RC-{patient_id}-{timestamp}",
    "patient_id": "{patient_id}",
    "nodes": [
        {{
            "node_id": "N1",
            "node_type": "症状",
            "description": "症状描述",
            "evidence": ["证据1", "证据2"],
            "timestamp": null,
            "parent_nodes": [],
            "child_nodes": ["N2"]
        }},
        {{
            "node_id": "N2",
            "node_type": "检查",
            "description": "检查项目及目的",
            "evidence": ["检查结果"],
            "timestamp": null,
            "parent_nodes": ["N1"],
            "child_nodes": ["N3"]
        }},
        {{
            "node_id": "N3",
            "node_type": "鉴别",
            "description": "考虑的鉴别诊断",
            "evidence": ["支持证据", "不支持证据"],
            "timestamp": null,
            "parent_nodes": ["N2"],
            "child_nodes": ["N4"]
        }},
        {{
            "node_id": "N4",
            "node_type": "诊断",
            "description": "最终诊断",
            "evidence": ["诊断依据"],
            "timestamp": null,
            "parent_nodes": ["N3"],
            "child_nodes": []
        }}
    ],
    "edges": [
        {{"from": "N1", "to": "N2"}},
        {{"from": "N2", "to": "N3"}},
        {{"from": "N3", "to": "N4"}}
    ],
    "entry_point": "N1",
    "conclusion": "最终诊断结论",
    "created_at": "{timestamp}"
}}

要求：
- nodes数组至少包含4个节点（症状、检查、鉴别、诊断）
- edges必须与nodes的父子关系一致
- description要详细描述每个节点的内容
- evidence数组列出支持该节点的关键证据
- 如果病历中没有明确提供某类信息，请基于上下文合理推断，但要在description中说明
"""

# 推理链验证prompt
CHAIN_VALIDATION_PROMPT = """你是一个临床推理分析专家。请验证以下推理链的完整性和逻辑性。

推理链信息：
{chain_info}

病历诊断：{diagnosis}

请验证：
1. 推理链是否完整（症状→检查→鉴别→诊断）
2. 节点之间的关系是否合理
3. 证据是否支持结论
4. 是否有明显的逻辑跳跃

请按以下JSON格式输出验证结果：
{{
    "is_valid": true/false,
    "issues": [
        {{
            "issue_type": "类型（incomplete/logical_error/evidence_gap）",
            "location": "问题位置",
            "description": "问题描述",
            "suggestion": "改进建议"
        }}
    ],
    "overall_assessment": "总体评价"
}}
"""

# 推理叙述生成prompt
NARRATIVE_GENERATION_PROMPT = """你是一个临床教育专家。请为以下偏离分析生成叙述性解释，帮助低年资医生学习。

推理链：{chain_info}

偏离分析：
{deviations}

请生成一段叙述性解释：
1. 解释每个偏离的具体内容
2. 说明为什么这样是偏离标准指南
3. 提供改进建议
4. 给出类似病例的学习要点

请用教育性的语言，不要使用"错误"、"有问题"等负面词汇，而是使用"可以改进"、"建议考虑"等建设性表达。
"""


def build_extraction_prompt(clinical_record) -> str:
    """
    构建推理链提取prompt

    Args:
        clinical_record: ClinicalRecord对象

    Returns:
        str: 格式化后的prompt
    """
    # 格式化检验结果
    lab_results_str = ""
    if clinical_record.lab_results:
        lab_lines = []
        for lr in clinical_record.lab_results:
            line = f"{lr.test_name}: {lr.value}"
            if lr.unit:
                line += f" {lr.unit}"
            if lr.is_abnormal:
                line += " (异常)"
            lab_lines.append(line)
        lab_results_str = "\n".join(lab_lines)
    else:
        lab_results_str = "无"

    # 格式化诊断
    diagnosis_str = ", ".join(clinical_record.diagnosis) if clinical_record.diagnosis else "无"

    # 生成时间戳
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")

    return REASONING_CHAIN_EXTRACTION_PROMPT.format(
        patient_id=clinical_record.patient_id or "未知",
        chief_complaint=clinical_record.chief_complaint or "无",
        history=clinical_record.history or "无",
        physical_exam=clinical_record.physical_exam or "无",
        lab_results=lab_results_str,
        diagnosis=diagnosis_str,
        timestamp=timestamp
    )


def build_validation_prompt(chain, diagnosis: str) -> str:
    """
    构建推理链验证prompt

    Args:
        chain: ReasoningChain对象
        diagnosis: 诊断字符串

    Returns:
        str: 格式化后的prompt
    """
    import json
    chain_info = json.dumps(chain.to_dict(), ensure_ascii=False, indent=2)
    return CHAIN_VALIDATION_PROMPT.format(
        chain_info=chain_info,
        diagnosis=diagnosis
    )


def build_narrative_prompt(chain, deviations) -> str:
    """
    构建叙述生成prompt

    Args:
        chain: ReasoningChain对象
        deviations: Deviation列表

    Returns:
        str: 格式化后的prompt
    """
    import json
    chain_info = json.dumps(chain.to_dict(), ensure_ascii=False, indent=2)

    deviations_info = []
    for d in deviations:
        deviations_info.append({
            "type": d.deviation_type.value,
            "location": d.location,
            "description": d.description,
            "severity": d.severity.value,
            "suggestion": d.suggestion or ""
        })

    return NARRATIVE_GENERATION_PROMPT.format(
        chain_info=chain_info,
        deviations=json.dumps(deviations_info, ensure_ascii=False, indent=2)
    )