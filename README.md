# QuantTrade - 基于 akshare 的 A 股量化交易平台

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 抓取实时行情
python main.py quote 000001

# 抓取今日全部数据 + 技术指标
python main.py today 000001

# 查看 A 股列表
python main.py list

# 查看指数成分
python main.py index 000300

# 宏观经济数据
python main.py macro
```

## 项目结构

```
quant_trade/
├── main.py                    # 统一入口 CLI
├── requirements.txt           # 依赖
├── config/
│   └── settings.py            # 全局配置 (市场/交易/风控)
└── quant_trade/
    ├── data/
    │   └── fetcher.py         # 数据层 (腾讯行情 + akshare)
    ├── strategy/
    │   └── base.py            # 策略基类 + 信号定义
    ├── backtest/
    │   └── engine.py          # 回测引擎
    ├── risk/
    │   └── manager.py         # 风控管理 (VaR/CVaR/止损止盈)
    └── utils/
        └── indicators.py      # 技术指标 (MACD/RSI/布林带/KDJ)
```

## 数据源

- **主数据源**: 腾讯行情 (`qt.gtimg.cn`) —— 实时行情、盘口五档
- **备用数据源**: akshare (东方财富/新浪) —— 日线、指数、宏观数据

## 核心功能

| 模块 | 功能 |
|------|------|
| `DataFetcher` | 实时行情、日线、指数、成分股、CPI/PMI |
| `BaseStrategy` | 策略基类，支持 K 线/Tick 回调，内置止损止盈 |
| `BacktestEngine` | 完整回测，输出夏普比率、最大回撤、盈亏比 |
| `RiskManager` | 仓位检查、回撤监控、VaR/CVaR 计算 |
| `TechnicalIndicators` | MACD、RSI、布林带、KDJ、ATR、OBV |
