"""多目标优化器

在时间最小化、风险最小化、成本最小化之间进行权衡分析，
支持 What-if 场景模拟和敏感性分析。
"""

from typing import Dict, List, Any, Optional, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
import networkx as nx

from .topo_sort import TopoSort
from .critical_path import CriticalPathAnalyzer
from .path_generator import PathGenerator, Priority


class OptimizationGoal(str, Enum):
    """优化目标"""
    TIME_MINIMIZE = "time_minimize"      # 时间最小化
    RISK_MINIMIZE = "risk_minimize"      # 风险最小化
    COST_MINIMIZE = "cost_minimize"      # 成本最小化


@dataclass
class ResourceConstraint:
    """资源约束"""
    deadline: Optional[float] = None           # 时间截止约束（工作量单位）
    max_concurrency: int = 3                  # 最大并发度（可同时进行的条款数）
    available_resources: Dict[str, float] = field(default_factory=dict)  # 各资源可用量


@dataclass
class WhatIfScenario:
    """What-if 场景"""
    name: str
    description: str
    assumptions: Dict[str, Any] = field(default_factory=dict)


class MultiObjectiveOptimizer:
    """多目标优化器

    支持在多种优化目标之间进行权衡分析。
    """

    def __init__(
        self,
        graph: nx.DiGraph,
        hospital_data: Optional[Dict[str, Any]] = None,
        clause_weights: Optional[Dict[str, float]] = None,
        clause_levels: Optional[Dict[str, str]] = None,
        risk_scores: Optional[Dict[str, float]] = None
    ):
        """初始化多目标优化器

        Args:
            graph: 知识图谱
            hospital_data: 医院自评数据
            clause_weights: 条款权重字典
            clause_levels: 条款级别字典
            risk_scores: 条款风险评分字典（0-1，越高越风险）
        """
        self.graph = graph
        self.hospital_data = hospital_data or {}
        self.clause_weights = clause_weights or {}
        self.clause_levels = clause_levels or {}
        self.risk_scores = risk_scores or {}

        # 初始化分析器
        self.topo_sorter = TopoSort(graph)
        self.cpm_analyzer = CriticalPathAnalyzer(graph, clause_weights)
        self.path_generator = PathGenerator(
            graph, hospital_data, clause_levels=clause_levels, clause_weights=clause_weights
        )

        # 默认权重
        self.default_risk_score = 0.5

    def _get_risk_score(self, clause_id: str) -> float:
        """获取条款风险评分"""
        if clause_id in self.risk_scores:
            return self.risk_scores[clause_id]
        # 基于关键路径位置计算基础风险
        critical_path = set(self.cpm_analyzer.get_critical_path())
        if clause_id in critical_path:
            return 0.8  # 关键路径上的条款风险较高
        return 0.3

    def _get_clause_cost(self, clause_id: str) -> float:
        """获取条款完成成本（权重越大，成本越高）"""
        weight = self.clause_weights.get(clause_id, 1.0)
        level = self.clause_levels.get(clause_id, "basic")

        # 核心条款成本系数更高
        level_multiplier = {"core": 1.5, "basic": 1.0, "optional": 0.8}
        return weight * level_multiplier.get(level, 1.0)

    def _get_unmet_clauses(self) -> List[str]:
        """获取未达标条款列表"""
        clauses = self.hospital_data.get("clauses", [])
        unmet = []
        for clause in clauses:
            if clause.get("status") in ("unmet", "partially_met", "unknown"):
                unmet.append(clause.get("clause_id"))
        return unmet

    def can_complete_with_constraints(
        self,
        constraints: ResourceConstraint,
        target_clauses: Optional[List[str]] = None
    ) -> Tuple[bool, Dict[str, Any]]:
        """判断是否能在约束条件下完成目标

        Args:
            constraints: 资源约束
            target_clauses: 目标条款列表（None 表示所有未达标条款）

        Returns:
            (是否可行, 详细分析结果)
        """
        unmet_clauses = target_clauses or self._get_unmet_clauses()
        if not unmet_clauses:
            return True, {"feasible": True, "reason": "所有目标条款已达标"}

        # 检查截止时间约束
        path_result = self.path_generator.generate_path()
        estimated_time = path_result.get("estimated_completion_time", {}).get("expected", 0.0)

        # 考虑并发度
        level_groups = self.topo_sorter.get_parallelizable_groups()
        unmet_in_groups = [
            [c for c in group if c in unmet_clauses]
            for group in level_groups
        ]

        # 计算考虑并发度后的实际完成时间
        concurrent_time = 0.0
        for group in unmet_in_groups:
            if group:
                # 取组内最大权重（该组完成所需时间）
                group_time = max(self.clause_weights.get(c, 1.0) for c in group)
                concurrent_time += group_time

        feasible = True
        reasons = []

        if constraints.deadline and concurrent_time > constraints.deadline:
            feasible = False
            reasons.append(f"预计时间 {concurrent_time:.1f} 超过截止时间 {constraints.deadline:.1f}")

        return feasible, {
            "feasible": feasible,
            "reasons": reasons,
            "estimated_time": concurrent_time,
            "deadline": constraints.deadline,
            "constraint_met": constraints.deadline is None or concurrent_time <= constraints.deadline
        }

    def optimize_for_time(
        self,
        constraints: Optional[ResourceConstraint] = None
    ) -> Dict[str, Any]:
        """针对时间最小化进行优化

        返回最优达标路径（时间视角）
        """
        constraints = constraints or ResourceConstraint()
        path_result = self.path_generator.generate_path()

        # 获取未达标条款
        unmet_clauses = self._get_unmet_clauses()

        # 计算每条未达标条款的时间价值比
        time_value_ratios = []
        for clause_id in unmet_clauses:
            weight = self.clause_weights.get(clause_id, 1.0)
            risk = self._get_risk_score(clause_id)
            dependents = self.graph.out_degree(clause_id)

            # 时间价值比 = 依赖者数量 / 权重（被依赖越多，越应该优先）
            time_value = (dependents + 1) / weight
            time_value_ratios.append({
                "clause_id": clause_id,
                "time_value_ratio": time_value,
                "weight": weight,
                "risk": risk,
                "dependents": dependents
            })

        # 按时间价值比排序
        time_value_ratios.sort(key=lambda x: x["time_value_ratio"], reverse=True)

        # 生成优化后的执行计划
        optimized_plan = self._generate_optimized_plan(
            unmet_clauses,
            sort_key=lambda c: self.graph.out_degree(c) / self.clause_weights.get(c, 1.0),
            reverse=True
        )

        return {
            "goal": "time_minimize",
            "optimized_plan": optimized_plan,
            "time_value_ratios": time_value_ratios,
            "estimated_time": path_result.get("estimated_completion_time", {}),
            "constraints": constraints.__dict__ if constraints else None
        }

    def optimize_for_risk(
        self,
        constraints: Optional[ResourceConstraint] = None
    ) -> Dict[str, Any]:
        """针对风险最小化进行优化

        返回最优达标路径（风险视角）
        """
        constraints = constraints or ResourceConstraint()
        unmet_clauses = self._get_unmet_clauses()

        # 识别关键路径上的条款（高风险）
        critical_path = set(self.cpm_analyzer.get_critical_path())

        # 优先处理关键路径上的未达标条款
        critical_unmet = [c for c in unmet_clauses if c in critical_path]
        non_critical_unmet = [c for c in unmet_clauses if c not in critical_path]

        # 在关键路径条款中，按风险评分排序
        critical_unmet.sort(key=lambda c: self._get_risk_score(c), reverse=True)

        optimized_plan = critical_unmet + non_critical_unmet

        # 计算整体风险评分
        total_risk = sum(self._get_risk_score(c) for c in unmet_clauses)
        avg_risk = total_risk / len(unmet_clauses) if unmet_clauses else 0

        return {
            "goal": "risk_minimize",
            "optimized_plan": optimized_plan,
            "critical_unmet": critical_unmet,
            "non_critical_unmet": non_critical_unmet,
            "total_risk_score": total_risk,
            "average_risk_score": avg_risk,
            "constraints": constraints.__dict__ if constraints else None
        }

    def optimize_for_cost(
        self,
        constraints: Optional[ResourceConstraint] = None
    ) -> Dict[str, Any]:
        """针对成本最小化进行优化

        返回最优达标路径（成本视角）
        """
        constraints = constraints or ResourceConstraint()
        unmet_clauses = self._get_unmet_clauses()

        # 计算每条条款的成本效益比
        cost_benefit_ratios = []
        for clause_id in unmet_clauses:
            cost = self._get_clause_cost(clause_id)
            dependents = self.graph.out_degree(clause_id)

            # 成本效益比 = 依赖者数量 / 成本（花最少成本满足最多依赖）
            benefit = dependents + 1
            cost_benefit = benefit / cost
            cost_benefit_ratios.append({
                "clause_id": clause_id,
                "cost": cost,
                "benefit": benefit,
                "cost_benefit_ratio": cost_benefit
            })

        # 按成本效益比排序
        cost_benefit_ratios.sort(key=lambda x: x["cost_benefit_ratio"], reverse=True)

        optimized_plan = [x["clause_id"] for x in cost_benefit_ratios]

        # 计算总成本
        total_cost = sum(self._get_clause_cost(c) for c in unmet_clauses)

        return {
            "goal": "cost_minimize",
            "optimized_plan": optimized_plan,
            "cost_benefit_ratios": cost_benefit_ratios,
            "total_cost": total_cost,
            "constraints": constraints.__dict__ if constraints else None
        }

    def _generate_optimized_plan(
        self,
        clauses: List[str],
        sort_key,
        reverse: bool = True
    ) -> List[List[str]]:
        """生成优化后的执行计划

        Args:
            clauses: 待排序条款列表
            sort_key: 排序键函数
            reverse: 是否降序

        Returns:
            按层级分组的执行计划
        """
        # 按排序键排序
        sorted_clauses = sorted(clauses, key=sort_key, reverse=reverse)

        # 按层级分组
        level_groups = self.topo_sorter.get_parallelizable_groups()
        result: List[List[str]] = []

        for group in level_groups:
            matched = [c for c in group if c in sorted_clauses]
            if matched:
                result.append(matched)

        return result

    def multi_objective_optimize(
        self,
        weights: Optional[Dict[str, float]] = None,
        constraints: Optional[ResourceConstraint] = None
    ) -> Dict[str, Any]:
        """多目标优化

        在时间、风险、成本之间权衡，返回帕累托最优解。

        Args:
            weights: 各目标权重 {goal: weight}，默认等权重
            constraints: 资源约束

        Returns:
            多目标优化结果
        """
        weights = weights or {
            "time_minimize": 0.4,
            "risk_minimize": 0.3,
            "cost_minimize": 0.3
        }

        # 分别计算各目标的最优解
        time_result = self.optimize_for_time(constraints)
        risk_result = self.optimize_for_risk(constraints)
        cost_result = self.optimize_for_cost(constraints)

        # 计算综合得分
        unmet_clauses = self._get_unmet_clauses()
        clause_scores: Dict[str, float] = {}

        for clause_id in unmet_clauses:
            score = 0.0

            # 时间得分（被依赖越多、分母权重越小，得分越高）
            time_score = self.graph.out_degree(clause_id) / self.clause_weights.get(clause_id, 1.0)
            score += weights.get("time_minimize", 0.4) * time_score

            # 风险得分（关键路径上的条款得高分）
            risk_score = self._get_risk_score(clause_id)
            score += weights.get("risk_minimize", 0.3) * risk_score

            # 成本效益得分
            cost_score = (self.graph.out_degree(clause_id) + 1) / self._get_clause_cost(clause_id)
            score += weights.get("cost_minimize", 0.3) * cost_score

            clause_scores[clause_id] = score

        # 按综合得分排序
        final_plan = sorted(
            unmet_clauses,
            key=lambda c: clause_scores.get(c, 0),
            reverse=True
        )

        # 生成最终的执行计划
        optimized_plan = []
        completed: Set[str] = set()
        level_groups = self.topo_sorter.get_parallelizable_groups()

        for group in level_groups:
            ready = [c for c in group if c in final_plan and c not in completed]
            if ready:
                optimized_plan.append(ready)
                completed.update(ready)

        return {
            "goal": "multi_objective",
            "weights": weights,
            "optimized_plan": optimized_plan,
            "clause_scores": clause_scores,
            "time_analysis": time_result,
            "risk_analysis": risk_result,
            "cost_analysis": cost_result,
            "constraints": constraints.__dict__ if constraints else None
        }

    def identify_leverage_points(self) -> List[Dict[str, Any]]:
        """识别敏感性分析结果：投入产出比最高的条款

        这些条款的改善对整体达标影响最大。

        Returns:
            敏感性分析结果列表
        """
        unmet_clauses = self._get_unmet_clauses()
        leverage_points = []

        for clause_id in unmet_clauses:
            # 计算该条款的直接影响
            dependents = list(self.graph.successors(clause_id))

            # 计算间接影响（依赖该条款的下游条款）
            indirect_impact = set()
            queue = list(dependents)
            while queue:
                node = queue.pop(0)
                if node not in indirect_impact:
                    indirect_impact.add(node)
                    queue.extend(list(self.graph.successors(node)))

            # 计算投入产出比
            cost = self._get_clause_cost(clause_id)
            total_impact = len(indirect_impact) + 1  # 直接影响 + 自身
            leverage_ratio = total_impact / cost if cost > 0 else 0

            # 计算对关键路径的影响
            critical_path = set(self.cpm_analyzer.get_critical_path())
            on_critical = clause_id in critical_path

            leverage_points.append({
                "clause_id": clause_id,
                "cost": cost,
                "direct_impact": len(dependents),
                "indirect_impact": len(indirect_impact),
                "total_impact": total_impact,
                "leverage_ratio": leverage_ratio,
                "on_critical_path": on_critical,
                "risk_score": self._get_risk_score(clause_id)
            })

        # 按投入产出比排序
        leverage_points.sort(key=lambda x: x["leverage_ratio"], reverse=True)

        return leverage_points

    def what_if_analyze(
        self,
        scenario: WhatIfScenario
    ) -> Dict[str, Any]:
        """What-if 场景模拟

        Args:
            scenario: What-if 场景配置

        Returns:
            场景分析结果
        """
        name = scenario.name
        assumptions = scenario.assumptions

        result = {
            "scenario_name": name,
            "scenario_description": scenario.description,
            "assumptions": assumptions,
            "analysis": {}
        }

        if "abandon_clause" in assumptions:
            # 「如果放弃条款X，还能否达标」场景
            abandoned_clause = assumptions["abandon_clause"]
            analysis = self._what_if_abandon_clause(abandoned_clause, assumptions)
            result["analysis"] = analysis

        elif "increase_resources" in assumptions:
            # 「如果加大人力，节省多少时间」场景
            resource_increase = assumptions["increase_resources"]
            analysis = self._what_if_increase_resources(resource_increase, assumptions)
            result["analysis"] = analysis

        elif "accelerate_clause" in assumptions:
            # 「如果加速条款X，能节省多少时间」场景
            accelerated_clause = assumptions["accelerate_clause"]
            analysis = self._what_if_accelerate_clause(accelerated_clause, assumptions)
            result["analysis"] = analysis

        else:
            result["analysis"] = {"error": "未识别的场景类型"}

        return result

    def _what_if_abandon_clause(
        self,
        clause_id: str,
        assumptions: Dict[str, Any]
    ) -> Dict[str, Any]:
        """What-if: 放弃某条款"""

        # 检查该条款是否有下游依赖
        dependents = list(self.graph.successors(clause_id))
        unmet_dependents = []

        for dep in dependents:
            status = self._get_clause_status(dep)
            if status in ("unmet", "partially_met", "unknown"):
                unmet_dependents.append(dep)

        # 检查放弃后是否仍能满足核心条款要求
        core_clauses = [c for c in self.graph.nodes()
                       if self.clause_levels.get(c) == "core"]

        # 模拟删除该条款后的影响
        can_still_complete = len(unmet_dependents) == 0 or \
            all(self._get_clause_status(d) == "met" for d in unmet_dependents)

        # 计算对整体完成时间的影响
        original_path = self.path_generator.generate_path()
        original_time = original_path.get("estimated_completion_time", {}).get("expected", 0)
        time_saved = self.clause_weights.get(clause_id, 1.0)

        return {
            "type": "abandon_clause",
            "clause_id": clause_id,
            "impacted_clauses": unmet_dependents,
            "can_complete": can_still_complete,
            "time_saved": time_saved,
            "warning": "放弃核心条款可能导致评审不通过" if clause_id in core_clauses else None,
            "recommendation": "不建议放弃" if clause_id in core_clauses else "可以考虑放弃"
        }

    def _what_if_increase_resources(
        self,
        resource_type: str,
        assumptions: Dict[str, Any]
    ) -> Dict[str, Any]:
        """What-if: 增加资源"""

        increase_factor = assumptions.get("factor", 2.0)  # 资源增加倍数
        max_concurrency = int(assumptions.get("max_concurrency", 5))

        # 计算新的并发度
        original_concurrency = assumptions.get("original_concurrency", 3)
        new_concurrency = min(original_concurrency * increase_factor, max_concurrency)

        # 计算时间节省
        original_path = self.path_generator.generate_path()
        original_time = original_path.get("estimated_completion_time", {}).get("expected", 0)

        # 估算新时间（考虑并行度提升）
        unmet_clauses = self._get_unmet_clauses()
        level_groups = self.topo_sorter.get_parallelizable_groups()

        # 模拟新的完成时间
        new_time = 0.0
        for group in level_groups:
            unmet_in_group = [c for c in group if c in unmet_clauses]
            if unmet_in_group:
                # 组内可并行，但受限于并发度
                group_time = sum(
                    self.clause_weights.get(c, 1.0)
                    for c in unmet_in_group
                ) / new_concurrency
                new_time += group_time

        time_saved = original_time - new_time
        efficiency_gain = (time_saved / original_time * 100) if original_time > 0 else 0

        return {
            "type": "increase_resources",
            "resource_type": resource_type,
            "original_concurrency": original_concurrency,
            "new_concurrency": new_concurrency,
            "original_time": original_time,
            "new_time": new_time,
            "time_saved": time_saved,
            "efficiency_gain_percent": efficiency_gain,
            "cost_increase_factor": increase_factor
        }

    def _what_if_accelerate_clause(
        self,
        clause_id: str,
        assumptions: Dict[str, Any]
    ) -> Dict[str, Any]:
        """What-if: 加速某条款"""

        acceleration_factor = assumptions.get("factor", 2.0)  # 加速倍数

        original_weight = self.clause_weights.get(clause_id, 1.0)
        new_weight = original_weight / acceleration_factor

        # 检查是否在关键路径上
        critical_path = self.cpm_analyzer.get_critical_path()
        on_critical = clause_id in critical_path

        # 计算对整体时间的影响
        original_path = self.path_generator.generate_path()
        original_time = original_path.get("estimated_completion_time", {}).get("expected", 0)

        # 简化计算：直接用时间差估算
        time_saved = original_weight - new_weight

        return {
            "type": "accelerate_clause",
            "clause_id": clause_id,
            "original_weight": original_weight,
            "new_weight": new_weight,
            "acceleration_factor": acceleration_factor,
            "time_saved": time_saved,
            "on_critical_path": on_critical,
            "impact_note": "关键路径上的条款加速才能真正缩短整体时间" if not on_critical else "该条款在关键路径上，加速可缩短整体时间"
        }

    def _get_clause_status(self, clause_id: str) -> str:
        """获取条款状态"""
        clauses = self.hospital_data.get("clauses", [])
        for clause in clauses:
            if clause.get("clause_id") == clause_id:
                return clause.get("status", "unknown")
        return "unknown"

    def evaluate_alternative_paths(
        self,
        constraints: Optional[ResourceConstraint] = None
    ) -> Dict[str, Any]:
        """评估多条达标路径

        返回时间最优、风险最优、成本最优三条路径的对比分析。
        """
        constraints = constraints or ResourceConstraint()

        time_opt = self.optimize_for_time(constraints)
        risk_opt = self.optimize_for_risk(constraints)
        cost_opt = self.optimize_for_cost(constraints)
        multi_opt = self.multi_objective_optimize(
            weights={
                "time_minimize": 0.4,
                "risk_minimize": 0.3,
                "cost_minimize": 0.3
            },
            constraints=constraints
        )

        # 提取各路径的执行计划
        plans = {
            "time_optimal": self._flatten_plan(time_opt.get("optimized_plan", [])),
            "risk_optimal": self._flatten_plan(risk_opt.get("optimized_plan", [])),
            "cost_optimal": self._flatten_plan(cost_opt.get("optimized_plan", [])),
            "multi_optimal": self._flatten_plan(multi_opt.get("optimized_plan", []))
        }

        # 计算各路径的综合得分
        plan_scores = {}
        for plan_name, plan in plans.items():
            score = sum(
                self.clause_scores.get(c, 0) if hasattr(self, 'clause_scores') else 0
                for c in plan
            ) / len(plan) if plan else 0
            plan_scores[plan_name] = score

        return {
            "paths": {
                "time_optimal": {
                    "plan": plans["time_optimal"],
                    "description": "以最短完成时间为目标的路径"
                },
                "risk_optimal": {
                    "plan": plans["risk_optimal"],
                    "description": "以最小化风险为目标的路径"
                },
                "cost_optimal": {
                    "plan": plans["cost_optimal"],
                    "description": "以最小化成本为目标的路径"
                },
                "multi_optimal": {
                    "plan": plans["multi_optimal"],
                    "description": "综合权衡后的平衡路径"
                }
            },
            "plan_scores": plan_scores,
            "recommended": max(plan_scores, key=plan_scores.get)
        }

    def _flatten_plan(self, plan: List[List[str]]) -> List[str]:
        """将分层计划展平为单层列表"""
        result = []
        for group in plan:
            result.extend(group)
        return result


def optimize_compliance_path(
    graph: nx.DiGraph,
    hospital_data: Optional[Dict[str, Any]] = None,
    goal: str = "multi_objective",
    constraints: Optional[ResourceConstraint] = None
) -> Dict[str, Any]:
    """多目标优化的便捷函数

    Args:
        graph: 知识图谱
        hospital_data: 医院自评数据
        goal: 优化目标
        constraints: 资源约束

    Returns:
        优化结果
    """
    optimizer = MultiObjectiveOptimizer(graph, hospital_data)

    if goal == "time_minimize":
        return optimizer.optimize_for_time(constraints)
    elif goal == "risk_minimize":
        return optimizer.optimize_for_risk(constraints)
    elif goal == "cost_minimize":
        return optimizer.optimize_for_cost(constraints)
    else:
        return optimizer.multi_objective_optimize(
            weights={"time_minimize": 0.4, "risk_minimize": 0.3, "cost_minimize": 0.3},
            constraints=constraints
        )