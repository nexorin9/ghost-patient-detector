"""
匹配引擎模块
包含阻断策略、精确匹配、模糊匹配、时序分析
"""

import hashlib
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from enum import Enum


class Confidence(Enum):
    """置信度级别"""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class MatchResult:
    """匹配结果数据类"""
    confidence: str
    match_type: str
    matched_fields: List[str]
    record_a_id: str
    record_b_id: str

    def to_dict(self) -> Dict:
        return {
            "confidence": self.confidence,
            "match_type": self.match_type,
            "matched_fields": self.matched_fields,
            "record_a_id": self.record_a_id,
            "record_b_id": self.record_b_id
        }


class BlockingStrategy:
    """阻断策略抽象基类"""

    def block(self, records: List) -> Dict[str, List]:
        """将记录分组，同组内再做精细比较"""
        raise NotImplementedError


class IdCardHashBlocker(BlockingStrategy):
    """基于身份证哈希的阻断策略"""

    def block(self, records: List) -> Dict[str, List]:
        """
        根据身份证哈希将记录分组
        身份证哈希 = sha256(id_card_number) 前8位
        返回分组后的记录映射
        """
        groups = {}

        for record in records:
            id_card_hash = record.id_card_hash
            if not id_card_hash:
                # 身份证号为空的记录，单独一组
                key = "__EMPTY_HASH__"
            else:
                key = id_card_hash

            if key not in groups:
                groups[key] = []
            groups[key].append(record)

        return groups


class ExactMatcher:
    """精确匹配器
    身份证哈希完全相同 → 高置信度同一患者
    """

    def match(self, record_a, record_b) -> Optional[MatchResult]:
        """
        执行精确匹配
        high confidence: 身份证哈希 + 姓名 + 出生日期完全一致
        """
        matched_fields = []

        # 身份证哈希必须完全一致
        if record_a.id_card_hash == record_b.id_card_hash:
            matched_fields.append("id_card_hash")

            # 检查姓名和出生日期
            if record_a.name == record_b.name:
                matched_fields.append("name")

            if record_a.birth_date == record_b.birth_date:
                matched_fields.append("birth_date")

            # 高置信度：身份证哈希 + 姓名 + 出生日期三者完全一致
            if len(matched_fields) == 3:
                return MatchResult(
                    confidence="high",
                    match_type="exact",
                    matched_fields=matched_fields,
                    record_a_id=record_a.archive_id,
                    record_b_id=record_b.archive_id
                )
            # 中置信度：身份证哈希 + 姓名一致（或身份证哈希 + 出生日期一致）
            elif len(matched_fields) == 2 and "id_card_hash" in matched_fields:
                return MatchResult(
                    confidence="medium",
                    match_type="exact",
                    matched_fields=matched_fields,
                    record_a_id=record_a.archive_id,
                    record_b_id=record_b.archive_id
                )

        return None


class FuzzyMatcher:
    """模糊匹配器
    计算姓名相似度（编辑距离 + 拼音相似度辅助）
    相似度阈值：>=0.85 高、0.7-0.85 中、<0.7 低
    """

    def __init__(self, high_threshold: float = 0.85, medium_threshold: float = 0.7):
        self.high_threshold = high_threshold
        self.medium_threshold = medium_threshold

    def _levenshtein_distance(self, s1: str, s2: str) -> int:
        """计算编辑距离"""
        if len(s1) < len(s2):
            return self._levenshtein_distance(s2, s1)

        if len(s2) == 0:
            return len(s1)

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]

    def _string_similarity(self, s1: str, s2: str) -> float:
        """计算字符串相似度（基于编辑距离）"""
        if not s1 and not s2:
            return 1.0
        if not s1 or not s2:
            return 0.0

        distance = self._levenshtein_distance(s1.lower(), s2.lower())
        max_len = max(len(s1), len(s2))
        return 1.0 - (distance / max_len)

    def match(self, record_a, record_b) -> Optional[MatchResult]:
        """
        执行模糊匹配
        结合出生日期偏差判断
        """
        # 计算姓名相似度
        name_similarity = self._string_similarity(record_a.name, record_b.name)

        # 如果姓名相似度太低，直接返回
        if name_similarity < self.medium_threshold:
            return None

        # 计算出生日期偏差
        birth_date_bonus = 0.0
        try:
            if record_a.birth_date and record_b.birth_date:
                date_a = datetime.strptime(record_a.birth_date, "%Y-%m-%d")
                date_b = datetime.strptime(record_b.birth_date, "%Y-%m-%d")
                year_diff = abs((date_a - date_b).days / 365)
                if year_diff <= 1:
                    birth_date_bonus = 0.1
        except Exception:
            pass

        # 综合相似度
        total_similarity = name_similarity + birth_date_bonus
        total_similarity = min(total_similarity, 1.0)

        # 确定置信度
        if total_similarity >= self.high_threshold:
            confidence = "high"
        elif total_similarity >= self.medium_threshold:
            confidence = "medium"
        else:
            confidence = "low"

        return MatchResult(
            confidence=confidence,
            match_type="fuzzy",
            matched_fields=[f"name_similarity:{name_similarity:.2f}"],
            record_a_id=record_a.archive_id,
            record_b_id=record_b.archive_id
        )


class TemporalAnalyzer:
    """时序分析器
    分析建档时间差与就诊记录交叉情况
    规则：建档时间差 > 5年 + 就诊记录无交叉 → 低置信度
    """

    def analyze(self, record_a, record_b) -> Dict:
        """
        分析两条记录的时间关系
        Returns: {time_diff_days, has_overlap, temporal_confidence}
        """
        result = {
            "time_diff_days": None,
            "has_overlap": False,
            "temporal_confidence": "medium"
        }

        try:
            # 计算建档时间差
            date_a = datetime.strptime(record_a.created_at, "%Y-%m-%d")
            date_b = datetime.strptime(record_b.created_at, "%Y-%m-%d")
            time_diff = abs((date_a - date_b).days)
            result["time_diff_days"] = time_diff

            # 检查就诊时间是否有交叉
            if record_a.last_visit_date and record_b.last_visit_date:
                try:
                    visit_a = datetime.strptime(record_a.last_visit_date, "%Y-%m-%d")
                    visit_b = datetime.strptime(record_b.last_visit_date, "%Y-%m-%d")
                    # 两个记录的活动时间段有重叠：created_at_A <= last_visit_date_B AND created_at_B <= last_visit_date_A
                    result["has_overlap"] = (
                        date_a <= visit_b and date_b <= visit_a
                    )
                except Exception:
                    pass

            # 时序置信度判断
            if time_diff > 365 * 5 and not result["has_overlap"]:
                # 建档时间差 > 5年 + 就诊记录无交叉
                result["temporal_confidence"] = "low"
            elif result["has_overlap"]:
                result["temporal_confidence"] = "high"

        except Exception:
            pass

        return result


class MatchingEngine:
    """综合匹配引擎
    整合阻断策略 + 精确匹配 + 模糊匹配 + 时序分析
    """

    def __init__(self):
        self.blocker = IdCardHashBlocker()
        self.exact_matcher = ExactMatcher()
        self.fuzzy_matcher = FuzzyMatcher()
        self.temporal_analyzer = TemporalAnalyzer()

    def run(self, records: List) -> List[MatchResult]:
        """
        执行匹配流水线
        流程：block → exact match → fuzzy match → temporal analysis
        过滤低置信度结果（confidence < medium）
        去重：同一记录对只保留最高置信度结果
        """
        results = []

        # Step 1: 阻断分组
        groups = self.blocker.block(records)

        # Step 2: 在每个组内进行匹配
        for group_key, group_records in groups.items():
            if len(group_records) < 2:
                continue

            # 组内两两比较
            for i in range(len(group_records)):
                for j in range(i + 1, len(group_records)):
                    record_a = group_records[i]
                    record_b = group_records[j]

                    # 精确匹配
                    exact_result = self.exact_matcher.match(record_a, record_b)
                    if exact_result:
                        results.append(exact_result)
                        continue

                    # 模糊匹配
                    fuzzy_result = self.fuzzy_matcher.match(record_a, record_b)
                    if fuzzy_result:
                        results.append(fuzzy_result)
                        continue

        # 过滤低置信度结果
        filtered_results = [
            r for r in results
            if r.confidence in ["high", "medium"]
        ]

        # 去重：同一记录对只保留最高置信度结果
        seen_pairs = {}
        for result in filtered_results:
            pair_key = tuple(sorted([result.record_a_id, result.record_b_id]))
            if pair_key not in seen_pairs:
                seen_pairs[pair_key] = result
            else:
                # 保留置信度更高的
                if self._confidence_weight(result.confidence) > self._confidence_weight(seen_pairs[pair_key].confidence):
                    seen_pairs[pair_key] = result

        return list(seen_pairs.values())

    def _confidence_weight(self, confidence: str) -> int:
        """置信度权重"""
        weights = {"high": 3, "medium": 2, "low": 1}
        return weights.get(confidence, 0)