# GhostPatientDetector

Electronic Health Card Ghost Patient Detector — Detects multiple health archives within a region corresponding to the same ID card number, analyzes archive creation time differences, hospital distribution, and visit intervals, and outputs a "Candidate List for Archive Merging". Supports exporting by county/district health bureau for manual verification and archive merging.

## Features

- **Blocking Strategy**: ID card hash-based pre-grouping to reduce comparison count
- **Multi-level Matching**: Exact match → Fuzzy match → Temporal analysis, layered filtering
- **Visual Report**: Rich colored CLI output with tables, progress bars, and detail panels
- **Multi-format Export**: CSV (for verification) / JSON (for program integration)
- **High Performance**: 10,000 records processed in < 30 seconds

## Technical Architecture

- **Python 3.9+** Pure deterministic rule engine, no LLM dependency
- **CLI**: click library, supports scan / help subcommands
- **Output**: rich library colored terminal output

## Directory Structure

```
ghost-patient-detector/
├── src/                 # Core modules
│   ├── __init__.py
│   ├── data_loader.py   # CSV/JSON data loading
│   ├── matcher.py       # Matching engine (exact/fuzzy/temporal)
│   ├── analyzer.py       # Statistical analyzer
│   ├── reporter.py       # Report generation and export
│   └── cli.py            # CLI entry point
├── data/                 # Sample data
├── output/               # Export results
├── tests/                # Test cases
└── README.md
```

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

```bash
# Scan a single file
python -m ghost_patient_detector scan ./data/ghost_patients_sample.csv

# Scan a directory (batch processing)
python -m ghost_patient_detector scan ./data/

# Specify output format
python -m ghost_patient_detector scan ./data/ --format console
python -m ghost_patient_detector scan ./data/ --format csv --output ./output/result.csv
python -m ghost_patient_detector scan ./data/ --format json --output ./output/result.json
```

### Command Line Arguments

- `scan <path>` - Scan specified file or directory
- `--output <path>` - Specify output file path
- `--format csv|json|console` - Output format (default: console)
- `--min-confidence medium|high` - Minimum confidence filter
- `--group-by hospital` - Group output by hospital
- `--verbose` - Verbose output
- `--quiet` - Quiet mode
- `--version` - Show version

### Output Example

```
┌─────────────────────────────────────────────────┐
│           Ghost Patient Detector                │
│              Detection Report                    │
├─────────────────────────────────────────────────┤
│  Total Archives: 60                              │
│  Duplicate Groups: 10                            │
│  Duplicate Rate: 16.7%                          │
└─────────────────────────────────────────────────┘
```

## Data Format

### CSV Input Format

```csv
id_card_hash,name,birth_date,gender,phone,archive_id,hospital_code,hospital_name,created_at,last_visit_date
a1b2c3d4e5f6g7h8,张三,1990-01-01,男,13800138000,A001,0001,县医院,2023-01-15,2024-06-01
```

### JSON Input Format

```json
[
  {
    "id_card_hash": "a1b2c3d4e5f6g7h8",
    "name": "张三",
    "birth_date": "1990-01-01",
    "gender": "男",
    "phone": "13800138000",
    "archive_id": "A001",
    "hospital_code": "0001",
    "hospital_name": "县医院",
    "created_at": "2023-01-15",
    "last_visit_date": "2024-06-01"
  }
]
```

## Confidence Levels

| Confidence | Condition | Recommended Action |
|------------|-----------|-------------------|
| HIGH | ID card hash + name + birth date completely match | Merge directly |
| MEDIUM | ID card hash matches, name or date slightly differs | Manual verification |
| LOW | Only ID card hash matches, but temporal analysis is abnormal | Ignore or flag |

## Performance

- 1,000 records: < 3 seconds
- 10,000 records: < 30 seconds
- 100,000 records: < 5 minutes

## Development

```bash
# Run tests
pytest tests/ -v

# Run example
python -m ghost_patient_detector scan ./data/ghost_patients_sample.csv --format console
```

## License

MIT License

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
