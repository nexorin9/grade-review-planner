"""路径推荐生成器

调用 LLM 生成最优达标路径推荐及理由。
"""

from typing import Dict, Any, Optional

from .client import LLMClient
from .templates import TemplateManager
from .summary import PRIORITY_DISPLAY


class PathRecommendationGenerator:
    """路径推荐生成器"""

    def __init__(
        self,
        client: LLMClient,
        template_manager: Optional[TemplateManager] = None
    ):
        """初始化路径推荐生成器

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
        critical_path = analysis_result.get("critical_path", [])
        execution_plan = analysis_result.get("execution_plan", [])
        estimated_time = analysis_result.get("estimated_completion_time", {})

        # 构建条款名称映射
        clause_names = {}
        priority_map = {}
        for node in path_nodes:
            clause_id = node.get("clause_id", "")
            clause_names[clause_id] = node.get("name", clause_id)
            priority_map[clause_id] = PRIORITY_DISPLAY.get(
                node.get("priority", "low"),
                node.get("priority", "low")
            )

        # 计算达标率
        total = len(path_nodes)
        met_count = len(analysis_result.get("met_clauses", []))
        met_rate = f"{met_count / total * 100:.1f}%" if total > 0 else "0%"

        return {
            "hospital_name": hospital_data.get("hospital_name", "未知医院"),
            "hospital_level": hospital_data.get("hospital_level", "未定级"),
            "met_count": met_count,
            "unmet_count": total - met_count,
            "met_rate": met_rate,
            "critical_path": critical_path,
            "execution_plan": execution_plan,
            "clause_names": clause_names,
            "priorities": priority_map,
            "estimated_time": estimated_time
        }

    def generate(self, analysis_result: Dict[str, Any], **kwargs) -> str:
        """生成路径推荐

        Args:
            analysis_result: 分析结果
            **kwargs: 传递给 LLM 的额外参数

        Returns:
            生成的路径推荐文本
        """
        context = self._prepare_context(analysis_result)
        prompt = self.template_manager.render_path_recommendation(context)

        return self.client.generate(prompt, **kwargs)


def create_path_recommendation_generator(
    client: Optional[LLMClient] = None,
    **kwargs
) -> PathRecommendationGenerator:
    """创建路径推荐生成器的便捷函数"""
    if client is None:
        from .client import create_auto_client
        client = create_auto_client()

    return PathRecommendationGenerator(client, **kwargs)