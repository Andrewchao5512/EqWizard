"""
基礎模型類
定義模型的抽象接口
"""

import pandas as pd
import numpy as np
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Tuple
import logging
import joblib
from pathlib import Path

logger = logging.getLogger(__name__)


class BaseModel(ABC):
    """模型抽象基類"""
    
    def __init__(self, model_name: str, config: Dict = None):
        """
        初始化基礎模型
        
        Args:
            model_name: 模型名稱
            config: 模型配置字典
        """
        self.model_name = model_name
        self.config = config or {}
        self.model = None
        self.is_fitted = False
        self.feature_importance = None
    
    @abstractmethod
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """訓練模型"""
        pass
    
    @abstractmethod
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """預測"""
        pass
    
    @abstractmethod
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """預測機率 (用於分類模型)"""
        pass
    
    def evaluate(self, X_test: pd.DataFrame, y_test: pd.Series) -> Dict:
        """
        評估模型性能
        
        Args:
            X_test: 測試集特徵
            y_test: 測試集標籤
            
        Returns:
            評估指標字典
        """
        from sklearn.metrics import (
            accuracy_score, precision_score, recall_score, 
            f1_score, roc_auc_score, confusion_matrix
        )
        
        y_pred = self.predict(X_test)
        y_proba = self.predict_proba(X_test)
        
        # 如果是二元分類，取第二類的機率
        if len(y_proba.shape) > 1:
            y_proba_class1 = y_proba[:, 1]
        else:
            y_proba_class1 = y_proba
        
        metrics = {
            'accuracy': accuracy_score(y_test, y_pred),
            'precision': precision_score(y_test, y_pred, zero_division=0),
            'recall': recall_score(y_test, y_pred, zero_division=0),
            'f1': f1_score(y_test, y_pred, zero_division=0),
            'roc_auc': roc_auc_score(y_test, y_proba_class1),
            'confusion_matrix': confusion_matrix(y_test, y_pred).tolist(),
        }
        
        logger.info(f"模型評估結果：Accuracy={metrics['accuracy']:.4f}, "
                   f"F1={metrics['f1']:.4f}, AUC={metrics['roc_auc']:.4f}")
        
        return metrics
    
    def save(self, filepath: str) -> None:
        """
        保存模型到文件
        
        Args:
            filepath: 保存路徑
        """
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        
        model_data = {
            'model': self.model,
            'config': self.config,
            'feature_importance': self.feature_importance,
            'is_fitted': self.is_fitted,
            'model_name': self.model_name,
        }
        
        joblib.dump(model_data, filepath)
        logger.info(f"模型已保存到 {filepath}")
    
    def load(self, filepath: str) -> None:
        """
        從文件載入模型
        
        Args:
            filepath: 模型文件路徑
        """
        model_data = joblib.load(filepath)
        
        self.model = model_data['model']
        self.config = model_data['config']
        self.feature_importance = model_data.get('feature_importance')
        self.is_fitted = model_data['is_fitted']
        
        logger.info(f"模型已從 {filepath} 載入")
    
    def get_feature_importance(self, feature_names: List[str]) -> pd.DataFrame:
        """
        獲取特徵重要性
        
        Args:
            feature_names: 特徵名稱列表
            
        Returns:
            特徵重要性 DataFrame
        """
        if self.feature_importance is None:
            logger.warning("此模型不支持特徵重要性分析")
            return pd.DataFrame()
        
        importance_df = pd.DataFrame({
            'feature': feature_names,
            'importance': self.feature_importance
        }).sort_values('importance', ascending=False)
        
        return importance_df
    
    def cross_validate(self, X: pd.DataFrame, y: pd.Series, 
                       n_folds: int = 5) -> Dict:
        """
        交叉驗證
        
        Args:
            X: 特徵數據
            y: 標籤數據
            n_folds: 折數
            
        Returns:
            交叉驗證結果
        """
        from sklearn.model_selection import cross_val_score, StratifiedKFold
        
        skf = StratifiedKFold(n_splits=n_folds, shuffle=True, random_state=42)
        
        scores = cross_val_score(
            self.model, X, y, 
            cv=skf, 
            scoring='roc_auc',
            n_jobs=-1
        )
        
        results = {
            'mean_score': scores.mean(),
            'std_score': scores.std(),
            'scores': scores.tolist(),
        }
        
        logger.info(f"交叉驗證結果：Mean AUC={results['mean_score']:.4f} "
                   f"(±{results['std_score']:.4f})")
        
        return results
