"""
风控管理模块
"""
from dataclasses import dataclass
import pandas as pd
import numpy as np
from loguru import logger
from config.settings import risk_config


@dataclass
class RiskCheck:
    """风控检查结果"""
    passed: bool
    reason: str = ""


class RiskManager:
    """风控管理器"""
    
    def __init__(self, config: dict | None = None):
        self.max_position_ratio = risk_config.max_position_ratio
        self.max_drawdown = risk_config.max_drawdown
        self.stop_loss_ratio = risk_config.stop_loss_ratio
        self.take_profit_ratio = risk_config.take_profit_ratio
        
        if config:
            for k, v in config.items():
                if hasattr(self, k):
                    setattr(self, k, v)
    
    def check_position(self, symbol: str, target_ratio: float,
                       current_positions: dict, total_value: float) -> RiskCheck:
        """
        仓位检查
        
        Args:
            symbol: 股票代码
            target_ratio: 目标仓位比例
            current_positions: 当前持仓
            total_value: 总资产
        """
        # 单票仓位限制
        if target_ratio > self.max_position_ratio:
            return RiskCheck(
                False,
                f"{symbol} 目标仓位 {target_ratio:.1%} 超过单票上限 {self.max_position_ratio:.1%}"
            )
        
        # 总仓位限制
        current_ratio = sum(
            p.get("market_value", 0) for p in current_positions.values()
        ) / total_value if total_value > 0 else 0
        
        if current_ratio + target_ratio > 0.95:
            return RiskCheck(False, f"总仓位将超过 95%")
        
        return RiskCheck(True, "仓位检查通过")
    
    def check_drawdown(self, equity_curve: pd.Series) -> RiskCheck:
        """回撤检查"""
        if len(equity_curve) < 2:
            return RiskCheck(True)
        
        cummax = equity_curve.cummax()
        drawdown = (equity_curve - cummax) / cummax
        current_dd = drawdown.iloc[-1]
        
        if abs(current_dd) > self.max_drawdown:
            return RiskCheck(
                False,
                f"当前回撤 {current_dd:.2%} 超过最大回撤限制 {self.max_drawdown:.2%}"
            )
        
        return RiskCheck(True, f"当前回撤 {current_dd:.2%}")
    
    def check_stop_loss(self, entry_price: float, current_price: float) -> RiskCheck:
        """止损检查"""
        pnl_pct = (current_price - entry_price) / entry_price
        if pnl_pct <= -self.stop_loss_ratio:
            return RiskCheck(False, f"触发止损: {pnl_pct:.2%}")
        return RiskCheck(True)
    
    def check_take_profit(self, entry_price: float, current_price: float) -> RiskCheck:
        """止盈检查"""
        pnl_pct = (current_price - entry_price) / entry_price
        if pnl_pct >= self.take_profit_ratio:
            return RiskCheck(False, f"触发止盈: {pnl_pct:.2%}")
        return RiskCheck(True)
    
    def calc_var(self, returns: pd.Series, confidence: float = 0.95) -> float:
        """计算 VaR (Value at Risk)"""
        if len(returns) < 2:
            return 0.0
        var = np.percentile(returns, (1 - confidence) * 100)
        return abs(var)
    
    def calc_cvar(self, returns: pd.Series, confidence: float = 0.95) -> float:
        """计算 CVaR (Conditional Value at Risk)"""
        if len(returns) < 2:
            return 0.0
        var = self.calc_var(returns, confidence)
        cvar = returns[returns <= -var].mean()
        return abs(cvar) if not np.isnan(cvar) else 0.0
