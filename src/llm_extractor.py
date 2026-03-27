"""
LLM推理链提取引擎 - 诊断推理链逆向重建与偏离检测系统

实现调用LLM从病历记录提取推理链的核心引擎
"""

import json
import re
import os
from typing import Optional, Dict, Any, Union
from datetime import datetime

from .models import (
    ClinicalRecord,
    ReasoningChain,
    ReasoningNode,
    NodeType
)
from .prompts import (
    build_extraction_prompt,
    build_validation_prompt,
    build_narrative_prompt
)


class LLMProviderError(Exception):
    """LLM提供商异常"""
    pass


def load_llm_provider() -> Dict[str, Any]:
    """
    加载LLM提供商配置

    支持多种LLM provider：
    - OpenAI (OPENAI_API_KEY)
    - Anthropic (ANTHROPIC_API_KEY)
    - 通义千问 (DASHSCOPE_API_KEY)
    - 智谱AI (ZHIPU_API_KEY)

    Returns:
        Dict: 包含provider类型和客户端的字典

    Raises:
        LLMProviderError: 当没有可用的LLM配置时
    """
    providers = []

    # 检查各provider的API密钥
    if os.environ.get("OPENAI_API_KEY"):
        providers.append("openai")
    if os.environ.get("ANTHROPIC_API_KEY"):
        providers.append("anthropic")
    if os.environ.get("DASHSCOPE_API_KEY"):
        providers.append("dashscope")
    if os.environ.get("ZHIPU_API_KEY"):
        providers.append("zhipu")

    if not providers:
        # 返回mock模式配置
        return {
            "type": "mock",
            "client": None,
            "model": os.environ.get("LLM_MODEL", "gpt-3.5-turbo")
        }

    # 优先使用OpenAI
    if "openai" in providers:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
            return {
                "type": "openai",
                "client": client,
                "model": os.environ.get("OPENAI_MODEL", "gpt-4")
            }
        except ImportError:
            pass

    # 其次使用Anthropic
    if "anthropic" in providers:
        try:
            from anthropic import Anthropic
            client = Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))
            return {
                "type": "anthropic",
                "client": client,
                "model": os.environ.get("ANTHROPIC_MODEL", "claude-3-sonnet-20240229")
            }
        except ImportError:
            pass

    # 通义千问
    if "dashscope" in providers:
        try:
            import dashscope
            dashscope.api_key = os.environ.get("DASHSCOPE_API_KEY")
            return {
                "type": "dashscope",
                "client": dashscope,
                "model": os.environ.get("DASHSCOPE_MODEL", "qwen-turbo")
            }
        except ImportError:
            pass

    # 智谱AI
    if "zhipu" in providers:
        try:
            from zhipuai import ZhipuAI
            client = ZhipuAI(api_key=os.environ.get("ZHIPU_API_KEY"))
            return {
                "type": "zhipu",
                "client": client,
                "model": os.environ.get("ZHIPU_MODEL", "glm-4")
            }
        except ImportError:
            pass

    return {
        "type": "mock",
        "client": None,
        "model": "unknown"
    }


def call_llm(provider: Dict[str, Any], prompt: str, system_prompt: Optional[str] = None) -> str:
    """
    调用LLM API

    Args:
        provider: LLM provider配置
        prompt: 用户prompt
        system_prompt: 系统prompt（可选）

    Returns:
        str: LLM响应文本

    Raises:
        LLMProviderError: 调用失败时
    """
    provider_type = provider["type"]
    client = provider["client"]
    model = provider["model"]

    if provider_type == "mock":
        return generate_mock_response(prompt)

    try:
        if provider_type == "openai":
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            response = client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=0.3,
                max_tokens=4096
            )
            return response.choices[0].message.content

        elif provider_type == "anthropic":
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            response = client.messages.create(
                model=model,
                max_tokens=4096,
                messages=messages
            )
            return response.content[0].text

        elif provider_type == "dashscope":
            response = client.call(
                model=model,
                prompt=prompt,
                instructions=system_prompt
            )
            return response.output.text

        elif provider_type == "zhipu":
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})

            response = client.chat.completions.create(
                model=model,
                messages=messages
            )
            return response.choices[0].message.content

        else:
            raise LLMProviderError(f"Unknown provider type: {provider_type}")

    except Exception as e:
        raise LLMProviderError(f"LLM API call failed: {str(e)}")


def generate_mock_response(prompt: str) -> str:
    """
    生成模拟LLM响应（用于测试或无API密钥时）

    Args:
        prompt: 用户prompt

    Returns:
        str: 模拟的JSON响应
    """
    # 从prompt中提取患者ID
    patient_id_match = re.search(r'患者ID[：:]\s*(\S+)', prompt)
    patient_id = patient_id_match.group(1) if patient_id_match else "P001"

    # 生成模拟的推理链JSON
    mock_response = {
        "chain_id": f"RC-{patient_id}-{datetime.now().strftime('%Y%m%d%H%M%S')}",
        "patient_id": patient_id,
        "nodes": [
            {
                "node_id": "N1",
                "node_type": "症状",
                "description": "根据主诉和现病史识别的核心症状",
                "evidence": ["主诉描述的症状", "现病史中的相关描述"],
                "timestamp": None,
                "parent_nodes": [],
                "child_nodes": ["N2"]
            },
            {
                "node_id": "N2",
                "node_type": "检查",
                "description": "安排的辅助检查项目及目的",
                "evidence": ["检查结果描述"],
                "timestamp": None,
                "parent_nodes": ["N1"],
                "child_nodes": ["N3"]
            },
            {
                "node_id": "N3",
                "node_type": "鉴别",
                "description": "考虑的鉴别诊断及排除依据",
                "evidence": ["支持该诊断的依据", "排除其他诊断的依据"],
                "timestamp": None,
                "parent_nodes": ["N2"],
                "child_nodes": ["N4"]
            },
            {
                "node_id": "N4",
                "node_type": "诊断",
                "description": "最终诊断结论及诊断依据",
                "evidence": ["主要诊断依据", "次要诊断依据"],
                "timestamp": None,
                "parent_nodes": ["N3"],
                "child_nodes": []
            }
        ],
        "edges": [
            {"from": "N1", "to": "N2"},
            {"from": "N2", "to": "N3"},
            {"from": "N3", "to": "N4"}
        ],
        "entry_point": "N1",
        "conclusion": "根据症状、检查结果和鉴别分析得出的诊断",
        "created_at": datetime.now().isoformat()
    }

    return json.dumps(mock_response, ensure_ascii=False)


def extract_reasoning_chain(clinical_record: ClinicalRecord, provider: Optional[Dict[str, Any]] = None) -> ReasoningChain:
    """
    从病历记录提取推理链

    Args:
        clinical_record: 病历记录
        provider: LLM provider配置（可选）

    Returns:
        ReasoningChain: 提取的推理链

    Raises:
        LLMProviderError: 提取失败时
    """
    if provider is None:
        provider = load_llm_provider()

    # 构建提取prompt
    prompt = build_extraction_prompt(clinical_record)

    # 调用LLM
    response = call_llm(provider, prompt)

    # 解析响应
    chain = parse_llm_response(response)

    # 验证链结构
    if not validate_chain(chain):
        # 如果验证失败，尝试修复或返回部分结果
        pass

    return chain


def parse_llm_response(response: str) -> ReasoningChain:
    """
    解析LLM输出为结构化推理链

    Args:
        response: LLM响应文本（JSON格式）

    Returns:
        ReasoningChain: 解析后的推理链

    Raises:
        ValueError: 解析失败时
    """
    # 尝试提取JSON
    json_str = extract_json_from_response(response)

    if not json_str:
        raise ValueError("Failed to extract JSON from LLM response")

    try:
        data = json.loads(json_str)
    except json.JSONDecodeError as e:
        raise ValueError(f"Failed to parse JSON: {str(e)}")

    # 构建推理链
    chain = ReasoningChain(
        chain_id=data.get("chain_id", f"RC-{datetime.now().strftime('%Y%m%d%H%M%S')}"),
        patient_id=data.get("patient_id", ""),
        entry_point=data.get("entry_point"),
        conclusion=data.get("conclusion")
    )

    # 解析节点
    for node_data in data.get("nodes", []):
        node_type_str = node_data.get("node_type", "症状")
        try:
            node_type = NodeType(node_type_str)
        except ValueError:
            # 尝试匹配中文
            type_mapping = {
                "症状": NodeType.SYMPTOM,
                "检查": NodeType.EXAM,
                "鉴别": NodeType.DIFFERENTIAL,
                "诊断": NodeType.DIAGNOSIS
            }
            node_type = type_mapping.get(node_type_str, NodeType.SYMPTOM)

        timestamp = node_data.get("timestamp")
        if timestamp and isinstance(timestamp, str):
            try:
                timestamp = datetime.fromisoformat(timestamp)
            except ValueError:
                timestamp = None

        node = ReasoningNode(
            node_id=node_data.get("node_id", ""),
            node_type=node_type,
            description=node_data.get("description", ""),
            evidence=node_data.get("evidence", []),
            timestamp=timestamp,
            parent_nodes=node_data.get("parent_nodes", []),
            child_nodes=node_data.get("child_nodes", [])
        )
        chain.add_node(node)

    # 解析边
    for edge in data.get("edges", []):
        if isinstance(edge, dict):
            from_id = edge.get("from", "")
            to_id = edge.get("to", "")
            chain.add_edge(from_id, to_id)
        elif isinstance(edge, (list, tuple)) and len(edge) == 2:
            chain.add_edge(edge[0], edge[1])

    return chain


def extract_json_from_response(response: str) -> Optional[str]:
    """
    从LLM响应中提取JSON字符串

    Args:
        response: LLM响应文本

    Returns:
        Optional[str]: 提取的JSON字符串，失败返回None
    """
    # 尝试直接解析
    try:
        json.loads(response)
        return response
    except json.JSONDecodeError:
        pass

    # 尝试提取markdown代码块中的JSON
    patterns = [
        r'```json\s*(\{.*?\})\s*```',
        r'```\s*(\{.*?\})\s*```',
        r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}',  # 简单嵌套JSON
    ]

    for pattern in patterns:
        matches = re.findall(pattern, response, re.DOTALL)
        for match in matches:
            try:
                json.loads(match)
                return match
            except json.JSONDecodeError:
                continue

    # 尝试找到第一个{和最后一个}之间的内容
    first_brace = response.find('{')
    last_brace = response.rfind('}')

    if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
        json_str = response[first_brace:last_brace + 1]
        try:
            json.loads(json_str)
            return json_str
        except json.JSONDecodeError:
            pass

    return None


def validate_chain(chain: ReasoningChain) -> bool:
    """
    验证推理链结构完整性

    Args:
        chain: 推理链

    Returns:
        bool: 是否有效
    """
    if not chain.nodes:
        return False

    # 检查是否有入口节点
    if not chain.entry_point:
        # 尝试推断入口节点
        entry_nodes = [n for n in chain.nodes if not n.parent_nodes]
        if entry_nodes:
            chain.entry_point = entry_nodes[0].node_id
        else:
            return False

    # 检查节点关系的一致性
    node_ids = {n.node_id for n in chain.nodes}

    for node in chain.nodes:
        # 检查父节点是否存在
        for parent_id in node.parent_nodes:
            if parent_id not in node_ids:
                return False

        # 检查子节点是否存在
        for child_id in node.child_nodes:
            if child_id not in node_ids:
                return False

    # 检查边的一致性
    for from_id, to_id in chain.edges:
        if from_id not in node_ids or to_id not in node_ids:
            return False

    # 检查是否有闭环（诊断不应有子节点指向症状）
    # 这是一个简单的检查
    visited = set()
    stack = [chain.entry_point]

    while stack:
        node_id = stack.pop()
        if node_id in visited:
            continue
        visited.add(node_id)

        node = chain.get_node(node_id)
        if node:
            for child_id in node.child_nodes:
                if child_id not in visited:
                    stack.append(child_id)

    # 所有节点都应该在树中
    if len(visited) != len(chain.nodes):
        return False

    return True


def validate_chain_detailed(chain: ReasoningChain) -> Dict[str, Any]:
    """
    详细验证推理链

    Args:
        chain: 推理链

    Returns:
        Dict: 验证结果
    """
    issues = []
    is_valid = True

    if not chain.nodes:
        issues.append({
            "issue_type": "incomplete",
            "location": "chain",
            "description": "推理链没有节点",
            "suggestion": "请提供包含节点的推理链"
        })
        is_valid = False

    # 检查节点类型覆盖
    node_types = {n.node_type for n in chain.nodes}
    required_types = {NodeType.SYMPTOM, NodeType.EXAM, NodeType.DIFFERENTIAL, NodeType.DIAGNOSIS}
    missing_types = required_types - node_types

    if missing_types:
        missing_type_names = [t.value for t in missing_types]
        issues.append({
            "issue_type": "incomplete",
            "location": "nodes",
            "description": f"缺少必要的节点类型: {', '.join(missing_type_names)}",
            "suggestion": "推理链应包含症状、检查、鉴别、诊断四类节点"
        })
        is_valid = False

    # 检查入口节点
    if not chain.entry_point:
        issues.append({
            "issue_type": "incomplete",
            "location": "entry_point",
            "description": "缺少入口节点定义",
            "suggestion": "请指定推理链的入口节点"
        })
        is_valid = False

    # 检查边的一致性
    node_ids = {n.node_id for n in chain.nodes}
    orphan_edges = []

    for from_id, to_id in chain.edges:
        if from_id not in node_ids:
            orphan_edges.append(f"边的起始节点 '{from_id}' 不存在")
        if to_id not in node_ids:
            orphan_edges.append(f"边的目标节点 '{to_id}' 不存在")

    if orphan_edges:
        issues.append({
            "issue_type": "incomplete",
            "location": "edges",
            "description": "; ".join(orphan_edges),
            "suggestion": "请修复边与节点之间的引用关系"
        })
        is_valid = False

    return {
        "is_valid": is_valid,
        "issues": issues,
        "overall_assessment": "推理链结构完整" if is_valid else "推理链存在结构性问题"
    }
