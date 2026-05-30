"""
回测引擎模块
"""
from dataclasses import dataclass, field
from datetime import datetime
import pandas as pd
import numpy as np
from loguru import logger
from config.settings import trade_config


@dataclass
class BacktestResult:
    """回测结果"""
    total_return: float = 0.0        # 总收益率
    annual_return: float = 0.0       # 年化收益率
    max_drawdown: float = 0.0         # 最大回撤
    sharpe_ratio: float = 0.0         # 夏普比率
    win_rate: float = 0.0             # 胜率
    total_trades: int = 0             # 总交易次数
    profit_loss_ratio: float = 0.0    # 盈亏比
    equity_curve: pd.Series | None = None  # 权益曲线
    trades: list[dict] = field(default_factory=list)
    
    def summary(self) -> str:
        return f"""
        ╔══════════════════════════════════╗
        ║         回 测 结 果              ║
        ╠══════════════════════════════════╣
        ║ 总收益率:   {self.total_return:>8.2%}     ║
        ║ 年化收益:   {self.annual_return:>8.2%}     ║
        ║ 最大回撤:   {self.max_drawdown:>8.2%}     ║
        ║ 夏普比率:   {self.sharpe_ratio:>8.2f}     ║
        ║ 胜率:       {self.win_rate:>8.2%}     ║
        ║ 总交易次数: {self.total_trades:>8}      ║
        ║ 盈亏比:     {self.profit_loss_ratio:>8.2f}     ║
        ╚══════════════════════════════════╝
        """


class BacktestEngine:
    """回测引擎"""
    
    def __init__(self, initial_capital: float = 1_000_000,
                 commission: float = 0.0003, slippage: float = 0.001):
        self.initial_capital = initial_capital
        self.commission = commission
        self.slippage = slippage
        self.cash = initial_capital
        self.positions: dict[str, dict] = {}  # symbol -> {volume, avg_cost}
        self.equity: list[float] = []
        self.trades: list[dict] = []
    
    def reset(self):
        """重置回测状态"""
        self.cash = self.initial_capital
        self.positions = {}
        self.equity = []
        self.trades = []
    
    def buy(self, symbol: str, price: float, volume: int,
            date: datetime | None = None) -> bool:
        """买入"""
        cost = price * volume * (1 + self.slippage)
        fee = cost * self.commission
        total_cost = cost + fee
        
        if total_cost > self.cash:
            logger.warning(f"资金不足: 需要 {total_cost:.2f}, 可用 {self.cash:.2f}")
            return False
        
        self.cash -= total_cost
        
        if symbol in self.positions:
            pos = self.positions[symbol]
            total_vol = pos["volume"] + volume
            pos["avg_cost"] = (pos["avg_cost"] * pos["volume"] + cost) / total_vol
            pos["volume"] = total_vol
        else:
            self.positions[symbol] = {"volume": volume, "avg_cost": price}
        
        self.trades.append({
            "date": date, "symbol": symbol, "action": "BUY",
            "price": price, "volume": volume, "fee": fee,
        })
        logger.info(f"买入 {symbol} {volume}手 @ {price:.2f}, 手续费: {fee:.2f}")
        return True
    
    def sell(self, symbol: str, price: float, volume: int,
             date: datetime | None = None) -> bool:
        """卖出"""
        if symbol not in self.positions:
            logger.warning(f"无持仓 {symbol}")
            return False
        
        pos = self.positions[symbol]
        if volume > pos["volume"]:
            volume = pos["volume"]
        
        revenue = price * volume * (1 - self.slippage)
        fee = revenue * self.commission
        stamp = revenue * 0.001  # 印花税
        self.cash += revenue - fee - stamp
        
        pos["volume"] -= volume
        if pos["volume"] <= 0:
            del self.positions[symbol]
        
        self.trades.append({
            "date": date, "symbol": symbol, "action": "SELL",
            "price": price, "volume": volume, "fee": fee + stamp,
        })
        logger.info(f"卖出 {symbol} {volume}手 @ {price:.2f}, 费用: {fee + stamp:.2f}")
        return True
    
    def get_total_value(self, prices: dict[str, float]) -> float:
        """计算总资产"""
        position_value = sum(
            pos["volume"] * prices.get(sym, 0)
            for sym, pos in self.positions.items()
        )
        return self.cash + position_value
    
    def run(self, data: dict[str, pd.DataFrame],
            strategy, start_date: str | None = None,
            end_date: str | None = None):
        """
        运行回测
        
        Args:
            data: {symbol: DataFrame} 多股票数据
            strategy: 策略实例
            start_date: 回测开始日期
            end_date: 回测结束日期
        """
        self.reset()
        strategy.reset()
        
        # 获取公共日期索引
        all_dates = sorted(set().union(*[
            set(df.index) for df in data.values()
        ]))
        
        if start_date:
            all_dates = [d for d in all_dates if d >= pd.Timestamp(start_date)]
        if end_date:
            all_dates = [d for d in all_dates if d <= pd.Timestamp(end_date)]
        
        logger.info(f"回测开始: {all_dates[0].date()} ~ {all_dates[-1].date()}, "
                    f"共 {len(all_dates)} 个交易日")
        
        for i, date in enumerate(all_dates):
            # 构建当日价格
            prices = {}
            bars = {}
            for sym, df in data.items():
                if date in df.index:
                    bar = df.loc[date]
                    bars[sym] = bar
                    prices[sym] = bar["close"]
            
            if not bars:
                continue
            
            # 构建上下文
            context = {
                "cash": self.cash,
                "positions": self.positions,
                "date": date,
                "prices": prices,
            }
            
            # 检查止损止盈
            for sym, pos in list(self.positions.items()):
                if sym not in prices:
                    continue
                current_price = prices[sym]
                pnl_pct = (current_price - pos["avg_cost"]) / pos["avg_cost"]
                
                if pnl_pct <= -0.05:  # 止损
                    self.sell(sym, current_price, pos["volume"], date)
                elif pnl_pct >= 0.15:  # 止盈
                    self.sell(sym, current_price, pos["volume"], date)
            
            # 执行策略
            for sym, bar in bars.items():
                signal = strategy.on_bar(bar, context)
                if signal is None:
                    continue
                
                price = prices.get(sym, bar["close"])
                
                if signal.signal_type.value == "BUY":
                    vol = signal.volume or self._calc_volume(price)
                    self.buy(sym, price, vol, date)
                elif signal.signal_type.value in ("SELL", "STOP", "TP"):
                    if sym in self.positions:
                        self.sell(sym, price, self.positions[sym]["volume"], date)
                    
            # 记录权益
            total = self.get_total_value(prices)
            self.equity.append(total)
        
        # 清算
        for sym, pos in list(self.positions.items()):
            if sym in prices:
                self.sell(sym, prices[sym], pos["volume"], all_dates[-1])
        
        return self._calc_result(all_dates)
    
    def _calc_volume(self, price: float, ratio: float = 0.2) -> int:
        """计算买入数量"""
        max_cost = self.cash * ratio
        vol = int(max_cost / (price * 100)) * 100  # A股100股整数倍
        return max(vol, 100)
    
    def _calc_result(self, dates: list) -> BacktestResult:
        """计算回测结果指标"""
        equity = pd.Series(self.equity, index=dates[:len(self.equity)])
        
        # 日收益率
        returns = equity.pct_change().dropna()
        
        # 总收益
        total_return = (equity.iloc[-1] / self.initial_capital) - 1
        
        # 年化收益
        days = len(equity)
        annual_return = (1 + total_return) ** (252 / max(days, 1)) - 1
        
        # 最大回撤
        cummax = equity.cummax()
        drawdown = (equity - cummax) / cummax
        max_drawdown = drawdown.min()
        
        # 夏普比率 (无风险利率设为 2%)
        rf_daily = 0.02 / 252
        excess = returns - rf_daily
        sharpe = np.sqrt(252) * excess.mean() / (returns.std() + 1e-10)
        
        # 交易统计
        buys = [t for t in self.trades if t["action"] == "BUY"]
        sells = [t for t in self.trades if t["action"] == "SELL"]
        total_trades = len(sells)
        
        if total_trades > 0:
            profits = []
            for i, sell in enumerate(sells):
                if i < len(buys):
                    pnl = (sell["price"] - buys[i]["price"]) / buys[i]["price"]
                    profits.append(pnl)
            win_rate = sum(1 for p in profits if p > 0) / len(profits) if profits else 0
            avg_win = np.mean([p for p in profits if p > 0]) if any(p > 0 for p in profits) else 0
            avg_loss = abs(np.mean([p for p in profits if p < 0])) if any(p < 0 for p in profits) else 1
            profit_loss_ratio = avg_win / (avg_loss + 1e-10)
        else:
            win_rate = 0
            profit_loss_ratio = 0
        
        result = BacktestResult(
            total_return=total_return,
            annual_return=annual_return,
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe,
            win_rate=win_rate,
            total_trades=total_trades,
            profit_loss_ratio=profit_loss_ratio,
            equity_curve=equity,
            trades=self.trades,
        )
        logger.success(result.summary())
        return result
