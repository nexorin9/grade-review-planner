"""状态总结生成器

调用 LLM 生成医院达标状态的通俗易懂总结。
"""

from typing import Dict, Any, Optional, List

from .client import LLMClient
from .templates import TemplateManager


# 状态显示名称映射
STATUS_DISPLAY = {
    "met": "已达标",
    "partially_met": "部分达标",
    "unmet": "未达标",
    "unknown": "未评估"
}

LEVEL_DISPLAY = {
    "core": "核心条款 ★",
    "basic": "基本条款",
    "optional": "可选条款"
}

PRIORITY_DISPLAY = {
    "critical": "紧急",
    "high": "高",
    "medium": "中",
    "low": "低"
}


class SummaryGenerator:
    """达标状态总结生成器"""

    def __init__(
        self,
        client: LLMClient,
        template_manager: Optional[TemplateManager] = None
    ):
        """初始化总结生成器

        Args:
            client: LLM 客户端
            template_manager: 模板管理器
        """
        self.client = client
        self.template_manager = template_manager or TemplateManager()

    def _prepare_context(self, analysis_result: Dict[str, Any]) -> Dict[str, Any]:
        """准备模板上下文"""
        hospital_data = analysis_result.get("hospital_data", {})
        path_nodes = analysis_result.get("path_nodes", [])

        # 构建条款名称映射
        clause_names = {}
        for node in path_nodes:
            clause_names[node.get("clause_id", "")] = node.get("name", "")

        # 计算完成率
        total = len(path_nodes)
        met_count = len(analysis_result.get("met_clauses", []))
        met_rate = f"{met_count / total * 100:.1f}%" if total > 0 else "0%"

        # 计算数据完成度
        assessed_count = len([
            n for n in path_nodes
            if n.get("status") != "unknown"
        ])
        completion_rate = f"{assessed_count / total * 100:.1f}%" if total > 0 else "0%"

        # 添加显示名称
        for node in path_nodes:
            node["status_display"] = STATUS_DISPLAY.get(
                node.get("status", "unknown"),
                node.get("status", "unknown")
            )
            node["level_display"] = LEVEL_DISPLAY.get(
                node.get("level", "basic"),
                node.get("level", "basic")
            )
            node["priority_display"] = PRIORITY_DISPLAY.get(
                node.get("priority", "low"),
                node.get("priority", "low")
            )

        return {
            "hospital_name": hospital_data.get("hospital_name", "未知医院"),
            "hospital_level": hospital_data.get("hospital_level", "未定级"),
            "assessment_date": hospital_data.get("assessment_date", "未知"),
            "total_clauses": total,
            "met_count": met_count,
            "unmet_count": total - met_count,
            "met_rate": met_rate,
            "completion_rate": completion_rate,
            "path_nodes": path_nodes,
            "clause_names": clause_names
        }

    def generate(self, analysis_result: Dict[str, Any], **kwargs) -> str:
        """生成达标状态总结

        Args:
            analysis_result: 分析结果（包含 path_nodes, hospital_data 等）
            **kwargs: 传递给 LLM 的额外参数

        Returns:
            生成的总结文本
        """
        context = self._prepare_context(analysis_result)
        prompt = self.template_manager.render_summary(context)

        return self.client.generate(prompt, **kwargs)


def create_summary_generator(
    client: Optional[LLMClient] = None,
    **kwargs
) -> SummaryGenerator:
    """创建总结生成器的便捷函数"""
    if client is None:
        from .client import create_auto_client
        client = create_auto_client()

    return SummaryGenerator(client, **kwargs)