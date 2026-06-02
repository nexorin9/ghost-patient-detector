"""
CLI 入口模块
使用 click 库实现命令行接口
"""

import sys
import click
from pathlib import Path
from typing import Optional

from .data_loader import load_data
from .matcher import MatchingEngine
from .analyzer import DuplicateGrouper, StatisticsAnalyzer
from .reporter import Reporter, CSVExporter, JSONExporter


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """
    GhostPatientDetector - 电子健康卡幽灵患者检测器

    检测区域内同一身份证号对应的多个健康档案，
    分析建档时间差、医院分布、就诊间隔，
    输出「档案合并候选清单」。
    """
    pass


@cli.command()
@click.argument('path', type=click.Path(exists=True))
@click.option('--output', '-o', type=click.Path(), help='输出文件路径')
@click.option('--format', '-f', type=click.Choice(['csv', 'json', 'console']),
              default='console', help='输出格式')
@click.option('--min-confidence', type=click.Choice(['medium', 'high']),
              default='medium', help='最低置信度')
@click.option('--group-by', type=click.Choice(['hospital', 'confidence']),
              default=None, help='分组方式')
@click.option('--verbose', '-v', is_flag=True, help='详细输出')
@click.option('--quiet', '-q', is_flag=True, help='静默模式')
def scan(path: str, output: Optional[str], format: str, min_confidence: str,
         group_by: Optional[str], verbose: bool, quiet: bool):
    """
    扫描患者档案数据，检测重复档案

    PATH: 数据文件路径（CSV 或 JSON）或目录路径
    """
    console = Reporter()

    try:
        # 加载数据
        if not quiet:
            console.console.print(f"[cyan]正在加载数据: {path}[/cyan]")

        records, stats = load_data(path)

        if not records:
            console.console.print("[red]错误: 未加载到任何有效记录[/red]")
            sys.exit(1)

        if not quiet:
            console.console.print(f"[green]成功加载 {len(records)} 条记录[/green]")
            if stats.get('skipped', 0) > 0:
                console.console.print(f"[yellow]跳过 {stats['skipped']} 条无效记录[/yellow]")

        # 运行匹配引擎
        if not quiet:
            console.console.print("[cyan]正在分析重复档案...[/cyan]")

        engine = MatchingEngine()
        match_results = engine.run(records)

        if not quiet:
            console.console.print(f"[green]发现 {len(match_results)} 对匹配记录[/green]")

        # 生成分组
        grouper = DuplicateGrouper()
        groups = grouper.group_results(match_results, records)

        if not quiet:
            console.console.print(f"[green]归组完成，共 {len(groups)} 组重复档案[/green]")

        # 统计分析
        stats_analyzer = StatisticsAnalyzer()
        basic_stats = stats_analyzer.basic_stats(groups)

        # 输出报告
        if format == 'console' or (format == 'console' and not output):
            console.print_summary(basic_stats)
            if groups:
                console.print_groups_table(groups)

        # 导出文件
        if output:
            if format == 'csv':
                exporter = CSVExporter()
                output_path = exporter.export(groups, output)
                if not quiet:
                    console.console.print(f"[green]CSV 已导出: {output_path}[/green]")
            elif format == 'json':
                exporter = JSONExporter()
                output_path = exporter.export(groups, output, basic_stats)
                if not quiet:
                    console.console.print(f"[green]JSON 已导出: {output_path}[/green]")
            else:
                # console format with output - export to file
                with open(output, 'w', encoding='utf-8') as f:
                    console.console.file = f
                    console.print_summary(basic_stats)
                    if groups:
                        console.print_groups_table(groups)
                if not quiet:
                    console.console.print(f"[green]报告已导出: {output}[/green]")

        sys.exit(0)

    except Exception as e:
        console.console.print(f"[red]错误: {str(e)}[/red]")
        if verbose:
            import traceback
            console.console.print(traceback.format_exc())
        sys.exit(1)


if __name__ == '__main__':
    cli()