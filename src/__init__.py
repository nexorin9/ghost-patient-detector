"""
GhostPatientDetector - 电子健康卡幽灵患者检测器
检测区域内同一身份证号对应的多个健康档案
"""

__version__ = "0.1.0"
__author__ = "GhostPatientDetector Team"

from .data_loader import PatientRecord, load_data, load_csv, load_json
from .matcher import MatchResult, MatchingEngine, ExactMatcher, FuzzyMatcher, TemporalAnalyzer
from .analyzer import DuplicateGroup, DuplicateGrouper, StatisticsAnalyzer
from .reporter import Reporter, CSVExporter, JSONExporter
from .cli import cli

__all__ = [
    "PatientRecord",
    "load_data",
    "load_csv",
    "load_json",
    "MatchResult",
    "MatchingEngine",
    "ExactMatcher",
    "FuzzyMatcher",
    "TemporalAnalyzer",
    "DuplicateGroup",
    "DuplicateGrouper",
    "StatisticsAnalyzer",
    "Reporter",
    "CSVExporter",
    "JSONExporter",
    "cli",
]