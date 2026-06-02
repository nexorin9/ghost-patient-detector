"""
分析器模块
包含重复档案分组器和统计分析器
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from datetime import datetime


@dataclass
class DuplicateGroup:
    """重复档案分组数据类"""
    group_id: str
    archive_ids: List[str] = field(default_factory=list)
    id_card_hash: str = ""
    records: List = field(default_factory=list)
    confidence_breakdown: Dict = field(default_factory=dict)
    suggested_action: str = "verify"  # merge/verify/ignore

    def add_record(self, record) -> None:
        """添加记录到分组"""
        if record.archive_id not in self.archive_ids:
            self.archive_ids.append(record.archive_id)
            self.records.append(record)

    def merge_with(self, other: 'DuplicateGroup') -> None:
        """合并另一个分组"""
        for archive_id in other.archive_ids:
            if archive_id not in self.archive_ids:
                self.archive_ids.append(archive_id)
                self.records.append(other)

        # 合并置信度详情
        for key, value in other.confidence_breakdown.items():
            if key not in self.confidence_breakdown:
                self.confidence_breakdown[key] = value

    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "group_id": self.group_id,
            "archive_ids": self.archive_ids,
            "id_card_hash": self.id_card_hash,
            "confidence_breakdown": self.confidence_breakdown,
            "suggested_action": self.suggested_action,
            "record_count": len(self.records)
        }


class DuplicateGrouper:
    """重复档案分组器
    将 MatchResult 列表转换为 DuplicateGroup 列表
    使用并查集（Union-Find）处理多对多关系
    """

    class _UnionFind:
        """并查集实现"""

        def __init__(self):
            self.parent = {}
            self.rank = {}

        def find(self, x: str) -> str:
            """查找根节点"""
            if x not in self.parent:
                self.parent[x] = x
                self.rank[x] = 0
            if self.parent[x] != x:
                self.parent[x] = self.find(self.parent[x])
            return self.parent[x]

        def union(self, x: str, y: str) -> None:
            """合并两个集合"""
            root_x = self.find(x)
            root_y = self.find(y)

            if root_x != root_y:
                # 按秩合并
                if self.rank[root_x] < self.rank[root_y]:
                    self.parent[root_x] = root_y
                elif self.rank[root_x] > self.rank[root_y]:
                    self.parent[root_y] = root_x
                else:
                    self.parent[root_y] = root_x
                    self.rank[root_x] += 1

        def get_groups(self) -> Dict[str, List[str]]:
            """获取所有分组"""
            groups = {}
            for element in self.parent:
                root = self.find(element)
                if root not in groups:
                    groups[root] = []
                groups[root].append(element)
            return groups

    def group_results(self, results: List, all_records: List) -> List[DuplicateGroup]:
        """
        将匹配结果分组
        处理多对多关系（例如：档案A匹配档案B，档案B匹配档案C → 三者同组）
        """
        if not results:
            return []

        # 构建并查集
        uf = self._UnionFind()
        archive_to_record = {r.archive_id: r for r in all_records}

        for result in results:
            uf.union(result.record_a_id, result.record_b_id)

        # 获取分组
        raw_groups = uf.get_groups()

        # 转换为 DuplicateGroup 对象
        duplicate_groups = []
        for root, archive_ids in raw_groups.items():
            if len(archive_ids) < 2:
                continue

            group = DuplicateGroup(
                group_id=f"DG-{len(duplicate_groups) + 1:04d}",
                archive_ids=archive_ids,
                records=[archive_to_record[aid] for aid in archive_ids if aid in archive_to_record]
            )

            # 设置身份证哈希
            if archive_ids and archive_ids[0] in archive_to_record:
                group.id_card_hash = archive_to_record[archive_ids[0]].id_card_hash

            # 计算综合置信度
            group_results = [
                r for r in results
                if r.record_a_id in archive_ids and r.record_b_id in archive_ids
            ]
            confidence_scores = [r.confidence for r in group_results]
            if "high" in confidence_scores:
                group.suggested_action = "merge"
            elif "medium" in confidence_scores:
                group.suggested_action = "verify"
            else:
                group.suggested_action = "ignore"

            # 设置置信度详情
            group.confidence_breakdown = {
                "count_high": confidence_scores.count("high"),
                "count_medium": confidence_scores.count("medium"),
                "count_low": confidence_scores.count("low")
            }

            duplicate_groups.append(group)

        return duplicate_groups


class StatisticsAnalyzer:
    """统计分析器"""

    def basic_stats(self, groups: List[DuplicateGroup]) -> Dict:
        """
        计算基础统计量
        总档案数、重复档案组数、重复率、按医院分布、按置信度分布
        """
        stats = {
            "total_groups": len(groups),
            "total_archives": sum(len(g.archive_ids) for g in groups),
            "merge_candidates": sum(1 for g in groups if g.suggested_action == "merge"),
            "verify_candidates": sum(1 for g in groups if g.suggested_action == "verify"),
            "ignore_count": sum(1 for g in groups if g.suggested_action == "ignore"),
            "by_confidence": {
                "high": sum(1 for g in groups if g.confidence_breakdown.get("count_high", 0) > 0),
                "medium": sum(1 for g in groups if g.confidence_breakdown.get("count_medium", 0) > 0),
                "low": sum(1 for g in groups if g.confidence_breakdown.get("count_low", 0) > 0)
            }
        }

        # 按医院分布
        hospital_dist = {}
        for group in groups:
            for record in group.records:
                hospital = record.hospital_name or record.hospital_code or "Unknown"
                if hospital not in hospital_dist:
                    hospital_dist[hospital] = 0
                hospital_dist[hospital] += 1
        stats["by_hospital"] = hospital_dist

        return stats

    def temporal_stats(self, groups: List[DuplicateGroup]) -> Dict:
        """
        计算时序统计
        各组建档时间差分布、跨医院分布、最近就诊时间分布
        """
        time_diff_distribution = {
            "<1年": 0,
            "1-3年": 0,
            "3-5年": 0,
            ">5年": 0
        }

        visit_distribution = {
            "<30天": 0,
            "30-90天": 0,
            "90-180天": 0,
            ">180天": 0
        }

        cross_hospital_count = 0

        for group in groups:
            if len(group.records) < 2:
                continue

            # 检查是否跨医院
            hospitals = set()
            for record in group.records:
                hospitals.add(record.hospital_code)
            if len(hospitals) > 1:
                cross_hospital_count += 1

            # 计算建档时间差
            try:
                dates = []
                for record in group.records:
                    if record.created_at:
                        dates.append(datetime.strptime(record.created_at, "%Y-%m-%d"))
                if len(dates) >= 2:
                    time_diff = abs((max(dates) - min(dates)).days)
                    if time_diff < 365:
                        time_diff_distribution["<1年"] += 1
                    elif time_diff < 365 * 3:
                        time_diff_distribution["1-3年"] += 1
                    elif time_diff < 365 * 5:
                        time_diff_distribution["3-5年"] += 1
                    else:
                        time_diff_distribution[">5年"] += 1
            except Exception:
                pass

            # 最近就诊时间分布
            try:
                for record in group.records:
                    if record.last_visit_date:
                        last_visit = datetime.strptime(record.last_visit_date, "%Y-%m-%d")
                        days_since = (datetime.now() - last_visit).days
                        if days_since < 30:
                            visit_distribution["<30天"] += 1
                        elif days_since < 90:
                            visit_distribution["30-90天"] += 1
                        elif days_since < 180:
                            visit_distribution["90-180天"] += 1
                        else:
                            visit_distribution[">180天"] += 1
            except Exception:
                pass

        return {
            "time_diff_distribution": time_diff_distribution,
            "visit_distribution": visit_distribution,
            "cross_hospital_count": cross_hospital_count,
            "cross_hospital_rate": cross_hospital_count / len(groups) if groups else 0
        }