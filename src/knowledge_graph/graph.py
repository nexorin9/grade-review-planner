"""评审条款知识图谱实现

使用 NetworkX 构建有向无环图（DAG），存储条款及其依赖关系，
支持拓扑排序、关键路径分析、环形依赖检测等图算法。
"""

import json
from typing import Dict, List, Any, Optional, Set

import networkx as nx


class KnowledgeGraph:
    """评审条款知识图谱

    使用 NetworkX DiGraph 存储条款依赖关系的有向无环图。
    节点代表评审条款，边代表条款之间的依赖关系（从前置条款指向目标条款）。
    """

    def __init__(self):
        """初始化空的知识图谱"""
        self.graph = nx.DiGraph()

    def add_clause(self, clause_id: str, clause_data: Dict[str, Any], dependencies: List[str]) -> None:
        """添加条款节点及其依赖关系

        Args:
            clause_id: 条款唯一标识符（如 '1.1', '2.3.1'）
            clause_data: 条款的附加数据（名称、级别、达标条件等）
            dependencies: 前置条款ID列表，这些条款必须在当前条款之前完成
        """
        # 添加节点，存储条款数据
        self.graph.add_node(clause_id, **clause_data)
        # 添加依赖边：从前置条款指向当前条款
        for dep in dependencies:
            if dep in self.graph:
                self.graph.add_edge(dep, clause_id)

    def add_clause_from_dict(self, clause_dict: Dict[str, Any]) -> None:
        """从条款字典添加节点

        Args:
            clause_dict: 包含 id, name, level, prerequisites 等字段的字典
        """
        clause_id = clause_dict["id"]
        # 提取非依赖字段作为节点数据
        node_data = {k: v for k, v in clause_dict.items() if k != "id" and k != "prerequisites"}
        dependencies = clause_dict.get("prerequisites", [])
        self.add_clause(clause_id, node_data, dependencies)

    def remove_clause(self, clause_id: str) -> bool:
        """移除条款节点及其所有关联边

        Args:
            clause_id: 要移除的条款ID

        Returns:
            是否成功移除
        """
        if clause_id in self.graph:
            self.graph.remove_node(clause_id)
            return True
        return False

    def get_clause_data(self, clause_id: str) -> Optional[Dict[str, Any]]:
        """获取条款节点数据

        Args:
            clause_id: 条款ID

        Returns:
            条款数据字典，不存在则返回 None
        """
        if clause_id in self.graph:
            return dict(self.graph.nodes[clause_id])
        return None

    def get_dependencies(self, clause_id: str) -> List[str]:
        """获取条款的前置依赖

        Args:
            clause_id: 条款ID

        Returns:
            前置条款ID列表
        """
        if clause_id not in self.graph:
            return []
        # 获取指向该节点的边（前置条款）
        return [pred for pred in self.graph.predecessors(clause_id)]

    def get_dependents(self, clause_id: str) -> List[str]:
        """获取依赖该条款的其他条款

        Args:
            clause_id: 条款ID

        Returns:
            依赖该条款的条款ID列表
        """
        if clause_id not in self.graph:
            return []
        # 获取从该节点指出的边（被依赖的条款）
        return [succ for succ in self.graph.successors(clause_id)]

    def detect_cycles(self) -> List[List[str]]:
        """检测环形依赖

        Returns:
            环列表，每个环是一个条款ID列表（首尾相连）。空列表表示无环。
        """
        try:
            cycles = list(nx.simple_cycles(self.graph))
            # 将环转换为闭合路径（首尾相同）
            closed_cycles = []
            for cycle in cycles:
                if cycle:
                    closed_cycles.append(cycle + [cycle[0]])
            return closed_cycles
        except Exception:
            return []

    def has_cycles(self) -> bool:
        """检查是否存在环形依赖

        Returns:
            是否存在环
        """
        return not nx.is_directed_acyclic_graph(self.graph)

    def is_dag(self) -> bool:
        """检查图是否为有向无环图

        Returns:
            是否为 DAG
        """
        return nx.is_directed_acyclic_graph(self.graph)

    def get_statistics(self) -> Dict[str, Any]:
        """获取图统计信息

        Returns:
            包含节点数、边数、是否为DAG、层级分布等统计信息
        """
        stats = {
            "node_count": self.graph.number_of_nodes(),
            "edge_count": self.graph.number_of_edges(),
            "is_dag": nx.is_directed_acyclic_graph(self.graph),
        }

        if self.graph.number_of_nodes() > 0:
            # 计算入度和出度分布
            in_degrees = dict(self.graph.in_degree())
            out_degrees = dict(self.graph.out_degree())

            stats["avg_in_degree"] = sum(in_degrees.values()) / len(in_degrees)
            stats["avg_out_degree"] = sum(out_degrees.values()) / len(out_degrees)

            # 找出入度最高和出度最高的节点
            if in_degrees:
                max_in_node = max(in_degrees, key=in_degrees.get)
                stats["max_in_degree_node"] = max_in_node
                stats["max_in_degree"] = in_degrees[max_in_node]

            if out_degrees:
                max_out_node = max(out_degrees, key=out_degrees.get)
                stats["max_out_degree_node"] = max_out_node
                stats["max_out_degree"] = out_degrees[max_out_node]

            # 计算层级分布
            levels = self.compute_levels()
            if levels:
                level_counts = {}
                for node, level in levels.items():
                    level_counts[str(level)] = level_counts.get(str(level), 0) + 1
                stats["level_distribution"] = level_counts
                stats["max_level"] = max(levels.values()) if levels else 0

        return stats

    def compute_levels(self) -> Dict[str, int]:
        """计算每个条款所处层级（拓扑排序）

        使用拓扑排序为每个节点分配层级序号。根节点（无前置依赖）为第0层，
        依赖链上的节点层级依次递增。

        Returns:
            条款ID到层级的映射字典，空图返回空字典
        """
        if self.graph.number_of_nodes() == 0:
            return {}

        if not nx.is_directed_acyclic_graph(self.graph):
            return {}

        # 使用拓扑排序获取节点顺序
        try:
            topo_order = list(nx.topological_sort(self.graph))
        except nx.NetworkXError:
            return {}

        # 计算每个节点的层级：节点层级 = max(前置节点层级) + 1
        levels = {}
        for node in topo_order:
            predecessors = list(self.graph.predecessors(node))
            if not predecessors:
                levels[node] = 0
            else:
                levels[node] = max(levels[pred] for pred in predecessors) + 1

        return levels

    def get_nodes_by_level(self, level: int) -> List[str]:
        """获取指定层级的所有节点

        Args:
            level: 层级序号

        Returns:
            该层级的条款ID列表
        """
        levels = self.compute_levels()
        return [node for node, lvl in levels.items() if lvl == level]

    def get_max_level(self) -> int:
        """获取图的最大层级深度

        Returns:
            最大层级号
        """
        levels = self.compute_levels()
        return max(levels.values()) if levels else 0

    def identify_core_clauses(self) -> List[str]:
        """识别核心条款（前置条款最多的条款）

        这些条款是其他条款依赖的关键节点，如果它们未完成，
        会影响多个下游条款的进度。

        Returns:
            核心条款ID列表，按出度降序排列
        """
        if self.graph.number_of_nodes() == 0:
            return []

        # 按出度降序排列（出度=作为其他条款前置条件的次数）
        out_degrees = dict(self.graph.out_degree())
        sorted_clauses = sorted(out_degrees.keys(), key=lambda x: out_degrees[x], reverse=True)

        # 返回出度大于0的条款（即作为其他条款前置条件的条款）
        core_clauses = [c for c in sorted_clauses if out_degrees[c] > 0]

        # 如果所有条款出度都为0，返回所有条款
        if not core_clauses:
            return sorted_clauses

        return core_clauses

    def identify_leaf_clauses(self) -> List[str]:
        """识别叶子条款（没有下游依赖的条款）

        这些条款不作为任何其他条款的前置条件。

        Returns:
            叶子条款ID列表
        """
        if self.graph.number_of_nodes() == 0:
            return []

        return [node for node in self.graph.nodes() if self.graph.out_degree(node) == 0]

    def identify_root_clauses(self) -> List[str]:
        """识别根条款（没有前置依赖的条款）

        这些条款是评审的起点，不需要依赖其他条款。

        Returns:
            根条款ID列表
        """
        if self.graph.number_of_nodes() == 0:
            return []

        return [node for node in self.graph.nodes() if self.graph.in_degree(node) == 0]

    def get_execution_order(self) -> List[str]:
        """获取条款执行顺序（拓扑排序）

        Returns:
            按依赖顺序排列的条款ID列表
        """
        if not nx.is_directed_acyclic_graph(self.graph):
            return []

        try:
            return list(nx.topological_sort(self.graph))
        except nx.NetworkXError:
            return []

    def get_parallelizable_groups(self) -> List[List[str]]:
        """识别可以并行处理的无依赖条款组

        同一层级的条款可以并行处理，因为它们之间没有依赖关系。

        Returns:
            按层级分组的条款ID列表
        """
        levels = self.compute_levels()
        if not levels:
            return []

        max_level = max(levels.values())
        groups = []

        for level in range(max_level + 1):
            level_nodes = self.get_nodes_by_level(level)
            if level_nodes:
                groups.append(sorted(level_nodes))

        return groups

    def get_path_between(self, source: str, target: str) -> Optional[List[str]]:
        """获取从源条款到目标条款的路径

        Args:
            source: 源条款ID
            target: 目标条款ID

        Returns:
            路径节点列表（不包含源节点），如果不存在路径则返回 None
        """
        if source not in self.graph or target not in self.graph:
            return None

        try:
            path = nx.shortest_path(self.graph, source, target)
            return path[1:]  # 排除源节点
        except nx.NetworkXNoPath:
            return None

    def get_all_paths(self, source: str, target: str) -> List[List[str]]:
        """获取从源条款到目标条款的所有路径

        Args:
            source: 源条款ID
            target: 目标条款ID

        Returns:
            所有路径的列表
        """
        if source not in self.graph or target not in self.graph:
            return []

        try:
            return list(nx.all_simple_paths(self.graph, source, target))
        except nx.NetworkXError:
            return []

    def get_critical_path(self) -> List[str]:
        """获取关键路径（最长依赖链）

        Returns:
            关键路径节点列表
        """
        if self.graph.number_of_nodes() == 0:
            return []

        # 获取所有根节点
        roots = self.identify_root_clauses()
        if not roots:
            return []

        # 获取所有叶子节点
        leaves = self.identify_leaf_clauses()
        if not leaves:
            return []

        # 找到从任意根节点到任意叶子节点的最长路径
        longest_path = []
        for root in roots:
            for leaf in leaves:
                paths = self.get_all_paths(root, leaf)
                for path in paths:
                    if len(path) > len(longest_path):
                        longest_path = path

        return longest_path

    def save_graph(self, filepath: str) -> None:
        """保存图为 JSON 文件

        Args:
            filepath: 保存路径
        """
        data = {
            "nodes": [],
            "edges": []
        }

        # 保存节点
        for node in self.graph.nodes():
            node_data = dict(self.graph.nodes[node])
            node_data["id"] = node
            data["nodes"].append(node_data)

        # 保存边
        for source, target in self.graph.edges():
            data["edges"].append({"source": source, "target": target})

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def load_graph(self, filepath: str) -> None:
        """从 JSON 文件加载图

        Args:
            filepath: 文件路径
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 重建图
        self.graph = nx.DiGraph()

        # 加载节点
        for node_data in data.get("nodes", []):
            clause_id = node_data.pop("id")
            self.graph.add_node(clause_id, **node_data)

        # 加载边
        for edge in data.get("edges", []):
            self.graph.add_edge(edge["source"], edge["target"])

    def to_dict(self) -> Dict[str, Any]:
        """将图转换为字典格式

        Returns:
            包含 nodes 和 edges 的字典
        """
        data = {
            "nodes": [],
            "edges": []
        }

        for node in self.graph.nodes():
            node_data = dict(self.graph.nodes[node])
            node_data["id"] = node
            data["nodes"].append(node_data)

        for source, target in self.graph.edges():
            data["edges"].append({"source": source, "target": target})

        return data

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "KnowledgeGraph":
        """从字典格式创建图

        Args:
            data: 包含 nodes 和 edges 的字典

        Returns:
            新的 KnowledgeGraph 实例
        """
        graph = cls()

        for node_data in data.get("nodes", []):
            clause_id = node_data.pop("id")
            graph.graph.add_node(clause_id, **node_data)

        for edge in data.get("edges", []):
            graph.graph.add_edge(edge["source"], edge["target"])

        return graph


def create_graph() -> KnowledgeGraph:
    """创建知识图谱实例的工厂函数

    Returns:
        新的 KnowledgeGraph 实例
    """
    return KnowledgeGraph()