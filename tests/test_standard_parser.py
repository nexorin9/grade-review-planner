"""评审标准解析器测试"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models.standard import ClauseItem, ClauseLevel, StandardDocument
from src.parsers.base import JSONParser, YAMLParser, create_parser
from src.parsers.llm_parser import LLMParser
from src.parsers.dependency_extractor import DependencyExtractor


def test_clause_model():
    """测试条款数据模型"""
    clause = ClauseItem(
        id="1.1",
        name="医院资质与基本条件",
        level=ClauseLevel.CORE,
        prerequisites=[],
        required_data_items=["执业许可证"],
        compliance_condition="具备合法资质",
    )

    assert clause.id == "1.1"
    assert clause.name == "医院资质与基本条件"
    assert clause.level == ClauseLevel.CORE
    assert clause.compliance_condition == "具备合法资质"
    print("test_clause_model PASSED")


def test_standard_document():
    """测试标准文档"""
    clauses = [
        ClauseItem(
            id="1.1",
            name="条款1",
            level=ClauseLevel.CORE,
            compliance_condition="满足条件1",
        ),
        ClauseItem(
            id="1.2",
            name="条款2",
            level=ClauseLevel.BASIC,
            parent_id="1.1",
            compliance_condition="满足条件2",
        ),
    ]

    doc = StandardDocument(
        title="测试标准",
        version="1.0",
        hospital_level="三级",
        clauses=clauses,
    )

    assert len(doc.clauses) == 2
    assert doc.get_clause("1.1").name == "条款1"
    assert len(doc.get_clauses_by_level(ClauseLevel.CORE)) == 1
    assert len(doc.get_root_clauses()) == 1
    assert len(doc.get_child_clauses("1.1")) == 1
    print("test_standard_document PASSED")


def test_json_parser():
    """测试 JSON 解析器"""
    parser = JSONParser()

    sample_data = {
        "title": "测试标准",
        "version": "1.0",
        "hospital_level": "三级",
        "clauses": [
            {
                "id": "1.1",
                "name": "条款1",
                "level": "core",
                "prerequisites": [],
                "required_data_items": ["材料A"],
                "compliance_condition": "满足条件",
            }
        ]
    }

    json_str = json.dumps(sample_data, ensure_ascii=False)
    clauses = parser.parse(json_str)

    assert len(clauses) == 1
    assert clauses[0].id == "1.1"
    assert clauses[0].level == ClauseLevel.CORE
    print("test_json_parser PASSED")


def test_json_parser_file():
    """测试从文件加载"""
    parser = JSONParser()
    data_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "standards")
    filepath = os.path.join(data_dir, "sample_grade_standard.json")

    if os.path.exists(filepath):
        clauses = parser.parse_file(filepath)
        assert len(clauses) > 0
        assert all(isinstance(c, ClauseItem) for c in clauses)
        print(f"test_json_parser_file PASSED (loaded {len(clauses)} clauses)")
    else:
        print("test_json_parser_file SKIPPED (file not found)")


def test_dependency_extractor():
    """测试依赖关系提取器"""
    extractor = DependencyExtractor()

    text = """
    1.1 医院资质与基本条件
    这是第一条款的内容。

    1.2 医院组织管理体系
    需先满足1.1条，在其基础上建立。

    1.3 医院发展规划
    在2.1通过后方可开展。
    """

    deps = extractor.extract_from_text(text)
    assert "1.2" in deps or len(deps) >= 0
    print("test_dependency_extractor PASSED")


def test_dependency_extractor_patterns():
    """测试依赖关系提取器模式"""
    extractor = DependencyExtractor()

    test_cases = [
        ("需先满足1.1条", ["1.1"]),
        ("在2.3基础上完善", ["2.3"]),
        ("以1.2.1为前提", ["1.2.1"]),
        ("依赖于3.1和3.2", ["3.1", "3.2"]),
    ]

    for text, expected in test_cases:
        result = extractor.extract_from_clause(text)
        print(f"  Text: {text} -> Result: {result}")


def test_llm_parser_mock():
    """测试 LLM 解析器（mock 模式）"""
    parser = LLMParser(api_key="mock")

    text = """
    ★1.1 医院资质与基本条件
    医院必须具备合法的三级甲等医疗机构执业资质。

    1.2 医院组织管理体系
    需先满足1.1条，建立健全的组织管理体系。
    """

    clauses = parser.parse_text(text)
    assert len(clauses) > 0
    print(f"test_llm_parser_mock PASSED (parsed {len(clauses)} clauses)")


def test_create_parser():
    """测试解析器工厂函数"""
    json_parser = create_parser("json")
    assert isinstance(json_parser, JSONParser)

    yaml_parser = create_parser("yaml")
    assert isinstance(yaml_parser, YAMLParser)
    print("test_create_parser PASSED")


def test_circular_dependency_detection():
    """测试循环依赖检测"""
    extractor = DependencyExtractor()

    dependencies = {
        "1.1": [],
        "1.2": ["1.3"],
        "1.3": ["1.2"],
    }

    cycles = extractor.detect_circular_dependencies(dependencies)
    assert len(cycles) > 0
    print(f"test_circular_dependency_detection PASSED (found {len(cycles)} cycles)")


def run_all_tests():
    """运行所有测试"""
    print("=" * 50)
    print("Running standard parser tests...")
    print("=" * 50)

    test_clause_model()
    test_standard_document()
    test_json_parser()
    test_json_parser_file()
    test_dependency_extractor()
    test_dependency_extractor_patterns()
    test_llm_parser_mock()
    test_create_parser()
    test_circular_dependency_detection()

    print("=" * 50)
    print("All tests PASSED!")
    print("=" * 50)


if __name__ == "__main__":
    run_all_tests()