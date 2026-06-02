"""
测试数据加载模块
"""

import pytest
import tempfile
import csv
import json
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.data_loader import PatientRecord, load_csv, load_json, load_data


class TestLoadCSV:
    """测试 CSV 加载"""

    def test_load_csv_normal(self):
        """测试正常 CSV 加载"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['id_card_hash', 'name', 'birth_date', 'gender', 'phone', 'archive_id', 'hospital_code', 'hospital_name', 'created_at', 'last_visit_date'])
            writer.writeheader()
            writer.writerow({
                'id_card_hash': 'ABC12345',
                'name': '张三',
                'birth_date': '1990-01-01',
                'gender': '男',
                'phone': '13800138000',
                'archive_id': 'ARCH001',
                'hospital_code': 'H001',
                'hospital_name': '测试医院',
                'created_at': '2023-01-01',
                'last_visit_date': '2024-01-01'
            })
            path = f.name

        records, stats = load_csv(path)
        assert len(records) == 1
        assert records[0].name == '张三'
        assert stats['loaded'] == 1
        assert stats['skipped'] == 0

    def test_load_csv_missing_field(self):
        """测试缺失字段处理"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['id_card_hash', 'name', 'birth_date'])
            writer.writeheader()
            writer.writerow({'id_card_hash': 'ABC12345', 'name': '张三', 'birth_date': '1990-01-01'})
            path = f.name

        records, stats = load_csv(path)
        assert stats['skipped'] == 1

    def test_load_csv_empty_hash(self):
        """测试空身份证哈希"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['id_card_hash', 'name', 'birth_date', 'gender', 'phone', 'archive_id', 'hospital_code', 'hospital_name', 'created_at', 'last_visit_date'])
            writer.writeheader()
            writer.writerow({
                'id_card_hash': '',
                'name': '张三',
                'birth_date': '1990-01-01',
                'gender': '男',
                'phone': '13800138000',
                'archive_id': 'ARCH001',
                'hospital_code': 'H001',
                'hospital_name': '测试医院',
                'created_at': '2023-01-01',
                'last_visit_date': '2024-01-01'
            })
            path = f.name

        records, stats = load_csv(path)
        assert stats['skipped'] == 1


class TestLoadJSON:
    """测试 JSON 加载"""

    def test_load_json_normal(self):
        """测试正常 JSON 加载"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump([{
                'id_card_hash': 'ABC12345',
                'name': '张三',
                'birth_date': '1990-01-01',
                'gender': '男',
                'phone': '13800138000',
                'archive_id': 'ARCH001',
                'hospital_code': 'H001',
                'hospital_name': '测试医院',
                'created_at': '2023-01-01',
                'last_visit_date': '2024-01-01'
            }], f)
            path = f.name

        records, stats = load_json(path)
        assert len(records) == 1
        assert stats['loaded'] == 1

    def test_load_json_nested(self):
        """测试嵌套 JSON 结构"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump({'data': [{
                'id_card_hash': 'ABC12345',
                'name': '张三',
                'birth_date': '1990-01-01',
                'gender': '男',
                'phone': '13800138000',
                'archive_id': 'ARCH001',
                'hospital_code': 'H001',
                'hospital_name': '测试医院',
                'created_at': '2023-01-01',
                'last_visit_date': '2024-01-01'
            }]}, f)
            path = f.name

        records, stats = load_json(path)
        assert len(records) == 1


class TestLoadData:
    """测试数据加载入口函数"""

    def test_load_data_auto_format(self):
        """测试自动格式选择"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False, encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['id_card_hash', 'name', 'birth_date', 'gender', 'phone', 'archive_id', 'hospital_code', 'hospital_name', 'created_at', 'last_visit_date'])
            writer.writeheader()
            writer.writerow({
                'id_card_hash': 'ABC12345',
                'name': '张三',
                'birth_date': '1990-01-01',
                'gender': '男',
                'phone': '13800138000',
                'archive_id': 'ARCH001',
                'hospital_code': 'H001',
                'hospital_name': '测试医院',
                'created_at': '2023-01-01',
                'last_visit_date': '2024-01-01'
            })
            csv_path = f.name

        records, stats = load_data(csv_path)
        assert len(records) == 1

    def test_load_data_unsupported_format(self):
        """测试不支持的格式"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False, encoding='utf-8') as f:
            f.write('test')
            path = f.name

        records, stats = load_data(path)
        assert len(records) == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])