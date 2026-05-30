"""
量化交易平台 - 统一入口
用法:
    python main.py quote 000001        # 抓取单只股票今日实时数据
    python main.py quote 000001,000002 # 批量抓取
    python main.py today 000001        # 抓取今日全部数据 + 技术指标
    python main.py list                # 查看 A 股列表
    python main.py index 000300        # 查看指数成分
    python main.py macro               # 宏观经济数据
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from loguru import logger
from quant_trade.data import DataFetcher
from quant_trade.utils import TechnicalIndicators

logger.remove()
logger.add(sys.stdout, format="<level>{level: <8}</level> | {message}", level="INFO")


def cmd_quote(symbols: list[str]):
    """抓取实时行情"""
    fetcher = DataFetcher()
    for sym in symbols:
        try:
            q = fetcher.get_stock_realtime(sym)
            print(f"""
╔══════════════════════════════════════════════════╗
║  {q['name']}({q['code']})  实时行情  |  {q['source']}
╠══════════════════════════════════════════════════╣
║  最新价: {q['price']:>10.2f}  涨跌: {q['change']:>+8.2f} ({q['pct_chg']:>+7.2f}%)
║  今开:   {q['open']:>10.2f}  昨收: {q['pre_close']:>10.2f}
║  最高:   {q['high']:>10.2f}  最低: {q['low']:>10.2f}
║  成交量: {q['volume']:>10,} 手  成交额: {q['amount']:>10,.0f} 万
║  换手率: {q['turnover']:>9.2f}%  市盈率: {q['pe']:>10.2f}
║  总市值: {q['total_mv']:>9.2f} 亿  市净率: {q['pb']:>10.2f}
╠══════════════════════════════════════════════════╣
║  盘口五档:
║    卖5: {q['sell5'][4][0]:>8.2f} x {q['sell5'][4][1]:>7,}  买5: {q['buy5'][4][0]:>8.2f} x {q['buy5'][4][1]:>7,}
║    卖4: {q['sell5'][3][0]:>8.2f} x {q['sell5'][3][1]:>7,}  买4: {q['buy5'][3][0]:>8.2f} x {q['buy5'][3][1]:>7,}
║    卖3: {q['sell5'][2][0]:>8.2f} x {q['sell5'][2][1]:>7,}  买3: {q['buy5'][2][0]:>8.2f} x {q['buy5'][2][1]:>7,}
║    卖2: {q['sell5'][1][0]:>8.2f} x {q['sell5'][1][1]:>7,}  买2: {q['buy5'][1][0]:>8.2f} x {q['buy5'][1][1]:>7,}
║    卖1: {q['sell5'][0][0]:>8.2f} x {q['sell5'][0][1]:>7,}  买1: {q['buy5'][0][0]:>8.2f} x {q['buy5'][0][1]:>7,}
╚══════════════════════════════════════════════════╝
""")
        except Exception as e:
            logger.error(f"  {sym} 获取失败: {e}")


def cmd_today(symbol: str):
    """抓取单只股票今日全部数据"""
    fetcher = DataFetcher()
    result = fetcher.get_stock_today(symbol)

    if "realtime" in result:
        q = result["realtime"]
        print(f"\n  {q['name']}({q['code']})  @ {q['time']}")
        print(f"  最新价: {q['price']:.2f}  涨跌幅: {q['pct_chg']:+.2f}%")
        print(f"  今开: {q['open']:.2f}  最高: {q['high']:.2f}  最低: {q['low']:.2f}")
        print(f"  成交量: {q['volume']:,}手  换手率: {q['turnover']:.2f}%")
        print(f"  市盈率: {q['pe']:.2f}  市净率: {q['pb']:.2f}  总市值: {q['total_mv']:.2f}亿")

    if "daily" in result:
        df = result["daily"]
        print(f"\n  日线数据: {len(df)} 条")
        if len(df) >= 20:
            df_ind = TechnicalIndicators.add_all_indicators(df)
            latest = df_ind.iloc[-1]
            print(f"  MA5: {latest.get('ma_5', 'N/A')}  MA20: {latest.get('ma_20', 'N/A')}")
            print(f"  RSI(14): {latest.get('rsi_14', 'N/A')}")
            print(f"  布林上轨: {latest.get('bb_upper', 'N/A')}  下轨: {latest.get('bb_lower', 'N/A')}")


def cmd_list():
    """查看 A 股列表"""
    fetcher = DataFetcher()
    df = fetcher.get_stock_list()
    print(f"\n  A 股列表: 共 {len(df)} 只")
    print(df.head(30).to_string(index=False))


def cmd_index(symbol: str = "000300"):
    """查看指数成分"""
    fetcher = DataFetcher()
    df = fetcher.get_index_components(symbol)
    print(f"\n  {symbol} 成分股: 共 {len(df)} 只")
    print(df.head(20).to_string(index=False))


def cmd_macro():
    """宏观经济数据"""
    fetcher = DataFetcher()
    print("\n  [CPI]")
    print(fetcher.get_cpi().tail(10).to_string(index=False))
    print("\n  [PMI]")
    print(fetcher.get_pmi().tail(10).to_string(index=False))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return

    cmd = sys.argv[1]

    if cmd == "quote":
        symbols = sys.argv[2].split(",") if len(sys.argv) > 2 else ["000001"]
        cmd_quote(symbols)
    elif cmd == "today":
        symbol = sys.argv[2] if len(sys.argv) > 2 else "000001"
        cmd_today(symbol)
    elif cmd == "list":
        cmd_list()
    elif cmd == "index":
        symbol = sys.argv[2] if len(sys.argv) > 2 else "000300"
        cmd_index(symbol)
    elif cmd == "macro":
        cmd_macro()
    else:
        print(f"未知命令: {cmd}\n")
        print(__doc__)


if __name__ == "__main__":
    main()
from quant_trade.backtest import BacktestEngine
from quant_trade.risk import RiskManager
from quant_trade.utils import TechnicalIndicators


# 配置日志
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
    level="INFO",
)
logger.add(
    "logs/quant_trade_{time:YYYY-MM-DD}.log",
    rotation="00:00",
    retention="30 days",
    level="DEBUG",
)


class MACrossStrategy(BaseStrategy):
    """均线交叉策略示例"""
    
    name = "MA_Cross"
    description = "短周期均线上穿长周期均线买入, 下穿卖出"
    
    def __init__(self, params: dict | None = None):
        super().__init__(params)
        self.fast_period = self.params.get("fast", 5)
        self.slow_period = self.params.get("slow", 20)
    
    def on_bar(self, bar, context: dict) -> Signal | None:
        # 需要预计算 MA
        fast_ma = bar.get(f"ma_{self.fast_period}")
        slow_ma = bar.get(f"ma_{self.slow_period}")
        
        if fast_ma is None or slow_ma is None:
            return None
        
        prev_fast = bar.get(f"prev_ma_{self.fast_period}")
        prev_slow = bar.get(f"prev_ma_{self.slow_period}")
        
        if prev_fast is None or prev_slow is None:
            return None
        
        symbol = context.get("symbol", "stock")
        
        # 金叉买入
        if prev_fast <= prev_slow and fast_ma > slow_ma:
            return self.generate_signal(
                symbol, SignalType.BUY, bar["close"],
                reason=f"金叉: MA{self.fast_period} 上穿 MA{self.slow_period}"
            )
        
        # 死叉卖出
        if prev_fast >= prev_slow and fast_ma < slow_ma:
            return self.generate_signal(
                symbol, SignalType.SELL, bar["close"],
                reason=f"死叉: MA{self.fast_period} 下穿 MA{self.slow_period}"
            )
        
        return None


def demo_fetch_data():
    """演示：从 akshare 获取数据"""
    logger.info("=" * 50)
    logger.info("开始从 akshare 获取数据演示")
    logger.info("=" * 50)
    
    fetcher = DataFetcher()
    
    # 1. 获取沪深300指数日线
    logger.info("\n>>> 1. 获取沪深300指数日线数据")
    df_index = fetcher.get_index_daily(
        symbol="000300",
        start_date="20240101",
        end_date="20250529",
    )
    print(df_index.tail(10))
    
    # 2. 获取平安银行个股日线
    logger.info("\n>>> 2. 获取平安银行 (000001) 日线数据")
    df_stock = fetcher.get_stock_daily(
        symbol="000001",
        start_date="20240101",
        end_date="20250529",
        adjust="qfq",
    )
    print(df_stock.tail(10))
    
    # 3. 获取 A 股列表前 10
    logger.info("\n>>> 3. 获取 A 股列表 (前10只)")
    df_list = fetcher.get_stock_list()
    print(df_list.head(10))
    
    # 4. 添加技术指标
    logger.info("\n>>> 4. 计算技术指标 (平安银行)")
    df_with_ind = TechnicalIndicators.add_all_indicators(df_stock)
    print(df_with_ind[["close", "ma_5", "ma_20", "rsi_14", "dif", "dea"]].tail(10))
    
    logger.success("\n数据获取演示完成!")
    return df_index, df_stock


def demo_backtest(df: "pd.DataFrame"):
    """演示：回测"""
    logger.info("\n" + "=" * 50)
    logger.info("开始回测演示")
    logger.info("=" * 50)
    
    # 添加前一日 MA 值用于策略判断
    df_bt = df.copy()
    df_bt["prev_ma_5"] = df_bt["ma_5"].shift(1)
    df_bt["prev_ma_20"] = df_bt["ma_20"].shift(1)
    df_bt["symbol"] = "000001"
    
    engine = BacktestEngine(initial_capital=100_000)
    strategy = MACrossStrategy(params={"fast": 5, "slow": 20})
    
    result = engine.run(
        data={"000001": df_bt},
        strategy=strategy,
        start_date="2024-06-01",
        end_date="2025-05-29",
    )
    
    # 绘制权益曲线
    try:
        import matplotlib.pyplot as plt
        import matplotlib
        matplotlib.use("Agg")  # 非交互后端
        
        fig, axes = plt.subplots(2, 1, figsize=(12, 8))
        
        # 权益曲线
        ax1 = axes[0]
        result.equity_curve.plot(ax=ax1, color="blue", linewidth=1)
        ax1.axhline(y=100_000, color="gray", linestyle="--", alpha=0.5)
        ax1.set_title("Equity Curve", fontsize=14)
        ax1.set_ylabel("Equity (CNY)")
        ax1.grid(True, alpha=0.3)
        
        # 价格与信号
        ax2 = axes[1]
        ax2.plot(df_bt.index, df_bt["close"], label="Close", color="black", linewidth=0.8)
        ax2.plot(df_bt.index, df_bt["ma_5"], label="MA5", alpha=0.7)
        ax2.plot(df_bt.index, df_bt["ma_20"], label="MA20", alpha=0.7)
        
        for trade in result.trades:
            if trade["date"]:
                if trade["action"] == "BUY":
                    ax2.scatter(trade["date"], trade["price"], color="red", marker="^", s=50)
                else:
                    ax2.scatter(trade["date"], trade["price"], color="green", marker="v", s=50)
        
        ax2.set_title("Price & Signals (000001)", fontsize=14)
        ax2.legend(loc="best")
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        save_path = Path(__file__).parent / "logs" / "backtest_result.png"
        plt.savefig(save_path, dpi=150, bbox_inches="tight")
        logger.success(f"回测图表已保存: {save_path}")
        plt.close()
    except Exception as e:
        logger.warning(f"图表绘制失败: {e}")
    
    return result


def main():
    """主函数"""
    logger.info("🚀 量化交易平台启动")
    
    # Step 1: 获取数据
    df_index, df_stock = demo_fetch_data()
    
    # Step 2: 回测
    df_with_ind = TechnicalIndicators.add_all_indicators(df_stock)
    result = demo_backtest(df_with_ind)
    
    # Step 3: 风控分析
    logger.info("\n" + "=" * 50)
    logger.info("风控分析")
    logger.info("=" * 50)
    rm = RiskManager()
    
    if result.equity_curve is not None:
        dd_check = rm.check_drawdown(result.equity_curve)
        logger.info(f"回撤检查: {'✅ 通过' if dd_check.passed else '❌ ' + dd_check.reason}")
        
        returns = result.equity_curve.pct_change().dropna()
        var_95 = rm.calc_var(returns)
        cvar_95 = rm.calc_cvar(returns)
        logger.info(f"VaR (95%): {var_95:.4%}")
        logger.info(f"CVaR (95%): {cvar_95:.4%}")
    
    logger.success("\n🎉 量化交易平台演示完成!")


if __name__ == "__main__":
    main()
