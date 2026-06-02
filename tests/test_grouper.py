"""
测试分组器与报告模块
"""

import pytest
import tempfile
import csv
import json
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data_loader import PatientRecord
from src.matcher import MatchResult, MatchingEngine
from src.analyzer import DuplicateGroup, DuplicateGrouper, StatisticsAnalyzer
from src.reporter import Reporter, CSVExporter, JSONExporter


class TestDuplicateGrouper:
    """测试重复档案分组器"""

    def test_grouper_two_pairs(self):
        """测试二对二匹配"""
        r1 = PatientRecord(id_card_hash='ABC12345', name='张三', archive_id='ARCH001', created_at='2023-01-01')
        r2 = PatientRecord(id_card_hash='ABC12345', name='张三', archive_id='ARCH002', created_at='2023-06-01')

        engine = MatchingEngine()
        results = engine.run([r1, r2])

        grouper = DuplicateGrouper()
        groups = grouper.group_results(results, [r1, r2])

        assert len(groups) == 1
        assert groups[0].suggested_action == 'merge'

    def test_grouper_three_records_chain(self):
        """测试链式匹配（A-B, B-C → A,B,C同组）"""
        r1 = PatientRecord(id_card_hash='ABC12345', name='张三', archive_id='ARCH001', created_at='2023-01-01')
        r2 = PatientRecord(id_card_hash='ABC12345', name='张三', archive_id='ARCH002', created_at='2023-06-01')
        r3 = PatientRecord(id_card_hash='ABC12345', name='张三', archive_id='ARCH003', created_at='2024-01-01')

        engine = MatchingEngine()
        results = engine.run([r1, r2, r3])

        grouper = DuplicateGrouper()
        groups = grouper.group_results(results, [r1, r2, r3])

        assert len(groups) == 1
        assert len(groups[0].archive_ids) == 3

    def test_grouper_disconnected_pairs(self):
        """测试不相连的两对（各自独立组）"""
        r1 = PatientRecord(id_card_hash='ABC12345', name='张三', archive_id='ARCH001', created_at='2023-01-01')
        r2 = PatientRecord(id_card_hash='ABC12345', name='张三', archive_id='ARCH002', created_at='2023-06-01')
        r3 = PatientRecord(id_card_hash='XYZ99999', name='李四', archive_id='ARCH003', created_at='2022-01-01')
        r4 = PatientRecord(id_card_hash='XYZ99999', name='李四', archive_id='ARCH004', created_at='2023-01-01')

        engine = MatchingEngine()
        results = engine.run([r1, r2, r3, r4])

        grouper = DuplicateGrouper()
        groups = grouper.group_results(results, [r1, r2, r3, r4])

        assert len(groups) == 2


class TestCSVExporter:
    """测试 CSV 导出"""

    def test_csv_export(self):
        """测试 CSV 导出"""
        r1 = PatientRecord(id_card_hash='ABC12345', name='张三', archive_id='ARCH001',
                          hospital_code='H001', hospital_name='医院A', created_at='2023-01-01')
        r2 = PatientRecord(id_card_hash='ABC12345', name='张三', archive_id='ARCH002',
                          hospital_code='H002', hospital_name='医院B', created_at='2023-06-01')

        engine = MatchingEngine()
        results = engine.run([r1, r2])
        groups = DuplicateGrouper().group_results(results, [r1, r2])

        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            tmppath = f.name

        exporter = CSVExporter()
        exporter.export(groups, tmppath)

        with open(tmppath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)

        assert len(rows) == 1
        assert rows[0]['group_id'] == 'DG-0001'
        assert 'ARCH001' in rows[0]['archive_ids']


class TestJSONExporter:
    """测试 JSON 导出"""

    def test_json_export(self):
        """测试 JSON 导出"""
        r1 = PatientRecord(id_card_hash='ABC12345', name='张三', archive_id='ARCH001',
                          hospital_code='H001', hospital_name='医院A', created_at='2023-01-01')
        r2 = PatientRecord(id_card_hash='ABC12345', name='张三', archive_id='ARCH002',
                          hospital_code='H002', hospital_name='医院B', created_at='2023-06-01')

        engine = MatchingEngine()
        results = engine.run([r1, r2])
        groups = DuplicateGrouper().group_results(results, [r1, r2])

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            tmppath = f.name

        exporter = JSONExporter()
        exporter.export(groups, tmppath, {'total_groups': 1})

        with open(tmppath, 'r', encoding='utf-8') as f:
            data = json.load(f)

        assert 'summary' in data
        assert 'groups' in data
        assert len(data['groups']) == 1


class TestStatisticsAnalyzer:
    """测试统计分析器"""

    def test_basic_stats(self):
        """测试基础统计"""
        r1 = PatientRecord(id_card_hash='ABC12345', name='张三', archive_id='ARCH001',
                          hospital_code='H001', hospital_name='医院A', created_at='2023-01-01')
        r2 = PatientRecord(id_card_hash='ABC12345', name='张三', archive_id='ARCH002',
                          hospital_code='H002', hospital_name='医院B', created_at='2023-06-01')

        groups = DuplicateGrouper().group_results(MatchingEngine().run([r1, r2]), [r1, r2])
        stats = StatisticsAnalyzer().basic_stats(groups)

        assert stats['total_groups'] == 1
        assert stats['merge_candidates'] == 1


if __name__ == '__main__':
    pytest.main([__file__, '-v'])