"""条款解析器基类和实现

从结构化文本（YAML/JSON）读取评审标准条款。
"""

import json
import yaml
from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Any, Optional

from ..models.standard import ClauseItem, ClauseLevel, StandardDocument


class BaseParser(ABC):
    """解析器抽象基类"""

    def __init__(self):
        self.clauses: Dict[str, ClauseItem] = {}

    @abstractmethod
    def parse(self, content: str) -> List[ClauseItem]:
        """解析文本内容为条款列表"""
        pass

    @abstractmethod
    def parse_file(self, filepath: str) -> List[ClauseItem]:
        """从文件加载并解析"""
        pass

    def load_from_dict(self, data: Dict[str, Any]) -> StandardDocument:
        """从字典加载标准文档"""
        clauses = []
        for clause_data in data.get("clauses", []):
            try:
                level_str = clause_data.get("level", "basic")
                if isinstance(level_str, str):
                    level = ClauseLevel(level_str)
                else:
                    level = level_str

                clause = ClauseItem(
                    id=clause_data["id"],
                    name=clause_data["name"],
                    level=level,
                    parent_id=clause_data.get("parent_id"),
                    prerequisites=clause_data.get("prerequisites", []),
                    required_data_items=clause_data.get("required_data_items", []),
                    compliance_condition=clause_data.get("compliance_condition", ""),
                    weight=clause_data.get("weight", 1.0),
                    category=clause_data.get("category"),
                )
                clauses.append(clause)
                self.clauses[clause.id] = clause
            except Exception as e:
                print(f"Warning: Failed to parse clause {clause_data.get('id', 'unknown')}: {e}")

        return StandardDocument(
            title=data.get("title", ""),
            version=data.get("version", ""),
            hospital_level=data.get("hospital_level", ""),
            clauses=clauses,
        )


class JSONParser(BaseParser):
    """JSON 格式解析器"""

    def parse(self, content: str) -> List[ClauseItem]:
        """从 JSON 文本解析"""
        data = json.loads(content)
        if isinstance(data, dict):
            doc = self.load_from_dict(data)
            return doc.clauses
        return []

    def parse_file(self, filepath: str) -> List[ClauseItem]:
        """从 JSON 文件加载"""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        if isinstance(data, dict):
            doc = self.load_from_dict(data)
            return doc.clauses
        return []


class YAMLParser(BaseParser):
    """YAML 格式解析器"""

    def parse(self, content: str) -> List[ClauseItem]:
        """从 YAML 文本解析"""
        data = yaml.safe_load(content)
        if isinstance(data, dict):
            doc = self.load_from_dict(data)
            return doc.clauses
        return []

    def parse_file(self, filepath: str) -> List[ClauseItem]:
        """从 YAML 文件加载"""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        if isinstance(data, dict):
            doc = self.load_from_dict(data)
            return doc.clauses
        return []


def create_parser(format: str = "json") -> BaseParser:
    """创建解析器实例

    Args:
        format: 格式类型，"json" 或 "yaml"

    Returns:
        对应格式的解析器实例
    """
    parsers = {
        "json": JSONParser,
        "yaml": YAMLParser,
    }
    parser_class = parsers.get(format.lower(), JSONParser)
    return parser_class()