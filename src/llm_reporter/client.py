"""LLM 客户端接口

支持 OpenAI/Anthropic/Google Gemini 多后端的 LLM 客户端。
"""

import os
import json
from typing import Dict, Any, Optional, List
from abc import ABC, abstractmethod


class LLMClient(ABC):
    """LLM 客户端抽象基类"""

    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> str:
        """生成文本

        Args:
            prompt: 提示词
            **kwargs: 其他参数（如 temperature, max_tokens 等）

        Returns:
            生成的文本
        """
        pass

    def generate_structured(
        self,
        prompt: str,
        output_schema: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """生成结构化输出（如果支持）

        Args:
            prompt: 提示词
            output_schema: 输出结构定义
            **kwargs: 其他参数

        Returns:
            结构化的生成结果
        """
        # 默认实现：返回纯文本
        text = self.generate(prompt, **kwargs)
        return {"text": text}


class OpenAIClient(LLMClient):
    """OpenAI 客户端"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gpt-4o-mini",
        base_url: Optional[str] = None
    ):
        """初始化 OpenAI 客户端

        Args:
            api_key: API key，默认从环境变量 OPENAI_API_KEY 获取
            model: 模型名称
            base_url: API 基础 URL（用于代理或自定义端点）
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.base_url = base_url or os.getenv("OPENAI_BASE_URL")
        self._client = None

    def _get_client(self):
        """获取 OpenAI 客户端实例"""
        if self._client is None:
            try:
                from openai import OpenAI
                kwargs = {"api_key": self.api_key}
                if self.base_url:
                    kwargs["base_url"] = self.base_url
                self._client = OpenAI(**kwargs)
            except ImportError:
                raise ImportError(
                    "OpenAI SDK 未安装，请运行: pip install openai"
                )
        return self._client

    def generate(self, prompt: str, **kwargs) -> str:
        """调用 OpenAI API"""
        if not self.api_key:
            raise ValueError(
                "OpenAI API key 未设置，请设置 OPENAI_API_KEY 环境变量"
            )

        temperature = kwargs.get("temperature", 0.7)
        max_tokens = kwargs.get("max_tokens", 2048)

        client = self._get_client()
        response = client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.choices[0].message.content

    def generate_structured(
        self,
        prompt: str,
        output_schema: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """生成结构化输出（使用 JSON mode）"""
        if not self.api_key:
            raise ValueError(
                "OpenAI API key 未设置，请设置 OPENAI_API_KEY 环境变量"
            )

        if not output_schema:
            return {"text": self.generate(prompt, **kwargs)}

        # 使用 JSON mode
        temperature = kwargs.get("temperature", 0.7)
        max_tokens = kwargs.get("max_tokens", 4096)

        client = self._get_client()

        # 构建 JSON schema prompt
        schema_str = json.dumps(output_schema, ensure_ascii=False, indent=2)
        full_prompt = (
            f"{prompt}\n\n"
            f"请严格按照以下 JSON Schema 返回结果：\n"
            f"```json\n{schema_str}\n```\n"
            f"只返回 JSON，不要包含其他内容。"
        )

        response = client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": full_prompt}],
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={"type": "json_object"}
        )

        content = response.choices[0].message.content
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return {"text": content, "_raw": content}


class AnthropicClient(LLMClient):
    """Anthropic Claude 客户端"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "claude-sonnet-4-20250514"
    ):
        """初始化 Anthropic 客户端

        Args:
            api_key: API key，默认从环境变量 ANTHROPIC_API_KEY 获取
            model: 模型名称
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self.model = model
        self._client = None

    def _get_client(self):
        """获取 Anthropic 客户端实例"""
        if self._client is None:
            try:
                from anthropic import Anthropic
                self._client = Anthropic(api_key=self.api_key)
            except ImportError:
                raise ImportError(
                    "Anthropic SDK 未安装，请运行: pip install anthropic"
                )
        return self._client

    def generate(self, prompt: str, **kwargs) -> str:
        """调用 Anthropic API"""
        if not self.api_key:
            raise ValueError(
                "Anthropic API key 未设置，请设置 ANTHROPIC_API_KEY 环境变量"
            )

        temperature = kwargs.get("temperature", 0.7)
        max_tokens = kwargs.get("max_tokens", 2048)

        client = self._get_client()
        response = client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text

    def generate_structured(
        self,
        prompt: str,
        output_schema: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """生成结构化输出"""
        if not output_schema:
            return {"text": self.generate(prompt, **kwargs)}

        # 在 prompt 中要求返回 JSON
        schema_str = json.dumps(output_schema, ensure_ascii=False, indent=2)
        full_prompt = (
            f"{prompt}\n\n"
            f"请严格按照以下 JSON Schema 返回结果：\n"
            f"```json\n{schema_str}\n```\n"
            f"只返回 JSON，不要包含其他内容。"
        )

        return {"text": self.generate(full_prompt, **kwargs)}


class GeminiClient(LLMClient):
    """Google Gemini 客户端"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: str = "gemini-2.0-flash"
    ):
        """初始化 Gemini 客户端

        Args:
            api_key: API key，默认从环境变量 GOOGLE_API_KEY 获取
            model: 模型名称
        """
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        self.model = model
        self._client = None

    def _get_client(self):
        """获取 Gemini 客户端实例"""
        if self._client is None:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                self._client = genai.GenerativeModel(self.model)
            except ImportError:
                raise ImportError(
                    "Google Generative AI SDK 未安装，请运行: pip install google-generativeai"
                )
        return self._client

    def generate(self, prompt: str, **kwargs) -> str:
        """调用 Gemini API"""
        if not self.api_key:
            raise ValueError(
                "Google API key 未设置，请设置 GOOGLE_API_KEY 环境变量"
            )

        temperature = kwargs.get("temperature", 0.7)
        max_tokens = kwargs.get("max_tokens", 2048)

        model = self._get_client()
        response = model.generate_content(
            prompt,
            generation_config={
                "temperature": temperature,
                "max_output_tokens": max_tokens
            }
        )
        return response.text

    def generate_structured(
        self,
        prompt: str,
        output_schema: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """生成结构化输出"""
        if not self.api_key:
            raise ValueError(
                "Google API key 未设置，请设置 GOOGLE_API_KEY 环境变量"
            )

        if not output_schema:
            return {"text": self.generate(prompt, **kwargs)}

        schema_str = json.dumps(output_schema, ensure_ascii=False, indent=2)
        full_prompt = (
            f"{prompt}\n\n"
            f"请严格按照以下 JSON Schema 返回结果：\n"
            f"```json\n{schema_str}\n```\n"
            f"只返回 JSON，不要包含其他内容。"
        )

        return {"text": self.generate(full_prompt, **kwargs)}


class MockClient(LLMClient):
    """Mock LLM 客户端（用于测试）"""

    def __init__(
        self,
        api_key: Optional[str] = None,
        response_template: Optional[str] = None,
        structured_response: Optional[Dict[str, Any]] = None
    ):
        """初始化 Mock 客户端

        Args:
            api_key: API key（Mock 客户端不使用，仅作兼容）
            response_template: 响应模板字符串，支持 {input} 占位符
            structured_response: 结构化响应数据
        """
        self.response_template = response_template or "Mock 响应: {input}"
        self.structured_response = structured_response

    def generate(self, prompt: str, **kwargs) -> str:
        """返回 Mock 响应"""
        return self.response_template.format(input=prompt[:100])

    def generate_structured(
        self,
        prompt: str,
        output_schema: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """返回 Mock 结构化响应"""
        if self.structured_response:
            return self.structured_response
        return {"text": self.generate(prompt, **kwargs)}


def create_client(
    provider: str = "anthropic",
    api_key: Optional[str] = None,
    **kwargs
) -> LLMClient:
    """创建 LLM 客户端工厂函数

    Args:
        provider: 提供商名称 "openai" | "anthropic" | "gemini" | "mock"
        api_key: API key
        **kwargs: 其他参数传递给客户端

    Returns:
        LLM 客户端实例
    """
    providers = {
        "openai": OpenAIClient,
        "anthropic": AnthropicClient,
        "gemini": GeminiClient,
        "mock": MockClient,
    }

    client_class = providers.get(provider.lower())
    if not client_class:
        raise ValueError(
            f"未知的 LLM 提供商: {provider}，支持的提供商: {list(providers.keys())}"
        )

    return client_class(api_key=api_key, **kwargs)


# 便捷函数：从环境变量自动检测可用客户端
def create_auto_client() -> LLMClient:
    """自动检测环境变量创建可用客户端

    优先级：ANTHROPIC_API_KEY > OPENAI_API_KEY > GOOGLE_API_KEY > mock
    """
    if os.getenv("ANTHROPIC_API_KEY"):
        return AnthropicClient()
    if os.getenv("OPENAI_API_KEY"):
        return OpenAIClient()
    if os.getenv("GOOGLE_API_KEY"):
        return GeminiClient()
    # 返回 Mock 客户端
    return MockClient(
        response_template=(
            "[Mock Mode] 这是一条模拟响应。"
            "在真实环境中配置相应的 API key 后将返回真实 LLM 生成的内容。\n\n"
            "收到的提示词摘要: {input}"
        )
    )