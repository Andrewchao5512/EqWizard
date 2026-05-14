"""
特徵工程模塊
計算技術指標、統計特徵、時間序列特徵
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)


class FeatureEngineer:
    """特徵工程器"""
    
    def __init__(self, lookback_periods: List[int] = None):
        """
        初始化特徵工程器
        
        Args:
            lookback_periods: 回溯期列表，例如 [5, 10, 20, 60]
        """
        self.lookback_periods = lookback_periods or [5, 10, 20, 60]
        self.feature_names = []
    
    def generate_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        生成所有特徵
        
        Args:
            df: 包含 OHLCV 數據的 DataFrame
            
        Returns:
            包含原始數據和所有特徵的 DataFrame
        """
        df_features = df.copy()
        
        # 1. 價格相關特徵
        df_features = self._add_price_features(df_features)
        
        # 2. 技術指標
        df_features = self._add_technical_indicators(df_features)
        
        # 3. 波動率特徵
        df_features = self._add_volatility_features(df_features)
        
        # 4. 成交量特徵
        df_features = self._add_volume_features(df_features)
        
        # 5. 時間序列特徵
        df_features = self._add_time_series_features(df_features)
        
        # 6. 統計特徵
        df_features = self._add_statistical_features(df_features)
        
        logger.info(f"特徵工程完成，共生成 {len(self.feature_names)} 個特徵")
        return df_features
    
    def _add_price_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加價格相關特徵"""
        # 收益率
        for period in self.lookback_periods:
            df[f'return_{period}d'] = df['close'].pct_change(periods=period)
            self.feature_names.append(f'return_{period}d')
        
        # 對數收益率
        df['log_return'] = np.log(df['close'] / df['close'].shift(1))
        self.feature_names.append('log_return')
        
        # 價格位置
        for period in self.lookback_periods:
            rolling_min = df['close'].rolling(window=period).min()
            rolling_max = df['close'].rolling(window=period).max()
            df[f'price_position_{period}d'] = (df['close'] - rolling_min) / (rolling_max - rolling_min + 1e-8)
            self.feature_names.append(f'price_position_{period}d')
        
        # 價格動量
        for period in self.lookback_periods:
            df[f'momentum_{period}d'] = df['close'] - df['close'].shift(period)
            self.feature_names.append(f'momentum_{period}d')
        
        return df
    
    def _add_technical_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加技術指標"""
        # 移動平均線
        for period in [5, 10, 20, 60]:
            df[f'sma_{period}'] = df['close'].rolling(window=period).mean()
            df[f'ema_{period}'] = df['close'].ewm(span=period, adjust=False).mean()
            
            # 價格與均線的關係
            df[f'price_to_sma_{period}'] = df['close'] / df[f'sma_{period}'] - 1
            df[f'price_to_ema_{period}'] = df['close'] / df[f'ema_{period}'] - 1
            
            self.feature_names.extend([f'sma_{period}', f'ema_{period}', 
                                       f'price_to_sma_{period}', f'price_to_ema_{period}'])
        
        # 均線交叉信號
        df['sma_golden_cross'] = (df['sma_5'] > df['sma_20']).astype(int)
        df['sma_death_cross'] = (df['sma_5'] < df['sma_20']).astype(int)
        self.feature_names.extend(['sma_golden_cross', 'sma_death_cross'])
        
        # RSI (相對強弱指標)
        for period in [7, 14, 21]:
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
            rs = gain / (loss + 1e-8)
            df[f'rsi_{period}'] = 100 - (100 / (1 + rs))
            self.feature_names.append(f'rsi_{period}')
        
        # MACD
        exp1 = df['close'].ewm(span=12, adjust=False).mean()
        exp2 = df['close'].ewm(span=26, adjust=False).mean()
        df['macd'] = exp1 - exp2
        df['macd_signal'] = df['macd'].ewm(span=9, adjust=False).mean()
        df['macd_hist'] = df['macd'] - df['macd_signal']
        self.feature_names.extend(['macd', 'macd_signal', 'macd_hist'])
        
        # 布林帶
        for period in [20]:
            sma = df['close'].rolling(window=period).mean()
            std = df['close'].rolling(window=period).std()
            df[f'bb_upper_{period}'] = sma + 2 * std
            df[f'bb_lower_{period}'] = sma - 2 * std
            df[f'bb_width_{period}'] = (df[f'bb_upper_{period}'] - df[f'bb_lower_{period}']) / sma
            df[f'bb_position_{period}'] = (df['close'] - df[f'bb_lower_{period}']) / \
                                          (df[f'bb_upper_{period}'] - df[f'bb_lower_{period}'] + 1e-8)
            self.feature_names.extend([f'bb_upper_{period}', f'bb_lower_{period}', 
                                       f'bb_width_{period}', f'bb_position_{period}'])
        
        # KDJ 指標
        for period in [9]:
            low_min = df['low'].rolling(window=period).min()
            high_max = df['high'].rolling(window=period).max()
            rsv = (df['close'] - low_min) / (high_max - low_min + 1e-8)
            df['kdj_k'] = rsv.ewm(com=2).mean() * 100
            df['kdj_d'] = df['kdj_k'].ewm(com=2).mean()
            df['kdj_j'] = 3 * df['kdj_k'] - 2 * df['kdj_d']
            self.feature_names.extend(['kdj_k', 'kdj_d', 'kdj_j'])
        
        # ATR (平均真實波幅)
        for period in [14]:
            high_low = df['high'] - df['low']
            high_close = np.abs(df['high'] - df['close'].shift())
            low_close = np.abs(df['low'] - df['close'].shift())
            tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
            df[f'atr_{period}'] = tr.rolling(window=period).mean()
            df[f'atr_ratio_{period}'] = df[f'atr_{period}'] / df['close']
            self.feature_names.extend([f'atr_{period}', f'atr_ratio_{period}'])
        
        return df
    
    def _add_volatility_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加波動率特徵"""
        # 歷史波動率
        for period in [5, 10, 20, 60]:
            df[f'volatility_{period}d'] = df['log_return'].rolling(window=period).std() * np.sqrt(252)
            self.feature_names.append(f'volatility_{period}d')
        
        # 波動率變化
        df['volatility_change'] = df['volatility_20d'] - df['volatility_20d'].shift(5)
        self.feature_names.append('volatility_change')
        
        # 已實現波動率 (使用高頻數據時更有效)
        df['realized_volatility'] = np.sqrt(
            (np.log(df['high'] / df['low']) ** 2).rolling(window=20).mean() * 252
        )
        self.feature_names.append('realized_volatility')
        
        # Parkinson 波動率估計
        log_hl = np.log(df['high'] / df['low'])
        df['parkinson_vol'] = np.sqrt(
            (1 / (4 * np.log(2))) * (log_hl ** 2).rolling(window=20).mean() * 252
        )
        self.feature_names.append('parkinson_vol')
        
        return df
    
    def _add_volume_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加成交量特徵"""
        if 'volume' not in df.columns:
            return df
        
        # 成交量移動平均
        for period in [5, 10, 20]:
            df[f'volume_sma_{period}'] = df['volume'].rolling(window=period).mean()
            df[f'volume_ratio_{period}'] = df['volume'] / df[f'volume_sma_{period}']
            self.feature_names.extend([f'volume_sma_{period}', f'volume_ratio_{period}'])
        
        # 成交量加權價格
        if 'turnover' in df.columns:
            df['vwap'] = df['turnover'] / (df['volume'] + 1e-8)
            df['price_to_vwap'] = df['close'] / df['vwap'] - 1
            self.feature_names.extend(['vwap', 'price_to_vwap'])
        
        # 資金流向指標
        df['money_flow'] = ((df['close'] - df['low']) - (df['high'] - df['close'])) / \
                          (df['high'] - df['low'] + 1e-8) * df['volume']
        self.feature_names.append('money_flow')
        
        return df
    
    def _add_time_series_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加時間序列特徵"""
        # 季節性特徵
        df['month'] = df.index.month
        df['quarter'] = df.index.quarter
        df['day_of_week'] = df.index.dayofweek
        df['is_month_end'] = df.index.is_month_end.astype(int)
        df['is_month_start'] = df.index.is_month_start.astype(int)
        df['is_quarter_end'] = df.index.is_quarter_end.astype(int)
        
        self.feature_names.extend(['month', 'quarter', 'day_of_week', 
                                   'is_month_end', 'is_month_start', 'is_quarter_end'])
        
        # 滯後特徵 (Lag features)
        for lag in [1, 2, 3, 5, 10]:
            df[f'return_lag_{lag}'] = df['log_return'].shift(lag)
            self.feature_names.append(f'return_lag_{lag}')
        
        return df
    
    def _add_statistical_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """添加統計特徵"""
        # 偏度和峰度
        for period in [20, 60]:
            df[f'skewness_{period}d'] = df['log_return'].rolling(window=period).skew()
            df[f'kurtosis_{period}d'] = df['log_return'].rolling(window=period).kurt()
            self.feature_names.extend([f'skewness_{period}d', f'kurtosis_{period}d'])
        
        # 趨勢強度
        for period in [20]:
            linreg_slope = df['close'].rolling(window=period).apply(
                lambda x: np.polyfit(np.arange(len(x)), x, 1)[0], raw=True
            )
            df[f'trend_slope_{period}d'] = linreg_slope
            df[f'trend_strength_{period}d'] = linreg_slope / df['close'].rolling(window=period).std()
            self.feature_names.extend([f'trend_slope_{period}d', f'trend_strength_{period}d'])
        
        return df
    
    def create_target(self, df: pd.DataFrame, 
                      horizon: int = 5, 
                      threshold: float = 0.0) -> pd.DataFrame:
        """
        創建目標變量 (用於分類或回歸)
        
        Args:
            df: 特徵 DataFrame
            horizon: 預測週期 (天)
            threshold: 分類閾值
            
        Returns:
            包含目標變量的 DataFrame
        """
        # 未來收益率
        df['target_return'] = df['close'].shift(-horizon) / df['close'] - 1
        
        # 二元分類：上漲 (1) 或下跌 (0)
        df['target_class'] = (df['target_return'] > threshold).astype(int)
        
        # 多元分類：大幅上漲 (2), 盤整 (1), 大幅下跌 (0)
        df['target_multiclass'] = pd.cut(
            df['target_return'],
            bins=[-np.inf, -threshold, threshold, np.inf],
            labels=[0, 1, 2]
        ).astype(int)
        
        self.feature_names.extend(['target_return', 'target_class', 'target_multiclass'])
        
        return df
    
    def get_feature_list(self) -> List[str]:
        """獲取所有特徵名稱"""
        return self.feature_names
    
    def select_features(self, df: pd.DataFrame, 
                        method: str = 'correlation',
                        **kwargs) -> List[str]:
        """
        特徵選擇
        
        Args:
            df: 包含特徵和目標的 DataFrame
            method: 選擇方法 ('correlation', 'importance', 'variance')
            **kwargs: 額外參數
            
        Returns:
            選中的特徵列表
        """
        if method == 'correlation':
            threshold = kwargs.get('threshold', 0.9)
            corr_matrix = df[self.feature_names].corr().abs()
            
            # 找出高度相關的特徵
            upper = corr_matrix.where(
                np.triu(np.ones(corr_matrix.shape), k=1).astype(bool)
            )
            
            # 刪除高度相關的特徵
            to_drop = [column for column in upper.columns 
                       if any(upper[column] > threshold)]
            
            selected = [f for f in self.feature_names if f not in to_drop]
            logger.info(f"相關性篩選：從 {len(self.feature_names)} 個特徵中選出 {len(selected)} 個")
            return selected
        
        elif method == 'variance':
            threshold = kwargs.get('threshold', 0.01)
            variances = df[self.feature_names].var()
            selected = variances[variances > threshold].index.tolist()
            logger.info(f"變異數篩選：從 {len(self.feature_names)} 個特徵中選出 {len(selected)} 個")
            return selected
        
        else:
            logger.warning(f"未知的特徵選擇方法：{method}")
            return self.feature_names
