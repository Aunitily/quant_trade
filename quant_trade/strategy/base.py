"""
策略基类模块
"""
from enum import Enum
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
import pandas as pd
from loguru import logger


class SignalType(Enum):
    """信号类型"""
    BUY = "BUY"           # 买入
    SELL = "SELL"         # 卖出
    HOLD = "HOLD"         # 持有
    STOP_LOSS = "STOP"    # 止损
    TAKE_PROFIT = "TP"    # 止盈


@dataclass
class Signal:
    """交易信号"""
    symbol: str
    signal_type: SignalType
    price: float
    volume: int = 0
    timestamp: datetime = field(default_factory=datetime.now)
    reason: str = ""


class BaseStrategy(ABC):
    """策略基类"""
    
    name: str = "BaseStrategy"
    description: str = "策略基类"
    
    def __init__(self, params: dict | None = None):
        self.params = params or {}
        self.signals: list[Signal] = []
    
    @abstractmethod
    def on_bar(self, bar: pd.Series, context: dict) -> Signal | None:
        """
        每根 K 线回调
        
        Args:
            bar: 当前 K 线数据
            context: 上下文数据 (持仓、资金等)
        
        Returns:
            交易信号或 None
        """
        pass
    
    def on_tick(self, tick: pd.Series, context: dict) -> Signal | None:
        """Tick 级别回调 (可选)"""
        return None
    
    def generate_signal(self, symbol: str, signal_type: SignalType,
                        price: float, volume: int = 0, reason: str = "") -> Signal:
        """生成交易信号"""
        signal = Signal(
            symbol=symbol,
            signal_type=signal_type,
            price=price,
            volume=volume,
            reason=reason,
        )
        self.signals.append(signal)
        logger.info(f"[{self.name}] {signal_type.value} {symbol} @ {price:.2f} | {reason}")
        return signal
    
    def reset(self):
        """重置策略状态"""
        self.signals.clear()
