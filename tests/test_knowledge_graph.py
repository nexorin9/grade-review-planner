"""知识图谱模块测试"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.knowledge_graph.graph import KnowledgeGraph, create_graph
from src.models.standard import ClauseItem, ClauseLevel, StandardDocument
from src.parsers.base import JSONParser


def test_create_graph():
    """测试创建知识图谱"""
    graph = create_graph()
    assert isinstance(graph, KnowledgeGraph)
    assert graph.graph.number_of_nodes() == 0
    print("test_create_graph PASSED")


def test_add_clause():
    """测试添加条款节点"""
    graph = KnowledgeGraph()

    clause_data = {
        "name": "医院资质与基本条件",
        "level": "core",
        "compliance_condition": "具备合法资质",
    }
    graph.add_clause("1.1", clause_data, [])

    assert "1.1" in graph.graph.nodes()
    assert graph.graph.nodes["1.1"]["name"] == "医院资质与基本条件"
    print("test_add_clause PASSED")


def test_add_clause_with_dependencies():
    """测试添加有依赖关系的条款"""
    graph = KnowledgeGraph()

    # 添加根条款
    clause_1_1 = {"name": "医院资质", "level": "core"}
    graph.add_clause("1.1", clause_1_1, [])

    # 添加依赖 1.1 的条款
    clause_1_2 = {"name": "医院组织管理", "level": "core"}
    graph.add_clause("1.2", clause_1_2, ["1.1"])

    assert "1.1" in graph.graph.nodes()
    assert "1.2" in graph.graph.nodes()
    assert ("1.1", "1.2") in graph.graph.edges()
    print("test_add_clause_with_dependencies PASSED")


def test_add_clause_from_dict():
    """测试从字典添加条款"""
    graph = KnowledgeGraph()

    clause_dict = {
        "id": "1.1",
        "name": "医院资质",
        "level": "core",
        "prerequisites": [],
        "compliance_condition": "具备资质",
    }
    graph.add_clause_from_dict(clause_dict)

    assert "1.1" in graph.graph.nodes()
    assert graph.graph.nodes["1.1"]["name"] == "医院资质"
    print("test_add_clause_from_dict PASSED")


def test_remove_clause():
    """测试移除条款"""
    graph = KnowledgeGraph()

    clause_data = {"name": "医院资质", "level": "core"}
    graph.add_clause("1.1", clause_data, [])
    graph.remove_clause("1.1")

    assert "1.1" not in graph.graph.nodes()
    print("test_remove_clause PASSED")


def test_get_dependencies():
    """测试获取前置依赖"""
    graph = KnowledgeGraph()

    graph.add_clause("1.1", {"name": "条款1"}, [])
    graph.add_clause("2.1", {"name": "条款2"}, ["1.1"])
    graph.add_clause("3.1", {"name": "条款3"}, ["1.1", "2.1"])

    deps_2_1 = graph.get_dependencies("2.1")
    deps_3_1 = graph.get_dependencies("3.1")

    assert deps_2_1 == ["1.1"]
    assert "1.1" in deps_3_1
    assert "2.1" in deps_3_1
    print("test_get_dependencies PASSED")


def test_get_dependents():
    """测试获取依赖该条款的其他条款"""
    graph = KnowledgeGraph()

    graph.add_clause("1.1", {"name": "条款1"}, [])
    graph.add_clause("2.1", {"name": "条款2"}, ["1.1"])
    graph.add_clause("3.1", {"name": "条款3"}, ["1.1"])

    dependents = graph.get_dependents("1.1")

    assert "2.1" in dependents
    assert "3.1" in dependents
    print("test_get_dependents PASSED")


def test_detect_cycles_no_cycle():
    """测试无环图检测"""
    graph = KnowledgeGraph()

    graph.add_clause("1.1", {"name": "条款1"}, [])
    graph.add_clause("1.2", {"name": "条款2"}, ["1.1"])
    graph.add_clause("1.3", {"name": "条款3"}, ["1.2"])

    cycles = graph.detect_cycles()
    assert len(cycles) == 0
    assert graph.is_dag() is True
    print("test_detect_cycles_no_cycle PASSED")


def test_detect_cycles_with_cycle():
    """测试有环图检测"""
    graph = KnowledgeGraph()

    graph.add_clause("1.1", {"name": "条款1"}, [])
    graph.add_clause("1.2", {"name": "条款2"}, ["1.1"])
    graph.add_clause("1.3", {"name": "条款3"}, ["1.2"])
    # 手动添加环: 1.1 -> 1.2 -> 1.3 -> 1.1 形成环
    graph.graph.add_edge("1.3", "1.1")

    cycles = graph.detect_cycles()
    assert len(cycles) > 0
    assert graph.has_cycles() is True
    print("test_detect_cycles_with_cycle PASSED")


def test_compute_levels():
    """测试计算条款层级"""
    graph = KnowledgeGraph()

    # 构建测试图
    # 0: 1.1
    # 1: 1.2, 1.3 (依赖 1.1)
    # 2: 1.4 (依赖 1.2, 1.3)
    graph.add_clause("1.1", {"name": "条款1"}, [])
    graph.add_clause("1.2", {"name": "条款2"}, ["1.1"])
    graph.add_clause("1.3", {"name": "条款3"}, ["1.1"])
    graph.add_clause("1.4", {"name": "条款4"}, ["1.2", "1.3"])

    levels = graph.compute_levels()

    assert levels["1.1"] == 0
    assert levels["1.2"] == 1
    assert levels["1.3"] == 1
    assert levels["1.4"] == 2
    print("test_compute_levels PASSED")


def test_get_nodes_by_level():
    """测试按层级获取节点"""
    graph = KnowledgeGraph()

    graph.add_clause("1.1", {"name": "条款1"}, [])
    graph.add_clause("1.2", {"name": "条款2"}, ["1.1"])
    graph.add_clause("1.3", {"name": "条款3"}, ["1.1"])
    graph.add_clause("1.4", {"name": "条款4"}, ["1.2"])

    level_0 = graph.get_nodes_by_level(0)
    level_1 = graph.get_nodes_by_level(1)

    assert "1.1" in level_0
    assert "1.2" in level_1
    assert "1.3" in level_1
    print("test_get_nodes_by_level PASSED")


def test_identify_core_clauses():
    """测试识别核心条款"""
    graph = KnowledgeGraph()

    graph.add_clause("1.1", {"name": "条款1"}, [])
    graph.add_clause("1.2", {"name": "条款2"}, ["1.1"])
    graph.add_clause("1.3", {"name": "条款3"}, ["1.1"])
    graph.add_clause("1.4", {"name": "条款4"}, ["1.2", "1.3"])

    core = graph.identify_core_clauses()

    assert "1.1" in core  # 被依赖最多
    print("test_identify_core_clauses PASSED")


def test_identify_root_clauses():
    """测试识别根条款"""
    graph = KnowledgeGraph()

    graph.add_clause("1.1", {"name": "条款1"}, [])
    graph.add_clause("1.2", {"name": "条款2"}, ["1.1"])
    graph.add_clause("1.3", {"name": "条款3"}, ["1.1"])

    roots = graph.identify_root_clauses()

    assert "1.1" in roots
    assert "1.2" not in roots
    assert "1.3" not in roots
    print("test_identify_leaf_clauses PASSED")


def test_identify_leaf_clauses():
    """测试识别叶子条款"""
    graph = KnowledgeGraph()

    graph.add_clause("1.1", {"name": "条款1"}, [])
    graph.add_clause("1.2", {"name": "条款2"}, ["1.1"])
    graph.add_clause("1.3", {"name": "条款3"}, ["1.1"])

    leaves = graph.identify_leaf_clauses()

    assert "1.2" in leaves
    assert "1.3" in leaves
    assert "1.1" not in leaves
    print("test_identify_leaf_clauses PASSED")


def test_get_execution_order():
    """测试获取执行顺序"""
    graph = KnowledgeGraph()

    graph.add_clause("1.1", {"name": "条款1"}, [])
    graph.add_clause("1.2", {"name": "条款2"}, ["1.1"])
    graph.add_clause("1.3", {"name": "条款3"}, ["1.1"])
    graph.add_clause("1.4", {"name": "条款4"}, ["1.2", "1.3"])

    order = graph.get_execution_order()

    assert order.index("1.1") < order.index("1.2")
    assert order.index("1.1") < order.index("1.3")
    assert order.index("1.2") < order.index("1.4")
    assert order.index("1.3") < order.index("1.4")
    print("test_get_execution_order PASSED")


def test_get_parallelizable_groups():
    """测试识别可并行处理的条款组"""
    graph = KnowledgeGraph()

    graph.add_clause("1.1", {"name": "条款1"}, [])
    graph.add_clause("1.2", {"name": "条款2"}, ["1.1"])
    graph.add_clause("1.3", {"name": "条款3"}, ["1.1"])
    graph.add_clause("1.4", {"name": "条款4"}, ["1.2", "1.3"])

    groups = graph.get_parallelizable_groups()

    # 第0层: 1.1
    # 第1层: 1.2, 1.3 (可并行)
    # 第2层: 1.4
    assert len(groups) == 3
    assert groups[0] == ["1.1"]
    assert set(groups[1]) == {"1.2", "1.3"}
    assert groups[2] == ["1.4"]
    print("test_get_parallelizable_groups PASSED")


def test_get_statistics():
    """测试图统计信息"""
    graph = KnowledgeGraph()

    graph.add_clause("1.1", {"name": "条款1"}, [])
    graph.add_clause("1.2", {"name": "条款2"}, ["1.1"])
    graph.add_clause("1.3", {"name": "条款3"}, ["1.1"])
    graph.add_clause("1.4", {"name": "条款4"}, ["1.2", "1.3"])

    stats = graph.get_statistics()

    assert stats["node_count"] == 4
    assert stats["edge_count"] == 4
    assert stats["is_dag"] is True
    assert stats["max_level"] == 2
    print("test_get_statistics PASSED")


def test_save_and_load_graph():
    """测试图序列化/反序列化"""
    graph = KnowledgeGraph()

    graph.add_clause("1.1", {"name": "条款1", "level": "core"}, [])
    graph.add_clause("1.2", {"name": "条款2", "level": "basic"}, ["1.1"])

    # 保存到字典
    data = graph.to_dict()

    # 从字典加载
    loaded_graph = KnowledgeGraph.from_dict(data)

    assert loaded_graph.graph.number_of_nodes() == 2
    assert loaded_graph.graph.number_of_edges() == 1
    assert "1.1" in loaded_graph.graph.nodes()
    assert "1.2" in loaded_graph.graph.nodes()
    assert ("1.1", "1.2") in loaded_graph.graph.edges()
    print("test_save_and_load_graph PASSED")


def test_load_from_sample_data():
    """测试从示例标准文件加载"""
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "standards")
    filepath = os.path.join(data_dir, "sample_grade_standard.json")

    if not os.path.exists(filepath):
        print("test_load_from_sample_data SKIPPED (file not found)")
        return

    # 解析标准文件
    parser = JSONParser()
    clauses = parser.parse_file(filepath)

    # 构建知识图谱
    graph = KnowledgeGraph()
    for clause in clauses:
        clause_dict = clause.model_dump()
        graph.add_clause_from_dict(clause_dict)

    # 验证图构建成功
    stats = graph.get_statistics()
    assert stats["node_count"] == len(clauses)
    assert stats["is_dag"] is True

    # 验证关键节点识别
    roots = graph.identify_root_clauses()
    assert len(roots) > 0

    levels = graph.compute_levels()
    assert len(levels) == len(clauses)

    print(f"test_load_from_sample_data PASSED (loaded {stats['node_count']} clauses, max_level={stats.get('max_level', 0)})")


def test_circular_dependency_warning():
    """测试环形依赖警告"""
    graph = KnowledgeGraph()

    # 手动创建一个有环的图
    graph.graph.add_node("1.1", name="条款1")
    graph.graph.add_node("1.2", name="条款2")
    graph.graph.add_node("1.3", name="条款3")
    graph.graph.add_edge("1.1", "1.2")
    graph.graph.add_edge("1.2", "1.3")
    graph.graph.add_edge("1.3", "1.1")  # 形成环

    cycles = graph.detect_cycles()
    assert len(cycles) > 0
    print("test_circular_dependency_warning PASSED")


def test_get_critical_path():
    """测试关键路径识别"""
    graph = KnowledgeGraph()

    # 构建测试图
    graph.add_clause("1.1", {"name": "条款1"}, [])
    graph.add_clause("1.2", {"name": "条款2"}, ["1.1"])
    graph.add_clause("1.3", {"name": "条款3"}, ["1.1"])
    graph.add_clause("1.4", {"name": "条款4"}, ["1.2"])
    graph.add_clause("1.5", {"name": "条款5"}, ["1.3"])
    graph.add_clause("1.6", {"name": "条款6"}, ["1.4", "1.5"])

    # 1.1 -> 1.2 -> 1.4 -> 1.6 是最长路径
    critical_path = graph.get_critical_path()

    # 验证关键路径存在
    assert len(critical_path) > 0
    print(f"test_get_critical_path PASSED (critical path length: {len(critical_path)})")


def run_all_tests():
    """运行所有测试"""
    print("=" * 50)
    print("Running knowledge graph tests...")
    print("=" * 50)

    test_create_graph()
    test_add_clause()
    test_add_clause_with_dependencies()
    test_add_clause_from_dict()
    test_remove_clause()
    test_get_dependencies()
    test_get_dependents()
    test_detect_cycles_no_cycle()
    test_detect_cycles_with_cycle()
    test_compute_levels()
    test_get_nodes_by_level()
    test_identify_core_clauses()
    test_identify_root_clauses()
    test_identify_leaf_clauses()
    test_get_execution_order()
    test_get_parallelizable_groups()
    test_get_statistics()
    test_save_and_load_graph()
    test_load_from_sample_data()
    test_circular_dependency_warning()
    test_get_critical_path()

    print("=" * 50)
    print("All tests PASSED!")
    print("=" * 50)


if __name__ == "__main__":
    run_all_tests()