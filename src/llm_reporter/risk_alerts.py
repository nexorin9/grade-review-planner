"""风险告警生成器

调用 LLM 生成风险条款的告警说明。
"""

from typing import Dict, Any, Optional, List

from .client import LLMClient
from .templates import TemplateManager
from .summary import PRIORITY_DISPLAY


class RiskAlertsGenerator:
    """风险告警生成器"""

    # 默认风险类型描述
    DEFAULT_RISK_TYPES = {
        "critical": "关键路径风险",
        "high_dependency": "高依赖风险",
        "bottleneck": "瓶颈风险",
        "deadline": "时间紧迫风险"
    }

    # 默认影响范围描述
    DEFAULT_IMPACT_RANGE = {
        "critical": "影响整体达标时间",
        "high_dependency": "影响多个下游条款",
        "bottleneck": "阻塞后续条款",
        "deadline": "缩短可用时间窗口"
    }

    def __init__(
        self,
        client: LLMClient,
        template_manager: Optional[TemplateManager] = None
    ):
        """初始化风险告警生成器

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
        risky_clauses = analysis_result.get("risky_clauses", [])

        if not risky_clauses:
            # 如果没有明确的风险条款，从关键路径提取
            risky_clauses = analysis_result.get("critical_path", [])

        # 构建条款名称映射
        clause_names = {}
        clause_info = {}
        for node in path_nodes:
            clause_id = node.get("clause_id", "")
            clause_names[clause_id] = node.get("name", clause_id)
            clause_info[clause_id] = node

        # 生成风险类型和影响范围
        risk_types = {}
        impact_range = {}
        risk_reasons = {}
        mitigations = {}

        for clause_id in risky_clauses:
            info = clause_info.get(clause_id, {})

            # 判断风险类型
            if info.get("is_critical"):
                risk_types[clause_id] = self.DEFAULT_RISK_TYPES["critical"]
                impact_range[clause_id] = self.DEFAULT_IMPACT_RANGE["critical"]
            elif info.get("dependents_count", 0) >= 3:
                risk_types[clause_id] = self.DEFAULT_RISK_TYPES["high_dependency"]
                impact_range[clause_id] = self.DEFAULT_IMPACT_RANGE["high_dependency"]
            elif info.get("slack", 0) < 5:
                risk_types[clause_id] = self.DEFAULT_RISK_TYPES["deadline"]
                impact_range[clause_id] = self.DEFAULT_IMPACT_RANGE["deadline"]
            else:
                risk_types[clause_id] = self.DEFAULT_RISK_TYPES.get(
                    "bottleneck", "一般风险"
                )
                impact_range[clause_id] = self.DEFAULT_IMPACT_RANGE.get(
                    "bottleneck", "需关注"
                )

            # 生成风险原因
            reasons = []
            if info.get("status") == "unmet":
                reasons.append("当前状态为未达标")
            if info.get("is_critical"):
                reasons.append("位于关键路径上")
            if info.get("dependents_count", 0) >= 3:
                reasons.append(f"被{info.get('dependents_count')}个条款依赖")
            if info.get("weight", 1) >= 3:
                reasons.append("工作量较大")

            risk_reasons[clause_id] = "；".join(reasons) if reasons else "综合风险因素"

            # 生成缓解措施建议
            mitigations[clause_id] = self._generate_mitigation(clause_id, info)

        return {
            "hospital_name": hospital_data.get("hospital_name", "未知医院"),
            "assessment_date": hospital_data.get("assessment_date", "未知"),
            "risky_clauses": risky_clauses,
            "clause_names": clause_names,
            "risk_types": risk_types,
            "impact_range": impact_range,
            "risk_reasons": risk_reasons,
            "mitigations": mitigations
        }

    def _generate_mitigation(self, clause_id: str, info: Dict[str, Any]) -> str:
        """生成缓解措施建议"""
        suggestions = []

        level = info.get("level", "basic")
        status = info.get("status", "unknown")
        weight = info.get("weight", 1.0)

        if level == "core":
            suggestions.append("核心条款，建议优先安排资源")

        if status == "unmet":
            suggestions.append("需尽快制定达标计划")

        if weight >= 3:
            suggestions.append("该条款工作量较大，建议预留充足时间")

        if info.get("prerequisites"):
            prereqs = info.get("prerequisites", [])
            suggestions.append(f"注意先完成前置条款：{', '.join(prereqs[:3])}")

        if not suggestions:
            suggestions.append("建议尽快评估并制定完成计划")

        return "；".join(suggestions)

    def generate(self, analysis_result: Dict[str, Any], **kwargs) -> str:
        """生成风险告警

        Args:
            analysis_result: 分析结果
            **kwargs: 传递给 LLM 的额外参数

        Returns:
            生成的风险告警文本
        """
        context = self._prepare_context(analysis_result)

        if not context["risky_clauses"]:
            return "## 风险评估\n\n当前未发现高风险条款，医院达标形势良好。"

        prompt = self.template_manager.render_risk_alerts(context)
        return self.client.generate(prompt, **kwargs)


def create_risk_alerts_generator(
    client: Optional[LLMClient] = None,
    **kwargs
) -> RiskAlertsGenerator:
    """创建风险告警生成器的便捷函数"""
    if client is None:
        from .client import create_auto_client
        client = create_auto_client()

    return RiskAlertsGenerator(client, **kwargs)