"""Python CLI 入口模块

提供命令行接口，支持加载标准、输入数据、执行分析和生成报告。
"""

import sys
import os
import json
import click
from pathlib import Path
from typing import Optional, Dict, Any

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.standard_parser import create_parser, StandardParser
from src.knowledge_graph import create_graph, KnowledgeGraph
from src.reasoning_engine import (
    create_engine,
    ReasoningEngine,
    MultiObjectiveOptimizer,
    ResourceConstraint,
    WhatIfScenario,
    optimize_compliance_path,
)
from src.loaders.hospital_data import load_hospital_data, validate_hospital_data
from src.visualizers.html_generator import generate_html_report, HTMLVisualizer
from src.visualizers.markdown_generator import generate_markdown_report as gen_md_report
from src.llm_reporter import create_reporter
from src.config import (
    load_config,
    ConfigLoader,
    Config,
    validate_api_keys,
    print_config_info,
    APIKeyValidator,
)


# 全局配置
_config: Optional[Config] = None


def get_config() -> Config:
    """获取全局配置（延迟加载）"""
    global _config
    if _config is None:
        loader = ConfigLoader()
        _config = loader.get_config()
    return _config


@click.group()
@click.option("--verbose", is_flag=True, help="显示详细日志")
@click.option("--config", "config_path", type=click.Path(exists=True), help="配置文件路径")
@click.pass_context
def cli(ctx, verbose, config_path):
    """等级评审达标路径推理器 CLI

    帮助医院规划等级评审达标路径，计算最优补充顺序。
    """
    global _config

    # 加载配置
    if config_path:
        loader = ConfigLoader(Path(config_path).parent)
        _config = loader.get_config()
    else:
        _config = get_config()

    # CLI 参数覆盖配置
    if verbose:
        _config.verbose = verbose

    ctx.ensure_object(dict)
    ctx.obj["verbose"] = _config.verbose
    ctx.obj["output_dir"] = None
    ctx.obj["config"] = _config


def _load_standard(standard_path: str) -> tuple[StandardParser, list]:
    """加载评审标准并构建知识图谱"""
    parser = create_parser()
    doc = parser.load_from_file(standard_path)
    clauses = parser.get_all_clauses()

    # 构建知识图谱
    kg = create_graph()
    for clause in clauses:
        kg.add_clause(
            clause_id=clause.id,
            clause_data={
                "name": clause.name,
                "level": clause.level.value if hasattr(clause.level, 'value') else clause.level,
                "weight": clause.weight,
                "category": clause.category or "",
                "compliance_condition": clause.compliance_condition,
            },
            dependencies=clause.prerequisites or []
        )

    # 检测环形依赖
    cycles = kg.detect_cycles()
    if cycles:
        click.echo(f"警告: 检测到环形依赖: {cycles}", err=True)

    return parser, clauses


def _load_hospital(hospital_path: str):
    """加载医院自评数据"""
    return load_hospital_data(hospital_path)


def _parse_constraint(constraint_str: Optional[str]) -> Optional[ResourceConstraint]:
    """解析约束字符串

    Args:
        constraint_str: 约束字符串，如 'deadline:30,concurrency:5'

    Returns:
        ResourceConstraint 对象
    """
    if not constraint_str:
        return None

    constraint = ResourceConstraint()

    parts = constraint_str.split(",")
    for part in parts:
        if ":" not in part:
            continue
        key, value = part.split(":", 1)
        key = key.strip().lower()
        value = value.strip()

        try:
            if key == "deadline":
                constraint.deadline = float(value)
            elif key == "concurrency":
                constraint.max_concurrency = int(value)
        except ValueError:
            continue

    return constraint


def _run_analysis(
    standard_path: str,
    hospital_path: str,
    verbose: bool = False
) -> Dict[str, Any]:
    """执行完整分析流程"""
    if verbose:
        click.echo("正在加载评审标准...")
    parser, clauses = _load_standard(standard_path)
    clause_ids = [c.id for c in clauses]

    if verbose:
        click.echo(f"已加载 {len(clauses)} 条评审标准")
        click.echo("正在加载医院自评数据...")
    hospital = _load_hospital(hospital_path)

    if verbose:
        click.echo(f"已加载医院: {hospital.hospital_name}")
        click.echo("正在验证数据...")

    # 验证数据
    validation = validate_hospital_data(hospital, clause_ids)
    if validation["warnings"]:
        for w in validation["warnings"]:
            click.echo(f"  警告: {w}", err=True)

    # 构建知识图谱
    kg = create_graph()
    for clause in clauses:
        kg.add_clause(
            clause_id=clause.id,
            clause_data={
                "name": clause.name,
                "level": clause.level.value if hasattr(clause.level, 'value') else clause.level,
                "weight": clause.weight,
                "category": clause.category or "",
                "compliance_condition": clause.compliance_condition,
            },
            dependencies=clause.prerequisites or []
        )

    # 将医院数据转换为推理引擎所需格式
    # PathGenerator._get_clause_status 期望 {"clauses": [{"clause_id": "...", "status": "..."}]}
    hospital_data_dict: Dict[str, Any] = {"clauses": []}
    for ca in hospital.clauses:
        status = ca.status if isinstance(ca.status, str) else ca.status.value
        hospital_data_dict["clauses"].append({
            "clause_id": ca.clause_id,
            "status": status,
            "notes": ca.notes or "",
        })

    # 创建推理引擎
    engine = create_engine(kg, hospital_data_dict)

    # 执行分析
    if verbose:
        click.echo("正在执行图推理分析...")

    # 生成达标路径
    path_result = engine.generate_path(hospital_data_dict)

    # 获取统计信息
    stats = engine.get_statistics()
    topo_order = engine.topological_sort()
    critical_path = engine.critical_path()
    risky_clauses = engine.identify_risky_clauses()
    parallel_groups = engine.identify_parallelizable()
    completion_time = engine.estimate_completion_time()

    # 构建结果
    result = {
        "hospital": {
            "id": hospital.hospital_id,
            "name": hospital.hospital_name,
            "assessment_date": hospital.assessment_date,
            "data_quality_score": hospital.data_quality_score,
        },
        "standard": {
            "title": parser.document.title if parser.document else "未知",
            "version": parser.document.version if parser.document else "未知",
            "hospital_level": parser.document.hospital_level if parser.document else "未知",
            "total_clauses": len(clauses),
        },
        "statistics": {
            **stats,
            "met_count": path_result.get("met_count", 0),
            "unmet_count": path_result.get("unmet_count", 0),
            "partially_met_count": path_result.get("partially_met_count", 0),
            "met_rate": path_result.get("met_rate", 0.0),
            "critical_path": critical_path,
            "critical_path_length": len(critical_path),
            "risky_clauses": risky_clauses,
            "parallel_groups_count": len(parallel_groups),
            "estimated_completion_time": completion_time,
        },
        "path_result": path_result,
        "topological_order": topo_order,
        "parallel_groups": parallel_groups,
        "validation": validation,
    }

    return result


@cli.command("init")
@click.argument("project_name")
@click.option("--output", type=click.Path(), default=".", help="输出目录")
@click.pass_context
def init_command(ctx, project_name: str, output: str):
    """初始化项目目录结构

    在指定目录下创建标准化的等级评审项目结构。
    """
    verbose = ctx.obj.get("verbose", False)
    base_dir = Path(output) / project_name

    if verbose:
        click.echo(f"创建项目目录: {base_dir}")

    # 创建目录结构
    dirs_to_create = [
        "standards",
        "hospitals",
        "reports",
        "reports/html",
        "reports/markdown",
        "data/examples",
    ]

    for d in dirs_to_create:
        dir_path = base_dir / d
        dir_path.mkdir(parents=True, exist_ok=True)
        if verbose:
            click.echo(f"  创建目录: {dir_path}")

    # 创建 .gitkeep 文件保持目录
    for d in dirs_to_create:
        gitkeep = base_dir / d / ".gitkeep"
        gitkeep.touch()

    # 创建 .env.example
    env_example = base_dir / ".env.example"
    env_example.write_text(
        "# LLM API 配置\n"
        "OPENAI_API_KEY=your_openai_api_key_here\n"
        "ANTHROPIC_API_KEY=your_anthropic_api_key_here\n"
        "GOOGLE_API_KEY=your_google_api_key_here\n"
        "\n"
        "# LLM 提供商: openai / anthropic / gemini / mock\n"
        "LLM_PROVIDER=mock\n"
        "\n"
        "# 输出详细日志\n"
        "VERBOSE=true\n",
        encoding="utf-8"
    )
    if verbose:
        click.echo(f"  创建文件: {env_example}")

    # 创建 config.yaml
    config_yaml = base_dir / "config.yaml"
    config_yaml.write_text(
        "# 等级评审达标路径推理器配置文件\n"
        "\n"
        "# LLM 配置\n"
        "llm:\n"
        "  provider: mock  # openai / anthropic / gemini / mock\n"
        "  api_key: \"\"\n"
        "  model: \"\"\n"
        "  base_url: \"\"\n"
        "  temperature: 0.7\n"
        "  max_tokens: 2048\n"
        "\n"
        "# 报告配置\n"
        "report_language: zh-CN\n"
        "report_detail_level: detailed\n"
        "\n"
        "# 调试模式\n"
        "debug: false\n"
        "dry_run: false\n"
        "verbose: false\n"
        "\n"
        "# 输出配置\n"
        "output_format: json\n",
        encoding="utf-8"
    )
    if verbose:
        click.echo(f"  创建文件: {config_yaml}")

    # 创建标准模板
    template = {
        "title": "三级综合医院评审标准",
        "version": "2023年版",
        "hospital_level": "三级甲等",
        "clauses": [
            {
                "id": "1.1",
                "name": "医院资质与基本条件",
                "level": "core",
                "parent_id": None,
                "prerequisites": [],
                "required_data_items": ["医疗机构执业许可证", "等级批复文件"],
                "compliance_condition": "医院具备合法的三级甲等医疗机构执业资质",
                "weight": 3.0,
                "category": "基础资质"
            }
        ]
    }
    std_file = base_dir / "standards" / "template.json"
    std_file.write_text(json.dumps(template, ensure_ascii=False, indent=2), encoding="utf-8")
    if verbose:
        click.echo(f"  创建文件: {std_file}")

    # 创建医院数据模板
    hospital_template = {
        "hospital_id": "H001",
        "hospital_name": "待自评医院",
        "assessment_date": "2024-01-01",
        "clauses": [
            {
                "clause_id": "1.1",
                "status": "unknown",
                "notes": ""
            }
        ],
        "data_quality_score": 1.0,
        "overall_notes": ""
    }
    hosp_file = base_dir / "hospitals" / "template.json"
    hosp_file.write_text(json.dumps(hospital_template, ensure_ascii=False, indent=2), encoding="utf-8")
    if verbose:
        click.echo(f"  创建文件: {hosp_file}")

    # 创建 README
    readme_content = f"""# {project_name}

等级评审达标路径规划项目

## 目录结构

- `standards/` - 评审标准文件
- `hospitals/` - 医院自评数据文件
- `reports/` - 生成的报告输出目录
- `data/` - 示例数据

## 快速开始

1. 准备评审标准文件（参考 `standards/template.json`）
2. 准备医院自评数据文件（参考 `hospitals/template.json`）
3. 执行分析:
   ```
   python -m src.cli analyze --standard standards/your_standard.json --hospital hospitals/your_hospital.json
   ```
"""
    readme_file = base_dir / "README.md"
    readme_file.write_text(readme_content, encoding="utf-8")
    if verbose:
        click.echo(f"  创建文件: {readme_file}")

    click.echo(f"✓ 项目 '{project_name}' 初始化完成: {base_dir}")


@cli.command("load-standard")
@click.argument("filepath", type=click.Path(exists=True))
@click.pass_context
def load_standard_command(ctx, filepath: str):
    """从文件加载评审标准

    支持 JSON 和 YAML 格式。
    """
    verbose = ctx.obj.get("verbose", False)
    try:
        parser = create_parser()
        doc = parser.load_from_file(filepath)
        clauses = parser.get_all_clauses()

        if verbose:
            click.echo(f"标准标题: {doc.title}")
            click.echo(f"标准版本: {doc.version}")
            click.echo(f"医院等级: {doc.hospital_level}")

        # 统计各级别条款（level 已是字符串值，因 use_enum_values=True）
        core = sum(1 for c in clauses if c.level == "core")
        basic = sum(1 for c in clauses if c.level == "basic")
        optional = sum(1 for c in clauses if c.level == "optional")

        click.echo(f"✓ 已加载 {len(clauses)} 条评审标准")
        click.echo(f"  - 核心条款: {core}")
        click.echo(f"  - 基本条款: {basic}")
        click.echo(f"  - 可选条款: {optional}")

        # 检查依赖
        deps_count = sum(len(c.prerequisites) for c in clauses)
        if deps_count > 0 and verbose:
            click.echo(f"  - 依赖关系: {deps_count} 条")

    except Exception as e:
        click.echo(f"加载失败: {e}", err=True)
        sys.exit(1)


@cli.command("load-hospital")
@click.argument("filepath", type=click.Path(exists=True))
@click.pass_context
def load_hospital_command(ctx, filepath: str):
    """从文件加载医院自评数据

    支持 JSON 和 YAML 格式。
    """
    verbose = ctx.obj.get("verbose", False)
    try:
        hospital = _load_hospital(filepath)

        if verbose:
            click.echo(f"医院编号: {hospital.hospital_id}")
            click.echo(f"医院名称: {hospital.hospital_name}")
            click.echo(f"自评日期: {hospital.assessment_date}")
            click.echo(f"数据质量评分: {hospital.data_quality_score:.2f}")

        # 统计各状态条款
        status_counts: Dict[str, int] = {}
        for ca in hospital.clauses:
            status = ca.status.value if hasattr(ca.status, 'value') else ca.status
            status_counts[status] = status_counts.get(status, 0) + 1

        click.echo(f"✓ 已加载 {len(hospital.clauses)} 条自评数据")
        for status, count in sorted(status_counts.items()):
            click.echo(f"  - {status}: {count}")

    except Exception as e:
        click.echo(f"加载失败: {e}", err=True)
        sys.exit(1)


@cli.command("analyze")
@click.option("--standard", required=True, type=click.Path(exists=True), help="评审标准文件路径")
@click.option("--hospital", required=True, type=click.Path(exists=True), help="医院自评数据文件路径")
@click.option("--output", type=click.Path(), default=None, help="输出目录路径")
@click.option("--format", "output_format", type=click.Choice(["json", "html", "markdown", "all"]), default="json", help="输出格式")
@click.option("--provider", type=click.Choice(["openai", "anthropic", "gemini", "mock", "auto"]), default=None, help="LLM 提供商")
@click.option("--dry-run", is_flag=True, help="Dry-run 模式：生成 prompt 但不调用真实 API")
@click.option("--constraint", type=str, default=None, help="资源约束，如 'deadline:30,concurrency:5'")
@click.option("--goal", type=click.Choice(["time", "risk", "cost", "multi"]), default="multi", help="优化目标")
@click.pass_context
def analyze_command(ctx, standard: str, hospital: str, output: Optional[str], output_format: str, provider: Optional[str], dry_run: bool, constraint: Optional[str], goal: str):
    """执行完整分析流程

    加载评审标准和医院自评数据，执行图推理分析，
    生成达标路径和可视化报告。
    """
    config = ctx.obj.get("config")
    verbose = config.verbose if config else ctx.obj.get("verbose", False)

    # CLI 参数覆盖配置
    if provider:
        config.llm.provider = provider if provider != "auto" else "mock"
    if dry_run:
        config.dry_run = True

    output_dir = Path(output) if output else Path.cwd()

    click.echo("=" * 50)
    click.echo("等级评审达标路径分析")
    click.echo("=" * 50)
    click.echo(f"标准文件: {standard}")
    click.echo(f"医院数据: {hospital}")
    click.echo(f"输出格式: {output_format}")
    click.echo(f"优化目标: {goal}")
    if constraint:
        click.echo(f"资源约束: {constraint}")
    if output:
        click.echo(f"输出目录: {output_dir}")
    click.echo(f"LLM 提供商: {config.llm.provider}")
    if config.dry_run:
        click.echo(f"模式: DRY-RUN（不调用真实 API）")
    click.echo("-" * 50)

    # Dry-run 模式检查
    if config.dry_run:
        click.echo("Dry-run 模式：仅生成 prompt，不调用真实 API")

    try:
        # 执行分析
        result = _run_analysis(standard, hospital, verbose)

        # 多目标优化
        constraints = _parse_constraint(constraint)
        if constraints or goal != "multi":
            # 解析条款级别和权重
            clause_levels = {}
            clause_weights = {}
            for node_id, node_data in result.get("path_result", {}).get("path_nodes", []):
                cid = node_data.get("clause_id")
                if cid:
                    clause_levels[cid] = node_data.get("level", "basic")
                    clause_weights[cid] = node_data.get("weight", 1.0)

            # 获取图表
            kg = create_graph()
            for clause in result.get("standard", {}).get("clauses", []):
                if isinstance(clause, dict):
                    kg.add_clause(
                        clause_id=clause.get("id"),
                        clause_data={
                            "name": clause.get("name", ""),
                            "level": clause.get("level", "basic"),
                            "weight": clause.get("weight", 1.0),
                        },
                        dependencies=clause.get("prerequisites", [])
                    )

            # 创建优化器
            hospital_data_dict = {
                "clauses": [
                    {"clause_id": n.get("clause_id"), "status": n.get("status")}
                    for n in result.get("path_result", {}).get("path_nodes", [])
                ]
            }

            optimizer = MultiObjectiveOptimizer(
                kg.graph,
                hospital_data_dict,
                clause_weights=clause_weights,
                clause_levels=clause_levels
            )

            # 执行优化
            goal_mapping = {
                "time": "time_minimize",
                "risk": "risk_minimize",
                "cost": "cost_minimize",
                "multi": "multi_objective"
            }
            opt_goal = goal_mapping.get(goal, "multi_objective")

            if opt_goal == "time_minimize":
                opt_result = optimizer.optimize_for_time(constraints)
            elif opt_goal == "risk_minimize":
                opt_result = optimizer.optimize_for_risk(constraints)
            elif opt_goal == "cost_minimize":
                opt_result = optimizer.optimize_for_cost(constraints)
            else:
                opt_result = optimizer.multi_objective_optimize(
                    weights={"time_minimize": 0.4, "risk_minimize": 0.3, "cost_minimize": 0.3},
                    constraints=constraints
                )

            # 敏感性分析
            leverage_points = optimizer.identify_leverage_points()

            # 评估替代路径
            alternative_paths = optimizer.evaluate_alternative_paths(constraints)

            # 将优化结果添加到 result
            result["optimization"] = {
                "goal": opt_goal,
                "constraints": constraints.__dict__ if constraints else None,
                "result": opt_result,
                "leverage_points": leverage_points[:10],  # 前10个高杠杆点
                "alternative_paths": alternative_paths
            }

            # 显示优化摘要
            click.echo("")
            click.echo("🎯 多目标优化结果:")
            click.echo(f"  优化目标: {opt_goal}")
            if constraints:
                if constraints.deadline:
                    click.echo(f"  时间截止约束: {constraints.deadline}")
                click.echo(f"  最大并发度: {constraints.max_concurrency}")

            if opt_result.get("optimized_plan"):
                plan = opt_result["optimized_plan"]
                click.echo(f"  优化后执行计划: {len(plan)} 个阶段")
                for i, group in enumerate(plan[:3], 1):
                    click.echo(f"    阶段{i}: {', '.join(group[:5])}")
                    if len(group) > 5:
                        click.echo(f"          ... 共 {len(group)} 项")

            if leverage_points:
                click.echo("")
                click.echo("📈 敏感性分析（投入产出比最高的条款）:")
                for i, lp in enumerate(leverage_points[:3], 1):
                    click.echo(f"  {i}. {lp['clause_id']}: 投入产出比={lp['leverage_ratio']:.2f}, 影响度={lp['total_impact']}")

            if alternative_paths:
                click.echo("")
                click.echo("🔄 替代达标路径对比:")
                for path_name, path_data in alternative_paths.get("paths", {}).items():
                    path_opt = path_data.get("plan", [])
                    click.echo(f"  {path_name}: {len(path_opt)} 个条款")

        # 显示摘要
        stats = result["statistics"]
        click.echo("")
        click.echo("📊 分析结果摘要:")
        click.echo(f"  医院: {result['hospital']['name']}")
        click.echo(f"  标准: {result['standard']['title']} ({result['standard']['version']})")
        click.echo(f"  总条款数: {stats['total_clauses']}")
        click.echo(f"  已达标: {stats['met_count']}")
        click.echo(f"  部分达标: {stats['partially_met_count']}")
        click.echo(f"  未达标: {stats['unmet_count']}")
        click.echo(f"  达标率: {stats['met_rate'] * 100:.1f}%")
        click.echo(f"  关键路径条款数: {len(stats['critical_path'])}")
        click.echo(f"  预计最短完成时间: {stats.get('estimated_completion_time', 0):.1f} 天")
        click.echo(f"  可并行处理组数: {stats['parallel_groups_count']}")

        # 关键路径
        if stats['critical_path']:
            click.echo("")
            click.echo("⚠️ 关键路径（必须优先完成）:")
            for cid in stats['critical_path'][:5]:
                # 找到条款名称
                node = next((n for n in result['path_result'].get('path_nodes', []) if n.get('clause_id') == cid), None)
                name = node.get('name', cid) if node else cid
                click.echo(f"  {cid}: {name}")
            if len(stats['critical_path']) > 5:
                click.echo(f"  ... 共 {len(stats['critical_path'])} 项")

        # 风险条款
        if stats.get('risky_clauses'):
            click.echo("")
            click.echo("⚠️ 风险条款（单点故障风险）:")
            for cid in stats['risky_clauses'][:5]:
                node = next((n for n in result['path_result'].get('path_nodes', []) if n.get('clause_id') == cid), None)
                name = node.get('name', cid) if node else cid
                click.echo(f"  {cid}: {name}")

        # 保存结果
        output_dir.mkdir(parents=True, exist_ok=True)

        if output_format in ("json", "all"):
            json_path = output_dir / "analysis_result.json"
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=2)
            click.echo("")
            click.echo(f"✓ JSON 结果已保存: {json_path}")

        if output_format in ("html", "all"):
            html_path = output_dir / "analysis_report.html"
            # 准备图数据
            kg = create_graph()
            for clause in result.get("standard", {}).get("clauses", []):
                pass  # 图数据已在 path_result 中

            # 生成 HTML
            html_result = generate_html_report(
                path_result=result["path_result"],
                graph_data=None,
                hospital_name=result["hospital"]["name"],
                output_path=str(html_path)
            )
            click.echo(f"✓ HTML 报告已保存: {html_path}")

        if output_format == "markdown":
            md_path = output_dir / "analysis_report.md"
            # 生成 Markdown 报告
            md_content = _generate_markdown_report(result)
            with open(md_path, "w", encoding="utf-8") as f:
                f.write(md_content)
            click.echo(f"✓ Markdown 报告已保存: {md_path}")

        click.echo("")
        click.echo("✓ 分析完成!")

    except Exception as e:
        click.echo(f"分析失败: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


def _generate_markdown_report(result: Dict[str, Any]) -> str:
    """生成 Markdown 格式的分析报告（使用专用模块）"""
    return gen_md_report(
        path_result=result.get("path_result", {}),
        hospital_info=result.get("hospital", {}),
        standard_info=result.get("standard", {}),
        parallel_groups=result.get("parallel_groups", []),
    )


@cli.command("visualize")
@click.option("--input", "input_path", required=True, type=click.Path(exists=True), help="分析结果 JSON 文件")
@click.option("--output", type=click.Path(), default=None, help="输出 HTML 文件路径")
@click.pass_context
def visualize_command(ctx, input_path: str, output: Optional[str]):
    """生成 HTML 可视化报告

    从分析结果 JSON 文件生成交互式 HTML 可视化页面。
    """
    verbose = ctx.obj.get("verbose", False)
    output_path = output or "visualization_report.html"

    if verbose:
        click.echo(f"加载分析结果: {input_path}")

    try:
        with open(input_path, "r", encoding="utf-8") as f:
            result = json.load(f)

        path_result = result.get("path_result", {})
        hospital_name = result.get("hospital", {}).get("name", "未知医院")

        click.echo(f"生成 HTML 可视化: {output_path}")
        generate_html_report(
            path_result=path_result,
            graph_data=None,
            hospital_name=hospital_name,
            output_path=output_path
        )

        click.echo(f"✓ 可视化报告已保存: {output_path}")

    except Exception as e:
        click.echo(f"可视化生成失败: {e}", err=True)
        sys.exit(1)


@cli.command("report")
@click.option("--input", "input_path", required=True, type=click.Path(exists=True), help="分析结果 JSON 文件")
@click.option("--output", type=click.Path(), default=None, help="输出报告文件路径")
@click.option("--format", "report_format", type=click.Choice(["markdown", "html", "llm"]), default="markdown", help="报告格式")
@click.option("--provider", type=click.Choice(["openai", "anthropic", "gemini", "mock", "auto"]), default=None, help="LLM 提供商")
@click.option("--dry-run", is_flag=True, help="Dry-run 模式：生成 prompt 但不调用真实 API")
@click.pass_context
def report_command(ctx, input_path: str, output: Optional[str], report_format: str, provider: Optional[str], dry_run: bool):
    """生成 LLM 叙事化报告

    生成通俗易懂的叙事化达标路径报告。
    - markdown: 生成 Markdown 格式报告
    - html: 生成 HTML 格式报告
    - llm: 调用 LLM API 生成叙事化报告（需配置 API key）
    """
    config = ctx.obj.get("config")
    verbose = config.verbose if config else ctx.obj.get("verbose", False)

    # CLI 参数覆盖配置
    effective_provider = provider if provider else (config.llm.provider if config else "mock")
    if effective_provider == "auto":
        effective_provider = "mock"

    is_dry_run = dry_run or (config.dry_run if config else False)

    output_path = output or f"report.{report_format}"

    if verbose:
        click.echo(f"加载分析结果: {input_path}")
        click.echo(f"LLM 提供商: {effective_provider}")
        if is_dry_run:
            click.echo(f"模式: DRY-RUN")

    try:
        with open(input_path, "r", encoding="utf-8") as f:
            result = json.load(f)

        if report_format == "markdown":
            md_content = _generate_markdown_report(result)
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(md_content)
            click.echo(f"✓ Markdown 报告已保存: {output_path}")

        elif report_format == "html":
            path_result = result.get("path_result", {})
            hospital_name = result.get("hospital", {}).get("name", "未知医院")
            generate_html_report(
                path_result=path_result,
                graph_data=None,
                hospital_name=hospital_name,
                output_path=output_path
            )
            click.echo(f"✓ HTML 报告已保存: {output_path}")

        elif report_format == "llm":
            click.echo(f"使用 {effective_provider} 生成 LLM 叙事化报告...")

            # Dry-run 模式
            if is_dry_run:
                click.echo("Dry-run 模式：不调用真实 API，仅输出提示词")
                click.echo("")
                click.echo("=== 将要生成的报告内容预览 ===")
                click.echo("(在真实运行时会调用 LLM API 生成完整报告)")
                click.echo("")
                # 生成示例 prompt 预览
                sample_prompt = (
                    f"以 {effective_provider} 提供商为例，"
                    f"基于分析结果生成叙事化达标路径报告..."
                )
                click.echo(f"Prompt 摘要: {sample_prompt}")
                click.echo("")
                click.echo(f"提示: 要生成完整报告，请移除 --dry-run 参数并配置有效的 API key")
                click.echo(f"✓ 报告已保存（dry-run 模式）: {output_path}")
                # 写入占位内容
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(f"# LLM 报告 (Dry-run 模式)\n\n")
                    f.write(f"提供商: {effective_provider}\n\n")
                    f.write("本报告为 dry-run 模式占位内容。\n")
                    f.write("移除 --dry-run 参数并配置有效的 API key 后可生成真实报告。\n")
                return

            # 创建 LLM Reporter
            reporter = create_reporter(provider=effective_provider)

            # 构建报告
            analysis_result = result.get("path_result", {})
            standard_data = result.get("standard", {})

            if verbose:
                click.echo("正在调用 LLM API...")

            report_content = reporter.build_report(
                analysis_result=analysis_result,
                standard_data=standard_data
            )

            with open(output_path, "w", encoding="utf-8") as f:
                f.write(report_content)

            click.echo(f"✓ LLM 报告已保存: {output_path}")

    except Exception as e:
        click.echo(f"报告生成失败: {e}", err=True)
        if verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


@cli.command("validate-api-keys")
@click.pass_context
def validate_api_keys_command(ctx):
    """验证 API Key 配置

    检查配置的 LLM API key 是否有效。
    """
    config = ctx.obj.get("config")
    verbose = config.verbose if config else False

    if config is None:
        loader = ConfigLoader()
        config = loader.get_config()

    validator = APIKeyValidator(config)
    is_valid = validator.print_validation_result()

    if verbose and is_valid:
        print_config_info(config)

    if is_valid:
        click.echo("✓ API Key 验证通过")
        sys.exit(0)
    else:
        click.echo("✗ API Key 验证失败")
        sys.exit(1)


def main():
    """CLI 主入口"""
    cli(obj={})


if __name__ == "__main__":
    main()
