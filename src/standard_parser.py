"""评审标准解析模块

负责将医院等级评审标准文本解析为结构化数据。
"""

from typing import List, Dict, Any, Optional

from .models.standard import ClauseItem, ClauseLevel, StandardDocument
from .parsers.base import JSONParser, YAMLParser, create_parser
from .parsers.llm_parser import LLMParser
from .parsers.dependency_extractor import DependencyExtractor


class StandardParser:
    """标准解析器

    支持从 JSON/YAML 文件加载结构化评审标准，
    也支持通过 LLM 解析非结构化文本。
    """

    def __init__(self):
        self.clauses: Dict[str, ClauseItem] = {}
        self.document: Optional[StandardDocument] = None
        self.dependency_extractor = DependencyExtractor()

    def load_from_file(self, filepath: str) -> StandardDocument:
        """从文件加载评审标准

        Args:
            filepath: 文件路径，支持 JSON 和 YAML 格式

        Returns:
            解析后的标准文档
        """
        import os
        ext = os.path.splitext(filepath)[1].lower()

        if ext == '.json':
            parser = JSONParser()
        elif ext in ['.yaml', '.yml']:
            parser = YAMLParser()
        else:
            parser = create_parser("json")

        clauses = parser.parse_file(filepath)
        for clause in clauses:
            self.clauses[clause.id] = clause

        from .parsers.base import BaseParser
        parser_instance = parser
        data = self._load_file_content(filepath)
        self.document = parser_instance.load_from_dict(data)

        return self.document

    def _load_file_content(self, filepath: str) -> Dict[str, Any]:
        """加载文件内容"""
        import json
        import yaml
        import os

        ext = os.path.splitext(filepath)[1].lower()
        with open(filepath, 'r', encoding='utf-8') as f:
            if ext == '.json':
                return json.load(f)
            elif ext in ['.yaml', '.yml']:
                return yaml.safe_load(f)
            else:
                return json.load(f)

    def parse_text(self, text: str, use_llm: bool = False, api_key: Optional[str] = None) -> List[ClauseItem]:
        """从文本解析条款

        Args:
            text: 条款文本
            use_llm: 是否使用 LLM 解析（非结构化文本时使用）
            api_key: LLM API 密钥

        Returns:
            解析后的条款列表
        """
        if use_llm:
            llm_parser = LLMParser(api_key=api_key)
            clauses = llm_parser.parse_text(text)
        else:
            extractor = DependencyExtractor()
            deps = extractor.extract_from_text(text)

            lines = text.strip().split('\n')
            clauses = []
            clause_id = 1

            for line in lines:
                line = line.strip()
                if not line:
                    continue

                import re
                match = re.match(r'^(\d+(?:\.\d+)*)\s*[.、:：]\s*(.+)', line)
                if match:
                    clause_id_str = match.group(1)
                    clause_text = match.group(2)

                    level = ClauseLevel.BASIC
                    if '★' in line or '核心' in clause_text:
                        level = ClauseLevel.CORE

                    clause = ClauseItem(
                        id=clause_id_str,
                        name=clause_text[:100],
                        level=level,
                        prerequisites=deps.get(clause_id_str, []),
                        compliance_condition="满足相应条件",
                    )
                    clauses.append(clause)
                    self.clauses[clause.id] = clause
                    clause_id += 1

        return clauses

    def get_clause(self, clause_id: str) -> Optional[ClauseItem]:
        """获取指定条款"""
        return self.clauses.get(clause_id)

    def get_all_clauses(self) -> List[ClauseItem]:
        """获取所有条款"""
        return list(self.clauses.values())

    def get_document(self) -> Optional[StandardDocument]:
        """获取标准文档"""
        return self.document

    def extract_prerequisites(self, text: str) -> Dict[str, List[str]]:
        """从文本中提取依赖关系"""
        return self.dependency_extractor.extract_from_text(text)


def create_parser(format: str = "json") -> StandardParser:
    """创建解析器实例"""
    return StandardParser()