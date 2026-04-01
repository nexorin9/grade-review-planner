"""LLM 报告生成模块

调用 LLM API 生成通俗易懂的叙事化达标路径报告。
本模块已重构，请使用 src/llm_reporter/ 中的新模块。
"""

# 为保持向后兼容，导出新模块的内容
from src.llm_reporter import (
    LLMClient,
    OpenAIClient,
    AnthropicClient,
    GeminiClient,
    MockClient,
    LLMReporter,
    create_reporter,
)

__all__ = [
    "LLMClient",
    "OpenAIClient",
    "AnthropicClient",
    "GeminiClient",
    "MockClient",
    "LLMReporter",
    "create_reporter",
]