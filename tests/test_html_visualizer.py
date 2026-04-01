"""HTML 可视化生成器测试"""

import pytest
import json
from pathlib import Path
import sys

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from visualizers.html_generator import HTMLVisualizer, generate_html_report


class TestHTMLVisualizer:
    """HTML 可视化生成器测试"""

    @pytest.fixture
    def sample_path_result(self):
        """示例达标路径结果"""
        return {
            "execution_plan": [["1.1", "2.1"], ["1.2", "2.2"]],
            "priority_order": ["4.3", "2.2", "2.3", "1.3"],
            "path_nodes": [
                {
                    "clause_id": "1.1",
                    "name": "医院资质与基本条件",
                    "level": "core",
                    "priority": "low",
                    "status": "met",
                    "weight": 3.0,
                    "prerequisites_met": True,
                    "dependents_count": 2,
                    "is_critical": False,
                    "estimated_time": 3.0,
                    "recommendation": "核心条款「1.1」已达标，保持现状"
                },
                {
                    "clause_id": "1.2",
                    "name": "医院组织管理体系",
                    "level": "core",
                    "priority": "high",
                    "status": "met",
                    "weight": 2.5,
                    "prerequisites_met": True,
                    "dependents_count": 5,
                    "is_critical": False,
                    "estimated_time": 2.5,
                    "recommendation": "核心条款「1.2」已达标，保持现状"
                },
                {
                    "clause_id": "2.2",
                    "name": "病历书写与管理规范",
                    "level": "core",
                    "priority": "critical",
                    "status": "partially_met",
                    "weight": 2.5,
                    "prerequisites_met": True,
                    "dependents_count": 0,
                    "is_critical": True,
                    "estimated_time": 2.5,
                    "recommendation": "【紧急】立即着手核心条款「2.2」，此为关键路径条款"
                },
                {
                    "clause_id": "4.3",
                    "name": "临床药师制",
                    "level": "basic",
                    "priority": "critical",
                    "status": "unmet",
                    "weight": 1.5,
                    "prerequisites_met": True,
                    "dependents_count": 0,
                    "is_critical": True,
                    "estimated_time": 1.5,
                    "recommendation": "【紧急】立即着手基本条款「4.3」，此为关键路径条款"
                }
            ],
            "critical_path": ["2.2", "4.3"],
            "met_clauses": ["1.1", "1.2"],
            "unmet_clauses": ["2.2", "4.3"],
            "total_clauses": 4,
            "met_count": 2,
            "unmet_count": 2,
            "met_rate": 0.5,
            "remaining_work": 4.0,
            "estimated_completion_time": {
                "optimistic": 3.2,
                "most_likely": 4.0,
                "pessimistic": 6.0,
                "expected": 4.0
            },
            "parallel_groups": [["1.1", "2.1"], ["1.2", "2.2"]],
            "cpm_analysis": {}
        }

    @pytest.fixture
    def sample_graph_data(self):
        """示例图数据"""
        return {
            "nodes": [
                {"id": "1.1", "name": "医院资质与基本条件", "level": "core"},
                {"id": "1.2", "name": "医院组织管理体系", "level": "core"},
                {"id": "2.2", "name": "病历书写与管理规范", "level": "core"},
                {"id": "4.3", "name": "临床药师制", "level": "basic"}
            ],
            "edges": [
                {"source": "1.1", "target": "1.2"},
                {"source": "1.2", "target": "2.2"},
                {"source": "4.1", "target": "4.3"}
            ]
        }

    def test_html_visualizer_init(self, sample_path_result):
        """测试 HTMLVisualizer 初始化"""
        visualizer = HTMLVisualizer(sample_path_result)
        assert visualizer.path_result == sample_path_result
        assert visualizer.hospital_name == "示例医院"

    def test_prepare_nodes(self, sample_path_result, sample_graph_data):
        """测试节点数据准备"""
        visualizer = HTMLVisualizer(sample_path_result, sample_graph_data)
        nodes = visualizer._prepare_nodes()

        assert len(nodes) == 4
        # 检查节点数据结构
        for node in nodes:
            assert "id" in node
            assert "name" in node
            assert "status" in node
            assert "status_color" in node
            assert "level" in node
            assert "level_icon" in node
            assert "is_critical" in node
            assert "priority" in node

    def test_prepare_links(self, sample_path_result, sample_graph_data):
        """测试边数据准备"""
        visualizer = HTMLVisualizer(sample_path_result, sample_graph_data)
        links = visualizer._prepare_links()

        assert len(links) == 3
        for link in links:
            assert "source" in link
            assert "target" in link

    def test_prepare_gantt_data(self, sample_path_result, sample_graph_data):
        """测试甘特图数据准备"""
        visualizer = HTMLVisualizer(sample_path_result, sample_graph_data)
        gantt_data = visualizer._prepare_gantt_data()

        # 只包含未达标条款
        assert len(gantt_data) == 2
        for item in gantt_data:
            assert "clause_id" in item
            assert "name" in item
            assert "start" in item
            assert "duration" in item
            assert "is_critical" in item

    def test_generate(self, sample_path_result, sample_graph_data):
        """测试 HTML 生成"""
        visualizer = HTMLVisualizer(
            sample_path_result,
            sample_graph_data,
            hospital_name="测试医院"
        )
        html = visualizer.generate()

        assert isinstance(html, str)
        assert len(html) > 0
        # 检查关键内容
        assert "测试医院" in html
        assert "d3" in html.lower()  # D3.js library
        assert "dependency-graph" in html
        assert "gantt-chart" in html

    def test_generate_with_real_data(self, sample_path_result, sample_graph_data):
        """测试完整 HTML 生成包含统计信息"""
        visualizer = HTMLVisualizer(
            sample_path_result,
            sample_graph_data,
            hospital_name="示例市人民医院"
        )
        html = visualizer.generate()

        # 检查统计数据
        assert "50.0%" in html  # 达标率
        assert "2" in html  # 已达标条款数
        assert "2" in html  # 未达标条款数
        assert "2" in html  # 关键路径条款数

    def test_save_html(self, sample_path_result, sample_graph_data, tmp_path):
        """测试 HTML 保存到文件"""
        output_file = tmp_path / "test_report.html"

        visualizer = HTMLVisualizer(
            sample_path_result,
            sample_graph_data,
            hospital_name="测试医院"
        )
        visualizer.save(str(output_file))

        assert output_file.exists()
        content = output_file.read_text(encoding='utf-8')
        assert "测试医院" in content
        assert len(content) > 0

    def test_generate_html_report_function(self, sample_path_result, sample_graph_data, tmp_path):
        """测试便捷函数 generate_html_report"""
        output_file = tmp_path / "便捷测试.html"

        result = generate_html_report(
            sample_path_result,
            sample_graph_data,
            hospital_name="测试函数",
            output_path=str(output_file)
        )

        assert Path(result) == output_file
        assert output_file.exists()


class TestHTMLVisualizerEdgeCases:
    """边界情况测试"""

    def test_empty_path_result(self):
        """测试空路径结果"""
        empty_result = {
            "path_nodes": [],
            "critical_path": [],
            "priority_order": [],
            "total_clauses": 0,
            "met_count": 0,
            "unmet_count": 0,
            "met_rate": 0.0,
            "estimated_completion_time": {}
        }

        visualizer = HTMLVisualizer(empty_result)
        html = visualizer.generate()

        assert isinstance(html, str)
        assert "0%" in html or "0.0%" in html

    def test_all_met_clauses(self):
        """测试所有条款都已达标"""
        all_met_result = {
            "path_nodes": [
                {
                    "clause_id": "1.1",
                    "name": "测试条款",
                    "level": "core",
                    "priority": "low",
                    "status": "met",
                    "weight": 1.0,
                    "prerequisites_met": True,
                    "dependents_count": 0,
                    "is_critical": False,
                    "estimated_time": 1.0,
                    "recommendation": "已达标"
                }
            ],
            "critical_path": [],
            "priority_order": [],
            "total_clauses": 1,
            "met_count": 1,
            "unmet_count": 0,
            "met_rate": 1.0,
            "estimated_completion_time": {"expected": 0}
        }

        visualizer = HTMLVisualizer(all_met_result)
        html = visualizer.generate()

        assert "100%" in html

    def test_no_graph_data(self):
        """测试没有图数据的情况"""
        result = {
            "path_nodes": [
                {
                    "clause_id": "1.1",
                    "name": "测试",
                    "level": "basic",
                    "priority": "medium",
                    "status": "unmet",
                    "weight": 1.0,
                    "prerequisites_met": True,
                    "dependents_count": 0,
                    "is_critical": False,
                    "estimated_time": 1.0,
                    "recommendation": "建议完成"
                }
            ],
            "critical_path": [],
            "priority_order": ["1.1"],
            "total_clauses": 1,
            "met_count": 0,
            "unmet_count": 1,
            "met_rate": 0.0,
            "estimated_completion_time": {}
        }

        visualizer = HTMLVisualizer(result, graph_data=None)
        html = visualizer.generate()

        assert isinstance(html, str)
        # 链接应该为空
        assert '"links":[]' in html or "[]" in html


if __name__ == "__main__":
    pytest.main([__file__, "-v"])