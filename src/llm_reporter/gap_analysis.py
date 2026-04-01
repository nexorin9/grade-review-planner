"""差距分析生成器

调用 LLM 分析未达标条款的差距原因。
"""

from typing import Dict, Any, Optional, List

from .client import LLMClient
from .templates import TemplateManager
from .summary import STATUS_DISPLAY, LEVEL_DISPLAY


class GapAnalysisGenerator:
    """差距分析生成器"""

    def __init__(
        self,
        client: LLMClient,
        template_manager: Optional[TemplateManager] = None
    ):
        """初始化差距分析生成器

        Args:
            client: LLM 客户端
            template_manager: 模板管理器
        """
        self.client = client
        self.template_manager = template_manager or TemplateManager()

    def _prepare_context(
        self,
        analysis_result: Dict[str, Any],
        standard_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """准备模板上下文"""
        hospital_data = analysis_result.get("hospital_data", {})
        unmet_clauses = analysis_result.get("unmet_clauses", [])
        path_nodes = analysis_result.get("path_nodes", [])

        # 构建条款详情映射
        clause_map = {node.get("clause_id"): node for node in path_nodes}

        # 构建标准数据映射
        standard_map = {}
        if standard_data:
            for clause in standard_data.get("clauses", []):
                standard_map[clause.get("id")] = clause

        # 构建未达标条款详情列表
        unmet_details = []
        for clause_id in unmet_clauses:
            node = clause_map.get(clause_id, {})
            standard = standard_map.get(clause_id, {})

            detail = {
                "clause_id": clause_id,
                "name": node.get("name", standard.get("name", clause_id)),
                "status_display": STATUS_DISPLAY.get(
                    node.get("status", "unmet"),
                    node.get("status", "unmet")
                ),
                "level_display": LEVEL_DISPLAY.get(
                    node.get("level", "basic"),
                    node.get("level", "basic")
                ),
                "compliance_condition": standard.get(
                    "compliance_condition",
                    node.get("recommendation", "未知达标条件")
                ),
                "notes": node.get("notes", ""),
                "prerequisites": node.get("prerequisites", []),
                "recommendation": node.get("recommendation", ""),
                "weight": node.get("weight", 1.0),
                "is_critical": node.get("is_critical", False)
            }
            unmet_details.append(detail)

        # 按优先级和权重排序
        unmet_details.sort(
            key=lambda x: (
                0 if x["is_critical"] else 1,
                -x["weight"]
            )
        )

        return {
            "hospital_name": hospital_data.get("hospital_name", "未知医院"),
            "assessment_date": hospital_data.get("assessment_date", "未知"),
            "unmet_clauses": unmet_details
        }

    def generate(
        self,
        analysis_result: Dict[str, Any],
        standard_data: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> str:
        """生成差距分析

        Args:
            analysis_result: 分析结果
            standard_data: 标准文档数据（可选，用于获取达标条件）
            **kwargs: 传递给 LLM 的额外参数

        Returns:
            生成的差距分析文本
        """
        context = self._prepare_context(analysis_result, standard_data)
        prompt = self.template_manager.render_gap_analysis(context)

        return self.client.generate(prompt, **kwargs)


def create_gap_analysis_generator(
    client: Optional[LLMClient] = None,
    **kwargs
) -> GapAnalysisGenerator:
    """创建差距分析生成器的便捷函数"""
    if client is None:
        from .client import create_auto_client
        client = create_auto_client()

    return GapAnalysisGenerator(client, **kwargs)