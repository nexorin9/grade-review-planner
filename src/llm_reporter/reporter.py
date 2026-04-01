"""LLM 报告生成器主模块

整合的 LLM 报告生成器，支持多后端调用。
"""

from typing import Dict, Any, Optional

from .client import (
    LLMClient,
    OpenAIClient,
    AnthropicClient,
    GeminiClient,
    MockClient,
    create_client,
    create_auto_client
)
from .templates import TemplateManager, create_template_manager
from .summary import SummaryGenerator, create_summary_generator
from .gap_analysis import GapAnalysisGenerator, create_gap_analysis_generator
from .path_recommendation import PathRecommendationGenerator, create_path_recommendation_generator
from .risk_alerts import RiskAlertsGenerator, create_risk_alerts_generator
from .report_builder import ReportBuilder, ReportSection, create_report_builder


class LLMReporter:
    """LLM 报告生成器

    整合状态总结、差距分析、路径推荐和风险告警的完整报告生成。
    """

    def __init__(
        self,
        client: Optional[LLMClient] = None,
        template_manager: Optional[TemplateManager] = None
    ):
        """初始化 LLM 报告生成器

        Args:
            client: LLM 客户端，默认自动检测
            template_manager: 模板管理器
        """
        self.client = client or create_auto_client()
        self.template_manager = template_manager or TemplateManager()

        # 创建各个生成器
        self.summary_generator = SummaryGenerator(
            self.client, self.template_manager
        )
        self.gap_analysis_generator = GapAnalysisGenerator(
            self.client, self.template_manager
        )
        self.path_recommendation_generator = PathRecommendationGenerator(
            self.client, self.template_manager
        )
        self.risk_alerts_generator = RiskAlertsGenerator(
            self.client, self.template_manager
        )

    def generate_summary(self, analysis_result: Dict[str, Any], **kwargs) -> str:
        """生成当前达标状态总结"""
        return self.summary_generator.generate(analysis_result, **kwargs)

    def generate_gap_analysis(
        self,
        analysis_result: Dict[str, Any],
        standard_data: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> str:
        """生成差距分析"""
        return self.gap_analysis_generator.generate(
            analysis_result, standard_data, **kwargs
        )

    def generate_path_recommendation(
        self,
        analysis_result: Dict[str, Any],
        **kwargs
    ) -> str:
        """生成最优路径推荐"""
        return self.path_recommendation_generator.generate(
            analysis_result, **kwargs
        )

    def generate_risk_alerts(
        self,
        analysis_result: Dict[str, Any],
        **kwargs
    ) -> str:
        """生成风险告警"""
        return self.risk_alerts_generator.generate(
            analysis_result, **kwargs
        )

    def build_report(
        self,
        analysis_result: Dict[str, Any],
        standard_data: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> str:
        """整合为完整报告"""
        report_builder = ReportBuilder(
            client=self.client,
            template_manager=self.template_manager
        )
        return report_builder.build(
            analysis_result, standard_data, **kwargs
        )


def create_reporter(
    provider: str = "auto",
    api_key: Optional[str] = None,
    **kwargs
) -> LLMReporter:
    """创建报告生成器实例

    Args:
        provider: LLM 提供商
            - "openai": OpenAI GPT
            - "anthropic": Anthropic Claude
            - "gemini": Google Gemini
            - "mock": Mock 客户端（用于测试）
            - "auto": 自动检测（默认）

        api_key: API key
        **kwargs: 其他参数传递给客户端

    Returns:
        LLMReporter 实例

    Examples:
        >>> reporter = create_reporter("anthropic", api_key="sk-...")
        >>> report = reporter.build_report(analysis_result)
    """
    if provider == "auto":
        client = create_auto_client()
    else:
        client = create_client(provider, api_key, **kwargs)

    return LLMReporter(client=client)