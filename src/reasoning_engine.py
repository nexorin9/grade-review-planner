"""推理引擎模块

基于拓扑排序和关键路径分析，计算达标路径和最优执行顺序。
提供 Kahn 拓扑排序、CPM/PERT 关键路径分析、多目标优化等功能。

此模块是 src/reasoning_engine/ 包的兼容性别名。
实际实现位于 src/reasoning_engine/ 包中。
"""

# 重新导出所有公共接口
from src.reasoning_engine import (
    ReasoningEngine,
    TopoSort,
    CriticalPathAnalyzer,
    PathGenerator,
    Priority,
    PathNode,
    topological_sort,
    get_parallelizable_groups,
    analyze_critical_path,
    generate_compliance_path,
    create_engine,
)

__all__ = [
    "ReasoningEngine",
    "TopoSort",
    "CriticalPathAnalyzer",
    "PathGenerator",
    "Priority",
    "PathNode",
    "topological_sort",
    "get_parallelizable_groups",
    "analyze_critical_path",
    "generate_compliance_path",
    "create_engine",
]