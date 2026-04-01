"""达标路径生成器

综合拓扑排序、关键路径分析结果，结合医院自评数据，
生成带优先级的达标路径和推荐行动计划。
"""

from typing import Dict, List, Any, Optional, Set
from dataclasses import dataclass
from enum import Enum

import networkx as nx

from .topo_sort import TopoSort
from .critical_path import CriticalPathAnalyzer


class Priority(str, Enum):
    """优先级枚举"""
    CRITICAL = "critical"      # 关键优先级（必须优先完成）
    HIGH = "high"             # 高优先级
    MEDIUM = "medium"         # 中优先级
    LOW = "low"               # 低优先级


class ClausePriority(BaseException):
    """条款优先级"""
    CRITICAL = "critical"   # 关键路径上的条款
    HIGH = "high"            # 高依赖（被多个条款依赖）
    MEDIUM = "medium"        # 中等
    LOW = "low"              # 可延后


@dataclass
class PathNode:
    """达标路径节点"""
    clause_id: str
    name: str
    level: str  # core, basic, optional
    priority: Priority
    status: str  # met, partially_met, unmet, unknown
    weight: float
    prerequisites_met: bool
    dependents_count: int  # 依赖该条款的下游条款数量
    is_critical: bool      # 是否在关键路径上
    estimated_time: float  # 预计完成时间（工作量）
    recommendation: str     # 推荐行动


class PathGenerator:
    """达标路径生成器

    综合分析拓扑排序、关键路径和医院自评数据，
    生成最优达标路径。
    """

    def __init__(
        self,
        graph: nx.DiGraph,
        hospital_data: Optional[Dict[str, Any]] = None,
        clause_names: Optional[Dict[str, str]] = None,
        clause_levels: Optional[Dict[str, str]] = None,
        clause_weights: Optional[Dict[str, float]] = None
    ):
        """初始化达标路径生成器

        Args:
            graph: 知识图谱
            hospital_data: 医院自评数据字典
            clause_names: 条款名称字典 {clause_id: name}
            clause_levels: 条款级别字典 {clause_id: level}
            clause_weights: 条款权重字典 {clause_id: weight}
        """
        self.graph = graph
        self.hospital_data = hospital_data or {}
        self.clause_names = clause_names or {}
        self.clause_levels = clause_levels or {}
        self.clause_weights = clause_weights or {}

        # 分析器
        self.topo_sorter = TopoSort(graph)
        self.cpm_analyzer = CriticalPathAnalyzer(graph, clause_weights)

    def _get_clause_status(self, clause_id: str) -> str:
        """获取条款状态"""
        if not self.hospital_data:
            return "unknown"

        clauses = self.hospital_data.get("clauses", [])
        for clause in clauses:
            if clause.get("clause_id") == clause_id:
                return clause.get("status", "unknown")
        return "unknown"

    def _get_clause_name(self, clause_id: str) -> str:
        """获取条款名称"""
        # 先从图中获取
        if clause_id in self.graph:
            node_data = self.graph.nodes[clause_id]
            if "name" in node_data:
                return node_data["name"]
        return self.clause_names.get(clause_id, clause_id)

    def _get_clause_level(self, clause_id: str) -> str:
        """获取条款级别"""
        if clause_id in self.graph:
            node_data = self.graph.nodes[clause_id]
            if "level" in node_data:
                return node_data["level"]
        return self.clause_levels.get(clause_id, "basic")

    def _get_clause_weight(self, clause_id: str) -> float:
        """获取条款权重"""
        if clause_id in self.graph:
            node_data = self.graph.nodes[clause_id]
            if "weight" in node_data:
                return float(node_data["weight"])
        return self.clause_weights.get(clause_id, 1.0)

    def _calculate_priority(
        self,
        clause_id: str,
        is_critical: bool,
        unmet_dependents_count: int,
        status: str
    ) -> Priority:
        """计算条款优先级"""
        # 已在关键路径上且未达标的为最高优先级
        if is_critical and status in ("unmet", "partially_met"):
            return Priority.CRITICAL

        # 高依赖条款（被多个条款依赖）
        if unmet_dependents_count >= 3:
            return Priority.HIGH

        # 核心条款未达标
        level = self._get_clause_level(clause_id)
        if level == "core" and status in ("unmet", "partially_met"):
            return Priority.HIGH

        # 中等优先级
        if status in ("unmet", "partially_met"):
            return Priority.MEDIUM

        return Priority.LOW

    def _generate_recommendation(
        self,
        clause_id: str,
        status: str,
        level: str,
        priority: Priority
    ) -> str:
        """生成推荐行动"""
        level_names = {"core": "核心条款", "basic": "基本条款", "optional": "可选条款"}
        status_names = {
            "met": "已达标",
            "partially_met": "部分达标",
            "unmet": "未达标",
            "unknown": "未评估"
        }

        level_name = level_names.get(level, "条款")
        status_name = status_names.get(status, "未知")

        if status == "met":
            return f"{level_name}「{clause_id}」已达标，保持现状"
        elif status == "partially_met":
            return f"优先完善{level_name}「{clause_id}」，尽快达到完全达标"
        elif status == "unmet":
            if priority == Priority.CRITICAL:
                return f"【紧急】立即着手{level_name}「{clause_id}」，此为关键路径条款"
            return f"抓紧完善{level_name}「{clause_id}」，优先安排资源"
        else:
            return f"建议尽快评估{level_name}「{clause_id}」的达标情况"

    def generate_path(self) -> Dict[str, Any]:
        """生成达标路径

        Returns:
            达标路径分析结果
        """
        # 获取拓扑排序
        topo_order = self.topo_sorter.sort()

        # 获取关键路径分析结果
        cpm_result = self.cpm_analyzer.analyze()
        critical_path = set(cpm_result.get("critical_path", []))
        slack = cpm_result.get("slack", {})

        # 获取并行任务组
        parallel_groups = self.topo_sorter.get_parallelizable_groups()

        # 计算每个条款的依赖者数量（出度）
        dependents_count = {
            node: self.graph.out_degree(node)
            for node in self.graph.nodes()
        }

        # 分类条款
        met_clauses = []
        unmet_clauses = []
        path_nodes: List[PathNode] = []

        for clause_id in topo_order:
            name = self._get_clause_name(clause_id)
            level = self._get_clause_level(clause_id)
            weight = self._get_clause_weight(clause_id)
            status = self._get_clause_status(clause_id)
            is_critical = clause_id in critical_path
            deps_count = dependents_count.get(clause_id, 0)

            # 检查前置条款是否都已达标
            prerequisites = list(self.graph.predecessors(clause_id))
            prereqs_met = all(
                self._get_clause_status(p) == "met"
                for p in prerequisites
            )

            # 计算优先级
            unmet_deps = deps_count if status != "met" else 0
            priority = self._calculate_priority(
                clause_id, is_critical, unmet_deps, status
            )

            # 生成推荐
            recommendation = self._generate_recommendation(
                clause_id, status, level, priority
            )

            node = PathNode(
                clause_id=clause_id,
                name=name,
                level=level,
                priority=priority,
                status=status,
                weight=weight,
                prerequisites_met=prereqs_met,
                dependents_count=deps_count,
                is_critical=is_critical,
                estimated_time=weight,
                recommendation=recommendation
            )
            path_nodes.append(node)

            if status == "met":
                met_clauses.append(clause_id)
            else:
                unmet_clauses.append(clause_id)

        # 按优先级排序未达标条款
        priority_order = {
            Priority.CRITICAL: 0,
            Priority.HIGH: 1,
            Priority.MEDIUM: 2,
            Priority.LOW: 3
        }
        unmet_clauses_sorted = sorted(
            unmet_clauses,
            key=lambda x: (
                priority_order.get(
                    next((p.priority for p in path_nodes if p.clause_id == x), Priority.LOW)
                ),
                slack.get(x, 0)
            )
        )

        # 构建达标路径
        execution_plan: List[List[str]] = []
        completed: Set[str] = set(met_clauses)

        for group in parallel_groups:
            ready_group = [c for c in group if c not in completed]
            if ready_group:
                execution_plan.append(sorted(ready_group))
                completed.update(ready_group)

        # 估算剩余工作量
        remaining_work = sum(
            self._get_clause_weight(c)
            for c in unmet_clauses
        )

        # 计算预计完成时间（考虑并行度）
        estimated_completion = self._estimate_remaining_time(unmet_clauses, met_clauses)

        return {
            "execution_plan": execution_plan,
            "priority_order": unmet_clauses_sorted,
            "path_nodes": [pn.__dict__ for pn in path_nodes],
            "critical_path": list(critical_path),
            "met_clauses": met_clauses,
            "unmet_clauses": unmet_clauses,
            "total_clauses": len(topo_order),
            "met_count": len(met_clauses),
            "unmet_count": len(unmet_clauses),
            "met_rate": len(met_clauses) / len(topo_order) if topo_order else 0.0,
            "remaining_work": remaining_work,
            "estimated_completion_time": estimated_completion,
            "parallel_groups": parallel_groups,
            "cpm_analysis": cpm_result,
        }

    def _estimate_remaining_time(
        self,
        unmet_clauses: List[str],
        met_clauses: List[str]
    ) -> Dict[str, float]:
        """估算剩余完成时间

        Returns:
            包含各阶段预计时间的字典
        """
        # 计算未达标条款的层级分布
        levels = self.topo_sorter.compute_levels() if hasattr(self.topo_sorter, 'compute_levels') else {}

        if not levels:
            # 使用 CPM 分析结果
            cpm_result = self.cpm_analyzer.analyze()
            total_time = sum(
                self._get_clause_weight(c)
                for c in unmet_clauses
            )
            return {
                "optimistic": total_time * 0.8,
                "most_likely": total_time,
                "pessimistic": total_time * 1.5,
                "expected": total_time * 1.0
            }

        max_level = max(levels.values()) if levels else 0

        # 按层级估算
        level_times = {}
        for clause_id in unmet_clauses:
            level = levels.get(clause_id, 0)
            if level not in level_times:
                level_times[level] = 0.0
            level_times[level] += self._get_clause_weight(clause_id)

        # 假设可以并行完成同一层级的条款
        total_parallel_time = sum(
            max(level_times.get(l, 0) for l in range(max_level + 1))
            for _ in range(max_level + 1)
        ) / (max_level + 1) if level_times else 0

        return {
            "optimistic": total_parallel_time * 0.8,
            "most_likely": total_parallel_time,
            "pessimistic": total_parallel_time * 1.5,
            "expected": total_parallel_time
        }

    def get_risky_clauses(self) -> List[str]:
        """获取风险条款列表

        Returns:
            风险条款 ID 列表
        """
        cpm_result = self.cpm_analyzer.analyze()
        return cpm_result.get("critical_path", [])

    def can_complete_on_time(self, deadline: float) -> bool:
        """判断是否能在给定时间内完成

        Args:
            deadline: 截止时间

        Returns:
            是否能按时完成
        """
        path_result = self.generate_path()
        estimated = path_result.get("estimated_completion_time", {})
        expected = estimated.get("expected", 0.0)
        return expected <= deadline


def generate_compliance_path(
    graph: nx.DiGraph,
    hospital_data: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """生成达标路径的便捷函数

    Args:
        graph: 知识图谱
        hospital_data: 医院自评数据

    Returns:
        达标路径分析结果
    """
    generator = PathGenerator(graph, hospital_data)
    return generator.generate_path()