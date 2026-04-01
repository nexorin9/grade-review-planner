"""LLM Reporter 模块测试

使用 Mock 客户端测试 LLM 报告生成功能。
"""

import pytest
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.llm_reporter.client import (
    LLMClient,
    MockClient,
    create_client,
    create_auto_client,
    OpenAIClient,
    AnthropicClient,
    GeminiClient
)
from src.llm_reporter.templates import TemplateManager, DEFAULT_TEMPLATES
from src.llm_reporter.summary import SummaryGenerator
from src.llm_reporter.gap_analysis import GapAnalysisGenerator
from src.llm_reporter.path_recommendation import PathRecommendationGenerator
from src.llm_reporter.risk_alerts import RiskAlertsGenerator
from src.llm_reporter.report_builder import ReportBuilder
from src.llm_reporter.reporter import LLMReporter, create_reporter


class TestMockClient:
    """Mock 客户端测试"""

    def test_mock_client_generate(self):
        """测试 Mock 客户端生成"""
        client = MockClient(response_template="测试响应: {input}")
        result = client.generate("你好")
        assert "测试响应" in result
        assert "你好" in result

    def test_mock_client_structured(self):
        """测试 Mock 客户端结构化输出"""
        structured_data = {"text": "测试文本", "status": "ok"}
        client = MockClient(structured_response=structured_data)
        result = client.generate_structured("prompt")
        assert result == structured_data

    def test_create_mock_client(self):
        """测试创建 Mock 客户端"""
        client = create_client("mock")
        assert isinstance(client, MockClient)


class TestClientFactory:
    """客户端工厂测试"""

    def test_create_auto_client_returns_mock_when_no_keys(self):
        """测试无 API key 时返回 Mock 客户端"""
        # 清除所有可能的 API key
        old_keys = {
            'OPENAI_API_KEY': os.environ.pop('OPENAI_API_KEY', None),
            'ANTHROPIC_API_KEY': os.environ.pop('ANTHROPIC_API_KEY', None),
            'GOOGLE_API_KEY': os.environ.pop('GOOGLE_API_KEY', None),
        }

        try:
            client = create_auto_client()
            assert isinstance(client, MockClient)
        finally:
            # 恢复环境变量
            for key, val in old_keys.items():
                if val is not None:
                    os.environ[key] = val

    def test_create_client_unknown_provider(self):
        """测试未知提供商"""
        with pytest.raises(ValueError):
            create_client("unknown_provider")


class TestTemplateManager:
    """模板管理器测试"""

    def test_get_default_template(self):
        """测试获取默认模板"""
        manager = TemplateManager()
        template = manager.get_template("summary")
        assert template is not None

    def test_render_summary_template(self):
        """测试渲染总结模板"""
        manager = TemplateManager()
        context = TemplateManager.create_default_context()
        result = manager.render_summary(context)
        assert "医院" in result
        assert "达标" in result

    def test_render_gap_analysis_template(self):
        """测试渲染差距分析模板"""
        manager = TemplateManager()
        context = TemplateManager.create_default_context()
        context["unmet_clauses"] = [
            {
                "clause_id": "1.1.1",
                "name": "测试条款",
                "level_display": "核心条款 ★",
                "status_display": "未达标",
                "compliance_condition": "满足条件A",
                "recommendation": "建议行动"
            }
        ]
        result = manager.render_gap_analysis(context)
        assert "差距分析" in result
        assert "测试条款" in result

    def test_render_path_recommendation_template(self):
        """测试渲染路径推荐模板"""
        manager = TemplateManager()
        context = TemplateManager.create_default_context()
        context["execution_plan"] = [["1.1.1", "1.1.2"], ["1.2.1"]]
        result = manager.render_path_recommendation(context)
        assert "达标路径" in result

    def test_render_risk_alerts_template(self):
        """测试渲染风险告警模板"""
        manager = TemplateManager()
        context = TemplateManager.create_default_context()
        context["risky_clauses"] = ["1.1.1", "1.2.1"]
        context["clause_names"] = {"1.1.1": "条款A", "1.2.1": "条款B"}
        result = manager.render_risk_alerts(context)
        assert "风险" in result


class TestGenerators:
    """各生成器测试"""

    @pytest.fixture
    def mock_client(self):
        """Mock 客户端 fixture"""
        return MockClient(response_template="[Mock] {input}")

    @pytest.fixture
    def sample_analysis_result(self):
        """示例分析结果 fixture"""
        return {
            "hospital_data": {
                "hospital_name": "测试医院",
                "hospital_level": "三级甲等",
                "assessment_date": "2024-01-01"
            },
            "path_nodes": [
                {
                    "clause_id": "1.1.1",
                    "name": "医院资质",
                    "level": "core",
                    "priority": "critical",
                    "status": "met",
                    "weight": 2.0,
                    "is_critical": True,
                    "recommendation": "保持现状",
                    "dependents_count": 3,
                    "prerequisites": []
                },
                {
                    "clause_id": "1.1.2",
                    "name": "人员配置",
                    "level": "core",
                    "priority": "high",
                    "status": "unmet",
                    "weight": 3.0,
                    "is_critical": True,
                    "recommendation": "尽快补充人员",
                    "dependents_count": 2,
                    "prerequisites": ["1.1.1"]
                },
                {
                    "clause_id": "1.2.1",
                    "name": "设备管理",
                    "level": "basic",
                    "priority": "medium",
                    "status": "partially_met",
                    "weight": 1.5,
                    "is_critical": False,
                    "recommendation": "完善管理制度",
                    "dependents_count": 1,
                    "prerequisites": []
                }
            ],
            "met_clauses": ["1.1.1"],
            "unmet_clauses": ["1.1.2", "1.2.1"],
            "critical_path": ["1.1.1", "1.1.2"],
            "execution_plan": [["1.1.1"], ["1.1.2", "1.2.1"]],
            "estimated_completion_time": {
                "optimistic": 10,
                "most_likely": 15,
                "pessimistic": 20
            },
            "risky_clauses": ["1.1.2"]
        }

    def test_summary_generator(self, mock_client, sample_analysis_result):
        """测试状态总结生成器"""
        generator = SummaryGenerator(mock_client)
        result = generator.generate(sample_analysis_result)
        assert "[Mock]" in result

    def test_gap_analysis_generator(self, mock_client, sample_analysis_result):
        """测试差距分析生成器"""
        generator = GapAnalysisGenerator(mock_client)
        result = generator.generate(sample_analysis_result)
        assert "[Mock]" in result

    def test_path_recommendation_generator(self, mock_client, sample_analysis_result):
        """测试路径推荐生成器"""
        generator = PathRecommendationGenerator(mock_client)
        result = generator.generate(sample_analysis_result)
        assert "[Mock]" in result

    def test_risk_alerts_generator(self, mock_client, sample_analysis_result):
        """测试风险告警生成器"""
        generator = RiskAlertsGenerator(mock_client)
        result = generator.generate(sample_analysis_result)
        assert "[Mock]" in result


class TestReportBuilder:
    """报告整合器测试"""

    @pytest.fixture
    def mock_client(self):
        """Mock 客户端 fixture"""
        return MockClient(response_template="[Mock Report] {input}")

    @pytest.fixture
    def sample_analysis_result(self):
        """示例分析结果 fixture"""
        return {
            "hospital_data": {
                "hospital_name": "测试医院",
                "hospital_level": "三级甲等",
                "assessment_date": "2024-01-01"
            },
            "path_nodes": [
                {
                    "clause_id": "1.1.1",
                    "name": "医院资质",
                    "level": "core",
                    "priority": "critical",
                    "status": "met",
                    "weight": 2.0,
                    "is_critical": True,
                    "recommendation": "保持现状",
                    "dependents_count": 3,
                    "prerequisites": []
                },
                {
                    "clause_id": "1.1.2",
                    "name": "人员配置",
                    "level": "core",
                    "priority": "high",
                    "status": "unmet",
                    "weight": 3.0,
                    "is_critical": True,
                    "recommendation": "尽快补充人员",
                    "dependents_count": 2,
                    "prerequisites": ["1.1.1"]
                }
            ],
            "met_clauses": ["1.1.1"],
            "unmet_clauses": ["1.1.2"],
            "critical_path": ["1.1.1", "1.1.2"],
            "execution_plan": [["1.1.1"], ["1.1.2"]],
            "estimated_completion_time": {
                "optimistic": 10,
                "most_likely": 15,
                "pessimistic": 20
            },
            "risky_clauses": ["1.1.2"]
        }

    def test_build_report(self, mock_client, sample_analysis_result):
        """测试构建完整报告"""
        builder = ReportBuilder(client=mock_client)
        result = builder.build(sample_analysis_result)

        assert "等级评审达标路径分析报告" in result
        assert "达标状态总览" in result
        assert "差距分析" in result
        assert "最优达标路径" in result
        assert "风险告警" in result

    def test_build_summary_only(self, mock_client, sample_analysis_result):
        """测试仅生成简要总结"""
        builder = ReportBuilder(client=mock_client)
        result = builder.build_summary_only(sample_analysis_result)
        assert "[Mock Report]" in result

    def test_build_with_disabled_sections(self, mock_client, sample_analysis_result):
        """测试禁用部分章节"""
        builder = ReportBuilder(
            client=mock_client,
            include_gap_analysis=False,
            include_risk_alerts=False
        )
        result = builder.build(sample_analysis_result)

        assert "达标状态总览" in result
        assert "差距分析" not in result
        assert "最优达标路径" in result
        assert "风险告警" not in result


class TestLLMReporter:
    """LLMReporter 主类测试"""

    @pytest.fixture
    def mock_client(self):
        """Mock 客户端 fixture"""
        return MockClient(response_template="[LLM Reporter Mock]")

    @pytest.fixture
    def sample_analysis_result(self):
        """示例分析结果 fixture"""
        return {
            "hospital_data": {
                "hospital_name": "测试医院",
                "hospital_level": "三级甲等",
                "assessment_date": "2024-01-01"
            },
            "path_nodes": [
                {
                    "clause_id": "1.1.1",
                    "name": "医院资质",
                    "level": "core",
                    "priority": "critical",
                    "status": "met",
                    "weight": 2.0,
                    "is_critical": True,
                    "recommendation": "保持现状",
                    "dependents_count": 3,
                    "prerequisites": []
                }
            ],
            "met_clauses": ["1.1.1"],
            "unmet_clauses": [],
            "critical_path": ["1.1.1"],
            "execution_plan": [],
            "estimated_completion_time": {
                "optimistic": 5,
                "most_likely": 10,
                "pessimistic": 15
            },
            "risky_clauses": []
        }

    def test_create_reporter(self):
        """测试创建报告生成器"""
        reporter = create_reporter("mock")
        assert isinstance(reporter, LLMReporter)

    def test_generate_summary(self, mock_client, sample_analysis_result):
        """测试生成总结"""
        reporter = LLMReporter(client=mock_client)
        result = reporter.generate_summary(sample_analysis_result)
        assert "[LLM Reporter Mock]" in result

    def test_generate_gap_analysis(self, mock_client, sample_analysis_result):
        """测试生成差距分析"""
        reporter = LLMReporter(client=mock_client)
        result = reporter.generate_gap_analysis(sample_analysis_result)
        assert "[LLM Reporter Mock]" in result

    def test_generate_path_recommendation(self, mock_client, sample_analysis_result):
        """测试生成路径推荐"""
        reporter = LLMReporter(client=mock_client)
        result = reporter.generate_path_recommendation(sample_analysis_result)
        assert "[LLM Reporter Mock]" in result

    def test_generate_risk_alerts(self, mock_client, sample_analysis_result):
        """测试生成风险告警"""
        reporter = LLMReporter(client=mock_client)
        result = reporter.generate_risk_alerts(sample_analysis_result)
        assert "[LLM Reporter Mock]" in result

    def test_build_report(self, mock_client, sample_analysis_result):
        """测试构建完整报告"""
        reporter = LLMReporter(client=mock_client)
        result = reporter.build_report(sample_analysis_result)
        assert "等级评审达标路径分析报告" in result


class TestIntegration:
    """集成测试"""

    def test_full_workflow_with_mock(self):
        """完整工作流测试"""
        # 1. 创建 Mock 客户端
        client = MockClient(
            response_template="[完整工作流测试] 医院: 测试医院, 达标率: 50.0%"
        )

        # 2. 创建报告生成器
        reporter = LLMReporter(client=client)

        # 3. 准备测试数据
        analysis_result = {
            "hospital_data": {
                "hospital_name": "测试医院",
                "hospital_level": "三级甲等",
                "assessment_date": "2024-01-01"
            },
            "path_nodes": [
                {
                    "clause_id": "1.1.1",
                    "name": "医院资质",
                    "level": "core",
                    "priority": "critical",
                    "status": "met",
                    "weight": 2.0,
                    "is_critical": True,
                    "recommendation": "保持现状",
                    "dependents_count": 3,
                    "prerequisites": []
                },
                {
                    "clause_id": "1.1.2",
                    "name": "人员配置",
                    "level": "core",
                    "priority": "high",
                    "status": "unmet",
                    "weight": 3.0,
                    "is_critical": True,
                    "recommendation": "尽快补充人员",
                    "dependents_count": 2,
                    "prerequisites": ["1.1.1"]
                }
            ],
            "met_clauses": ["1.1.1"],
            "unmet_clauses": ["1.1.2"],
            "critical_path": ["1.1.1", "1.1.2"],
            "execution_plan": [["1.1.1"], ["1.1.2"]],
            "estimated_completion_time": {
                "optimistic": 10,
                "most_likely": 15,
                "pessimistic": 20
            },
            "risky_clauses": ["1.1.2"]
        }

        # 4. 生成各部分报告
        summary = reporter.generate_summary(analysis_result)
        gap = reporter.generate_gap_analysis(analysis_result)
        path = reporter.generate_path_recommendation(analysis_result)
        risk = reporter.generate_risk_alerts(analysis_result)

        # 5. 生成完整报告
        full_report = reporter.build_report(analysis_result)

        # 验证结果
        assert "[完整工作流测试]" in summary
        assert "[完整工作流测试]" in gap
        assert "[完整工作流测试]" in path
        assert "[完整工作流测试]" in risk
        assert "等级评审达标路径分析报告" in full_report


if __name__ == "__main__":
    pytest.main([__file__, "-v"])