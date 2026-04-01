"""LLM 提示词模板管理

使用 Jinja2 模板管理提示词，支持自定义模板。
"""

import os
from typing import Dict, Any, Optional
from jinja2 import Template, Environment, FileSystemLoader, select_autoescape


# 默认模板（当模板文件不存在时使用）
DEFAULT_TEMPLATES = {
    "summary": """# 医院等级评审达标状态总结

## 医院信息
- 医院名称：{{ hospital_name }}
- 评审类型：{{ hospital_level }}
- 自评日期：{{ assessment_date }}

## 达标概况
- 总条款数：{{ total_clauses }}
- 已达标：{{ met_count }} 条 ({{ met_rate }})
- 未达标：{{ unmet_count }} 条
- 数据完成度：{{ completion_rate }}

## 达标状态详情
{% for node in path_nodes %}
- [{{ node.clause_id }}] {{ node.name }} ({{ node.level_display }})
  状态：{{ node.status_display }} | 优先级：{{ node.priority }}
  {% if node.status != 'met' %}推荐行动：{{ node.recommendation }}{% endif %}
{% endfor %}

## 总体评价
请用通俗易懂的语言总结该医院当前的整体达标状态，重点关注：
1. 整体达标形势（乐观/一般/严峻）
2. 核心优势和薄弱环节
3. 与达标目标的差距

请用医院管理者能够理解的语言撰写，避免过多专业术语。""",

    "gap_analysis": """# 医院等级评审差距分析

## 医院信息
- 医院名称：{{ hospital_name }}
- 自评日期：{{ assessment_date }}

## 未达标条款清单
{% for clause in unmet_clauses %}
### {{ loop.index }}. {{ clause.clause_id }} - {{ clause.name }}
- 级别：{{ clause.level_display }}
- 当前状态：{{ clause.status_display }}
- 达标条件：{{ clause.compliance_condition }}
{% if clause.notes %}
- 自评备注：{{ clause.notes }}
{% endif %}
{% if clause.prerequisites %}
- 前置条款：{{ clause.prerequisites|join(', ') }}
{% endif %}
- 推荐行动：{{ clause.recommendation }}
{% endfor %}

## 差距分析任务
请分析上述未达标条款的差距原因，包括：
1. **共性问题**：这些条款未达标的共同原因是什么？
2. **关键瓶颈**：哪些条款是达标的关键障碍？
3. **资源需求**：弥补这些差距大致需要哪些方面的努力？
4. **改进建议**：按优先级排序的改进建议。

请用医院管理者能够理解的语言撰写，突出重点、简明扼要。""",

    "path_recommendation": """# 达标路径推荐

## 医院信息
- 医院名称：{{ hospital_name }}
- 目标等级：{{ hospital_level }}

## 当前达标状态
- 已达标：{{ met_count }} 条
- 未达标：{{ unmet_count }} 条
- 达标率：{{ met_rate }}

## 关键路径条款（必须优先完成）
{% for clause_id in critical_path %}
- {{ clause_id }}: {{ clause_names.get(clause_id, clause_id) }}
{% endfor %}

## 执行计划（按批次）
{% for batch in execution_plan %}
### 第 {{ loop.index }} 批（可并行处理）
{% for clause_id in batch %}
- {{ clause_id }}: {{ clause_names.get(clause_id, clause_id) }}
  {% if priorities.get(clause_id) %}优先级：{{ priorities.get(clause_id) }}{% endif %}
{% endfor %}
{% endfor %}

## 预计完成时间
- 乐观估计：{{ estimated_time.optimistic }} 工作日
- 最可能：{{ estimated_time.most_likely }} 工作日
- 保守估计：{{ estimated_time.pessimistic }} 工作日

## 路径推荐任务
请基于上述执行计划，生成最优达标路径推荐：
1. **核心策略**：完成达标的核心思路是什么？
2. **优先级解读**：为什么要按这个顺序完成？
3. **并行机会**：哪些条款可以同时进行以节省时间？
4. **风险提示**：执行过程中需要特别注意什么？

请用医院管理者能够理解的语言，重点说明"为什么要按这个顺序做"和"这样做的好处"。""",

    "risk_alerts": """# 风险告警报告

## 医院信息
- 医院名称：{{ hospital_name }}
- 评审日期：{{ assessment_date }}

## 风险条款清单
{% for clause_id in risky_clauses %}
### {{ loop.index }}. {{ clause_id }} - {{ clause_names.get(clause_id, clause_id) }}
- 风险类型：{{ risk_types.get(clause_id, '关键路径风险') }}
- 影响范围：{{ impact_range.get(clause_id, '影响整体达标时间') }}
{% if risk_reasons.get(clause_id) %}
- 风险原因：{{ risk_reasons.get(clause_id) }}
{% endif %}
{% if mitigations.get(clause_id) %}
- 缓解措施：{{ mitigations.get(clause_id) }}
{% endif %}
{% endfor %}

## 风险分析任务
请对上述风险条款进行深入分析：
1. **整体风险评估**：医院当前面临的最大风险是什么？
2. **连锁风险**：某些条款的延迟会如何影响其他条款？
3. **时间风险**：如果关键路径上的条款延期，整体计划会受到多大影响？
4. **缓解建议**：针对每类风险的具体缓解建议。

请用医院管理者能够理解的语言，强调"如果不处理会怎样"和"如何避免最坏情况"。"""
}


class TemplateManager:
    """提示词模板管理器"""

    def __init__(self, template_dir: Optional[str] = None):
        """初始化模板管理器

        Args:
            template_dir: 模板文件目录路径
        """
        self.template_dir = template_dir
        self.env = None

        if template_dir and os.path.exists(template_dir):
            self.env = Environment(
                loader=FileSystemLoader(template_dir),
                autoescape=select_autoescape(['html', 'xml'])
            )

    def get_template(self, name: str) -> Template:
        """获取模板

        Args:
            name: 模板名称（如 "summary", "gap_analysis"）

        Returns:
            Jinja2 Template 对象
        """
        if self.env:
            try:
                return self.env.get_template(f"{name}.j2")
            except Exception:
                pass

        # 回退到默认模板
        if name in DEFAULT_TEMPLATES:
            return Template(DEFAULT_TEMPLATES[name])

        raise ValueError(f"未找到模板: {name}")

    def render(self, name: str, context: Dict[str, Any]) -> str:
        """渲染模板

        Args:
            name: 模板名称
            context: 渲染上下文

        Returns:
            渲染后的字符串
        """
        template = self.get_template(name)
        return template.render(**context)

    def render_summary(self, context: Dict[str, Any]) -> str:
        """渲染状态总结模板"""
        return self.render("summary", context)

    def render_gap_analysis(self, context: Dict[str, Any]) -> str:
        """渲染差距分析模板"""
        return self.render("gap_analysis", context)

    def render_path_recommendation(self, context: Dict[str, Any]) -> str:
        """渲染路径推荐模板"""
        return self.render("path_recommendation", context)

    def render_risk_alerts(self, context: Dict[str, Any]) -> str:
        """渲染风险告警模板"""
        return self.render("risk_alerts", context)

    @staticmethod
    def create_default_context() -> Dict[str, Any]:
        """创建默认上下文（用于测试）"""
        return {
            "hospital_name": "测试医院",
            "hospital_level": "三级甲等",
            "assessment_date": "2024-01-01",
            "total_clauses": 50,
            "met_count": 30,
            "unmet_count": 20,
            "met_rate": "60%",
            "completion_rate": "80%",
            "path_nodes": [],
            "unmet_clauses": [],
            "critical_path": [],
            "execution_plan": [],
            "clause_names": {},
            "priorities": {},
            "estimated_time": {
                "optimistic": 30,
                "most_likely": 45,
                "pessimistic": 60
            },
            "risky_clauses": [],
            "risk_types": {},
            "impact_range": {},
            "risk_reasons": {},
            "mitigations": {}
        }


def create_template_manager(
    template_dir: Optional[str] = None,
    templates: Optional[Dict[str, str]] = None
) -> TemplateManager:
    """创建模板管理器的便捷函数

    Args:
        template_dir: 模板目录
        templates: 自定义模板字典

    Returns:
        TemplateManager 实例
    """
    manager = TemplateManager(template_dir)

    if templates:
        # 合并自定义模板
        DEFAULT_TEMPLATES.update(templates)

    return manager