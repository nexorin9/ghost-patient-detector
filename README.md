# GhostPatientDetector

电子健康卡幽灵患者检测器 — 检测区域内同一身份证号对应的多个健康档案，分析建档时间差、医院分布、就诊间隔，输出「档案合并候选清单」。支持按县/区卫健局导出，便于人工核实与档案合并。

## 功能特点

- **阻断策略**：基于身份证哈希的预分组，减少比较次数
- **多级匹配**：精确匹配 → 模糊匹配 → 时序分析，层层过滤
- **可视化报告**：Rich 彩色 CLI 输出，表格、进度条、详情面板
- **多格式导出**：CSV（便于核对）/ JSON（便于程序对接）
- **高性能**：10000 条记录处理 < 30 秒

## 技术架构

- **Python 3.9+** 纯确定性规则引擎，无 LLM 依赖
- **CLI**：click 库，支持 scan / help 子命令
- **输出**：rich 库彩色终端输出

## 目录结构

```
ghost-patient-detector/
├── src/                 # 核心模块
│   ├── __init__.py
│   ├── data_loader.py   # CSV/JSON 数据加载
│   ├── matcher.py        # 匹配引擎（精确/模糊/时序）
│   ├── analyzer.py       # 统计分析器
│   ├── reporter.py       # 报告生成与导出
│   └── cli.py            # CLI 入口
├── data/                 # 示例数据
├── output/               # 导出结果
├── tests/                # 测试用例
└── README.md
```

## 安装

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本用法

```bash
# 扫描单文件
python -m ghost_patient_detector scan ./data/ghost_patients_sample.csv

# 扫描目录（批量处理）
python -m ghost_patient_detector scan ./data/

# 指定输出格式
python -m ghost_patient_detector scan ./data/ --format console
python -m ghost_patient_detector scan ./data/ --format csv --output ./output/result.csv
python -m ghost_patient_detector scan ./data/ --format json --output ./output/result.json
```

### 命令行参数

- `scan <path>` - 扫描指定文件或目录
- `--output <path>` - 指定输出文件路径
- `--format csv|json|console` - 输出格式（默认 console）
- `--min-confidence medium|high` - 最低置信度过滤
- `--group-by hospital` - 按医院分组输出
- `--verbose` - 详细输出
- `--quiet` - 静默模式
- `--version` - 显示版本

### 输出示例

```
┌─────────────────────────────────────────────────┐
│           Ghost Patient Detector                │
│              检测报告                             │
├─────────────────────────────────────────────────┤
│  总档案数：60                                    │
│  重复组数：10                                    │
│  重复率：16.7%                                   │
└─────────────────────────────────────────────────┘
```

## 数据格式

### CSV 输入格式

```csv
id_card_hash,name,birth_date,gender,phone,archive_id,hospital_code,hospital_name,created_at,last_visit_date
a1b2c3d4e5f6g7h8,张三,1990-01-01,男,13800138000,A001,0001,县医院,2023-01-15,2024-06-01
```

### JSON 输入格式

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

## 置信度说明

| 置信度 | 条件 | 建议操作 |
|--------|------|----------|
| HIGH | 身份证哈希 + 姓名 + 出生日期完全一致 | 直接合并 |
| MEDIUM | 身份证哈希一致，姓名或日期略有差异 | 人工核实 |
| LOW | 仅身份证哈希一致，但时序分析异常 | 忽略或标记 |

## 性能

- 1,000 条记录：< 3 秒
- 10,000 条记录：< 30 秒
- 100,000 条记录：< 5 分钟

## 开发

```bash
# 运行测试
pytest tests/ -v

# 运行示例
python -m ghost_patient_detector scan ./data/ghost_patients_sample.csv --format console
```

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |