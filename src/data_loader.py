"""
数据加载模块
负责从 CSV/JSON 文件加载患者档案数据
"""

import csv
import json
import hashlib
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple, Union
from datetime import datetime
from pathlib import Path


@dataclass
class PatientRecord:
    """患者档案数据类"""
    id: Optional[int] = None
    id_card_hash: str = ""
    name: str = ""
    birth_date: str = ""
    gender: str = ""
    phone: str = ""
    archive_id: str = ""
    hospital_code: str = ""
    hospital_name: str = ""
    created_at: str = ""
    last_visit_date: str = ""

    def validate_record(self) -> Tuple[bool, List[str]]:
        """
        校验必填字段
        Returns: (is_valid, error_messages)
        """
        errors = []
        if not self.id_card_hash:
            errors.append("身份证哈希不能为空")
        if not self.name:
            errors.append("姓名不能为空")
        if not self.created_at:
            errors.append("建档时间不能为空")
        return len(errors) == 0, errors

    @classmethod
    def from_dict(cls, data: Dict) -> 'PatientRecord':
        """从字典创建实例"""
        return cls(
            id=data.get("id"),
            id_card_hash=data.get("id_card_hash", ""),
            name=data.get("name", ""),
            birth_date=data.get("birth_date", ""),
            gender=data.get("gender", ""),
            phone=data.get("phone", ""),
            archive_id=data.get("archive_id", ""),
            hospital_code=data.get("hospital_code", ""),
            hospital_name=data.get("hospital_name", ""),
            created_at=data.get("created_at", ""),
            last_visit_date=data.get("last_visit_date", "")
        )

    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "id": self.id,
            "id_card_hash": self.id_card_hash,
            "name": self.name,
            "birth_date": self.birth_date,
            "gender": self.gender,
            "phone": self.phone,
            "archive_id": self.archive_id,
            "hospital_code": self.hospital_code,
            "hospital_name": self.hospital_name,
            "created_at": self.created_at,
            "last_visit_date": self.last_visit_date
        }


def load_csv(path: Union[str, Path]) -> Tuple[List[PatientRecord], Dict]:
    """
    加载 CSV 文件
    CSV 列：id_card_hash, name, birth_date, gender, phone, archive_id,
            hospital_code, hospital_name, created_at, last_visit_date
    """
    records = []
    skipped = 0
    stats = {"total": 0, "loaded": 0, "skipped": 0}

    with open(path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            stats["total"] += 1
            # 跳过空行
            if not row or not row.get('id_card_hash'):
                skipped += 1
                continue

            try:
                record = PatientRecord.from_dict(row)
                is_valid, errors = record.validate_record()
                if not is_valid:
                    skipped += 1
                    continue
                records.append(record)
            except Exception:
                skipped += 1
                continue

    stats["loaded"] = len(records)
    stats["skipped"] = skipped
    return records, stats


def load_json(path: Union[str, Path]) -> Tuple[List[PatientRecord], Dict]:
    """
    加载 JSON 文件
    JSON 格式：记录数组
    """
    records = []
    skipped = 0
    stats = {"total": 0, "loaded": 0, "skipped": 0}

    # 尝试不同编码
    for encoding in ['utf-8', 'gbk']:
        try:
            with open(path, 'r', encoding=encoding) as f:
                data = json.load(f)
            break
        except UnicodeDecodeError:
            continue
        except Exception:
            return [], stats

    # 支持嵌套结构
    if isinstance(data, dict):
        if "records" in data:
            data = data["records"]
        elif "data" in data:
            data = data["data"]

    if not isinstance(data, list):
        data = [data]

    for item in data:
        stats["total"] += 1
        if not item:
            skipped += 1
            continue

        try:
            record = PatientRecord.from_dict(item)
            is_valid, errors = record.validate_record()
            if not is_valid:
                skipped += 1
                continue
            records.append(record)
        except Exception:
            skipped += 1
            continue

    stats["loaded"] = len(records)
    stats["skipped"] = skipped
    return records, stats


def load_data(path: Union[str, Path]) -> Tuple[List[PatientRecord], Dict]:
    """
    加载数据的入口函数
    根据文件扩展名自动选择 CSV 或 JSON 加载器
    支持目录批量加载
    """
    path = Path(path)

    # 支持目录批量加载
    if path.is_dir():
        all_records = []
        stats = {"files": 0, "total": 0, "loaded": 0, "skipped": 0}

        for pattern in ["*.csv", "*.json"]:
            for file_path in path.glob(pattern):
                stats["files"] += 1
                try:
                    if file_path.suffix == '.csv':
                        records, file_stats = load_csv(file_path)
                    else:
                        records, file_stats = load_json(file_path)

                    all_records.extend(records)
                    for key in ["total", "loaded", "skipped"]:
                        stats[key] += file_stats.get(key, 0)
                except Exception:
                    stats["files"] -= 1
                    continue

        return all_records, stats

    # 单文件加载
    if path.suffix == '.csv':
        return load_csv(path)
    elif path.suffix == '.json':
        return load_json(path)
    else:
        return [], {"error": "unsupported file format"}


def hash_id_card(id_card: str) -> str:
    """对身份证号进行 SHA256 哈希，取前8位"""
    return hashlib.sha256(id_card.encode()).hexdigest()[:8].upper()