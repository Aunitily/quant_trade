"""
全局配置模块
"""
from pathlib import Path
from pydantic import BaseModel

# 项目根目录
ROOT_DIR = Path(__file__).parent.parent

# 数据存储目录
DATA_DIR = ROOT_DIR / "quant_trade" / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# 日志目录
LOG_DIR = ROOT_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)


class MarketConfig(BaseModel):
    """市场配置"""
    # 默认股票池
    default_symbols: list[str] = [
        "000300",  # 沪深300
        "000905",  # 中证500
        "000852",  # 中证1000
    ]
    # 默认指数
    default_index: str = "000300"


class TradeConfig(BaseModel):
    """交易配置"""
    initial_capital: float = 1_000_000.0  # 初始资金
    commission_rate: float = 0.0003       # 手续费率(万三)
    slippage: float = 0.001               # 滑点
    stamp_tax: float = 0.001              # 印花税(卖出)


class RiskConfig(BaseModel):
    """风控配置"""
    max_position_ratio: float = 0.3       # 单只股票最大仓位
    max_drawdown: float = 0.2             # 最大回撤限制
    stop_loss_ratio: float = 0.05         # 止损比例
    take_profit_ratio: float = 0.15       # 止盈比例


# 全局配置实例
market_config = MarketConfig()
trade_config = TradeConfig()
risk_config = RiskConfig()
