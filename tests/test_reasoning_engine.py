"""推理引擎测试

测试拓扑排序、关键路径分析和路径生成功能。
"""

import pytest
import networkx as nx
import json
import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.reasoning_engine import (
    TopoSort,
    CriticalPathAnalyzer,
    PathGenerator,
    generate_compliance_path,
    topological_sort,
    analyze_critical_path,
)
from src.knowledge_graph import KnowledgeGraph


class TestTopoSort:
    """拓扑排序测试"""

    def test_simple_chain(self):
        """测试简单链式依赖"""
        graph = nx.DiGraph()
        graph.add_edges_from([("A", "B"), ("B", "C"), ("C", "D")])

        sorter = TopoSort(graph)
        result = sorter.sort()

        assert result == ["A", "B", "C", "D"]

    def test_parallel_branches(self):
        """测试并行分支"""
        graph = nx.DiGraph()
        # A -> B -> C
        # A -> D -> E
        graph.add_edges_from([("A", "B"), ("B", "C"), ("A", "D"), ("D", "E")])

        sorter = TopoSort(graph)
        result = sorter.sort()

        # A 必须在 B 和 D 之前
        assert result.index("A") < result.index("B")
        assert result.index("A") < result.index("D")
        # B 必须在 C 之前
        assert result.index("B") < result.index("C")
        # D 必须在 E 之前
        assert result.index("D") < result.index("E")

    def test_no_cycle(self):
        """测试无环图检测"""
        graph = nx.DiGraph()
        graph.add_edges_from([("A", "B"), ("B", "C")])

        sorter = TopoSort(graph)
        assert sorter.has_cycle() is False

    def test_with_cycle(self):
        """测试有环图检测"""
        graph = nx.DiGraph()
        graph.add_edges_from([("A", "B"), ("B", "C"), ("C", "A")])

        sorter = TopoSort(graph)
        assert sorter.has_cycle() is True
        assert sorter.sort() == []

    def test_parallelizable_groups(self):
        """测试并行任务组识别"""
        graph = nx.DiGraph()
        # 层级0: A
        # 层级1: B, C (可并行)
        # 层级2: D
        graph.add_edges_from([("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")])

        sorter = TopoSort(graph)
        groups = sorter.get_parallelizable_groups()

        assert len(groups) == 3
        assert groups[0] == ["A"]
        assert set(groups[1]) == {"B", "C"}
        assert groups[2] == ["D"]

    def test_ready_nodes(self):
        """测试可执行节点识别"""
        graph = nx.DiGraph()
        graph.add_edges_from([("A", "B"), ("A", "C"), ("B", "D")])

        sorter = TopoSort(graph)
        ready = sorter.get_ready_nodes(set())

        assert ready == ["A"]

        ready_after_a = sorter.get_ready_nodes({"A"})
        assert set(ready_after_a) == {"B", "C"}

    def test_empty_graph(self):
        """测试空图"""
        graph = nx.DiGraph()
        sorter = TopoSort(graph)
        assert sorter.sort() == []


class TestCriticalPathAnalyzer:
    """关键路径分析测试"""

    def test_simple_chain_critical_path(self):
        """测试简单链式关键路径"""
        graph = nx.DiGraph()
        graph.add_edges_from([("A", "B"), ("B", "C"), ("C", "D")])

        analyzer = CriticalPathAnalyzer(graph)
        critical = analyzer.get_critical_path()

        # 简单链式结构，整条链都是关键路径
        assert len(critical) >= 1
        assert "A" in critical
        assert "D" in critical

    def test_weighted_critical_path(self):
        """测试有权重的关键路径"""
        graph = nx.DiGraph()
        graph.add_edges_from([("A", "B"), ("B", "C"), ("A", "D"), ("D", "E")])

        # A(1) -> B(5) -> C(1)
        # A(1) -> D(1) -> E(1)
        # 关键路径应该是 A -> B -> C
        weights = {"A": 1, "B": 5, "C": 1, "D": 1, "E": 1}
        analyzer = CriticalPathAnalyzer(graph, weights)
        critical = analyzer.get_critical_path()

        assert "B" in critical

    def test_completion_time(self):
        """测试完成时间估算"""
        graph = nx.DiGraph()
        graph.add_edges_from([("A", "B"), ("B", "C")])

        weights = {"A": 2, "B": 3, "C": 1}
        analyzer = CriticalPathAnalyzer(graph, weights)

        completion_time = analyzer.estimate_completion_time()
        assert completion_time == 6.0  # 2 + 3 + 1

    def test_slack_calculation(self):
        """测试浮动时间计算"""
        graph = nx.DiGraph()
        graph.add_edges_from([("A", "B"), ("A", "C"), ("B", "D"), ("C", "D")])

        weights = {"A": 1, "B": 3, "C": 1, "D": 1}
        analyzer = CriticalPathAnalyzer(graph, weights)

        slack = analyzer.compute_slack()

        # A 在关键路径上，slack = 0
        assert abs(slack.get("A", -1)) < 1e-9
        # C slack 应该大于 0
        assert slack.get("C", 0) > 0

    def test_risky_clauses(self):
        """测试风险条款识别"""
        graph = nx.DiGraph()
        graph.add_edges_from([("A", "B"), ("B", "C"), ("C", "D")])

        analyzer = CriticalPathAnalyzer(graph)
        risky = analyzer.identify_risky_clauses()

        assert len(risky) >= 1

    def test_parallel_path_critical_path(self):
        """测试有并行路径时的关键路径"""
        graph = nx.DiGraph()
        # 长路径 A -> B -> C
        # 短路径 A -> D
        graph.add_edges_from([("A", "B"), ("B", "C"), ("A", "D")])

        weights = {"A": 1, "B": 5, "C": 1, "D": 1}
        analyzer = CriticalPathAnalyzer(graph, weights)

        critical = analyzer.get_critical_path()
        completion_time = analyzer.estimate_completion_time()

        # 关键路径是 A -> B -> C，总时间 7
        assert completion_time == 7.0
        assert "B" in critical


class TestPathGenerator:
    """路径生成器测试"""

    @pytest.fixture
    def sample_graph(self):
        """创建示例图"""
        graph = nx.DiGraph()
        graph.add_edges_from([
            ("1.1", "1.2"),
            ("1.2", "1.3"),
            ("2.1", "2.2"),
            ("2.2", "2.3"),
        ])
        # 添加节点属性
        for node in graph.nodes():
            graph.nodes[node]["name"] = f"条款{node}"
            graph.nodes[node]["level"] = "core" if node.startswith("1") else "basic"
            graph.nodes[node]["weight"] = 1.0
        return graph

    @pytest.fixture
    def sample_hospital_data(self):
        """创建示例医院数据"""
        return {
            "clauses": [
                {"clause_id": "1.1", "status": "met"},
                {"clause_id": "1.2", "status": "partially_met"},
                {"clause_id": "1.3", "status": "unmet"},
                {"clause_id": "2.1", "status": "met"},
                {"clause_id": "2.2", "status": "met"},
                {"clause_id": "2.3", "status": "partially_met"},
            ]
        }

    def test_generate_path(self, sample_graph, sample_hospital_data):
        """测试路径生成"""
        generator = PathGenerator(sample_graph, sample_hospital_data)
        result = generator.generate_path()

        assert "execution_plan" in result
        assert "priority_order" in result
        assert "met_clauses" in result
        assert "unmet_clauses" in result
        assert result["met_count"] == 3
        assert result["unmet_count"] == 3

    def test_path_with_no_hospital_data(self, sample_graph):
        """测试无医院数据时的路径生成"""
        generator = PathGenerator(sample_graph)
        result = generator.generate_path()

        # 所有条款都应该是未评估状态
        assert all(c["status"] == "unknown" for c in result["path_nodes"])

    def test_priority_order(self, sample_graph, sample_hospital_data):
        """测试优先级排序"""
        generator = PathGenerator(sample_graph, sample_hospital_data)
        result = generator.generate_path()

        # 1.3 应该是最高优先级（unmet 且在依赖链末端）
        priority_order = result["priority_order"]
        assert len(priority_order) > 0

    def test_critical_path_in_result(self, sample_graph, sample_hospital_data):
        """测试结果中包含关键路径"""
        generator = PathGenerator(sample_graph, sample_hospital_data)
        result = generator.generate_path()

        assert "critical_path" in result

    def test_execution_plan(self, sample_graph, sample_hospital_data):
        """测试执行计划"""
        generator = PathGenerator(sample_graph, sample_hospital_data)
        result = generator.generate_path()

        execution_plan = result["execution_plan"]
        assert len(execution_plan) > 0
        # 执行计划中的条款总数应该等于未达标条款数
        total_in_plan = sum(len(group) for group in execution_plan)
        assert total_in_plan == result["unmet_count"]


class TestIntegration:
    """集成测试"""

    def test_with_real_standard_data(self):
        """使用真实标准数据测试"""
        # 加载示例标准数据
        data_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "data",
            "standards",
            "sample_grade_standard.json"
        )

        if not os.path.exists(data_path):
            pytest.skip("Sample data not found")

        with open(data_path, "r", encoding="utf-8") as f:
            standard_data = json.load(f)

        # 构建图
        graph = nx.DiGraph()
        clause_weights = {}

        for clause in standard_data.get("clauses", []):
            clause_id = clause["id"]
            graph.add_node(clause_id, **clause)
            clause_weights[clause_id] = clause.get("weight", 1.0)

            for prereq in clause.get("prerequisites", []):
                graph.add_edge(prereq, clause_id)

        # 拓扑排序
        sorter = TopoSort(graph)
        topo_order = sorter.sort()
        assert len(topo_order) > 0
        assert sorter.has_cycle() is False

        # 关键路径分析
        cpm_analyzer = CriticalPathAnalyzer(graph, clause_weights)
        cpm_result = cpm_analyzer.analyze()
        assert cpm_result["total_clauses"] == len(standard_data.get("clauses", []))

        # 路径生成
        hospital_path = os.path.join(
            os.path.dirname(__file__),
            "..",
            "data",
            "hospitals",
            "sample_hospital.json"
        )

        if os.path.exists(hospital_path):
            with open(hospital_path, "r", encoding="utf-8") as f:
                hospital_data = json.load(f)

            path_generator = PathGenerator(graph, hospital_data)
            path_result = path_generator.generate_path()

            assert path_result["met_count"] + path_result["unmet_count"] == len(
                standard_data.get("clauses", [])
            )

    def test_compatibility_function(self):
        """测试便捷函数"""
        graph = nx.DiGraph()
        graph.add_edges_from([("A", "B"), ("B", "C")])

        # topological_sort 函数
        result = topological_sort(graph)
        assert result == ["A", "B", "C"]

        # analyze_critical_path 函数
        cpm_result = analyze_critical_path(graph)
        assert "completion_time" in cpm_result
        assert "critical_path" in cpm_result

        # generate_compliance_path 函数
        hospital_data = {"clauses": [{"clause_id": "A", "status": "met"}]}
        path_result = generate_compliance_path(graph, hospital_data)
        assert "execution_plan" in path_result


class TestEdgeCases:
    """边界情况测试"""

    def test_single_node(self):
        """测试单节点图"""
        graph = nx.DiGraph()
        graph.add_node("A")

        analyzer = CriticalPathAnalyzer(graph)
        critical = analyzer.get_critical_path()

        assert len(critical) >= 1

    def test_disconnected_graph(self):
        """测试断开连接的图"""
        graph = nx.DiGraph()
        graph.add_edges_from([("A", "B"), ("C", "D")])

        sorter = TopoSort(graph)
        result = sorter.sort()

        assert len(result) == 4

    def test_all_met_clauses(self):
        """测试所有条款都已达标"""
        graph = nx.DiGraph()
        graph.add_edges_from([("A", "B"), ("B", "C")])

        hospital_data = {
            "clauses": [
                {"clause_id": "A", "status": "met"},
                {"clause_id": "B", "status": "met"},
                {"clause_id": "C", "status": "met"},
            ]
        }

        generator = PathGenerator(graph, hospital_data)
        result = generator.generate_path()

        assert result["met_count"] == 3
        assert result["unmet_count"] == 0
        assert len(result["priority_order"]) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])