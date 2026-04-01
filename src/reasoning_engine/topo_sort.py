"""拓扑排序推理器

使用 Kahn 算法实现拓扑排序，计算条款执行的先后顺序。
支持检测图中是否存在环，以及返回可以并行执行的任务组。
"""

from typing import List, Dict, Set, Optional, Tuple
import networkx as nx


class TopoSort:
    """基于 Kahn 算法的拓扑排序推理器"""

    def __init__(self, graph: nx.DiGraph):
        """初始化拓扑排序器

        Args:
            graph: NetworkX 有向图
        """
        self.graph = graph

    def sort(self) -> List[str]:
        """执行拓扑排序（Kahn 算法）

        Returns:
            排好序的节点列表。如果图中有环，返回空列表。
        """
        if not nx.is_directed_acyclic_graph(self.graph):
            return []

        # 计算所有节点的入度
        in_degree = dict(self.graph.in_degree())

        # 将所有入度为 0 的节点加入队列（这些节点没有前置依赖）
        queue = [node for node, degree in in_degree.items() if degree == 0]
        sorted_list = []

        while queue:
            # 取出队首节点
            node = queue.pop(0)
            sorted_list.append(node)

            # 遍历该节点的所有下游节点
            for successor in self.graph.successors(node):
                # 减少下游节点的入度
                in_degree[successor] -= 1
                # 如果入度变为 0，则加入队列
                if in_degree[successor] == 0:
                    queue.append(successor)

        return sorted_list

    def has_cycle(self) -> bool:
        """检查图中是否存在环

        Returns:
            存在环返回 True，否则返回 False
        """
        return not nx.is_directed_acyclic_graph(self.graph)

    def detect_cycle_path(self) -> Optional[List[str]]:
        """检测并返回环路径

        Returns:
            环路径列表（首尾相连），如果不存在环返回 None
        """
        try:
            cycles = list(nx.simple_cycles(self.graph))
            if cycles:
                # 返回第一个环，并确保首尾相连
                cycle = cycles[0]
                return cycle + [cycle[0]]
            return None
        except Exception:
            return None

    def get_parallelizable_groups(self) -> List[List[str]]:
        """获取可以并行执行的任务组

        同一层级的任务可以并行执行，因为它们之间没有依赖关系。

        Returns:
            按层级分组的任务列表
        """
        sorted_nodes = self.sort()
        if not sorted_nodes:
            return []

        # 计算每个节点的层级
        levels: Dict[str, int] = {}
        for node in sorted_nodes:
            predecessors = list(self.graph.predecessors(node))
            if not predecessors:
                levels[node] = 0
            else:
                levels[node] = max(levels[pred] for pred in predecessors) + 1

        # 按层级分组
        max_level = max(levels.values()) if levels else 0
        groups = []
        for level in range(max_level + 1):
            level_nodes = sorted([node for node, lvl in levels.items() if lvl == level])
            if level_nodes:
                groups.append(level_nodes)

        return groups

    def get_ready_nodes(self, completed: Set[str]) -> List[str]:
        """获取当前可以执行的任务节点

        这些节点的所有前置任务都已完成。

        Args:
            completed: 已完成的任务节点集合

        Returns:
            可执行的任务节点列表
        """
        ready = []
        for node in self.graph.nodes():
            if node in completed:
                continue
            # 检查所有前置节点是否都已完成
            predecessors = list(self.graph.predecessors(node))
            if all(pred in completed for pred in predecessors):
                ready.append(node)
        return sorted(ready)

    def get_executable_order(self, completed: Set[str]) -> List[str]:
        """获取考虑已完成状态的任务执行顺序

        返回从当前状态可以继续执行的任务顺序。

        Args:
            completed: 已完成的任务节点集合

        Returns:
            可执行的任务顺序
        """
        ready = self.get_ready_nodes(completed)
        # 按照全局拓扑顺序排序
        topo_order = self.sort()
        return sorted(ready, key=lambda x: topo_order.index(x))


def topological_sort(graph: nx.DiGraph) -> List[str]:
    """拓扑排序的便捷函数

    Args:
        graph: NetworkX 有向图

    Returns:
        排好序的节点列表
    """
    sorter = TopoSort(graph)
    return sorter.sort()


def get_parallelizable_groups(graph: nx.DiGraph) -> List[List[str]]:
    """获取可并行任务组的便捷函数

    Args:
        graph: NetworkX 有向图

    Returns:
        按层级分组的任务列表
    """
    sorter = TopoSort(graph)
    return sorter.get_parallelizable_groups()