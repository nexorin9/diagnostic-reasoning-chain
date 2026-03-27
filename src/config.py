"""
配置模块 - 诊断推理链逆向重建与偏离检测系统

从环境变量读取LLM API配置，支持多种provider的密钥管理
"""

import os
import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass


@dataclass
class LLMConfig:
    """LLM配置"""
    provider: str
    api_key: str
    model: str
    is_mock: bool = False


def get_config_from_env() -> LLMConfig:
    """
    从环境变量读取LLM配置

    优先级：OpenAI > Anthropic > 通义千问 > 智谱AI

    Returns:
        LLMConfig: LLM配置对象
    """
    # 检查各provider的API密钥
    if os.environ.get("OPENAI_API_KEY"):
        return LLMConfig(
            provider="openai",
            api_key=os.environ["OPENAI_API_KEY"],
            model=os.environ.get("OPENAI_MODEL", "gpt-4"),
            is_mock=False
        )

    if os.environ.get("ANTHROPIC_API_KEY"):
        return LLMConfig(
            provider="anthropic",
            api_key=os.environ["ANTHROPIC_API_KEY"],
            model=os.environ.get("ANTHROPIC_MODEL", "claude-3-sonnet-20240229"),
            is_mock=False
        )

    if os.environ.get("DASHSCOPE_API_KEY"):
        return LLMConfig(
            provider="dashscope",
            api_key=os.environ["DASHSCOPE_API_KEY"],
            model=os.environ.get("DASHSCOPE_MODEL", "qwen-turbo"),
            is_mock=False
        )

    if os.environ.get("ZHIPU_API_KEY"):
        return LLMConfig(
            provider="zhipu",
            api_key=os.environ["ZHIPU_API_KEY"],
            model=os.environ.get("ZHIPU_MODEL", "glm-4"),
            is_mock=False
        )

    # 无有效API密钥，返回mock模式
    return LLMConfig(
        provider="mock",
        api_key="",
        model=os.environ.get("LLM_MODEL", "mock"),
        is_mock=True
    )


def verify_api_key(config: Optional[LLMConfig] = None) -> bool:
    """
    验证API密钥有效性

    Args:
        config: LLM配置（可选，默认从环境变量读取）

    Returns:
        bool: API密钥是否有效
    """
    if config is None:
        config = get_config_from_env()

    # mock模式视为有效（允许运行）
    if config.is_mock:
        return True

    # 检查API密钥是否为空
    if not config.api_key:
        return False

    # 检查密钥长度（各provider密钥长度均有最小要求）
    if len(config.api_key) < 10:
        return False

    # 检查密钥格式
    # OpenAI: sk-开头
    # Anthropic: sk-ant-开头
    # 通义千问: 不限格式
    # 智谱AI: 不限格式
    if config.provider == "openai" and not config.api_key.startswith("sk-"):
        return False

    if config.provider == "anthropic" and not config.api_key.startswith("sk-ant-"):
        return False

    return True


def fallback_to_mock_mode() -> LLMConfig:
    """
    无API密钥时切换到模拟模式

    Returns:
        LLMConfig: mock模式配置
    """
    logging.warning("未检测到有效的API密钥，将使用模拟模式运行")
    logging.info("模拟模式将返回预设的推理链结构，不调用真实LLM API")

    return LLMConfig(
        provider="mock",
        api_key="",
        model="mock",
        is_mock=True
    )


def get_available_providers() -> List[str]:
    """
    获取当前环境可用的LLM provider列表

    Returns:
        List[str]: 可用provider列表
    """
    providers = []

    if os.environ.get("OPENAI_API_KEY"):
        providers.append("openai")
    if os.environ.get("ANTHROPIC_API_KEY"):
        providers.append("anthropic")
    if os.environ.get("DASHSCOPE_API_KEY"):
        providers.append("dashscope")
    if os.environ.get("ZHIPU_API_KEY"):
        providers.append("zhipu")

    if not providers:
        providers.append("mock")

    return providers


def configure_logging(level: Optional[str] = None) -> None:
    """
    配置日志格式和级别

    Args:
        level: 日志级别（DEBUG/INFO/WARNING/ERROR），默认从环境变量读取
    """
    if level is None:
        level = os.environ.get("LOG_LEVEL", "INFO")

    numeric_level = getattr(logging, level.upper(), logging.INFO)

    logging.basicConfig(
        level=numeric_level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )


def is_mock_mode() -> bool:
    """
    检查当前是否处于模拟模式

    Returns:
        bool: 是否为模拟模式
    """
    config = get_config_from_env()
    return config.is_mock


def get_provider_display_name(provider: str) -> str:
    """
    获取provider的显示名称

    Args:
        provider: provider标识

    Returns:
        str: 显示名称
    """
    names = {
        "openai": "OpenAI GPT",
        "anthropic": "Anthropic Claude",
        "dashscope": "阿里云通义千问",
        "zhipu": "智谱AI GLM",
        "mock": "模拟模式"
    }
    return names.get(provider, provider)
