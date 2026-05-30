"""
技术指标计算模块
"""
import pandas as pd
import numpy as np
from loguru import logger


class TechnicalIndicators:
    """常用技术指标"""
    
    @staticmethod
    def sma(series: pd.Series, period: int = 20) -> pd.Series:
        """简单移动平均线"""
        return series.rolling(window=period).mean()
    
    @staticmethod
    def ema(series: pd.Series, period: int = 20) -> pd.Series:
        """指数移动平均线"""
        return series.ewm(span=period, adjust=False).mean()
    
    @staticmethod
    def macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
        """
        MACD 指标
        
        Returns:
            dif, dea, macd_hist
        """
        ema_fast = close.ewm(span=fast, adjust=False).mean()
        ema_slow = close.ewm(span=slow, adjust=False).mean()
        dif = ema_fast - ema_slow
        dea = dif.ewm(span=signal, adjust=False).mean()
        macd_hist = 2 * (dif - dea)
        return dif, dea, macd_hist
    
    @staticmethod
    def rsi(close: pd.Series, period: int = 14) -> pd.Series:
        """RSI 相对强弱指标"""
        delta = close.diff()
        gain = delta.where(delta > 0, 0.0)
        loss = -delta.where(delta < 0, 0.0)
        
        avg_gain = gain.ewm(alpha=1/period, adjust=False).mean()
        avg_loss = loss.ewm(alpha=1/period, adjust=False).mean()
        
        rs = avg_gain / (avg_loss + 1e-10)
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    @staticmethod
    def bollinger_bands(close: pd.Series, period: int = 20, std: int = 2):
        """
        布林带
        
        Returns:
            upper, middle, lower
        """
        middle = close.rolling(window=period).mean()
        std_dev = close.rolling(window=period).std()
        upper = middle + std * std_dev
        lower = middle - std * std_dev
        return upper, middle, lower
    
    @staticmethod
    def kdj(high: pd.Series, low: pd.Series, close: pd.Series,
            n: int = 9, m1: int = 3, m2: int = 3):
        """KDJ 指标"""
        lowest_low = low.rolling(window=n).min()
        highest_high = high.rolling(window=n).max()
        
        rsv = (close - lowest_low) / (highest_high - lowest_low + 1e-10) * 100
        k = rsv.ewm(alpha=1/m1, adjust=False).mean()
        d = k.ewm(alpha=1/m2, adjust=False).mean()
        j = 3 * k - 2 * d
        return k, d, j
    
    @staticmethod
    def atr(high: pd.Series, low: pd.Series, close: pd.Series,
            period: int = 14) -> pd.Series:
        """ATR 平均真实波幅"""
        prev_close = close.shift(1)
        tr1 = high - low
        tr2 = abs(high - prev_close)
        tr3 = abs(low - prev_close)
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.ewm(alpha=1/period, adjust=False).mean()
        return atr
    
    @staticmethod
    def obv(close: pd.Series, volume: pd.Series) -> pd.Series:
        """OBV 能量潮"""
        direction = np.sign(close.diff())
        obv = (direction * volume).cumsum()
        return obv
    
    @staticmethod
    def add_all_indicators(df: pd.DataFrame, 
                           ma_periods: list[int] | None = None) -> pd.DataFrame:
        """
        批量添加技术指标到 DataFrame
        
        Args:
            df: 包含 open, high, low, close, volume 的 DataFrame
            ma_periods: MA 周期列表, 默认 [5, 10, 20, 60]
        """
        if ma_periods is None:
            ma_periods = [5, 10, 20, 60]
        
        result = df.copy()
        
        # 移动均线
        for p in ma_periods:
            result[f"ma_{p}"] = TechnicalIndicators.sma(result["close"], p)
            result[f"ema_{p}"] = TechnicalIndicators.ema(result["close"], p)
        
        # MACD
        result["dif"], result["dea"], result["macd_hist"] = \
            TechnicalIndicators.macd(result["close"])
        
        # RSI
        result["rsi_6"] = TechnicalIndicators.rsi(result["close"], 6)
        result["rsi_14"] = TechnicalIndicators.rsi(result["close"], 14)
        
        # 布林带
        result["bb_upper"], result["bb_middle"], result["bb_lower"] = \
            TechnicalIndicators.bollinger_bands(result["close"])
        
        # KDJ
        result["kdj_k"], result["kdj_d"], result["kdj_j"] = \
            TechnicalIndicators.kdj(result["high"], result["low"], result["close"])
        
        # ATR
        result["atr_14"] = TechnicalIndicators.atr(
            result["high"], result["low"], result["close"]
        )
        
        # OBV
        result["obv"] = TechnicalIndicators.obv(result["close"], result["volume"])
        
        logger.info(f"已添加所有技术指标, shape={result.shape}")
        return result
