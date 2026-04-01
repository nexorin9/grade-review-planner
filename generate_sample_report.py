"""生成示例 HTML 报告"""

import sys
import json
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent / "src"))

from visualizers.html_generator import generate_html_report
from knowledge_graph import KnowledgeGraph
from models.standard import StandardDocument
from models.hospital import HospitalData
from loaders.hospital_data import HospitalDataLoader
from reasoning_engine.path_generator import generate_compliance_path


def main():
    # 加载评审标准
    standard_path = Path(__file__).parent / "data" / "standards" / "sample_grade_standard.json"
    with open(standard_path, 'r', encoding='utf-8') as f:
        standard_data = json.load(f)

    standard = StandardDocument(**standard_data)

    # 加载医院自评数据
    hospital_path = Path(__file__).parent / "data" / "hospitals" / "sample_hospital.json"
    with open(hospital_path, 'r', encoding='utf-8') as f:
        hospital_data = json.load(f)

    hospital = HospitalData(**hospital_data)

    # 构建知识图谱
    graph = KnowledgeGraph()
    for clause in standard.clauses:
        graph.add_clause_from_dict(clause.model_dump())

    # 获取图数据
    graph_data = graph.to_dict()

    # 生成达标路径
    path_result = generate_compliance_path(graph.graph, hospital_data)

    # 生成 HTML 报告
    output_path = Path(__file__).parent / "data" / "examples" / "sample_report.html"
    generate_html_report(
        path_result,
        graph_data,
        hospital_name=hospital.hospital_name,
        output_path=str(output_path)
    )

    print(f"Sample HTML report generated: {output_path}")


if __name__ == "__main__":
    main()