"""推理引擎模块

基于拓扑排序和关键路径分析，计算达标路径和最优执行顺序。
提供 Kahn 拓扑排序、CPM/PERT 关键路径分析、多目标优化等功能。
"""

from .topo_sort import TopoSort, topological_sort, get_parallelizable_groups
from .critical_path import CriticalPathAnalyzer, analyze_critical_path
from .path_generator import (
    PathGenerator,
    Priority,
    PathNode,
    generate_compliance_path
)
from .multi_objective import (
    MultiObjectiveOptimizer,
    ResourceConstraint,
    WhatIfScenario,
    OptimizationGoal,
    optimize_compliance_path
)

__all__ = [
    # 拓扑排序
    "TopoSort",
    "topological_sort",
    "get_parallelizable_groups",
    # 关键路径分析
    "CriticalPathAnalyzer",
    "analyze_critical_path",
    # 路径生成
    "PathGenerator",
    "Priority",
    "PathNode",
    "generate_compliance_path",
    # 多目标优化
    "MultiObjectiveOptimizer",
    "ResourceConstraint",
    "WhatIfScenario",
    "OptimizationGoal",
    "optimize_compliance_path",
]


class ReasoningEngine:
    """推理引擎主类

    整合拓扑排序、关键路径分析和路径生成功能。
    提供统一的推理引擎接口。
    """

    def __init__(
        self,
        knowledge_graph,
        hospital_data=None
    ):
        """初始化推理引擎

        Args:
            knowledge_graph: KnowledgeGraph 实例
            hospital_data: 医院自评数据字典
        """
        self.kg = knowledge_graph

        # 提取条款信息
        clause_names = {}
        clause_levels = {}
        clause_weights = {}

        for node_id in knowledge_graph.graph.nodes():
            node_data = knowledge_graph.graph.nodes[node_id]
            clause_names[node_id] = node_data.get("name", node_id)
            clause_levels[node_id] = node_data.get("level", "basic")
            clause_weights[node_id] = node_data.get("weight", 1.0)

        # 创建子模块
        self.topo_sort = TopoSort(knowledge_graph.graph)
        self.cpm = CriticalPathAnalyzer(knowledge_graph.graph, clause_weights)
        self.path_gen = PathGenerator(
            knowledge_graph.graph,
            hospital_data,
            clause_names,
            clause_levels,
            clause_weights
        )

    def topological_sort(self) -> list:
        """Kahn算法拓扑排序，返回条款执行顺序"""
        return self.topo_sort.sort()

    def can_complete_on_time(self, deadline: float) -> bool:
        """判断在给定时间内是否能完成所有达标工作"""
        return self.path_gen.can_complete_on_time(deadline)

    def critical_path(self) -> list:
        """计算关键路径"""
        return self.cpm.get_critical_path()

    def identify_parallelizable(self) -> list:
        """识别可以并行处理的无依赖条款组"""
        return self.topo_sort.get_parallelizable_groups()

    def estimate_completion_time(self) -> float:
        """估算最短完成时间"""
        return self.cpm.estimate_completion_time()

    def identify_risky_clauses(self) -> list:
        """识别风险条款（关键路径上的条款）"""
        return self.cpm.identify_risky_clauses()

    def generate_path(self, hospital_data=None) -> dict:
        """生成达标路径"""
        if hospital_data:
            self.path_gen.hospital_data = hospital_data
        return self.path_gen.generate_path()

    def get_statistics(self) -> dict:
        """获取推理引擎统计信息"""
        cpm_result = self.cpm.analyze()
        return {
            "total_clauses": self.kg.graph.number_of_nodes(),
            "critical_path_length": len(cpm_result.get("critical_path", [])),
            "estimated_time": cpm_result.get("completion_time", 0),
            "parallel_groups": len(self.identify_parallelizable()),
        }


def create_engine(knowledge_graph, hospital_data=None) -> ReasoningEngine:
    """创建推理引擎实例"""
    return ReasoningEngine(knowledge_graph, hospital_data)