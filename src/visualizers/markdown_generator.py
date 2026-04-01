"""Markdown 报告生成器

将达标路径分析结果生成为 Markdown 格式的报告，
便于医院内部传阅、打印和存档。
"""

from typing import Dict, List, Any, Optional
from datetime import datetime


class MarkdownReportGenerator:
    """Markdown 报告生成器

    将达标路径分析结果转换为结构化的 Markdown 报告。
    包含执行摘要、达标状态、关键路径、风险告警、推荐行动等章节。
    """

    def __init__(
        self,
        path_result: Dict[str, Any],
        hospital_info: Optional[Dict[str, Any]] = None,
        standard_info: Optional[Dict[str, Any]] = None,
        parallel_groups: Optional[List[List[str]]] = None,
    ):
        """初始化 Markdown 报告生成器

        Args:
            path_result: 达标路径分析结果（来自 PathGenerator.generate_path()）
            hospital_info: 医院信息字典 {id, name, assessment_date, data_quality_score}
            standard_info: 评审标准信息字典 {title, version, hospital_level}
            parallel_groups: 并行处理组列表
        """
        self.path_result = path_result
        self.hospital_info = hospital_info or {}
        self.standard_info = standard_info or {}
        self.parallel_groups = parallel_groups or []

    def generate(self) -> str:
        """生成完整的 Markdown 报告

        Returns:
            Markdown 格式的报告字符串
        """
        sections = []

        # 1. 标题和基本信息
        sections.append(self._generate_header())

        # 2. 执行摘要
        sections.append(self._generate_executive_summary())

        # 3. 达标状态总览
        sections.append(self._generate_compliance_overview())

        # 4. 关键路径
        sections.append(self._generate_critical_path())

        # 5. 未达标条款（按优先级）
        sections.append(self._generate_unmet_clauses())

        # 6. 风险条款
        sections.append(self._generate_risky_clauses())

        # 7. 推荐行动
        sections.append(self._generate_recommendations())

        # 8. 并行处理建议
        sections.append(self._generate_parallel_suggestions())

        # 9. 时间线估算
        sections.append(self._generate_timeline())

        # 10. 页脚
        sections.append(self._generate_footer())

        return "\n\n".join(sections)

    def _generate_header(self) -> str:
        """生成报告标题和基本信息"""
        hospital_name = self.hospital_info.get("name", "未知医院")
        standard_title = self.standard_info.get("title", "未知评审标准")
        standard_version = self.standard_info.get("version", "")
        hospital_level = self.standard_info.get("hospital_level", "")
        assessment_date = self.hospital_info.get("assessment_date", datetime.now().strftime("%Y-%m-%d"))

        lines = [
            f"# {hospital_name} 等级评审达标路径分析报告",
            "",
            f"**评审标准**: {standard_title} {standard_version}",
            f"**医院等级**: {hospital_level}",
            f"**自评日期**: {assessment_date}",
            f"**报告生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        ]
        return "\n".join(lines)

    def _generate_executive_summary(self) -> str:
        """生成执行摘要"""
        stats = self.path_result.get("statistics", self.path_result)
        met_rate = stats.get("met_rate", 0.0) * 100
        total = stats.get("total_clauses", 0)
        met = stats.get("met_count", 0)
        unmet = stats.get("unmet_count", 0)
        partially_met = stats.get("partially_met_count", 0)

        # 判断达标形势
        if met_rate >= 90:
            assessment = "🏆 优秀 - 距离达标仅一步之遥"
        elif met_rate >= 70:
            assessment = "📈 良好 - 需继续努力完善"
        elif met_rate >= 50:
            assessment = "⚠️ 一般 - 需加大工作力度"
        else:
            assessment = "🚨 紧迫 - 需立即行动"

        lines = [
            "## 📋 执行摘要",
            "",
            f"本报告基于对医院等级评审达标情况的全面分析，提供了清晰的差距识别和行动路线图。",
            "",
            f"**整体评估**: {assessment}",
            "",
            f"**达标率**: {met_rate:.1f}% ({met}/{total} 条)",
            "",
            "### 达标情况一览",
            "",
            "| 状态 | 数量 | 占比 |",
            "|------|------|------|",
            f"| ✅ 已达标 | {met} | {met/total*100:.1f}% |" if total > 0 else "| ✅ 已达标 | 0 | 0% |",
            f"| ⚠️ 部分达标 | {partially_met} | {partially_met/total*100:.1f}% |" if total > 0 else "| ⚠️ 部分达标 | 0 | 0% |",
            f"| ❌ 未达标 | {unmet} | {unmet/total*100:.1f}% |" if total > 0 else "| ❌ 未达标 | 0 | 0% |",
        ]
        return "\n".join(lines)

    def _generate_compliance_overview(self) -> str:
        """生成达标状态总览表格"""
        stats = self.path_result.get("statistics", self.path_result)
        path_result = self.path_result

        critical_path = stats.get("critical_path", [])
        if not critical_path and "cpm_analysis" in path_result:
            critical_path = path_result.get("cpm_analysis", {}).get("critical_path", [])

        estimated_time = stats.get("estimated_completion_time", 0)
        if isinstance(estimated_time, dict):
            estimated_time = estimated_time.get("expected", 0)

        parallel_count = len(self.parallel_groups) if self.parallel_groups else stats.get("parallel_groups_count", 0)

        lines = [
            "## 📊 达标状态详情",
            "",
            "| 指标 | 数值 | 说明 |",
            "|------|------|------|",
            f"| 总条款数 | {stats.get('total_clauses', 0)} | 评审标准包含的所有条款 |",
            f"| 关键路径条款数 | {len(critical_path)} | 必须优先完成 |",
            f"| 预计完成时间 | {estimated_time:.1f} 天 | 最短完成时间估算 |",
            f"| 可并行处理组数 | {parallel_count} | 可同时开展的工作组 |",
            f"| 剩余工作量 | {stats.get('remaining_work', 0):.1f} | 待完成的加权工作量 |",
        ]

        # 添加时间估算
        if isinstance(stats.get("estimated_completion_time"), dict):
            time_est = stats["estimated_completion_time"]
            lines.extend([
                "",
                "### 预计完成时间估算",
                "",
                f"- **乐观估计**: {time_est.get('optimistic', 0):.1f} 天",
                f"- **最可能估计**: {time_est.get('most_likely', 0):.1f} 天",
                f"- **保守估计**: {time_est.get('pessimistic', 0):.1f} 天",
            ])

        return "\n".join(lines)

    def _generate_critical_path(self) -> str:
        """生成关键路径章节"""
        stats = self.path_result.get("statistics", self.path_result)
        path_result = self.path_result

        critical_path = stats.get("critical_path", [])
        if not critical_path:
            critical_path = path_result.get("cpm_analysis", {}).get("critical_path", [])
        if not critical_path:
            critical_path = path_result.get("critical_path", [])

        if not critical_path:
            return "## ⚠️ 关键路径\n\n暂无可用的关键路径数据。\n"

        path_nodes = path_result.get("path_nodes", [])

        lines = [
            "## ⚠️ 关键路径（必须优先完成）",
            "",
            "关键路径是影响整体达标时间的最长依赖链。一旦关键路径上的条款延迟，整个项目都将延期。",
            "",
        ]

        for i, cid in enumerate(critical_path, 1):
            node = next((n for n in path_nodes if n.get("clause_id") == cid), None)
            name = node.get("name", "未知条款") if node else cid
            level = node.get("level", "") if node else ""
            level_badge = self._format_level_badge(level)

            status = node.get("status", "unknown") if node else "unknown"
            status_text = self._format_status_text(status)

            lines.append(f"{i}. **{cid}** {level_badge} {name}")
            lines.append(f"   - 状态: {status_text}")

        lines.append("")
        lines.append("> 💡 **建议**: 优先配置资源确保关键路径条款按计划完成，同时关注其前置条款的准备情况。")

        return "\n".join(lines)

    def _generate_unmet_clauses(self) -> str:
        """生成未达标条款章节（按优先级排序）"""
        path_result = self.path_result
        path_nodes = path_result.get("path_nodes", [])

        # 筛选未达标条款
        unmet_nodes = [
            n for n in path_nodes
            if n.get("status") in ("unmet", "partially_met")
        ]

        if not unmet_nodes:
            return "## 📋 未达标条款\n\n🎉 所有条款均已达标！\n"

        # 按优先级分组
        priority_groups: Dict[str, List] = {
            "critical": [],
            "high": [],
            "medium": [],
            "low": [],
        }

        priority_labels = {
            "critical": "🔴 紧急",
            "high": "🟠 高优先级",
            "medium": "🟡 中优先级",
            "low": "🟢 低优先级",
        }

        for node in unmet_nodes:
            priority = node.get("priority", "low")
            priority_groups.get(priority, priority_groups["low"]).append(node)

        lines = [
            "## 📋 未达标条款（按优先级排序）",
            "",
            "以下条款尚未达标，需要尽快完善。",
            "",
        ]

        # 添加表格
        lines.append("| 优先级 | 条款编号 | 条款名称 | 级别 | 状态 | 推荐行动 |")
        lines.append("|--------|----------|----------|------|------|----------|")

        for priority in ["critical", "high", "medium", "low"]:
            nodes = priority_groups.get(priority, [])
            if not nodes:
                continue

            lines.append(f"| **{priority_labels[priority]}** | | | | | |")

            for node in nodes[:10]:  # 每个优先级最多显示10条
                cid = node.get("clause_id", "")
                name = node.get("name", "")
                level = node.get("level", "")
                level_badge = self._format_level_short(level)
                status = node.get("status", "unknown")
                status_text = self._format_status_text(status)
                rec = node.get("recommendation", "")

                # 截断过长的推荐文字
                if len(rec) > 50:
                    rec = rec[:47] + "..."

                lines.append(f"| | {cid} | {name} | {level_badge} | {status_text} | {rec} |")

            if len(nodes) > 10:
                lines.append(f"| | ... | ... | 共 {len(nodes)} 条 | | (其余条款详见完整报告) |")

        lines.append("")
        lines.append(f"_📌 共计 {len(unmet_nodes)} 条条款未达标，其中关键/高优先级 {len(priority_groups.get('critical', []) + priority_groups.get('high', []))} 条_")

        return "\n".join(lines)

    def _generate_risky_clauses(self) -> str:
        """生成风险条款章节"""
        stats = self.path_result.get("statistics", self.path_result)
        path_result = self.path_result

        risky = stats.get("risky_clauses", [])
        if not risky:
            risky = stats.get("critical_path", [])
        if not risky:
            risky = path_result.get("critical_path", [])

        if not risky:
            return "## 🔴 风险条款\n\n暂无可识别的风险条款。\n"

        path_nodes = path_result.get("path_nodes", [])

        lines = [
            "## 🔴 风险条款（单点故障风险）",
            "",
            "以下条款位于关键路径或依赖链关键节点，若未能按时完成将直接影响整体达标进度。",
            "",
        ]

        for cid in risky:
            node = next((n for n in path_nodes if n.get("clause_id") == cid), None)
            name = node.get("name", "未知条款") if node else cid

            slack = 0.0
            if "cpm_analysis" in path_result:
                slack = path_result["cpm_analysis"].get("slack", {}).get(cid, 0.0)

            lines.append(f"- **{cid}**: {name} (浮动时间: {slack:.1f} 天)")

        lines.append("")
        lines.append("> ⚠️ **注意**: 风险条款需要重点监控，确保资源充足、及时解决问题。")

        return "\n".join(lines)

    def _generate_recommendations(self) -> str:
        """生成推荐行动章节"""
        path_result = self.path_result
        path_nodes = path_result.get("path_nodes", [])

        # 获取高优先级未达标条款的推荐
        high_priority = [
            n for n in path_nodes
            if n.get("priority") in ("critical", "high") and n.get("status") != "met"
        ]

        if not high_priority:
            return "## 💡 推荐行动\n\n🎉 暂无紧急推荐行动，请继续保持当前工作状态。\n"

        lines = [
            "## 💡 推荐行动",
            "",
            "基于分析结果，建议按以下优先级开展整改工作：",
            "",
        ]

        for i, node in enumerate(high_priority[:5], 1):
            cid = node.get("clause_id", "")
            name = node.get("name", "")
            level = node.get("level", "")
            level_name = {"core": "核心条款", "basic": "基本条款", "optional": "可选条款"}.get(level, "条款")
            rec = node.get("recommendation", "")

            lines.append(f"{i}. **{level_name} {cid} - {name}**")
            lines.append(f"   - 推荐: {rec}")

        if len(high_priority) > 5:
            lines.append("")
            lines.append(f"_📌 其余 {len(high_priority) - 5} 条高优先级建议详见完整分析结果_")

        return "\n".join(lines)

    def _generate_parallel_suggestions(self) -> str:
        """生成并行处理建议章节"""
        if not self.parallel_groups:
            return "## 🔧 并行处理建议\n\n暂无并行处理组数据。\n"

        lines = [
            "## 🔧 并行处理建议",
            "",
            "以下条款组可以并行处理，有助于缩短整体达标时间：",
            "",
        ]

        for i, group in enumerate(self.parallel_groups[:5], 1):
            lines.append(f"**第 {i} 批（可并行）**: {', '.join(group)}")

        if len(self.parallel_groups) > 5:
            lines.append(f"")
            lines.append(f"_📌 共 {len(self.parallel_groups)} 批可并行任务_")

        lines.append("")
        lines.append("> 💡 **建议**: 在资源允许的情况下，同一批次中的条款可分配给不同团队并行推进。")

        return "\n".join(lines)

    def _generate_timeline(self) -> str:
        """生成时间线估算章节"""
        path_result = self.path_result
        stats = self.path_result.get("statistics", path_result)

        estimated_time = stats.get("estimated_completion_time", 0)
        if isinstance(estimated_time, dict):
            time_est = estimated_time
        else:
            time_est = {
                "optimistic": estimated_time * 0.8,
                "most_likely": estimated_time,
                "pessimistic": estimated_time * 1.5,
                "expected": estimated_time,
            }

        # 获取层级信息
        parallel_groups = self.parallel_groups or stats.get("parallel_groups", [])

        lines = [
            "## 📅 时间线估算",
            "",
            "基于条款依赖关系和工作量估算，预计达标时间如下：",
            "",
        ]

        # 简化甘特图风格展示
        if parallel_groups:
            lines.append("### 达标路线图")
            lines.append("")

            for i, group in enumerate(parallel_groups[:6], 1):
                group_str = ", ".join(group[:6])
                if len(group) > 6:
                    group_str += f" ... (+{len(group) - 6})"
                lines.append(f"**阶段 {i}**: {group_str}")

            if len(parallel_groups) > 6:
                lines.append(f"**后续阶段**: ... (+{len(parallel_groups) - 6} 个阶段)")

        lines.append("")
        lines.append("### 预计时间")
        lines.append("")
        lines.append(f"- 🚀 乐观情况: **{time_est.get('optimistic', 0):.1f} 天**")
        lines.append(f"- 📊 一般情况: **{time_est.get('most_likely', 0):.1f} 天**")
        lines.append(f"- 🐢 保守情况: **{time_est.get('pessimistic', 0):.1f} 天**")

        return "\n".join(lines)

    def _generate_footer(self) -> str:
        """生成报告页脚"""
        return """---

_本报告由 **等级评审达标路径推理器** 自动生成_

> 💡 提示: 本报告仅供参考，实际达标情况请以官方评审结果为准。建议定期更新自评数据以获得更准确的分析结果。
"""

    def _format_level_badge(self, level: str) -> str:
        """格式化级别徽章"""
        badges = {
            "core": "⭐ 核心",
            "basic": "📋 基本",
            "optional": "📄 可选",
        }
        return badges.get(level, level)

    def _format_level_short(self, level: str) -> str:
        """格式化级别简写"""
        badges = {
            "core": "⭐核心",
            "basic": "📋基本",
            "optional": "📄可选",
        }
        return badges.get(level, level)

    def _format_status_text(self, status: str) -> str:
        """格式化状态文本"""
        status_map = {
            "met": "✅ 已达标",
            "partially_met": "⚠️ 部分达标",
            "unmet": "❌ 未达标",
            "unknown": "❓ 未评估",
        }
        return status_map.get(status, status)

    def _format_priority_badge(self, priority: str) -> str:
        """格式化优先级徽章"""
        badges = {
            "critical": "🔴 紧急",
            "high": "🟠 高",
            "medium": "🟡 中",
            "low": "🟢 低",
        }
        return badges.get(priority, priority)


def generate_markdown_report(
    path_result: Dict[str, Any],
    hospital_info: Optional[Dict[str, Any]] = None,
    standard_info: Optional[Dict[str, Any]] = None,
    parallel_groups: Optional[List[List[str]]] = None,
) -> str:
    """生成 Markdown 报告的便捷函数

    Args:
        path_result: 达标路径分析结果
        hospital_info: 医院信息
        standard_info: 评审标准信息
        parallel_groups: 并行处理组

    Returns:
        Markdown 格式的报告字符串
    """
    generator = MarkdownReportGenerator(
        path_result=path_result,
        hospital_info=hospital_info,
        standard_info=standard_info,
        parallel_groups=parallel_groups,
    )
    return generator.generate()


def save_markdown_report(
    path_result: Dict[str, Any],
    output_path: str,
    hospital_info: Optional[Dict[str, Any]] = None,
    standard_info: Optional[Dict[str, Any]] = None,
    parallel_groups: Optional[List[List[str]]] = None,
) -> None:
    """生成并保存 Markdown 报告到文件

    Args:
        path_result: 达标路径分析结果
        output_path: 输出文件路径
        hospital_info: 医院信息
        standard_info: 评审标准信息
        parallel_groups: 并行处理组
    """
    content = generate_markdown_report(
        path_result=path_result,
        hospital_info=hospital_info,
        standard_info=standard_info,
        parallel_groups=parallel_groups,
    )
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)
