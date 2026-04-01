"""报告整合器

将所有生成内容整合为完整的达标路径报告。
"""

from typing import Dict, Any, Optional, List
from dataclasses import dataclass

from .client import LLMClient, create_auto_client
from .templates import TemplateManager
from .summary import SummaryGenerator, create_summary_generator
from .gap_analysis import GapAnalysisGenerator, create_gap_analysis_generator
from .path_recommendation import PathRecommendationGenerator, create_path_recommendation_generator
from .risk_alerts import RiskAlertsGenerator, create_risk_alerts_generator


@dataclass
class ReportSection:
    """报告章节"""
    title: str
    content: str
    order: int


class ReportBuilder:
    """达标路径报告整合器

    综合调用各个 LLM 生成器，生成完整的叙事化报告。
    """

    def __init__(
        self,
        client: Optional[LLMClient] = None,
        template_manager: Optional[TemplateManager] = None,
        include_summary: bool = True,
        include_gap_analysis: bool = True,
        include_path_recommendation: bool = True,
        include_risk_alerts: bool = True
    ):
        """初始化报告整合器

        Args:
            client: LLM 客户端
            template_manager: 模板管理器
            include_summary: 是否包含状态总结
            include_gap_analysis: 是否包含差距分析
            include_path_recommendation: 是否包含路径推荐
            include_risk_alerts: 是否包含风险告警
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

        # 配置选项
        self.include_summary = include_summary
        self.include_gap_analysis = include_gap_analysis
        self.include_path_recommendation = include_path_recommendation
        self.include_risk_alerts = include_risk_alerts

    def build(
        self,
        analysis_result: Dict[str, Any],
        standard_data: Optional[Dict[str, Any]] = None,
        **llm_kwargs
    ) -> str:
        """构建完整报告

        Args:
            analysis_result: 达标路径分析结果
            standard_data: 标准文档数据（可选）
            **llm_kwargs: 传递给 LLM 的参数（如 temperature, max_tokens）

        Returns:
            完整的报告文本
        """
        sections: List[ReportSection] = []
        order = 0

        # 1. 状态总结
        if self.include_summary:
            order += 1
            summary = self.summary_generator.generate(
                analysis_result, **llm_kwargs
            )
            sections.append(ReportSection(
                title="一、达标状态总览",
                content=summary,
                order=order
            ))

        # 2. 差距分析
        if self.include_gap_analysis:
            order += 1
            gap_analysis = self.gap_analysis_generator.generate(
                analysis_result, standard_data, **llm_kwargs
            )
            sections.append(ReportSection(
                title="二、差距分析",
                content=gap_analysis,
                order=order
            ))

        # 3. 路径推荐
        if self.include_path_recommendation:
            order += 1
            path_recommendation = self.path_recommendation_generator.generate(
                analysis_result, **llm_kwargs
            )
            sections.append(ReportSection(
                title="三、最优达标路径",
                content=path_recommendation,
                order=order
            ))

        # 4. 风险告警
        if self.include_risk_alerts:
            order += 1
            risk_alerts = self.risk_alerts_generator.generate(
                analysis_result, **llm_kwargs
            )
            sections.append(ReportSection(
                title="四、风险告警",
                content=risk_alerts,
                order=order
            ))

        # 组装报告
        return self._assemble_report(sections)

    def _assemble_report(self, sections: List[ReportSection]) -> str:
        """组装报告章节"""
        lines = [
            "# 医院等级评审达标路径分析报告",
            "",
            "---",
            ""
        ]

        for section in sorted(sections, key=lambda s: s.order):
            lines.extend([
                section.title,
                "",
                section.content,
                "",
                "---",
                ""
            ])

        lines.append(
            "_本报告由 LLM 辅助生成，如有疑问请与项目组联系_"
        )

        return "\n".join(lines)

    def build_summary_only(
        self,
        analysis_result: Dict[str, Any],
        **llm_kwargs
    ) -> str:
        """仅生成简要总结（快速模式）"""
        return self.summary_generator.generate(
            analysis_result, **llm_kwargs
        )

    def build_detailed(
        self,
        analysis_result: Dict[str, Any],
        standard_data: Optional[Dict[str, Any]] = None,
        **llm_kwargs
    ) -> str:
        """生成详细报告（包含所有章节）"""
        original_config = (
            self.include_summary,
            self.include_gap_analysis,
            self.include_path_recommendation,
            self.include_risk_alerts
        )

        # 临时启用所有章节
        self.include_summary = True
        self.include_gap_analysis = True
        self.include_path_recommendation = True
        self.include_risk_alerts = True

        result = self.build(analysis_result, standard_data, **llm_kwargs)

        # 恢复原配置
        (
            self.include_summary,
            self.include_gap_analysis,
            self.include_path_recommendation,
            self.include_risk_alerts
        ) = original_config

        return result


def create_report_builder(
    provider: str = "auto",
    api_key: Optional[str] = None,
    **kwargs
) -> ReportBuilder:
    """创建报告整合器的便捷函数

    Args:
        provider: LLM 提供商 "openai" | "anthropic" | "gemini" | "auto" | "mock"
        api_key: API key
        **kwargs: 其他参数

    Returns:
        ReportBuilder 实例
    """
    from .client import create_client, create_auto_client

    if provider == "auto":
        client = create_auto_client()
    else:
        client = create_client(provider, api_key)

    return ReportBuilder(client=client, **kwargs)