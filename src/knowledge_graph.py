"""知识图谱构建模块

使用 NetworkX 构建评审条款的有向无环图，支持依赖关系管理和图分析。
"""

import networkx as nx
from typing import Dict, List, Any, Optional, Tuple


class KnowledgeGraph:
    """评审条款知识图谱"""

    def __init__(self):
        self.graph = nx.DiGraph()

    def add_clause(self, clause_id: str, clause_data: Dict[str, Any], dependencies: List[str]) -> None:
        """添加条款节点及其依赖关系"""
        self.graph.add_node(clause_id, **clause_data)
        for dep in dependencies:
            self.graph.add_edge(dep, clause_id)

    def detect_cycles(self) -> List[List[str]]:
        """检测环形依赖"""
        try:
            cycles = list(nx.simple_cycles(self.graph))
            return cycles
        except Exception:
            return []

    def get_statistics(self) -> Dict[str, Any]:
        """获取图统计信息"""
        return {
            "node_count": self.graph.number_of_nodes(),
            "edge_count": self.graph.number_of_edges(),
            "is_dag": nx.is_directed_acyclic_graph(self.graph),
        }

    def compute_levels(self) -> Dict[str, int]:
        """计算每个条款所处层级（拓扑排序）"""
        if not nx.is_directed_acyclic_graph(self.graph):
            return {}
        return dict(zip(*list(nx.topological_generations(self.graph))))

    def identify_core_clauses(self) -> List[str]:
        """识别核心条款（前置条款最多的条款）"""
        if self.graph.number_of_nodes() == 0:
            return []
        in_degrees = dict(self.graph.in_degree())
        max_degree = max(in_degrees.values())
        return [node for node, degree in in_degrees.items() if degree == max_degree]

    def save_graph(self, filepath: str) -> None:
        """保存图为 JSON"""
        import json
        data = nx.node_link_data(self.graph)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load_graph(self, filepath: str) -> None:
        """从 JSON 加载图"""
        import json
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.graph = nx.node_link_graph(data)


def create_graph() -> KnowledgeGraph:
    """创建知识图谱实例"""
    return KnowledgeGraph()
