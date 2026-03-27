"""
诊断推理链逆向重建与偏离检测系统

安装配置
"""

from setuptools import setup, find_packages
from pathlib import Path

# 读取README
readme_file = Path(__file__).parent / "README.md"
long_description = ""
if readme_file.exists():
    long_description = readme_file.read_text(encoding="utf-8")

setup(
    name="diagnostic-reasoning-chain",
    version="1.0.0",
    author="Medical AI Team",
    author_email="example@example.com",
    description="诊断推理链逆向重建与偏离检测系统 - 从电子病历中提取诊断决策链并与标准指南对比",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/example/diagnostic-reasoning-chain",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Healthcare Industry",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Medical",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.8",
    install_requires=[
        "pydantic>=2.0.0",
    ],
    extras_require={
        "openai": ["openai>=1.0.0"],
        "anthropic": ["anthropic>=0.18.0"],
        "dashscope": ["dashscope>=1.10.0"],
        "zhipu": ["zhipuai>=2.0.0"],
        "all": [
            "openai>=1.0.0",
            "anthropic>=0.18.0",
            "dashscope>=1.10.0",
            "zhipuai>=2.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "diagnostic-chain=src.cli:main",
        ],
    },
    include_package_data=True,
    package_data={
        "src": ["../data/*.json"],
    },
    zip_safe=False,
)