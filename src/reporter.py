"""
报告生成模块
包含 Rich 彩色 CLI 输出、CSV 导出、JSON 导出
"""

import csv
import json
from pathlib import Path
from typing import List, Dict, Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import Progress
from rich.text import Text


class Reporter:
    """使用 Rich 库的彩色 CLI 报告输出"""

    def __init__(self, console: Optional[Console] = None):
        self.console = console or Console()

    def print_summary(self, stats: Dict) -> None:
        """用 Panel 输出统计摘要"""
        summary_text = Text()
        summary_text.append(f"总重复档案组数: {stats.get('total_groups', 0)}\n")
        summary_text.append(f"涉及档案总数: {stats.get('total_archives', 0)}\n")
        summary_text.append(f"建议合并: {stats.get('merge_candidates', 0)}\n")
        summary_text.append(f"需人工核实: {stats.get('verify_candidates', 0)}\n")
        summary_text.append(f"可忽略: {stats.get('ignore_count', 0)}\n")

        panel = Panel(
            summary_text,
            title="[bold]幽灵患者检测结果摘要[/bold]",
            border_style="cyan"
        )
        self.console.print(panel)

    def print_groups_table(self, groups: List) -> None:
        """用 Table 输出分组列表"""
        table = Table(title="重复档案分组列表", show_lines=True)
        table.add_column("序号", style="cyan", width=6)
        table.add_column("分组ID", style="cyan")
        table.add_column("档案数", justify="center", width=8)
        table.add_column("身份证哈希", style="yellow")
        table.add_column("医院", style="green")
        table.add_column("置信度", width=12)
        table.add_column("建议操作", width=12)

        for idx, group in enumerate(groups, 1):
            hospitals = set()
            for record in group.records:
                hospitals.add(record.hospital_name or record.hospital_code or "Unknown")
            hospital_str = "; ".join(hospitals)[:30]

            # 置信度颜色
            if group.confidence_breakdown.get("count_high", 0) > 0:
                confidence_str = "[green]高[/green]"
            elif group.confidence_breakdown.get("count_medium", 0) > 0:
                confidence_str = "[yellow)中[/yellow]"
            else:
                confidence_str = "[red]低[/red]"

            # 建议操作颜色
            action = group.suggested_action
            if action == "merge":
                action_str = "[green]合并[/green]"
            elif action == "verify":
                action_str = "[yellow]核实[/yellow]"
            else:
                action_str = "[dim]忽略[/dim]"

            table.add_row(
                str(idx),
                group.group_id,
                str(len(group.archive_ids)),
                group.id_card_hash or "N/A",
                hospital_str,
                confidence_str,
                action_str
            )

        self.console.print(table)

    def print_group_detail(self, group) -> None:
        """用 Rich 输出单组详细信息"""
        detail_text = Text()
        detail_text.append(f"分组ID: {group.group_id}\n")
        detail_text.append(f"身份证哈希: {group.id_card_hash or 'N/A'}\n")
        detail_text.append(f"建议操作: {group.suggested_action}\n")
        detail_text.append(f"\n[bold]档案列表:[/bold]\n")

        for record in group.records:
            detail_text.append(f"  - {record.archive_id} | {record.name} | {record.hospital_name} | 建档:{record.created_at}\n")

        panel = Panel(
            detail_text,
            title=f"[bold]分组详情 - {group.group_id}[/bold]",
            border_style="cyan"
        )
        self.console.print(panel)

    def print_progress(self, current: int, total: int, description: str = "") -> None:
        """显示处理进度"""
        if total > 0:
            percentage = current / total * 100
            self.console.print(f"[cyan]{description}[/cyan] {current}/{total} ({percentage:.1f}%)")


class CSVExporter:
    """CSV 导出器"""

    def export(self, groups: List, path: str) -> str:
        """
        将重复档案分组导出为 CSV 文件
        格式：group_id, archive_ids, hospital_codes, confidence, time_diff_days, suggested_action
        """
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8', newline='') as f:
            writer = csv.writer(f)
            # 写入表头
            writer.writerow([
                'group_id',
                'archive_ids',
                'hospital_names',
                'hospital_codes',
                'confidence',
                'time_diff_days',
                'suggested_action'
            ])

            # 写入数据
            for group in groups:
                archive_ids_str = ";".join(group.archive_ids)

                hospitals = []
                codes = []
                for record in group.records:
                    if record.hospital_name:
                        hospitals.append(record.hospital_name)
                    if record.hospital_code:
                        codes.append(record.hospital_code)

                writer.writerow([
                    group.group_id,
                    archive_ids_str,
                    ";".join(hospitals),
                    ";".join(codes),
                    f"high:{group.confidence_breakdown.get('count_high', 0)}/medium:{group.confidence_breakdown.get('count_medium', 0)}/low:{group.confidence_breakdown.get('count_low', 0)}",
                    "",  # time_diff_days - 需要额外计算
                    group.suggested_action
                ])

        return str(output_path)


class JSONExporter:
    """JSON 导出器"""

    def export(self, groups: List, path: str, basic_stats: Optional[Dict] = None) -> str:
        """
        将完整结果导出为 JSON 文件
        格式：{summary, groups: [{group_id, records: [...], confidence_breakdown}]}
        """
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        output_data = {
            "summary": basic_stats or {},
            "groups": []
        }

        for group in groups:
            # 脱敏：只保留必要字段
            records_sanitized = []
            for record in group.records:
                records_sanitized.append({
                    "archive_id": record.archive_id,
                    "name": record.name,
                    "id_card_hash": record.id_card_hash,
                    "hospital_code": record.hospital_code,
                    "hospital_name": record.hospital_name,
                    "created_at": record.created_at,
                    "last_visit_date": record.last_visit_date
                })

            group_data = {
                "group_id": group.group_id,
                "archive_ids": group.archive_ids,
                "id_card_hash": group.id_card_hash,
                "confidence_breakdown": group.confidence_breakdown,
                "suggested_action": group.suggested_action,
                "records": records_sanitized
            }
            output_data["groups"].append(group_data)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)

        return str(output_path)