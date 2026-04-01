"""HTML 可视化生成器

将达标路径分析结果生成为交互式 HTML 页面，
使用 D3.js 绘制依赖关系图、关键路径高亮、甘特图等。
"""

import json
from typing import Dict, List, Any, Optional
from pathlib import Path
import os


class HTMLVisualizer:
    """HTML 可视化生成器

    将达标路径分析结果转换为交互式 HTML 页面。
    包含依赖关系图、关键路径高亮、风险条款标记、甘特图等功能。
    支持使用模板文件或动态生成 HTML。
    """

    def __init__(
        self,
        path_result: Dict[str, Any],
        graph_data: Optional[Dict[str, Any]] = None,
        hospital_name: str = "示例医院",
        template_path: Optional[str] = None
    ):
        """初始化 HTML 可视化生成器

        Args:
            path_result: 达标路径分析结果（来自 PathGenerator.generate_path()）
            graph_data: 知识图谱数据（包含 nodes 和 edges）
            hospital_name: 医院名称
            template_path: 模板文件路径（可选）
        """
        self.path_result = path_result
        self.graph_data = graph_data
        self.hospital_name = hospital_name

        # 尝试查找模板文件
        if template_path is None:
            # 尝试多个可能的模板路径
            possible_paths = [
                Path(__file__).parent.parent / "templates" / "report_template.html",
                Path("templates") / "report_template.html",
                Path("../templates/report_template.html"),
            ]
            for p in possible_paths:
                if p.exists():
                    template_path = str(p)
                    break

        self.template_path = template_path

    def generate(self) -> str:
        """生成完整的 HTML 页面

        Returns:
            HTML 字符串
        """
        # 如果有模板文件，使用模板生成
        if self.template_path and os.path.exists(self.template_path):
            return self._generate_from_template()

        # 否则使用内置的 HTML 生成
        nodes = self._prepare_nodes()
        links = self._prepare_links()
        gantt_data = self._prepare_gantt_data()
        return self._generate_html(nodes, links, gantt_data)

    def _generate_from_template(self) -> str:
        """从模板文件生成 HTML

        Returns:
            HTML 字符串
        """
        # 准备数据
        nodes = self._prepare_nodes()
        links = self._prepare_links()
        gantt_data = self._prepare_gantt_data()

        # 统计信息
        total_clauses = self.path_result.get("total_clauses", len(nodes))
        met_count = self.path_result.get("met_count", 0)
        unmet_count = self.path_result.get("unmet_count", 0)
        met_rate = self.path_result.get("met_rate", 0.0) * 100
        critical_path = self.path_result.get("critical_path", [])
        estimated_time = self.path_result.get("estimated_completion_time", {})

        # 读取模板
        with open(self.template_path, 'r', encoding='utf-8') as f:
            template = f.read()

        # 替换变量
        html = template.replace('{{ hospital_name }}', self.hospital_name)
        html = html.replace('{{ met_rate }}', f'{met_rate:.1f}')
        html = html.replace('{{ met_count }}', str(met_count))
        html = html.replace('{{ unmet_count }}', str(unmet_count))
        html = html.replace('{{ estimated_time.optimistic }}', f'{estimated_time.get("optimistic", 0):.1f}')
        html = html.replace('{{ estimated_time.most_likely }}', f'{estimated_time.get("most_likely", 0):.1f}')
        html = html.replace('{{ estimated_time.pessimistic }}', f'{estimated_time.get("pessimistic", 0):.1f}')
        html = html.replace('{{ estimated_time.expected }}', f'{estimated_time.get("expected", 0):.1f}')

        # 替换 JSON 数据
        html = html.replace('{{ nodes_json }}', json.dumps(nodes, ensure_ascii=False))
        html = html.replace('{{ links_json }}', json.dumps(links, ensure_ascii=False))
        html = html.replace('{{ gantt_json }}', json.dumps(gantt_data, ensure_ascii=False))
        html = html.replace('{{ critical_path_json }}', json.dumps(critical_path, ensure_ascii=False))

        return html

    def _prepare_nodes(self) -> List[Dict[str, Any]]:
        """准备节点数据

        Returns:
            D3.js 格式的节点列表
        """
        path_nodes = self.path_result.get("path_nodes", [])
        critical_path = set(self.path_result.get("critical_path", []))
        priority_order = self.path_result.get("priority_order", [])

        # 创建 ID 到优先级的映射
        priority_map = {cid: idx for idx, cid in enumerate(priority_order)}

        nodes = []
        for node in path_nodes:
            clause_id = node.get("clause_id", "")
            is_critical = clause_id in critical_path

            # 确定状态颜色
            status = node.get("status", "unknown")
            status_colors = {
                "met": "#28a745",           # 绿色 - 已达标
                "partially_met": "#ffc107", # 黄色 - 部分达标
                "unmet": "#dc3545",          # 红色 - 未达标
                "unknown": "#6c757d"         # 灰色 - 未知
            }
            status_color = status_colors.get(status, "#6c757d")

            # 确定级别图标
            level = node.get("level", "basic")
            level_icons = {
                "core": "★",      # 核心条款
                "basic": "A",      # 基本条款
                "optional": "B"    # 可选条款
            }
            level_icon = level_icons.get(level, "?")

            nodes.append({
                "id": clause_id,
                "name": node.get("name", clause_id),
                "status": status,
                "status_color": status_color,
                "level": level,
                "level_icon": level_icon,
                "is_critical": is_critical,
                "priority": node.get("priority", "low"),
                "weight": node.get("weight", 1.0),
                "recommendation": node.get("recommendation", ""),
                "prerequisites_met": node.get("prerequisites_met", True),
                "dependents_count": node.get("dependents_count", 0),
                "estimated_time": node.get("estimated_time", 1.0),
                "priority_rank": priority_map.get(clause_id, 999)
            })

        return nodes

    def _prepare_links(self) -> List[Dict[str, Any]]:
        """准备边数据

        Returns:
            D3.js 格式的边列表
        """
        if not self.graph_data:
            return []

        links = []
        for edge in self.graph_data.get("edges", []):
            links.append({
                "source": edge.get("source", ""),
                "target": edge.get("target", "")
            })

        return links

    def _prepare_whatif_data(self) -> Dict[str, Any]:
        """准备 What-if 场景数据

        Returns:
            What-if 场景配置
        """
        path_nodes = self.path_result.get("path_nodes", [])
        unmet_clauses = [
            n.get("clause_id") for n in path_nodes
            if n.get("status") in ("unmet", "partially_met", "unknown")
        ]

        # 敏感性分析数据（杠杆点）
        leverage_points = []
        for node in path_nodes:
            clause_id = node.get("clause_id", "")
            dependents = node.get("dependents_count", 0)
            weight = node.get("weight", 1.0)
            leverage_ratio = (dependents + 1) / weight if weight > 0 else 0

            leverage_points.append({
                "clause_id": clause_id,
                "name": node.get("name", clause_id),
                "leverage_ratio": leverage_ratio,
                "dependents": dependents,
                "weight": weight,
                "is_critical": node.get("is_critical", False),
                "status": node.get("status", "unknown")
            })

        leverage_points.sort(key=lambda x: x["leverage_ratio"], reverse=True)

        return {
            "available_clauses": unmet_clauses[:20],  # 前20个未达标条款
            "leverage_points": leverage_points[:10],   # 前10个高杠杆点
            "scenarios": [
                {
                    "id": "abandon",
                    "name": "放弃条款",
                    "description": "分析放弃某条款后对整体达标的影响"
                },
                {
                    "id": "accelerate",
                    "name": "加速条款",
                    "description": "分析加速某条款后能节省多少时间"
                },
                {
                    "id": "resources",
                    "name": "增加资源",
                    "description": "分析增加资源（人力）后对完成时间的影响"
                }
            ]
        }

    def _generate_whatif_section(self) -> str:
        """生成 What-if 分析部分的 HTML

        Returns:
            What-if HTML 字符串
        """
        whatif_data = self._prepare_whatif_data()
        scenarios_json = json.dumps(whatif_data["scenarios"], ensure_ascii=False)
        clauses_json = json.dumps(whatif_data["available_clauses"], ensure_ascii=False)
        leverage_json = json.dumps(whatif_data["leverage_points"], ensure_ascii=False)

        return f'''
        <!-- What-if 分析 -->
        <div id="tab-whatif" class="tab-content">
            <h3 style="margin-bottom:16px">What-if 场景模拟</h3>

            <div class="whatif-controls">
                <div class="whatif-scenario-selector">
                    <label>选择场景类型:</label>
                    <select id="whatif-scenario" onchange="updateWhatIfUI()">
                        <option value="">-- 请选择 --</option>
                        {''.join(f'<option value="{s["id"]}">{s["name"]}: {s["description"]}</option>' for s in whatif_data["scenarios"])}
                    </select>
                </div>

                <div id="whatif-clause-selector" class="whatif-clause-selector" style="display:none">
                    <label>选择条款:</label>
                    <select id="whatif-clause">
                        <option value="">-- 请选择条款 --</option>
                        {''.join(f'<option value="{c}">{c}</option>' for c in whatif_data["available_clauses"])}
                    </select>
                </div>

                <div id="whatif-factor-input" class="whatif-factor-input" style="display:none">
                    <label>影响因子:</label>
                    <input type="number" id="whatif-factor" value="2.0" min="1.0" max="10.0" step="0.5">
                </div>

                <button class="btn-primary" onclick="runWhatIf()" style="margin-top:16px">执行分析</button>
            </div>

            <div id="whatif-results" class="whatif-results" style="display:none;margin-top:24px">
                <h4>分析结果</h4>
                <div id="whatif-result-content"></div>
            </div>

            <div style="margin-top:32px">
                <h4>敏感性分析（投入产出比最高的条款）</h4>
                <p style="color:#666;font-size:13px;margin-bottom:12px">
                    以下条款的改善对整体达标影响最大，优先处理可获得最大收益
                </p>
                <div class="leverage-table">
                    <table style="width:100%;border-collapse:collapse">
                        <thead>
                            <tr style="background:#f8f9fa">
                                <th style="padding:10px;text-align:left;border-bottom:1px solid #ddd">条款编号</th>
                                <th style="padding:10px;text-align:left;border-bottom:1px solid #ddd">条款名称</th>
                                <th style="padding:10px;text-align:center;border-bottom:1px solid #ddd">投入产出比</th>
                                <th style="padding:10px;text-align:center;border-bottom:1px solid #ddd">影响度</th>
                                <th style="padding:10px;text-align:center;border-bottom:1px solid #ddd">工作量</th>
                                <th style="padding:10px;text-align:center;border-bottom:1px solid #ddd">关键路径</th>
                            </tr>
                        </thead>
                        <tbody id="leverage-tbody">
                        </tbody>
                    </table>
                </div>
            </div>
        </div>

        <style>
            .whatif-controls {{
                background: #f8f9fa;
                padding: 20px;
                border-radius: 8px;
            }}
            .whatif-controls label {{
                display: block;
                font-weight: 500;
                margin-bottom: 8px;
            }}
            .whatif-controls select, .whatif-controls input {{
                padding: 8px 12px;
                border: 1px solid #ddd;
                border-radius: 6px;
                font-size: 14px;
                width: 100%;
                max-width: 300px;
            }}
            .btn-primary {{
                background: #667eea;
                color: white;
                border: none;
                padding: 10px 24px;
                border-radius: 6px;
                font-size: 14px;
                cursor: pointer;
            }}
            .btn-primary:hover {{
                background: #5a6fd6;
            }}
            .whatif-result-content {{
                background: #fff;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                padding: 20px;
            }}
            .result-item {{
                margin-bottom: 12px;
                padding: 12px;
                background: #f8f9fa;
                border-radius: 6px;
            }}
            .result-item strong {{
                color: #667eea;
            }}
        </style>

        <script>
            const whatifScenarios = {scenarios_json};
            const availableClauses = {clauses_json};
            const leveragePoints = {leverage_json};

            function updateWhatIfUI() {{
                const scenario = document.getElementById('whatif-scenario').value;
                const clauseSelector = document.getElementById('whatif-clause-selector');
                const factorInput = document.getElementById('whatif-factor-input');

                if (scenario === 'abandon' || scenario === 'accelerate') {{
                    clauseSelector.style.display = 'block';
                    factorInput.style.display = scenario === 'accelerate' ? 'block' : 'none';
                }} else if (scenario === 'resources') {{
                    clauseSelector.style.display = 'none';
                    factorInput.style.display = 'block';
                }} else {{
                    clauseSelector.style.display = 'none';
                    factorInput.style.display = 'none';
                }}
            }}

            function runWhatIf() {{
                const scenario = document.getElementById('whatif-scenario').value;
                const clauseId = document.getElementById('whatif-clause').value;
                const factor = parseFloat(document.getElementById('whatif-factor').value) || 2.0;
                const resultsDiv = document.getElementById('whatif-results');
                const contentDiv = document.getElementById('whatif-result-content');

                if (!scenario) {{
                    alert('请选择场景类型');
                    return;
                }}

                let resultHtml = '';

                if (scenario === 'abandon') {{
                    if (!clauseId) {{
                        alert('请选择要放弃的条款');
                        return;
                    }}
                    const lp = leveragePoints.find(l => l.clause_id === clauseId);
                    const dependents = lp ? lp.dependents : 0;
                    const timeSaved = lp ? lp.weight : 1.0;
                    const onCritical = lp && lp.is_critical;

                    resultHtml = '<div class="result-item">' +
                        '<div><strong>场景:</strong> 放弃条款 ' + clauseId + '</div>' +
                        '</div>' +
                        '<div class="result-item">' +
                        '<div><strong>该条款被依赖数:</strong> ' + dependents + ' 个条款</div>' +
                        '</div>' +
                        '<div class="result-item">' +
                        '<div><strong>预计节省工作量:</strong> ' + timeSaved.toFixed(1) + ' 天</div>' +
                        '</div>' +
                        '<div class="result-item">' +
                        '<div><strong>是否在关键路径:</strong> ' + (onCritical ? '是 (!)' : '否') + '</div>' +
                        '</div>' +
                        '<div class="result-item" style="background:' + (onCritical ? '#f8d7da' : '#fff3cd') + '">' +
                        '<strong>' + (onCritical ? '(!) 警告' : '[i] 建议') + ':</strong> ' +
                        (onCritical ? '不建议放弃核心条款，可能导致评审不通过' : '可以考虑放弃，但需评估对整体达标的影响') +
                        '</div>';
                }} else if (scenario === 'accelerate') {{
                    if (!clauseId) {{
                        alert('请选择要加速的条款');
                        return;
                    }}
                    const lp = leveragePoints.find(l => l.clause_id === clauseId);
                    const originalTime = lp ? lp.weight : 1.0;
                    const newTime = originalTime / factor;
                    const timeSaved = originalTime - newTime;
                    const onCritical = lp && lp.is_critical;

                    resultHtml = '<div class="result-item">' +
                        '<div><strong>场景:</strong> 加速条款 ' + clauseId + '</div>' +
                        '</div>' +
                        '<div class="result-item">' +
                        '<div><strong>原始工作量:</strong> ' + originalTime.toFixed(1) + ' 天</div>' +
                        '</div>' +
                        '<div class="result-item">' +
                        '<div><strong>加速因子:</strong> ' + factor + 'x</div>' +
                        '</div>' +
                        '<div class="result-item">' +
                        '<div><strong>加速后工作量:</strong> ' + newTime.toFixed(1) + ' 天</div>' +
                        '</div>' +
                        '<div class="result-item">' +
                        '<div><strong>节省时间:</strong> ' + timeSaved.toFixed(1) + ' 天</div>' +
                        '</div>' +
                        '<div class="result-item">' +
                        '<strong>' + (onCritical ? '[OK]' : '[i]') + '</strong> ' +
                        (onCritical ? '该条款在关键路径上，加速可真正缩短整体时间' : '该条款不在关键路径上，加速效果有限') +
                        '</div>';
                }} else if (scenario === 'resources') {{
                    const originalConcurrency = 3;
                    const newConcurrency = Math.round(originalConcurrency * factor);

                    resultHtml = '<div class="result-item">' +
                        '<div><strong>场景:</strong> 增加资源（人力）</div>' +
                        '</div>' +
                        '<div class="result-item">' +
                        '<div><strong>原始并发度:</strong> ' + originalConcurrency + '</div>' +
                        '</div>' +
                        '<div class="result-item">' +
                        '<div><strong>资源增加倍数:</strong> ' + factor + 'x</div>' +
                        '</div>' +
                        '<div class="result-item">' +
                        '<div><strong>新并发度:</strong> ' + newConcurrency + '</div>' +
                        '</div>' +
                        '<div class="result-item">' +
                        '<div><strong>预计时间节省:</strong> 约 ' + ((1 - 1/factor) * 100).toFixed(0) + '%</div>' +
                        '</div>' +
                        '<div class="result-item">' +
                        '<strong>[i] 注意:</strong> 并行度提升受限于可并行的任务数量，实际效果可能略有差异' +
                        '</div>';
                }}

                contentDiv.innerHTML = resultHtml;
                resultsDiv.style.display = 'block';
            }}

            // 渲染敏感性分析表格
            function renderLeverageTable() {{
                const tbody = document.getElementById('leverage-tbody');
                if (!tbody) return;

                tbody.innerHTML = leveragePoints.map(lp => {{
                    const criticalIcon = lp.is_critical ? '<span style="color:#dc3545">!</span>' : '-';
                    return '<tr>' +
                        '<td style="padding:10px;border-bottom:1px solid #ddd">' + lp.clause_id + '</td>' +
                        '<td style="padding:10px;border-bottom:1px solid #ddd">' + lp.name + '</td>' +
                        '<td style="padding:10px;text-align:center;border-bottom:1px solid #ddd">' +
                        '<span style="background:#667eea;color:white;padding:2px 8px;border-radius:10px;font-size:12px">' +
                        lp.leverage_ratio.toFixed(2) + '</span></td>' +
                        '<td style="padding:10px;text-align:center;border-bottom:1px solid #ddd">' + (lp.dependents + 1) + '</td>' +
                        '<td style="padding:10px;text-align:center;border-bottom:1px solid #ddd">' + lp.weight + '</td>' +
                        '<td style="padding:10px;text-align:center;border-bottom:1px solid #ddd">' + criticalIcon + '</td>' +
                        '</tr>';
                }}).join('');
            }}

            // 初始化时渲染敏感性分析表格
            document.addEventListener('DOMContentLoaded', () => {{
                renderLeverageTable();
            }});
        </script>
        '''

    def _prepare_gantt_data(self) -> List[Dict[str, Any]]:
        """准备甘特图数据

        Returns:
            甘特图条目列表
        """
        path_nodes = self.path_result.get("path_nodes", [])
        priority_order = self.path_result.get("priority_order", [])
        critical_path = set(self.path_result.get("critical_path", []))

        gantt_data = []
        cumulative_time = 0.0

        # 按优先级顺序处理未达标条款
        for idx, clause_id in enumerate(priority_order):
            node = next((n for n in path_nodes if n.get("clause_id") == clause_id), None)
            if not node:
                continue

            status = node.get("status", "unknown")
            if status == "met":
                continue

            weight = node.get("weight", 1.0)
            is_critical = clause_id in critical_path

            gantt_data.append({
                "clause_id": clause_id,
                "name": node.get("name", clause_id),
                "start": cumulative_time,
                "duration": weight,
                "level": node.get("level", "basic"),
                "status": status,
                "is_critical": is_critical,
                "priority": node.get("priority", "low")
            })

            # 非关键路径可以与后续任务并行
            if not is_critical:
                cumulative_time += weight * 0.3  # 假设可以压缩到30%时间
            else:
                cumulative_time += weight

        return gantt_data

    def _generate_html(
        self,
        nodes: List[Dict[str, Any]],
        links: List[Dict[str, Any]],
        gantt_data: List[Dict[str, Any]]
    ) -> str:
        """生成完整 HTML 页面

        Args:
            nodes: 节点数据
            links: 边数据
            gantt_data: 甘特图数据

        Returns:
            HTML 字符串
        """
        # 统计数据
        total_clauses = self.path_result.get("total_clauses", len(nodes))
        met_count = self.path_result.get("met_count", 0)
        unmet_count = self.path_result.get("unmet_count", 0)
        met_rate = self.path_result.get("met_rate", 0.0) * 100
        critical_path = self.path_result.get("critical_path", [])
        estimated_time = self.path_result.get("estimated_completion_time", {})

        # 序列化数据为 JSON
        nodes_json = json.dumps(nodes, ensure_ascii=False)
        links_json = json.dumps(links, ensure_ascii=False)
        gantt_json = json.dumps(gantt_data, ensure_ascii=False)

        html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>等级评审达标路径 - {self.hospital_name}</title>
    <script src="https://d3js.org/d3.v7.min.js"></script>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}

        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
            background: #f5f5f5;
            color: #333;
        }}

        .container {{
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }}

        /* 头部统计 */
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 12px;
            margin-bottom: 24px;
            box-shadow: 0 4px 20px rgba(102, 126, 234, 0.3);
        }}

        .header h1 {{
            font-size: 28px;
            margin-bottom: 20px;
        }}

        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 16px;
        }}

        .stat-card {{
            background: rgba(255, 255, 255, 0.15);
            backdrop-filter: blur(10px);
            padding: 16px;
            border-radius: 8px;
            text-align: center;
        }}

        .stat-value {{
            font-size: 32px;
            font-weight: bold;
        }}

        .stat-label {{
            font-size: 14px;
            opacity: 0.9;
        }}

        /* 选项卡 */
        .tabs {{
            display: flex;
            gap: 8px;
            margin-bottom: 16px;
            background: white;
            padding: 8px;
            border-radius: 8px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        }}

        .tab {{
            padding: 12px 24px;
            border: none;
            background: transparent;
            border-radius: 6px;
            cursor: pointer;
            font-size: 15px;
            font-weight: 500;
            color: #666;
            transition: all 0.2s;
        }}

        .tab:hover {{
            background: #f0f0f0;
        }}

        .tab.active {{
            background: #667eea;
            color: white;
        }}

        .tab-content {{
            display: none;
            background: white;
            border-radius: 12px;
            padding: 24px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        }}

        .tab-content.active {{
            display: block;
        }}

        /* 依赖图 */
        #dependency-graph {{
            width: 100%;
            height: 600px;
            border: 1px solid #e0e0e0;
            border-radius: 8px;
            background: #fafafa;
        }}

        .node {{
            cursor: pointer;
        }}

        .node circle {{
            stroke: #fff;
            stroke-width: 2px;
            transition: all 0.2s;
        }}

        .node:hover circle {{
            stroke: #333;
            stroke-width: 3px;
        }}

        .node text {{
            font-size: 11px;
            fill: #333;
            text-anchor: middle;
            pointer-events: none;
        }}

        .link {{
            stroke: #999;
            stroke-opacity: 0.6;
            fill: none;
        }}

        .link.critical {{
            stroke: #dc3545;
            stroke-opacity: 1;
            stroke-width: 2px;
        }}

        /* 甘特图 */
        #gantt-chart {{
            width: 100%;
            overflow-x: auto;
        }}

        .gantt-bar {{
            rx: 4;
            ry: 4;
        }}

        .gantt-bar.met {{
            fill: #28a745;
        }}

        .gantt-bar.partially_met {{
            fill: #ffc107;
        }}

        .gantt-bar.unmet {{
            fill: #dc3545;
        }}

        .gantt-bar.critical {{
            stroke: #333;
            stroke-width: 2px;
        }}

        .gantt-axis text {{
            font-size: 12px;
            fill: #666;
        }}

        .gantt-axis line, .gantt-axis path {{
            stroke: #ddd;
        }}

        /* 详情面板 */
        .detail-panel {{
            position: fixed;
            top: 50%;
            right: 20px;
            transform: translateY(-50%);
            width: 320px;
            background: white;
            border-radius: 12px;
            box-shadow: 0 8px 32px rgba(0,0,0,0.15);
            padding: 24px;
            display: none;
            max-height: 80vh;
            overflow-y: auto;
            z-index: 1000;
        }}

        .detail-panel.show {{
            display: block;
        }}

        .detail-header {{
            display: flex;
            justify-content: space-between;
            align-items: flex-start;
            margin-bottom: 16px;
            padding-bottom: 16px;
            border-bottom: 1px solid #eee;
        }}

        .detail-close {{
            background: none;
            border: none;
            font-size: 24px;
            cursor: pointer;
            color: #999;
            line-height: 1;
        }}

        .detail-close:hover {{
            color: #333;
        }}

        .detail-title {{
            font-size: 18px;
            font-weight: 600;
            color: #333;
        }}

        .detail-subtitle {{
            font-size: 13px;
            color: #888;
            margin-top: 4px;
        }}

        .detail-section {{
            margin-bottom: 16px;
        }}

        .detail-section-title {{
            font-size: 12px;
            text-transform: uppercase;
            color: #888;
            letter-spacing: 0.5px;
            margin-bottom: 8px;
        }}

        .detail-badge {{
            display: inline-block;
            padding: 4px 10px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: 500;
        }}

        .badge-met {{ background: #d4edda; color: #155724; }}
        .badge-partially_met {{ background: #fff3cd; color: #856404; }}
        .badge-unmet {{ background: #f8d7da; color: #721c24; }}
        .badge-unknown {{ background: #e2e3e5; color: #383d41; }}
        .badge-critical {{ background: #f8d7da; color: #721c24; }}
        .badge-core {{ background: #e7e7ff; color: #4a4a8a; }}

        .detail-recommendation {{
            background: #f8f9fa;
            padding: 12px;
            border-radius: 8px;
            font-size: 14px;
            line-height: 1.6;
            color: #333;
        }}

        .legend {{
            display: flex;
            gap: 20px;
            flex-wrap: wrap;
            padding: 16px;
            background: #f8f9fa;
            border-radius: 8px;
            margin-bottom: 16px;
        }}

        .legend-item {{
            display: flex;
            align-items: center;
            gap: 6px;
            font-size: 13px;
        }}

        .legend-dot {{
            width: 12px;
            height: 12px;
            border-radius: 50%;
        }}

        /* 未达标条款列表 */
        .clause-list {{
            max-height: 500px;
            overflow-y: auto;
        }}

        .clause-item {{
            display: flex;
            align-items: center;
            gap: 12px;
            padding: 12px;
            border-bottom: 1px solid #f0f0f0;
            cursor: pointer;
            transition: background 0.2s;
        }}

        .clause-item:hover {{
            background: #f8f9fa;
        }}

        .clause-priority {{
            width: 32px;
            height: 32px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-weight: bold;
            font-size: 14px;
            color: white;
            flex-shrink: 0;
        }}

        .priority-critical {{ background: #dc3545; }}
        .priority-high {{ background: #fd7e14; }}
        .priority-medium {{ background: #ffc107; color: #333; }}
        .priority-low {{ background: #6c757d; }}

        .clause-info {{
            flex: 1;
        }}

        .clause-name {{
            font-size: 14px;
            font-weight: 500;
            color: #333;
        }}

        .clause-meta {{
            font-size: 12px;
            color: #888;
            margin-top: 2px;
        }}

        /* 图例说明 */
        .graph-legend {{
            position: absolute;
            top: 10px;
            left: 10px;
            background: rgba(255,255,255,0.95);
            padding: 12px;
            border-radius: 8px;
            font-size: 12px;
            z-index: 100;
        }}

        .graph-container {{
            position: relative;
        }}

        /* 时间估算 */
        .time-estimate {{
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 12px;
            margin-top: 16px;
        }}

        .time-card {{
            background: #f8f9fa;
            padding: 12px;
            border-radius: 8px;
            text-align: center;
        }}

        .time-label {{
            font-size: 11px;
            color: #888;
            margin-bottom: 4px;
        }}

        .time-value {{
            font-size: 18px;
            font-weight: 600;
            color: #333;
        }}
    </style>
</head>
<body>
    <div class="container">
        <!-- 头部统计 -->
        <div class="header">
            <h1>🏥 {self.hospital_name} - 等级评审达标路径分析</h1>
            <div class="stats">
                <div class="stat-card">
                    <div class="stat-value">{met_rate:.1f}%</div>
                    <div class="stat-label">达标率</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">{met_count}</div>
                    <div class="stat-label">已达标条款</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">{unmet_count}</div>
                    <div class="stat-label">未达标条款</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">{len(critical_path)}</div>
                    <div class="stat-label">关键路径条款</div>
                </div>
                <div class="stat-card">
                    <div class="stat-value">{estimated_time.get("expected", 0):.1f}</div>
                    <div class="stat-label">预计工作量(天)</div>
                </div>
            </div>
        </div>

        <!-- 选项卡 -->
        <div class="tabs">
            <button class="tab active" data-tab="graph">📊 依赖关系图</button>
            <button class="tab" data-tab="gantt">📅 达标甘特图</button>
            <button class="tab" data-tab="list">📋 未达标条款</button>
            <button class="tab" data-tab="whatif">🔮 What-if 分析</button>
        </div>

        {self._generate_whatif_section()}

        <!-- 依赖关系图 -->
        <div id="tab-graph" class="tab-content active">
            <div class="legend">
                <div class="legend-item"><div class="legend-dot" style="background:#28a745"></div> 已达标</div>
                <div class="legend-item"><div class="legend-dot" style="background:#ffc107"></div> 部分达标</div>
                <div class="legend-item"><div class="legend-dot" style="background:#dc3545"></div> 未达标</div>
                <div class="legend-item"><div class="legend-dot" style="background:#6c757d"></div> 未知</div>
                <div class="legend-item"><div class="legend-dot" style="background:#dc3545;width:20px;height:3px;border-radius:0"></div> 关键路径</div>
            </div>
            <div class="graph-container">
                <div class="graph-legend">
                    <div>★ 核心条款</div>
                    <div>A 基本条款</div>
                    <div>B 可选条款</div>
                </div>
                <div id="dependency-graph"></div>
            </div>
        </div>

        <!-- 甘特图 -->
        <div id="tab-gantt" class="tab-content">
            <h3 style="margin-bottom:16px">达标时间线预测</h3>
            <div id="gantt-chart"></div>
            <div class="time-estimate">
                <div class="time-card">
                    <div class="time-label">乐观估计</div>
                    <div class="time-value">{estimated_time.get("optimistic", 0):.1f} 天</div>
                </div>
                <div class="time-card">
                    <div class="time-label">最可能</div>
                    <div class="time-value">{estimated_time.get("most_likely", 0):.1f} 天</div>
                </div>
                <div class="time-card">
                    <div class="time-label">保守估计</div>
                    <div class="time-value">{estimated_time.get("pessimistic", 0):.1f} 天</div>
                </div>
            </div>
        </div>

        <!-- 未达标条款列表 -->
        <div id="tab-list" class="tab-content">
            <h3 style="margin-bottom:16px">按优先级排序的未达标条款</h3>
            <div class="clause-list" id="clause-list"></div>
        </div>
    </div>

    <!-- 详情面板 -->
    <div class="detail-panel" id="detail-panel">
        <div class="detail-header">
            <div>
                <div class="detail-title" id="detail-title">条款详情</div>
                <div class="detail-subtitle" id="detail-subtitle"></div>
            </div>
            <button class="detail-close" onclick="closeDetail()">×</button>
        </div>
        <div class="detail-section">
            <div class="detail-section-title">状态</div>
            <span class="detail-badge" id="detail-status"></span>
            <span class="detail-badge" id="detail-level"></span>
            <span class="detail-badge" id="detail-critical" style="display:none"></span>
        </div>
        <div class="detail-section">
            <div class="detail-section-title">指标信息</div>
            <div id="detail-metrics" style="font-size:13px;color:#666"></div>
        </div>
        <div class="detail-section">
            <div class="detail-section-title">推荐行动</div>
            <div class="detail-recommendation" id="detail-recommendation"></div>
        </div>
    </div>

    <script>
        // 数据
        const nodes = {nodes_json};
        const links = {links_json};
        const ganttData = {gantt_json};
        const criticalPath = {json.dumps(critical_path, ensure_ascii=False)};

        // 选项卡切换
        document.querySelectorAll('.tab').forEach(tab => {{
            tab.addEventListener('click', () => {{
                document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
                document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
                tab.classList.add('active');
                document.getElementById('tab-' + tab.dataset.tab).classList.add('active');

                if (tab.dataset.tab === 'gantt') {{
                    renderGantt();
                }}
            }});
        }});

        // 依赖图
        function renderDependencyGraph() {{
            const container = document.getElementById('dependency-graph');
            const width = container.clientWidth;
            const height = container.clientHeight;

            // 清理旧内容
            container.innerHTML = '';

            const svg = d3.select('#dependency-graph')
                .append('svg')
                .attr('width', width)
                .attr('height', height);

            // 创建缩放
            const zoom = d3.zoom()
                .scaleExtent([0.3, 3])
                .on('zoom', (event) => {{
                    g.attr('transform', event.transform);
                }});

            svg.call(zoom);

            const g = svg.append('g');

            // 创建力导向图
            const simulation = d3.forceSimulation(nodes)
                .force('link', d3.forceLink(links)
                    .id(d => d.id)
                    .distance(100))
                .force('charge', d3.forceManyBody().strength(-300))
                .force('center', d3.forceCenter(width / 2, height / 2))
                .force('collision', d3.forceCollide().radius(40));

            // 绘制边
            const link = g.append('g')
                .selectAll('line')
                .data(links)
                .join('line')
                .attr('class', d => criticalPath.includes(d.source.id || d.source) && criticalPath.includes(d.target.id || d.target) ? 'link critical' : 'link')
                .attr('stroke-width', 1);

            // 绘制节点组
            const node = g.append('g')
                .selectAll('g')
                .data(nodes)
                .join('g')
                .attr('class', 'node')
                .call(d3.drag()
                    .on('start', dragstarted)
                    .on('drag', dragged)
                    .on('end', dragended))
                .on('click', (event, d) => showDetail(d));

            // 绘制节点圆圈
            node.append('circle')
                .attr('r', d => d.level === 'core' ? 18 : 14)
                .attr('fill', d => d.status_color);

            // 绘制级别图标
            node.append('text')
                .attr('dy', '0.35em')
                .attr('text-anchor', 'middle')
                .attr('fill', d => d.status === 'met' ? 'white' : 'white')
                .attr('font-size', d => d.level === 'core' ? '12px' : '10px')
                .attr('font-weight', 'bold')
                .text(d => d.level_icon);

            // 绘制条款ID
            node.append('text')
                .attr('dy', 30)
                .text(d => d.id);

            // 更新边
            simulation.on('tick', () => {{
                link
                    .attr('x1', d => d.source.x)
                    .attr('y1', d => d.source.y)
                    .attr('x2', d => d.target.x)
                    .attr('y2', d => d.target.y);

                node.attr('transform', d => `translate(${{d.x}},${{d.y}})`);
            }});

            function dragstarted(event, d) {{
                if (!event.active) simulation.alphaTarget(0.3).restart();
                d.fx = d.x;
                d.fy = d.y;
            }}

            function dragged(event, d) {{
                d.fx = event.x;
                d.fy = event.y;
            }}

            function dragended(event, d) {{
                if (!event.active) simulation.alphaTarget(0);
                d.fx = null;
                d.fy = null;
            }}
        }}

        // 显示详情
        function showDetail(d) {{
            const panel = document.getElementById('detail-panel');
            document.getElementById('detail-title').textContent = d.name;
            document.getElementById('detail-subtitle').textContent = '条款 ' + d.id;

            const statusBadge = document.getElementById('detail-status');
            statusBadge.textContent = {{'met': '已达标', 'partially_met': '部分达标', 'unmet': '未达标', 'unknown': '未知'}}[d.status] || d.status;
            statusBadge.className = 'detail-badge badge-' + d.status;

            const levelBadge = document.getElementById('detail-level');
            levelBadge.textContent = {{'core': '★ 核心条款', 'basic': 'A 基本条款', 'optional': 'B 可选条款'}}[d.level] || d.level;
            levelBadge.className = 'detail-badge badge-core';

            const criticalBadge = document.getElementById('detail-critical');
            if (d.is_critical) {{
                criticalBadge.style.display = 'inline-block';
                criticalBadge.textContent = '⚠ 关键路径';
                criticalBadge.className = 'detail-badge badge-critical';
            }} else {{
                criticalBadge.style.display = 'none';
            }}

            document.getElementById('detail-metrics').innerHTML = `
                <div>工作量权重: ${{d.weight}}</div>
                <div>依赖条款数: ${{d.dependents_count}}</div>
                <div>前置条款已满足: ${{d.prerequisites_met ? '是' : '否'}}</div>
                <div>预计时间: ${{d.estimated_time}} 天</div>
            `;

            document.getElementById('detail-recommendation').textContent = d.recommendation;

            panel.classList.add('show');
        }}

        function closeDetail() {{
            document.getElementById('detail-panel').classList.remove('show');
        }}

        // 甘特图
        function renderGantt() {{
            const container = document.getElementById('gantt-chart');
            if (!ganttData || ganttData.length === 0) {{
                container.innerHTML = '<p style="text-align:center;color:#888;padding:40px">暂无数据</p>';
                return;
            }}

            const margin = {{ top: 40, right: 30, bottom: 30, left: 200 }};
            const width = container.clientWidth - margin.left - margin.right;
            const barHeight = 30;
            const height = ganttData.length * (barHeight + 10) + margin.top + margin.bottom;

            container.innerHTML = '';

            const svg = d3.select('#gantt-chart')
                .append('svg')
                .attr('width', width + margin.left + margin.right)
                .attr('height', height);

            const g = svg.append('g')
                .attr('transform', `translate(${{margin.left}},${{margin.top}})`);

            // 计算时间范围
            const maxTime = d3.max(ganttData, d => d.start + d.duration) || 10;

            // 比例尺
            const xScale = d3.scaleLinear()
                .domain([0, maxTime])
                .range([0, width]);

            // 绘制条形
            g.selectAll('.gantt-bar')
                .data(ganttData)
                .join('rect')
                .attr('class', d => `gantt-bar ${{d.status}}${{d.is_critical ? ' critical' : ''}}`)
                .attr('x', d => xScale(d.start))
                .attr('y', (d, i) => i * (barHeight + 10))
                .attr('width', d => Math.max(xScale(d.duration), 20))
                .attr('height', barHeight);

            // 绘制标签
            g.selectAll('.gantt-label')
                .data(ganttData)
                .join('text')
                .attr('x', -10)
                .attr('y', (d, i) => i * (barHeight + 10) + barHeight / 2)
                .attr('text-anchor', 'end')
                .attr('dominant-baseline', 'middle')
                .attr('font-size', 12)
                .text(d => `${{d.clause_id}} ${{d.name.substring(0, 15)}}${{d.name.length > 15 ? '...' : ''}}`);

            // 绘制时间轴
            const xAxis = d3.axisTop(xScale)
                .ticks(10)
                .tickFormat(d => `Day ${{d}}`);

            g.append('g')
                .attr('class', 'gantt-axis')
                .call(xAxis);
        }}

        // 渲染未达标条款列表
        function renderClauseList() {{
            const container = document.getElementById('clause-list');
            const unmetClauses = nodes.filter(n => n.status !== 'met').sort((a, b) => a.priority_rank - b.priority_rank);

            if (unmetClauses.length === 0) {{
                container.innerHTML = '<p style="text-align:center;color:#28a745;padding:40px">🎉 所有条款均已达标！</p>';
                return;
            }}

            container.innerHTML = unmetClauses.map((clause, idx) => `
                <div class="clause-item" onclick="showDetail(nodes.find(n => n.id === '${{clause.id}}'))">
                    <div class="clause-priority priority-${{clause.priority}}">${{idx + 1}}</div>
                    <div class="clause-info">
                        <div class="clause-name">${{clause.name}}</div>
                        <div class="clause-meta">
                            ${{clause.id}} · ${{{{'core': '★ 核心', 'basic': 'A 基本', 'optional': 'B 可选'}}[clause.level] || clause.level}}
                            ${{clause.is_critical ? ' · ⚠ 关键路径' : ''}}
                        </div>
                    </div>
                    <span class="detail-badge badge-${{clause.status}}">
                        ${{{{'partially_met': '部分达标', 'unmet': '未达标', 'unknown': '未知'}}[clause.status] || clause.status}}
                    </span>
                </div>
            `).join('');
        }}

        // 初始化
        document.addEventListener('DOMContentLoaded', () => {{
            renderDependencyGraph();
            renderClauseList();
        }});

        // 窗口调整时重新渲染
        window.addEventListener('resize', () => {{
            if (document.getElementById('tab-graph').classList.contains('active')) {{
                renderDependencyGraph();
            }}
        }});
    </script>
</body>
</html>'''
        return html

    def save(self, filepath: str) -> None:
        """保存 HTML 到文件

        Args:
            filepath: 保存路径
        """
        html = self.generate()
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(html)


def generate_html_report(
    path_result: Dict[str, Any],
    graph_data: Optional[Dict[str, Any]] = None,
    hospital_name: str = "示例医院",
    output_path: Optional[str] = None
) -> str:
    """生成达标路径 HTML 报告的便捷函数

    Args:
        path_result: 达标路径分析结果
        graph_data: 知识图谱数据
        hospital_name: 医院名称
        output_path: 输出文件路径（可选）

    Returns:
        HTML 字符串
    """
    visualizer = HTMLVisualizer(path_result, graph_data, hospital_name)

    if output_path:
        visualizer.save(output_path)
        return output_path

    return visualizer.generate()