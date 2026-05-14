"""
統計模型模塊
包含 ARIMA, GARCH, Logistic Regression 等統計模型
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
import logging

from .base_model import BaseModel

logger = logging.getLogger(__name__)


class ARIMAModel(BaseModel):
    """ARIMA 時間序列預測模型"""
    
    def __init__(self, config: Dict = None):
        super().__init__('ARIMA', config)
        self.order = config.get('order', (1, 0, 1)) if config else (1, 0, 1)
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """訓練 ARIMA 模型"""
        try:
            from statsmodels.tsa.arima.model import ARIMA
            
            # ARIMA 通常只用單變量時間序列
            target_series = y if isinstance(y, pd.Series) else pd.Series(y)
            
            self.model = ARIMA(
                target_series, 
                order=self.order,
                enforce_stationarity=self.config.get('enforce_stationarity', True),
                enforce_invertibility=self.config.get('enforce_invertibility', True)
            )
            self.model_fit = self.model.fit()
            self.is_fitted = True
            
            logger.info(f"ARIMA 模型訓練完成，AIC={self.model_fit.aic:.4f}")
            
        except Exception as e:
            logger.error(f"ARIMA 模型訓練失敗：{e}")
            raise
    
    def predict(self, X: pd.DataFrame, steps: int = 1) -> np.ndarray:
        """預測未來值"""
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        
        forecast = self.model_fit.forecast(steps=steps)
        return forecast.values
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """ARIMA 不直接輸出機率，此方法返回預測值的置信區間"""
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        
        # 返回預測值和置信區間
        forecast_result = self.model_fit.get_forecast(steps=1)
        mean_pred = forecast_result.predicted_mean.values[0]
        conf_int = forecast_result.conf_int().values[0]
        
        # 簡化為機率形式 (基於與當前值的比較)
        return np.array([[1 - mean_pred, mean_pred]])


class GARCHModel(BaseModel):
    """GARCH 波動率模型"""
    
    def __init__(self, config: Dict = None):
        super().__init__('GARCH', config)
        self.p = config.get('p', 1) if config else 1
        self.q = config.get('q', 1) if config else 1
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """訓練 GARCH 模型"""
        try:
            from arch import arch_model
            
            # 計算收益率
            if isinstance(y, pd.Series):
                returns = y
            else:
                returns = pd.Series(y)
            
            # 如果傳入的是價格，轉換為收益率
            if returns.mean() > 0.01:  # 可能是價格而非收益率
                returns = np.log(returns / returns.shift(1)).dropna()
            
            self.model = arch_model(
                returns * 100,  # 轉換為百分比
                vol='GARCH',
                p=self.p,
                q=self.q,
                mean='Constant',
                dist=self.config.get('dist', 'normal')
            )
            
            self.model_fit = self.model.fit(disp='off')
            self.is_fitted = True
            
            logger.info(f"GARCH 模型訓練完成，AIC={self.model_fit.aic:.4f}")
            
        except Exception as e:
            logger.error(f"GARCH 模型訓練失敗：{e}")
            raise
    
    def predict(self, X: pd.DataFrame, steps: int = 1) -> np.ndarray:
        """預測未來波動率"""
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        
        forecast = self.model_fit.forecast(horizon=steps)
        return forecast.variance.values[-1, :]
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """返回波動率預測的置信區間"""
        volatility = self.predict(X, steps=1)
        # 簡化處理
        return np.array([[1 - volatility[0]/100, volatility[0]/100]])


class LogisticRegressionModel(BaseModel):
    """Logistic Regression 分類模型"""
    
    def __init__(self, config: Dict = None):
        super().__init__('LogisticRegression', config)
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """訓練 Logistic Regression 模型"""
        try:
            from sklearn.linear_model import LogisticRegression
            
            self.model = LogisticRegression(
                penalty=self.config.get('penalty', 'l2'),
                C=self.config.get('C', 1.0),
                solver=self.config.get('solver', 'lbfgs'),
                max_iter=self.config.get('max_iter', 1000),
                class_weight=self.config.get('class_weight', 'balanced'),
                random_state=self.config.get('random_state', 42)
            )
            
            self.model.fit(X, y)
            self.is_fitted = True
            
            # 獲取特徵重要性 (係數絕對值)
            self.feature_importance = np.abs(self.model.coef_[0])
            
            logger.info("Logistic Regression 模型訓練完成")
            
        except Exception as e:
            logger.error(f"Logistic Regression 模型訓練失敗：{e}")
            raise
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """預測類別"""
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        
        return self.model.predict(X)
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """預測機率"""
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        
        return self.model.predict_proba(X)
