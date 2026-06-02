"""
测试匹配引擎模块
"""

import pytest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data_loader import PatientRecord
from src.matcher import (
    ExactMatcher, FuzzyMatcher, TemporalAnalyzer,
    MatchingEngine, IdCardHashBlocker
)


class TestExactMatcher:
    """测试精确匹配器"""

    def test_exact_match_high_confidence(self):
        """测试高置信度匹配：身份证哈希 + 姓名 + 出生日期完全一致"""
        r1 = PatientRecord(
            id_card_hash='ABC12345', name='张三', birth_date='1990-01-01',
            archive_id='ARCH001', created_at='2023-01-01'
        )
        r2 = PatientRecord(
            id_card_hash='ABC12345', name='张三', birth_date='1990-01-01',
            archive_id='ARCH002', created_at='2023-06-01'
        )

        matcher = ExactMatcher()
        result = matcher.match(r1, r2)

        assert result is not None
        assert result.confidence == 'high'
        assert result.match_type == 'exact'
        assert len(result.matched_fields) == 3

    def test_exact_match_medium_confidence(self):
        """测试中置信度匹配：身份证哈希 + 姓名一致"""
        r1 = PatientRecord(
            id_card_hash='ABC12345', name='张三', birth_date='1990-01-01',
            archive_id='ARCH001', created_at='2023-01-01'
        )
        r2 = PatientRecord(
            id_card_hash='ABC12345', name='张三', birth_date='1985-05-05',
            archive_id='ARCH002', created_at='2023-06-01'
        )

        matcher = ExactMatcher()
        result = matcher.match(r1, r2)

        assert result is not None
        assert result.confidence == 'medium'

    def test_exact_match_no_match(self):
        """测试不匹配：身份证哈希不同"""
        r1 = PatientRecord(
            id_card_hash='ABC12345', name='张三', birth_date='1990-01-01',
            archive_id='ARCH001', created_at='2023-01-01'
        )
        r2 = PatientRecord(
            id_card_hash='XYZ99999', name='张三', birth_date='1990-01-01',
            archive_id='ARCH002', created_at='2023-06-01'
        )

        matcher = ExactMatcher()
        result = matcher.match(r1, r2)

        assert result is None


class TestFuzzyMatcher:
    """测试模糊匹配器"""

    def test_fuzzy_match_high_similarity(self):
        """测试高相似度匹配"""
        r1 = PatientRecord(
            id_card_hash='ABC12345', name='张三', birth_date='1990-01-01',
            archive_id='ARCH001', created_at='2023-01-01'
        )
        # 张三 vs 张三 (same name with birth date within 1 year bonus)
        r2 = PatientRecord(
            id_card_hash='ABC12345', name='张三', birth_date='1990-06-01',  # 6 months apart
            archive_id='ARCH002', created_at='2023-06-01'
        )

        matcher = FuzzyMatcher()
        result = matcher.match(r1, r2)

        assert result is not None
        assert result.confidence in ['high', 'medium']

    def test_fuzzy_match_low_similarity(self):
        """测试低相似度不匹配"""
        r1 = PatientRecord(
            id_card_hash='ABC12345', name='张三', birth_date='1990-01-01',
            archive_id='ARCH001', created_at='2023-01-01'
        )
        r2 = PatientRecord(
            id_card_hash='ABC12345', name='王五', birth_date='1985-05-05',
            archive_id='ARCH002', created_at='2023-06-01'
        )

        matcher = FuzzyMatcher()
        result = matcher.match(r1, r2)

        # 编辑距离太大，相似度 < 0.7，应返回 None
        assert result is None

    def test_levenshtein_distance(self):
        """测试编辑距离计算"""
        matcher = FuzzyMatcher()
        assert matcher._levenshtein_distance('kitten', 'sitting') == 3
        assert matcher._levenshtein_distance('hello', 'hello') == 0

    def test_string_similarity(self):
        """测试字符串相似度"""
        matcher = FuzzyMatcher()
        assert matcher._string_similarity('hello', 'hello') == 1.0
        assert matcher._string_similarity('kitten', 'sitting') < 0.6


class TestTemporalAnalyzer:
    """测试时序分析器"""

    def test_temporal_analyze_overlap(self):
        """测试时间重叠"""
        r1 = PatientRecord(
            id_card_hash='ABC12345', name='张三', archive_id='ARCH001',
            created_at='2023-01-01', last_visit_date='2024-06-01'
        )
        r2 = PatientRecord(
            id_card_hash='ABC12345', name='张三', archive_id='ARCH002',
            created_at='2023-06-01', last_visit_date='2024-12-01'
        )

        analyzer = TemporalAnalyzer()
        result = analyzer.analyze(r1, r2)

        assert result['has_overlap'] is True
        assert result['temporal_confidence'] == 'high'

    def test_temporal_analyze_no_overlap(self):
        """测试时间不重叠"""
        r1 = PatientRecord(
            id_card_hash='ABC12345', name='张三', archive_id='ARCH001',
            created_at='2018-01-01', last_visit_date='2019-01-01'
        )
        r2 = PatientRecord(
            id_card_hash='ABC12345', name='张三', archive_id='ARCH002',
            created_at='2023-06-01', last_visit_date='2024-06-01'
        )

        analyzer = TemporalAnalyzer()
        result = analyzer.analyze(r1, r2)

        assert result['time_diff_days'] > 365 * 5
        assert result['has_overlap'] is False
        assert result['temporal_confidence'] == 'low'


class TestMatchingEngine:
    """测试综合匹配引擎"""

    def test_matching_engine_pipeline(self):
        """测试匹配引擎流水线"""
        r1 = PatientRecord(
            id_card_hash='ABC12345', name='张三', birth_date='1990-01-01',
            archive_id='ARCH001', hospital_code='H001', hospital_name='医院A',
            created_at='2023-01-01', last_visit_date='2024-01-01'
        )
        r2 = PatientRecord(
            id_card_hash='ABC12345', name='张三', birth_date='1990-01-01',
            archive_id='ARCH002', hospital_code='H002', hospital_name='医院B',
            created_at='2023-06-01', last_visit_date='2024-06-01'
        )

        engine = MatchingEngine()
        results = engine.run([r1, r2])

        assert len(results) == 1
        assert results[0].confidence == 'high'


class TestIdCardHashBlocker:
    """测试身份证哈希阻断策略"""

    def test_blocker_groups(self):
        """测试阻断分组"""
        r1 = PatientRecord(id_card_hash='ABC12345', name='张三', archive_id='ARCH001', created_at='2023-01-01')
        r2 = PatientRecord(id_card_hash='ABC12345', name='张三', archive_id='ARCH002', created_at='2023-06-01')
        r3 = PatientRecord(id_card_hash='XYZ99999', name='李四', archive_id='ARCH003', created_at='2022-01-01')

        blocker = IdCardHashBlocker()
        groups = blocker.block([r1, r2, r3])

        assert len(groups) == 2
        assert len(groups['ABC12345']) == 2
        assert len(groups['XYZ99999']) == 1

    def test_blocker_empty_hash(self):
        """测试空哈希处理"""
        r1 = PatientRecord(id_card_hash='', name='张三', archive_id='ARCH001', created_at='2023-01-01')
        r2 = PatientRecord(id_card_hash='', name='李四', archive_id='ARCH002', created_at='2023-06-01')

        blocker = IdCardHashBlocker()
        groups = blocker.block([r1, r2])

        assert '__EMPTY_HASH__' in groups
        assert len(groups['__EMPTY_HASH__']) == 2


if __name__ == '__main__':
    pytest.main([__file__, '-v'])