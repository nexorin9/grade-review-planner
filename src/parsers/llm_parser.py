"""LLM 辅助解析器

调用 LLM 将非结构化标准文本转为结构化条款结构。
"""

import os
import json
import re
from typing import List, Dict, Any, Optional

from ..models.standard import ClauseItem, ClauseLevel


class LLMParser:
    """LLM 辅助解析器

    将非结构化的评审标准文本转换为结构化的条款列表。
    """

    def __init__(self, api_key: Optional[str] = None, provider: str = "anthropic"):
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY") or os.getenv("OPENAI_API_KEY")
        self.provider = provider

    def parse_text(self, text: str) -> List[ClauseItem]:
        """将非结构化文本解析为条款列表

        Args:
            text: 非结构化的评审标准文本

        Returns:
            结构化的条款列表
        """
        prompt = self._build_prompt(text)

        if not self.api_key or self.api_key == "mock":
            return self._mock_parse(text)

        response = self._call_llm(prompt)
        return self._parse_llm_response(response)

    def _build_prompt(self, text: str) -> str:
        """构建 LLM 提示词"""
        return f"""你是一个医院等级评审专家。请将以下评审标准文本转换为结构化的 JSON 格式条款列表。

要求：
1. 每个条款需要包含：id（自动生成，如1.1、1.2等）、name（条款名称）、level（core核心/basic基本/optional可选）、prerequisites（前置条款数组，从文本中识别"需先满足"、"在...基础上"等关键词）、required_data_items（需要准备的数据项/材料）、compliance_condition（达标条件）
2. 从文本中识别条款之间的依赖关系
3. 识别核心条款（标记为核心条款的或对其他条款有基础作用的）

评审标准文本：
{text}

请以 JSON 数组格式输出条款列表，只输出 JSON，不要有其他解释。"""

    def _call_llm(self, prompt: str) -> str:
        """调用 LLM API"""
        if self.provider == "anthropic" and os.getenv("ANTHROPIC_API_KEY"):
            return self._call_anthropic(prompt)
        elif os.getenv("OPENAI_API_KEY"):
            return self._call_openai(prompt)
        else:
            return self._mock_parse(prompt)

    def _call_anthropic(self, prompt: str) -> str:
        """调用 Anthropic API"""
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=self.api_key)
            response = client.messages.create(
                model="claude-sonnet-4-6-20250514",
                max_tokens=4096,
                messages=[{"role": "user", "content": prompt}]
            )
            return response.content[0].text
        except Exception as e:
            print(f"Warning: Anthropic API call failed: {e}")
            return self._mock_parse(prompt)

    def _call_openai(self, prompt: str) -> str:
        """调用 OpenAI API"""
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key)
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}]
            )
            return response.choices[0].message.content
        except Exception as e:
            print(f"Warning: OpenAI API call failed: {e}")
            return self._mock_parse(prompt)

    def _parse_llm_response(self, response: str) -> List[ClauseItem]:
        """解析 LLM 响应"""
        try:
            json_str = self._extract_json(response)
            data = json.loads(json_str)

            clauses = []
            for item in data:
                try:
                    level_str = item.get("level", "basic")
                    if isinstance(level_str, str) and level_str not in ["core", "basic", "optional"]:
                        if "核心" in level_str or "★" in level_str:
                            level_str = "core"
                        else:
                            level_str = "basic"

                    clause = ClauseItem(
                        id=item.get("id", ""),
                        name=item.get("name", ""),
                        level=ClauseLevel(level_str),
                        prerequisites=item.get("prerequisites", []),
                        required_data_items=item.get("required_data_items", []),
                        compliance_condition=item.get("compliance_condition", ""),
                        weight=item.get("weight", 1.0),
                        category=item.get("category"),
                    )
                    clauses.append(clause)
                except Exception as e:
                    print(f"Warning: Failed to parse clause: {e}")
            return clauses
        except Exception as e:
            print(f"Warning: Failed to parse LLM response: {e}")
            return []

    def _extract_json(self, text: str) -> str:
        """从文本中提取 JSON 部分"""
        text = text.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            text = "\n".join(lines[1:-1] if lines[-1].startswith("```") else lines[1:])
        match = re.search(r'\[.*\]', text, re.DOTALL)
        if match:
            return match.group(0)
        return text

    def _mock_parse(self, text: str) -> List[ClauseItem]:
        """使用规则进行简单的模拟解析（无 API key 时使用）"""
        clauses = []
        lines = text.split("\n")

        clause_id = 1
        current_name = None
        current_level = ClauseLevel.BASIC

        for line in lines:
            line = line.strip()
            if not line:
                continue

            if "★" in line or "核心" in line or ("*" in line and "条款" in line):
                current_level = ClauseLevel.CORE
                current_name = re.sub(r'^[★*\d.\s]+', '', line)
            elif re.match(r'^\d+[.、]', line):
                parts = re.split(r'[.、]', line, 1)
                current_name = parts[1] if len(parts) > 1 else line
            elif current_name and line:
                current_name = f"{current_name} {line}"

            if current_name and clause_id <= 30:
                prerequisites = self._extract_prerequisites(text)
                clause = ClauseItem(
                    id=f"1.{clause_id}",
                    name=current_name[:50],
                    level=current_level,
                    prerequisites=prerequisites.get(f"1.{clause_id}", []),
                    compliance_condition="满足相应条件",
                )
                clauses.append(clause)
                clause_id += 1
                current_name = None
                current_level = ClauseLevel.BASIC

        return clauses[:20] if clauses else clauses

    def _extract_prerequisites(self, text: str) -> Dict[str, List[str]]:
        """从文本中提取依赖关系"""
        prereq_patterns = [
            r'需先满足\s*([\d.]+)',
            r'在([\d.]+)基础上',
            r'以([\d.]+)为前提',
            r'依赖于?\s*([\d.]+)',
        ]

        dependencies = {}
        for pattern in prereq_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if match:
                    dep_id = match if isinstance(match, str) else match[0]
                    for num in re.findall(r'\d+\.\d+', dep_id):
                        if num not in dependencies:
                            dependencies[num] = []
                        if num != "1.1":
                            dependencies.setdefault("1.2", []).append(num)

        return dependencies


def create_llm_parser(provider: str = "anthropic", api_key: Optional[str] = None) -> LLMParser:
    """创建 LLM 解析器实例"""
    return LLMParser(api_key=api_key, provider=provider)