"""知识图谱构建模块

使用 NetworkX 构建评审条款的有向无环图，支持依赖关系管理和图分析。
"""

from src.knowledge_graph.graph import KnowledgeGraph, create_graph

__all__ = ["KnowledgeGraph", "create_graph"]