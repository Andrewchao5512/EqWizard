"""
數據存儲模塊
負責將處理後的數據存儲到資料庫或文件系統
"""

import pandas as pd
from typing import Dict, Optional
from pathlib import Path
import logging
import json

logger = logging.getLogger(__name__)


class DataStore:
    """數據存儲器"""
    
    def __init__(self, db_config: Optional[Dict] = None, 
                 storage_path: Optional[str] = None):
        """
        初始化數據存儲器
        
        Args:
            db_config: 資料庫配置
            storage_path: 文件存儲路徑
        """
        self.db_config = db_config
        self.storage_path = Path(storage_path) if storage_path else None
        self.connection = None
        
        if db_config:
            self._connect_db()
    
    def _connect_db(self):
        """建立資料庫連接"""
        try:
            import psycopg2
            from psycopg2.extras import execute_values
            self.connection = psycopg2.connect(**self.db_config)
            logger.info("數據存儲：成功連接到資料庫")
        except Exception as e:
            logger.error(f"數據存儲：資料庫連接失敗 {e}")
            raise
    
    def save_to_database(self, df: pd.DataFrame, 
                         table_name: str,
                         symbol: str,
                         timeframe: str = '1D'):
        """
        將數據保存到資料庫的 market_candles 表
        
        Args:
            df: 包含 OHLCV 數據的 DataFrame
            table_name: 目標表名
            symbol: 證券代碼
            timeframe: 時間週期
        """
        if not self.connection:
            raise ValueError("未連接資料庫")
        
        try:
            cursor = self.connection.cursor()
            
            # 獲取 instrument_id
            cursor.execute(
                "SELECT instrument_id FROM instruments WHERE symbol = %s",
                (symbol,)
            )
            result = cursor.fetchone()
            
            if not result:
                logger.warning(f"標的 {symbol} 不存在於資料庫中")
                return
            
            instrument_id = result[0]
            
            # 準備數據
            records = []
            for idx, row in df.iterrows():
                records.append((
                    instrument_id,
                    timeframe,
                    idx,  # open_time
                    idx,  # close_time (對於日線相同)
                    row.get('open', 0),
                    row.get('high', 0),
                    row.get('low', 0),
                    row.get('close', 0),
                    row.get('volume', 0),
                    row.get('turnover', 0)
                ))
            
            # 批量插入
            from psycopg2.extras import execute_values
            query = """
                INSERT INTO market_candles 
                (instrument_id, timeframe, open_time, close_time, 
                 open_price, high_price, low_price, close_price, 
                 volume, turnover)
                VALUES %s
                ON CONFLICT (instrument_id, timeframe, open_time) 
                DO UPDATE SET
                    close_price = EXCLUDED.close_price,
                    volume = EXCLUDED.volume,
                    turnover = EXCLUDED.turnover
            """
            
            execute_values(cursor, query, records)
            self.connection.commit()
            cursor.close()
            
            logger.info(f"成功保存 {len(records)} 筆 {symbol} 數據到 {table_name}")
            
        except Exception as e:
            logger.error(f"保存到資料庫失敗：{e}")
            if self.connection:
                self.connection.rollback()
            raise
    
    def save_features_to_database(self, df: pd.DataFrame,
                                   symbol: str,
                                   feature_table: str = 'market_features'):
        """
        將特徵數據保存到資料庫
        
        Args:
            df: 包含特徵的 DataFrame
            symbol: 證券代碼
            feature_table: 特徵表名
        """
        # TODO: 實現特徵存儲邏輯
        logger.warning("特徵存儲功能尚未完全實現")
        pass
    
    def save_to_csv(self, df: pd.DataFrame, 
                    filename: str,
                    include_index: bool = True):
        """
        將數據保存到 CSV 文件
        
        Args:
            df: DataFrame
            filename: 文件名
            include_index: 是否包含索引
        """
        if self.storage_path:
            filepath = self.storage_path / filename
        else:
            filepath = Path(filename)
        
        df.to_csv(filepath, index=include_index)
        logger.info(f"數據已保存到 {filepath}")
    
    def save_model_predictions(self, predictions: Dict,
                                model_name: str,
                                symbol: str,
                                prediction_date: str):
        """
        保存模型預測結果
        
        Args:
            predictions: 預測結果字典
            model_name: 模型名稱
            symbol: 證券代碼
            prediction_date: 預測日期
        """
        data = {
            'model_name': model_name,
            'symbol': symbol,
            'prediction_date': prediction_date,
            'predictions': predictions,
            'timestamp': pd.Timestamp.now().isoformat()
        }
        
        if self.storage_path:
            filepath = self.storage_path / 'predictions' / f"{symbol}_{model_name}_{prediction_date}.json"
            filepath.parent.mkdir(parents=True, exist_ok=True)
            
            with open(filepath, 'w') as f:
                json.dump(data, f, indent=2, default=str)
            
            logger.info(f"預測結果已保存到 {filepath}")
        else:
            logger.warning("未設置存儲路徑，無法保存預測結果")
    
    def load_historical_predictions(self, symbol: str,
                                     model_name: str,
                                     start_date: str,
                                     end_date: str) -> pd.DataFrame:
        """
        載入歷史預測記錄
        
        Args:
            symbol: 證券代碼
            model_name: 模型名稱
            start_date: 開始日期
            end_date: 結束日期
            
        Returns:
            歷史預測數據 DataFrame
        """
        if not self.storage_path:
            raise ValueError("未設置存儲路徑")
        
        pred_dir = self.storage_path / 'predictions'
        predictions = []
        
        for file in pred_dir.glob(f"{symbol}_{model_name}_*.json"):
            with open(file, 'r') as f:
                data = json.load(f)
                pred_date = data.get('prediction_date')
                
                if start_date <= pred_date <= end_date:
                    predictions.append(data)
        
        df = pd.DataFrame(predictions)
        logger.info(f"載入 {len(predictions)} 筆歷史預測記錄")
        return df
    
    def close(self):
        """關閉資料庫連接"""
        if self.connection:
            self.connection.close()
            logger.info("資料庫連接已關閉")
