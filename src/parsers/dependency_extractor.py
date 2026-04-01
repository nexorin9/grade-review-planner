"""条款依赖关系提取器

从条款文本中识别前置条件词（"需先满足"、"在...基础上"等），
自动提取条款之间的依赖关系。
"""

import re
from typing import List, Dict, Set, Tuple


class DependencyExtractor:
    """条款依赖关系提取器

    从评审标准文本中自动识别并提取条款之间的依赖关系。
    """

    PREREQUISITE_PATTERNS = [
        (r'需先满足\s*第?\s*([\d.]+)条', '需先满足'),
        (r'需先满足\s*([\d.]+)', '需先满足'),
        (r'在([\d.]+)基础上', '在...基础上'),
        (r'在第?([\d.]+)条基础上', '在...基础上'),
        (r'以([\d.]+)为前提', '以...为前提'),
        (r'前提条件：?\s*第?([\d.]+)条?', '前提条件'),
        (r'须在([\d.]+)完成', '须在...完成'),
        (r'必须满足\s*第?\s*([\d.]+)条', '必须满足'),
        (r'依赖于?\s*第?\s*([\d.]+)条?', '依赖于'),
        (r'在完成([\d.]+)后', '在完成...后'),
        (r'在([\d.]+)通过后', '在...通过后'),
        (r'需有?([\d.]+)作为支撑', '需有...作为支撑'),
    ]

    CROSS_REF_PATTERNS = [
        r'见\s*第?\s*([\d.]+)条',
        r'参见\s*第?\s*([\d.]+)条',
        r'参照\s*第?\s*([\d.]+)条',
        r'同\s*第?\s*([\d.]+)条',
    ]

    def __init__(self):
        self.clause_pattern = re.compile(r'^(\d+(?:\.\d+)*)\s*[.、:：]?\s*(.+)')

    def extract_from_text(self, text: str) -> Dict[str, List[str]]:
        """从文本中提取所有依赖关系

        Args:
            text: 条款文本（包含多条条款）

        Returns:
            字典，key为条款ID，value为该条款的前置条款ID列表
        """
        dependencies: Dict[str, List[str]] = {}
        clause_map = self._extract_clause_ids(text)

        for clause_id, clause_text in clause_map.items():
            prereqs = self._extract_prerequisites(clause_text)
            if prereqs:
                dependencies[clause_id] = prereqs

        return dependencies

    def extract_from_clause(self, clause_text: str) -> List[str]:
        """从单条条款文本中提取前置条款

        Args:
            clause_text: 单条条款的文本内容

        Returns:
            前置条款ID列表
        """
        prerequisites = []

        for pattern, pattern_type in self.PREREQUISITE_PATTERNS:
            matches = re.findall(pattern, clause_text)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0]
                clause_ids = self._normalize_clause_id(match)
                prerequisites.extend(clause_ids)

        return list(set(prerequisites))

    def _extract_clause_ids(self, text: str) -> Dict[str, str]:
        """提取文本中所有条款ID和对应文本"""
        clause_map = {}
        lines = text.split('\n')

        current_clause_id = None
        current_clause_text = []

        for line in lines:
            line = line.strip()
            if not line:
                continue

            match = self.clause_pattern.match(line)
            if match:
                if current_clause_id:
                    clause_map[current_clause_id] = '\n'.join(current_clause_text)

                current_clause_id = self._normalize_clause_id([match.group(1)])[0]
                current_clause_text = [match.group(2)]
            elif current_clause_id:
                current_clause_text.append(line)

        if current_clause_id:
            clause_map[current_clause_id] = '\n'.join(current_clause_text)

        return clause_map

    def _extract_prerequisites(self, text: str) -> List[str]:
        """从条款文本中提取前置条款ID"""
        prerequisites = []

        for pattern, pattern_type in self.PREREQUISITE_PATTERNS:
            matches = re.findall(pattern, text)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0]
                clause_ids = self._normalize_clause_id(match)
                prerequisites.extend(clause_ids)

        cross_refs = self._extract_cross_references(text)
        prerequisites.extend(cross_refs)

        return list(set(prerequisites))

    def _extract_cross_references(self, text: str) -> List[str]:
        """提取交叉引用（见X条、参见X条等）"""
        cross_refs = []

        for pattern in self.CROSS_REF_PATTERNS:
            matches = re.findall(pattern, text)
            for match in matches:
                clause_ids = self._normalize_clause_id(match)
                cross_refs.extend(clause_ids)

        return cross_refs

    def _normalize_clause_id(self, match: str) -> List[str]:
        """标准化条款ID格式"""
        if isinstance(match, (list, tuple)):
            match = match[0] if match else ""

        match = str(match).strip()
        match = re.sub(r'第\s*', '', match)
        match = re.sub(r'条', '', match)

        if not match:
            return []

        parts = match.split(',')
        result = []

        for part in parts:
            part = part.strip()
            if re.match(r'^\d+(\.\d+)*$', part):
                result.append(part)
            elif re.match(r'^\d+$', part):
                result.append(part)
            else:
                numbers = re.findall(r'\d+(?:\.\d+)*', part)
                result.extend(numbers)

        return result

    def validate_dependencies(self, dependencies: Dict[str, List[str]], all_clause_ids: Set[str]) -> List[str]:
        """验证依赖关系的有效性

        Args:
            dependencies: 依赖关系字典
            all_clause_ids: 所有条款ID集合

        Returns:
            无效依赖列表（格式：'clause_id -> missing_prereq'）
        """
        invalid = []

        for clause_id, prereqs in dependencies.items():
            for prereq in prereqs:
                if prereq not in all_clause_ids:
                    invalid.append(f"{clause_id} -> {prereq}")

        return invalid

    def detect_circular_dependencies(self, dependencies: Dict[str, List[str]]) -> List[List[str]]:
        """检测循环依赖

        Args:
            dependencies: 依赖关系字典

        Returns:
            循环依赖列表，每个循环是一个条款ID列表
        """
        graph = {clause: deps[:] for clause, deps in dependencies.items()}

        for clause, deps in graph.items():
            for dep in deps:
                if dep not in graph:
                    graph[dep] = []

        visited = set()
        rec_stack = []
        cycles = []

        def dfs(node: str, path: List[str]) -> None:
            visited.add(node)
            rec_stack.append(node)

            if node in graph:
                for neighbor in graph[node]:
                    if neighbor not in visited:
                        dfs(neighbor, path + [node])
                    elif neighbor in rec_stack:
                        cycle_start = rec_stack.index(neighbor)
                        cycle = rec_stack[cycle_start:] + [neighbor]
                        cycles.append(cycle)

            rec_stack.pop()

        for node in graph:
            if node not in visited:
                dfs(node, [])

        return cycles


def create_dependency_extractor() -> DependencyExtractor:
    """创建依赖关系提取器实例"""
    return DependencyExtractor()