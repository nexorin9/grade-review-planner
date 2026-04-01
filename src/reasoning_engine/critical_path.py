"""关键路径分析器

使用 CPM（关键路径法）和 PERT（计划评审技术）分析评审条款依赖图，
计算最短完成时间、关键路径、风险条款等。
"""

from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import networkx as nx


@dataclass
class ClauseNode:
    """条款节点信息"""
    clause_id: str
    name: str
    weight: float  # 工作量权重
    level: int     # 层级
    earliest_start: float = 0.0
    earliest_finish: float = 0.0
    latest_start: float = 0.0
    latest_finish: float = 0.0
    slack: float = 0.0  # 浮动时间


class CriticalPathAnalyzer:
    """关键路径分析器

    使用 CPM/PERT 算法分析评审条款依赖图。
    """

    def __init__(self, graph: nx.DiGraph, clause_weights: Optional[Dict[str, float]] = None):
        """初始化关键路径分析器

        Args:
            graph: NetworkX 有向图
            clause_weights: 条款权重字典，key 为条款 ID，value 为权重（用于时间估算）
        """
        self.graph = graph
        # 默认权重为 1.0
        self.weights = clause_weights or {node: 1.0 for node in graph.nodes()}

    def _get_weight(self, node: str) -> float:
        """获取节点权重"""
        return self.weights.get(node, 1.0)

    def _identify_roots(self) -> List[str]:
        """识别根节点（无前置依赖）"""
        return [node for node in self.graph.nodes() if self.graph.in_degree(node) == 0]

    def _identify_leaves(self) -> List[str]:
        """识别叶子节点（无下游依赖）"""
        return [node for node in self.graph.nodes() if self.graph.out_degree(node) == 0]

    def compute_earliest_times(self) -> Dict[str, Tuple[float, float]]:
        """计算每个节点的最早开始和最早完成时间（向前计算）

        Returns:
            字典，key 为节点 ID，value 为 (最早开始时间, 最早完成时间)
        """
        if not self.graph.nodes():
            return {}

        # 按拓扑顺序排序
        topo_order = list(nx.topological_sort(self.graph))
        earliest_times: Dict[str, Tuple[float, float]] = {}

        for node in topo_order:
            predecessors = list(self.graph.predecessors(node))
            weight = self._get_weight(node)

            if not predecessors:
                # 根节点，最早开始时间为 0
                earliest_start = 0.0
            else:
                # 非根节点，最早开始时间 = max(所有前置节点的最早完成时间)
                earliest_start = max(
                    earliest_times[pred][1] for pred in predecessors
                )

            earliest_finish = earliest_start + weight
            earliest_times[node] = (earliest_start, earliest_finish)

        return earliest_times

    def compute_latest_times(self) -> Dict[str, Tuple[float, float]]:
        """计算每个节点的最晚开始和最晚完成时间（向后计算）

        Returns:
            字典，key 为节点 ID，value 为 (最晚开始时间, 最晚完成时间)
        """
        if not self.graph.nodes():
            return {}

        # 按拓扑顺序排序
        topo_order = list(nx.topological_sort(self.graph))
        earliest_times = self.compute_earliest_times()

        # 计算项目总工期（所有叶子节点中最晚完成时间）
        leaves = self._identify_leaves()
        if leaves:
            project_duration = max(
                earliest_times[leaf][1] for leaf in leaves if leaf in earliest_times
            )
        else:
            project_duration = max(
                times[1] for times in earliest_times.values()
            ) if earliest_times else 0.0

        latest_times: Dict[str, Tuple[float, float]] = {}

        # 按逆拓扑顺序计算
        for node in reversed(topo_order):
            successors = list(self.graph.successors(node))
            weight = self._get_weight(node)

            if not successors:
                # 叶子节点，最晚完成时间 = 项目总工期
                latest_finish = project_duration
            else:
                # 非叶子节点，最晚完成时间 = min(所有下游节点的最晚开始时间)
                latest_finish = min(
                    latest_times[succ][0] for succ in successors if succ in latest_times
                )

            latest_start = latest_finish - weight
            latest_times[node] = (latest_start, latest_finish)

        return latest_times

    def compute_slack(self) -> Dict[str, float]:
        """计算每个节点的浮动时间（slack）

        slack = 最晚开始时间 - 最早开始时间
             = 最晚完成时间 - 最早完成时间

        Returns:
            字典，key 为节点 ID，value 为浮动时间
        """
        earliest_times = self.compute_earliest_times()
        latest_times = self.compute_latest_times()

        slack: Dict[str, float] = {}
        for node in self.graph.nodes():
            if node in earliest_times and node in latest_times:
                earliest_start = earliest_times[node][0]
                latest_start = latest_times[node][0]
                slack[node] = latest_start - earliest_start
            else:
                slack[node] = 0.0

        return slack

    def get_critical_path(self) -> List[str]:
        """获取关键路径

        关键路径上的节点 slack 为 0 或接近 0。

        Returns:
            关键路径节点列表
        """
        if not self.graph.nodes():
            return []

        slack = self.compute_slack()
        earliest_times = self.compute_earliest_times()

        # 找到所有根节点和叶子节点
        roots = self._identify_roots()
        leaves = self._identify_leaves()

        if not roots or not leaves:
            return []

        # 找出 slack 为 0 的节点，按拓扑顺序连接成路径
        critical_nodes = [node for node, s in slack.items() if s < 1e-9]
        critical_nodes.sort(key=lambda x: earliest_times.get((x, 0), (0, 0))[0])

        # 构建关键路径：从根节点到叶子节点，只经过 slack 为 0 的节点
        def find_critical_path_from(root: str) -> List[str]:
            path = []
            current = root
            visited = set()

            while current not in visited and current in critical_nodes:
                visited.add(current)
                path.append(current)

                # 找到下一个关键节点
                successors = sorted(self.graph.successors(current))
                next_critical = None
                for succ in successors:
                    if succ in critical_nodes and succ not in visited:
                        next_critical = succ
                        break

                if next_critical is None:
                    break
                current = next_critical

            return path

        # 尝试从根节点开始构建关键路径
        for root in sorted(roots):
            if root in critical_nodes:
                path = find_critical_path_from(root)
                if path:
                    return path

        # 备选方案：找最长路径
        return self._get_longest_path()

    def _get_longest_path(self) -> List[str]:
        """获取最长依赖路径（作为关键路径的近似）"""
        roots = self._identify_roots()
        leaves = self._identify_leaves()

        if not roots or not leaves:
            return []

        longest_path = []
        for root in roots:
            for leaf in leaves:
                try:
                    paths = list(nx.all_simple_paths(self.graph, root, leaf))
                    for path in paths:
                        # 计算路径总权重
                        total_weight = sum(self._get_weight(node) for node in path)
                        if not longest_path or total_weight > sum(self._get_weight(n) for n in longest_path):
                            longest_path = path
                except nx.NetworkXNoPath:
                    continue

        return longest_path

    def get_critical_path_nodes(self) -> List[str]:
        """获取关键路径上的所有节点

        Returns:
            关键路径节点列表
        """
        return self.get_critical_path()

    def identify_risky_clauses(self) -> List[str]:
        """识别风险条款（关键路径上的条款）

        这些条款的延迟会直接影响整体完成时间。

        Returns:
            风险条款 ID 列表
        """
        return self.get_critical_path()

    def estimate_completion_time(self) -> float:
        """估算最短完成时间

        Returns:
            项目总工期（所有叶子节点的最早完成时间中的最大值）
        """
        earliest_times = self.compute_earliest_times()
        if not earliest_times:
            return 0.0

        leaves = self._identify_leaves()
        if not leaves:
            return max(times[1] for times in earliest_times.values())

        return max(
            earliest_times[leaf][1] for leaf in leaves if leaf in earliest_times
        )

    def analyze(self) -> Dict[str, Any]:
        """执行完整的关键路径分析

        Returns:
            包含所有分析结果的字典
        """
        earliest_times = self.compute_earliest_times()
        latest_times = self.compute_latest_times()
        slack = self.compute_slack()
        critical_path = self.get_critical_path()
        completion_time = self.estimate_completion_time()

        # 构建节点详情
        nodes_detail = {}
        for node in self.graph.nodes():
            weight = self._get_weight(node)
            earliest = earliest_times.get(node, (0.0, 0.0))
            latest = latest_times.get(node, (0.0, 0.0))
            node_slack = slack.get(node, 0.0)

            nodes_detail[node] = {
                "clause_id": node,
                "weight": weight,
                "earliest_start": earliest[0],
                "earliest_finish": earliest[1],
                "latest_start": latest[0],
                "latest_finish": latest[1],
                "slack": node_slack,
                "is_critical": node_slack < 1e-9,
            }

        return {
            "completion_time": completion_time,
            "critical_path": critical_path,
            "critical_path_nodes": critical_path,
            "slack": slack,
            "earliest_times": earliest_times,
            "latest_times": latest_times,
            "nodes_detail": nodes_detail,
            "total_clauses": self.graph.number_of_nodes(),
            "critical_count": len(critical_path),
        }


def analyze_critical_path(
    graph: nx.DiGraph,
    clause_weights: Optional[Dict[str, float]] = None
) -> Dict[str, Any]:
    """关键路径分析的便捷函数

    Args:
        graph: NetworkX 有向图
        clause_weights: 条款权重字典

    Returns:
        分析结果字典
    """
    analyzer = CriticalPathAnalyzer(graph, clause_weights)
    return analyzer.analyze()