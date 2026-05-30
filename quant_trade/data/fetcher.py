"""
数据获取模块
主数据源: 腾讯行情 (qt.gtimg.cn) | 备用: akshare (东方财富/新浪)
"""
import requests
import pandas as pd
from pathlib import Path
from datetime import datetime
from loguru import logger
from config.settings import DATA_DIR


class DataFetcher:
    """A 股数据获取器 —— 腾讯行情为主, akshare 为辅"""

    # 腾讯行情字段索引
    _TX_FIELDS = {
        "name": 1, "code": 2, "price": 3, "pre_close": 4, "open": 5,
        "volume": 6, "outer": 7, "inner": 8,
        "buy1_price": 9, "buy1_vol": 10, "buy2_price": 11, "buy2_vol": 12,
        "buy3_price": 13, "buy3_vol": 14, "buy4_price": 15, "buy4_vol": 16,
        "buy5_price": 17, "buy5_vol": 18,
        "sell1_price": 19, "sell1_vol": 20, "sell2_price": 21, "sell2_vol": 22,
        "sell3_price": 23, "sell3_vol": 24, "sell4_price": 25, "sell4_vol": 26,
        "sell5_price": 27, "sell5_vol": 28,
        "time": 30, "change": 31, "pct_chg": 32, "high": 33, "low": 34,
        "amount": 37, "turnover": 38, "pe": 39, "high_low": 43,
        "total_mv": 45, "float_mv": 46, "pb": 48,
    }

    def __init__(self, cache_dir: Path = DATA_DIR):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    # ==================== 腾讯行情 (主数据源) ====================

    def _fetch_tencent(self, symbol: str) -> list[str]:
        """从腾讯接口获取原始数据, 返回按 ~ 分割的字段列表"""
        prefix = "sh" if symbol.startswith(("6", "9")) else "sz"
        url = f"http://qt.gtimg.cn/q={prefix}{symbol}"
        r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        r.raise_for_status()
        return r.text.split("~")

    def get_stock_realtime(self, symbol: str) -> dict:
        """
        获取个股实时行情 → 返回结构化 dict

        Returns:
            {name, code, price, pre_close, open, high, low, change, pct_chg,
             volume, amount, turnover, pe, pb, total_mv, float_mv,
             buy5, sell5, time, source}
        """
        logger.info(f"获取 {symbol} 实时行情 (腾讯)")
        d = self._fetch_tencent(symbol)
        F = self._TX_FIELDS
        return {
            "name": d[F["name"]], "code": d[F["code"]],
            "price": float(d[F["price"]]), "pre_close": float(d[F["pre_close"]]),
            "open": float(d[F["open"]]), "high": float(d[F["high"]]),
            "low": float(d[F["low"]]),
            "change": float(d[F["change"]]), "pct_chg": float(d[F["pct_chg"]]),
            "volume": int(d[F["volume"]]), "amount": float(d[F["amount"]]),
            "turnover": float(d[F["turnover"]]),
            "pe": float(d[F["pe"]]), "pb": float(d[F["pb"]]),
            "total_mv": float(d[F["total_mv"]]),
            "float_mv": float(d[F["float_mv"]]),
            "outer": int(d[F["outer"]]), "inner": int(d[F["inner"]]),
            "buy5": [(float(d[9 + i * 2]), int(d[10 + i * 2])) for i in range(5)],
            "sell5": [(float(d[19 + i * 2]), int(d[20 + i * 2])) for i in range(5)],
            "time": (f"{d[F['time']][:4]}-{d[F['time']][4:6]}-{d[F['time']][6:8]} "
                     f"{d[F['time']][8:10]}:{d[F['time']][10:12]}:{d[F['time']][12:14]}"),
            "source": "腾讯行情",
        }

    def get_stock_today(self, symbol: str) -> dict:
        """
        获取单只股票今日全部数据

        Returns:
            {realtime, daily, ...}
        """
        logger.info(f"===== 抓取 {symbol} 今日全部数据 =====")
        result = {}

        # 1. 腾讯实时行情 (最可靠)
        try:
            result["realtime"] = self.get_stock_realtime(symbol)
            q = result["realtime"]
            logger.success(f"实时行情: {q['name']} @ {q['price']:.2f} "
                           f"({q['pct_chg']:+.2f}%)")
        except Exception as e:
            logger.error(f"腾讯行情失败: {e}")

        # 2. 日线 (akshare, 网络可能受限)
        try:
            today = datetime.now().strftime("%Y%m%d")
            df = self.get_stock_daily(symbol, "20260101", today)
            result["daily"] = df
            logger.success(f"日线: {len(df)} 条")
        except Exception as e:
            logger.warning(f"日线获取失败 (东方财富不可用): {e}")

        logger.info(f"===== {symbol} 完成, 共 {len(result)} 类 =====")
        return result

    def get_batch_realtime(self, symbols: list[str]) -> pd.DataFrame:
        """批量获取多只股票实时行情"""
        rows = []
        for sym in symbols:
            try:
                rows.append(self.get_stock_realtime(sym))
            except Exception as e:
                logger.warning(f"  {sym} 失败: {e}")
        return pd.DataFrame(rows)

    # ==================== 日线 (akshare / 东方财富) ====================

    def get_stock_daily(self, symbol: str, start_date: str = "20200101",
                        end_date: str = "20251231", adjust: str = "qfq") -> pd.DataFrame:
        """获取个股日线 (akshare, 需要东方财富网络畅通)"""
        import akshare as ak
        logger.info(f"获取 {symbol} 日线 [{start_date} ~ {end_date}]")
        df = ak.stock_zh_a_hist(
            symbol=symbol, period="daily",
            start_date=start_date, end_date=end_date, adjust=adjust,
        )
        df["date"] = pd.to_datetime(df["日期"])
        df = df.rename(columns={
            "开盘": "open", "收盘": "close", "最高": "high",
            "最低": "low", "成交量": "volume", "成交额": "amount",
            "振幅": "amplitude", "涨跌幅": "pct_chg",
            "涨跌额": "change", "换手率": "turnover",
        })
        df.set_index("date", inplace=True)
        logger.success(f"{symbol} 日线: {len(df)} 条")
        return df

    def get_index_daily(self, symbol: str = "000300",
                        start_date: str = "20200101",
                        end_date: str = "20251231") -> pd.DataFrame:
        """获取指数日线"""
        import akshare as ak
        logger.info(f"获取指数 {symbol} 日线")
        df = ak.index_zh_a_hist(
            symbol=symbol, period="daily",
            start_date=start_date, end_date=end_date,
        )
        df["date"] = pd.to_datetime(df["日期"])
        df = df.rename(columns={
            "开盘": "open", "收盘": "close", "最高": "high",
            "最低": "low", "成交量": "volume", "成交额": "amount",
        })
        df.set_index("date", inplace=True)
        logger.success(f"指数 {symbol}: {len(df)} 条")
        return df

    # ==================== 基础数据 (akshare 稳定接口) ====================

    def get_stock_list(self) -> pd.DataFrame:
        """获取全部 A 股列表"""
        import akshare as ak
        logger.info("获取 A 股列表")
        df = ak.stock_info_a_code_name()
        logger.success(f"A 股列表: {len(df)} 只")
        return df

    def get_index_components(self, symbol: str = "000300") -> pd.DataFrame:
        """获取指数成分股"""
        import akshare as ak
        logger.info(f"获取 {symbol} 成分股")
        df = ak.index_stock_cons(symbol=symbol)
        logger.success(f"{symbol} 成分股: {len(df)} 只")
        return df

    def get_industry_list(self) -> pd.DataFrame:
        """获取行业板块列表"""
        import akshare as ak
        logger.info("获取行业板块")
        df = ak.stock_board_industry_name_em()
        logger.success(f"行业板块: {len(df)} 个")
        return df

    def get_concept_list(self) -> pd.DataFrame:
        """获取概念板块列表"""
        import akshare as ak
        logger.info("获取概念板块")
        df = ak.stock_board_concept_name_em()
        logger.success(f"概念板块: {len(df)} 个")
        return df

    # ==================== 宏观数据 (akshare 稳定接口) ====================

    def get_cpi(self) -> pd.DataFrame:
        """中国年度 CPI"""
        import akshare as ak
        df = ak.macro_china_cpi_yearly()
        logger.success(f"CPI: {len(df)} 条")
        return df

    def get_pmi(self) -> pd.DataFrame:
        """中国 PMI"""
        import akshare as ak
        df = ak.macro_china_pmi()
        logger.success(f"PMI: {len(df)} 条")
        return df

    # ==================== 缓存 ====================

    def cache_data(self, df: pd.DataFrame, name: str):
        path = self.cache_dir / f"{name}.parquet"
        df.to_parquet(path)
        logger.info(f"缓存: {path}")

    def load_cache(self, name: str) -> pd.DataFrame | None:
        path = self.cache_dir / f"{name}.parquet"
        return pd.read_parquet(path) if path.exists() else None
