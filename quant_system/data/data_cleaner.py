"""
數據清洗模塊
處理缺失值、異常值、數據標準化等
"""

import pandas as pd
import numpy as np
from typing import Optional, List, Dict
import logging

logger = logging.getLogger(__name__)


class DataCleaner:
    """數據清洗器"""
    
    def __init__(self, 
                 fill_method: str = 'forward_fill',
                 outlier_method: str = 'iqr',
                 normalize: bool = False):
        """
        初始化數據清洗器
        
        Args:
            fill_method: 缺失值填充方法 ('forward_fill', 'backward_fill', 'mean', 'drop')
            outlier_method: 異常值處理方法 ('iqr', 'zscore', 'clip', 'drop')
            normalize: 是否進行標準化
        """
        self.fill_method = fill_method
        self.outlier_method = outlier_method
        self.normalize = normalize
        self.stats = {}  # 存儲統計信息
    
    def clean(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        執行完整的數據清洗流程
        
        Args:
            df: 原始數據 DataFrame
            
        Returns:
            清洗後的 DataFrame
        """
        df_clean = df.copy()
        
        # 1. 處理缺失值
        df_clean = self._handle_missing_values(df_clean)
        
        # 2. 處理異常值
        df_clean = self._handle_outliers(df_clean)
        
        # 3. 標準化 (可選)
        if self.normalize:
            df_clean = self._normalize_data(df_clean)
        
        # 4. 去除重複值
        df_clean = df_clean[~df_clean.index.duplicated(keep='first')]
        
        logger.info(f"數據清洗完成，原始 {len(df)} 筆，清洗後 {len(df_clean)} 筆")
        return df_clean
    
    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """處理缺失值"""
        missing_before = df.isnull().sum().sum()
        
        if self.fill_method == 'forward_fill':
            df = df.ffill()
        elif self.fill_method == 'backward_fill':
            df = df.bfill()
        elif self.fill_method == 'mean':
            df = df.fillna(df.mean())
        elif self.fill_method == 'drop':
            df = df.dropna()
        else:
            logger.warning(f"未知的填充方法：{self.fill_method}，使用 forward_fill")
            df = df.ffill()
        
        missing_after = df.isnull().sum().sum()
        logger.info(f"缺失值處理：移除/填充 {missing_before - missing_after} 個缺失值")
        
        # 如果仍有缺失值，嘗試用前後填充
        if missing_after > 0:
            df = df.ffill().bfill()
            logger.info("使用前後填充處理剩餘缺失值")
        
        return df
    
    def _handle_outliers(self, df: pd.DataFrame) -> pd.DataFrame:
        """處理異常值"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols:
            if col in ['volume', 'turnover']:
                continue  # 跳過成交量等可能有大範圍變化的欄位
            
            if self.outlier_method == 'iqr':
                df = self._handle_outliers_iqr(df, col)
            elif self.outlier_method == 'zscore':
                df = self._handle_outliers_zscore(df, col)
            elif self.outlier_method == 'clip':
                df = self._handle_outliers_clip(df, col)
        
        return df
    
    def _handle_outliers_iqr(self, df: pd.DataFrame, col: str) -> pd.DataFrame:
        """使用 IQR 方法處理異常值"""
        Q1 = df[col].quantile(0.25)
        Q3 = df[col].quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - 3 * IQR
        upper_bound = Q3 + 3 * IQR
        
        # 將異常值替換為邊界值
        df.loc[df[col] < lower_bound, col] = lower_bound
        df.loc[df[col] > upper_bound, col] = upper_bound
        
        outliers_count = ((df[col] < lower_bound) | (df[col] > upper_bound)).sum()
        if outliers_count > 0:
            logger.debug(f"{col} 列使用 IQR 處理 {outliers_count} 個異常值")
        
        # 存儲統計信息
        self.stats[f'{col}_iqr_bounds'] = (lower_bound, upper_bound)
        
        return df
    
    def _handle_outliers_zscore(self, df: pd.DataFrame, col: str) -> pd.DataFrame:
        """使用 Z-Score 方法處理異常值"""
        mean = df[col].mean()
        std = df[col].std()
        
        z_score = np.abs((df[col] - mean) / std)
        threshold = 3.0
        
        # 將異常值替換為均值
        mask = z_score > threshold
        df.loc[mask, col] = mean
        
        outliers_count = mask.sum()
        if outliers_count > 0:
            logger.debug(f"{col} 列使用 Z-Score 處理 {outliers_count} 個異常值")
        
        self.stats[f'{col}_zscore_stats'] = (mean, std)
        
        return df
    
    def _handle_outliers_clip(self, df: pd.DataFrame, col: str) -> pd.DataFrame:
        """使用剪尾法處理異常值"""
        lower = df[col].quantile(0.01)
        upper = df[col].quantile(0.99)
        
        df[col] = df[col].clip(lower, upper)
        
        self.stats[f'{col}_clip_bounds'] = (lower, upper)
        
        return df
    
    def _normalize_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """標準化數據 (Z-Score Normalization)"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        for col in numeric_cols:
            mean = df[col].mean()
            std = df[col].std()
            
            if std > 0:
                df[col] = (df[col] - mean) / std
                self.stats[f'{col}_norm_params'] = (mean, std)
        
        logger.info("數據標準化完成")
        return df
    
    def adjust_price_for_splits(self, df: pd.DataFrame, 
                                 split_ratio: float) -> pd.DataFrame:
        """
        調整價格以反映股票分割
        
        Args:
            df: 價格數據
            split_ratio: 分割比例 (例如 2:1 分割則為 2.0)
            
        Returns:
            調整後的數據
        """
        price_cols = ['open', 'high', 'low', 'close']
        for col in price_cols:
            if col in df.columns:
                df[col] = df[col] / split_ratio
        
        if 'volume' in df.columns:
            df['volume'] = df['volume'] * split_ratio
        
        logger.info(f"價格已按分割比例 {split_ratio} 調整")
        return df
    
    def validate_data(self, df: pd.DataFrame) -> Dict:
        """
        驗證數據質量
        
        Args:
            df: 待驗證的數據
            
        Returns:
            驗證報告字典
        """
        report = {
            'total_rows': len(df),
            'total_columns': len(df.columns),
            'missing_values': df.isnull().sum().to_dict(),
            'duplicate_index': df.index.duplicated().sum(),
            'date_range': (df.index.min(), df.index.max()) if hasattr(df.index, 'min') else None,
            'negative_prices': False,
            'zero_volume_days': 0,
        }
        
        # 檢查負價格
        price_cols = ['open', 'high', 'low', 'close']
        for col in price_cols:
            if col in df.columns and (df[col] < 0).any():
                report['negative_prices'] = True
        
        # 檢查零成交量
        if 'volume' in df.columns:
            report['zero_volume_days'] = (df['volume'] == 0).sum()
        
        # 檢查價格合理性 (high >= low)
        if 'high' in df.columns and 'low' in df.columns:
            invalid_hl = (df['high'] < df['low']).sum()
            report['invalid_high_low'] = invalid_hl
        
        return report
