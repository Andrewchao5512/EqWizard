"""
數據導入模塊
支援從資料庫、CSV 檔案、API 等多種來源導入歷史數據
"""

import pandas as pd
import numpy as np
from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Union
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class DataLoader(ABC):
    """數據載入器抽象基類"""
    
    @abstractmethod
    def load(self, symbol: str, start_date: str, end_date: str) -> pd.DataFrame:
        """載入數據"""
        pass
    
    @abstractmethod
    def get_available_symbols(self) -> List[str]:
        """獲取可用的標的列表"""
        pass


class DatabaseLoader(DataLoader):
    """從 PostgreSQL 資料庫載入數據"""
    
    def __init__(self, db_config: Dict):
        """
        初始化資料庫載入器
        
        Args:
            db_config: 資料庫配置字典，包含 host, port, database, user, password
        """
        self.db_config = db_config
        self.connection = None
        self._connect()
    
    def _connect(self):
        """建立資料庫連接"""
        try:
            import psycopg2
            self.connection = psycopg2.connect(
                host=self.db_config.get('host', 'localhost'),
                port=self.db_config.get('port', 5432),
                database=self.db_config.get('database', 'trading_system'),
                user=self.db_config.get('user', 'postgres'),
                password=self.db_config.get('password', 'postgres')
            )
            logger.info("成功連接到資料庫")
        except Exception as e:
            logger.error(f"資料庫連接失敗：{e}")
            raise
    
    def load(self, symbol: str, start_date: str, end_date: str, 
             timeframe: str = '1D') -> pd.DataFrame:
        """
        從資料庫載入 K 線數據
        
        Args:
            symbol: 證券代碼
            start_date: 開始日期 (YYYY-MM-DD)
            end_date: 結束日期 (YYYY-MM-DD)
            timeframe: 時間週期 (1M, 5M, 1H, 1D)
            
        Returns:
            DataFrame 包含 OHLCV 數據
        """
        query = """
            SELECT 
                c.open_time,
                c.close_time,
                c.open_price,
                c.high_price,
                c.low_price,
                c.close_price,
                c.volume,
                c.turnover
            FROM market_candles c
            JOIN instruments i ON c.instrument_id = i.instrument_id
            WHERE i.symbol = %s 
              AND c.timeframe = %s
              AND c.open_time >= %s 
              AND c.open_time <= %s
            ORDER BY c.open_time ASC
        """
        
        try:
            cursor = self.connection.cursor()
            cursor.execute(query, (symbol, timeframe, start_date, end_date))
            
            columns = [desc[0] for desc in cursor.description]
            data = cursor.fetchall()
            cursor.close()
            
            df = pd.DataFrame(data, columns=columns)
            
            if not df.empty:
                df['open_time'] = pd.to_datetime(df['open_time'])
                df.set_index('open_time', inplace=True)
                
                # 標準化欄位名稱
                df.rename(columns={
                    'open_price': 'open',
                    'high_price': 'high',
                    'low_price': 'low',
                    'close_price': 'close',
                }, inplace=True)
                
                logger.info(f"成功載入 {len(df)} 筆 {symbol} 的數據")
            
            return df
            
        except Exception as e:
            logger.error(f"數據載入失敗：{e}")
            raise
    
    def get_available_symbols(self) -> List[str]:
        """獲取資料庫中所有可用的證券代碼"""
        query = "SELECT symbol FROM instruments WHERE is_active = TRUE"
        
        try:
            cursor = self.connection.cursor()
            cursor.execute(query)
            symbols = [row[0] for row in cursor.fetchall()]
            cursor.close()
            return symbols
        except Exception as e:
            logger.error(f"獲取標的列表失敗：{e}")
            return []
    
    def close(self):
        """關閉資料庫連接"""
        if self.connection:
            self.connection.close()
            logger.info("資料庫連接已關閉")


class CSVLoder(DataLoader):
    """從 CSV 檔案載入數據"""
    
    def __init__(self, data_dir: Union[str, Path]):
        """
        初始化 CSV 載入器
        
        Args:
            data_dir: 數據文件目錄路徑
        """
        self.data_dir = Path(data_dir)
        self.file_pattern = "{symbol}_{timeframe}.csv"
    
    def load(self, symbol: str, start_date: str, end_date: str,
             timeframe: str = '1D') -> pd.DataFrame:
        """
        從 CSV 檔案載入數據
        
        Args:
            symbol: 證券代碼
            start_date: 開始日期 (YYYY-MM-DD)
            end_date: 結束日期 (YYYY-MM-DD)
            timeframe: 時間週期
            
        Returns:
            DataFrame 包含 OHLCV 數據
        """
        file_path = self.data_dir / self.file_pattern.format(
            symbol=symbol, timeframe=timeframe
        )
        
        if not file_path.exists():
            # 嘗試不加 timefram 的文件名
            file_path = self.data_dir / f"{symbol}.csv"
        
        if not file_path.exists():
            raise FileNotFoundError(f"找不到文件：{file_path}")
        
        try:
            df = pd.read_csv(file_path, parse_dates=['date'], index_col='date')
            
            # 篩選日期範圍
            mask = (df.index >= start_date) & (df.index <= end_date)
            df = df.loc[mask]
            
            # 標準化欄位名稱
            column_mapping = {
                'Open': 'open', 'High': 'high', 'Low': 'low', 
                'Close': 'close', 'Volume': 'volume',
                'open': 'open', 'high': 'high', 'low': 'low',
                'close': 'close', 'volume': 'volume'
            }
            df.rename(columns=column_mapping, inplace=True)
            
            logger.info(f"成功從 CSV 載入 {len(df)} 筆 {symbol} 的數據")
            return df
            
        except Exception as e:
            logger.error(f"CSV 數據載入失敗：{e}")
            raise
    
    def get_available_symbols(self) -> List[str]:
        """從文件名獲取可用的證券代碼"""
        symbols = set()
        for file in self.data_dir.glob("*.csv"):
            parts = file.stem.split('_')
            if parts:
                symbols.add(parts[0])
        return list(symbols)


class APILoader(DataLoader):
    """從 API 載入數據 (例如 Yahoo Finance, 交易所 API)"""
    
    def __init__(self, api_provider: str = 'yahoo', api_key: Optional[str] = None):
        """
        初始化 API 載入器
        
        Args:
            api_provider: API 提供商 ('yahoo', 'alphavantage', 'twse')
            api_key: API 金鑰 (如果需要)
        """
        self.api_provider = api_provider
        self.api_key = api_key
    
    def load(self, symbol: str, start_date: str, end_date: str,
             timeframe: str = '1D') -> pd.DataFrame:
        """從 API 載入數據"""
        
        if self.api_provider == 'yahoo':
            return self._load_from_yahoo(symbol, start_date, end_date)
        elif self.api_provider == 'twse':
            return self._load_from_twse(symbol, start_date, end_date)
        else:
            raise ValueError(f"不支持的 API 提供商：{self.api_provider}")
    
    def _load_from_yahoo(self, symbol: str, start_date: str, 
                         end_date: str) -> pd.DataFrame:
        """從 Yahoo Finance 載入數據"""
        try:
            import yfinance as yf
            
            ticker = yf.Ticker(symbol)
            df = ticker.history(start=start_date, end=end_date)
            
            if df.empty:
                logger.warning(f"Yahoo Finance 沒有 {symbol} 的數據")
                return pd.DataFrame()
            
            # 標準化欄位
            df.rename(columns={
                'Open': 'open', 'High': 'high', 'Low': 'low',
                'Close': 'close', 'Volume': 'volume'
            }, inplace=True)
            
            logger.info(f"成功從 Yahoo Finance 載入 {len(df)} 筆 {symbol} 的數據")
            return df
            
        except Exception as e:
            logger.error(f"Yahoo Finance API 調用失敗：{e}")
            raise
    
    def _load_from_twse(self, symbol: str, start_date: str,
                        end_date: str) -> pd.DataFrame:
        """從台灣證券交易所載入數據"""
        # TODO: 實作 TWSE API 調用
        logger.warning("TWSE API 尚未實作")
        raise NotImplementedError("TWSE API 載入器尚未實作")
    
    def get_available_symbols(self) -> List[str]:
        """獲取可用的證券代碼列表"""
        # 根據不同的 API 提供商實現
        logger.warning("此方法需要根據具體 API 實現")
        return []
