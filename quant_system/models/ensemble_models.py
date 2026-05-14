"""
集成模型模塊
包含 Voting, Stacking 等集成學習方法
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional
import logging

from .base_model import BaseModel

logger = logging.getLogger(__name__)


class EnsembleModel(BaseModel):
    """集成學習模型"""
    
    def __init__(self, models: List[BaseModel], config: Dict = None):
        """
        初始化集成模型
        
        Args:
            models: 基礎模型列表
            config: 配置字典
        """
        super().__init__('Ensemble', config)
        self.base_models = models
        self.voting = config.get('voting', 'soft')
        self.weights = config.get('weights', None)
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """訓練所有基礎模型"""
        try:
            for i, model in enumerate(self.base_models):
                logger.info(f"訓練第 {i+1}/{len(self.base_models)} 個基礎模型：{model.model_name}")
                model.fit(X, y)
            
            self.is_fitted = True
            logger.info(f"集成模型訓練完成，共 {len(self.base_models)} 個基礎模型")
            
        except Exception as e:
            logger.error(f"集成模型訓練失敗：{e}")
            raise
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """集成預測"""
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        
        if self.voting == 'hard':
            # 硬投票：多數決
            predictions = np.array([model.predict(X) for model in self.base_models])
            return np.apply_along_axis(
                lambda x: np.bincount(x.astype(int)).argmax(), 
                axis=0, 
                arr=predictions
            )
        else:
            # 軟投票：機率平均 (預設)
            probas = self.predict_proba(X)
            return np.argmax(probas, axis=1)
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """集成機率預測"""
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        
        # 收集所有模型的機率預測
        all_probas = []
        for i, model in enumerate(self.base_models):
            proba = model.predict_proba(X)
            
            # 確保是二元分類的機率
            if len(proba.shape) == 1:
                proba = np.column_stack([1 - proba, proba])
            
            if self.weights:
                proba = proba * self.weights[i]
            
            all_probas.append(proba)
        
        # 平均或加權平均
        if self.weights:
            ensemble_proba = np.sum(all_probas, axis=0) / np.sum(self.weights)
        else:
            ensemble_proba = np.mean(all_probas, axis=0)
        
        return ensemble_proba


class StackingEnsemble(BaseModel):
    """Stacking 集成模型"""
    
    def __init__(self, base_models: List[BaseModel], 
                 meta_model: BaseModel,
                 config: Dict = None):
        """
        初始化 Stacking 集成
        
        Args:
            base_models: 基礎模型列表
            meta_model: 元學習器模型
            config: 配置字典
        """
        super().__init__('StackingEnsemble', config)
        self.base_models = base_models
        self.meta_model = meta_model
        self.n_folds = config.get('n_folds', 5)
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """訓練 Stacking 集成模型"""
        try:
            from sklearn.model_selection import KFold
            
            n_samples = len(X)
            n_classes = len(np.unique(y))
            
            # 生成 OOF (Out-of-Fold) 預測作為元學習器的訓練數據
            oof_predictions = np.zeros((n_samples, n_classes))
            
            kf = KFold(n_splits=self.n_folds, shuffle=True, random_state=42)
            
            # 對每個基礎模型進行交叉驗證
            for model_idx, model in enumerate(self.base_models):
                logger.info(f"訓練基礎模型 {model_idx + 1}/{len(self.base_models)}: {model.model_name}")
                
                fold_predictions = np.zeros((n_samples, n_classes))
                
                for fold_idx, (train_idx, val_idx) in enumerate(kf.split(X)):
                    X_train_fold, X_val_fold = X.iloc[train_idx], X.iloc[val_idx]
                    y_train_fold, y_val_fold = y.iloc[train_idx], y.iloc[val_idx]
                    
                    # 複製模型以避免影響原始模型
                    import copy
                    model_copy = copy.deepcopy(model)
                    model_copy.fit(X_train_fold, y_train_fold)
                    
                    # 預測驗證集
                    fold_predictions[val_idx] = model_copy.predict_proba(X_val_fold)
                
                oof_predictions += fold_predictions
            
            # 平均 OOF 預測
            oof_predictions /= len(self.base_models)
            
            # 訓練元學習器
            logger.info("訓練元學習器...")
            if hasattr(self.meta_model, 'fit'):
                self.meta_model.fit(pd.DataFrame(oof_predictions), y)
            
            # 用全部數據重新訓練基礎模型
            for model in self.base_models:
                model.fit(X, y)
            
            self.is_fitted = True
            logger.info("Stacking 集成模型訓練完成")
            
        except Exception as e:
            logger.error(f"Stacking 集成模型訓練失敗：{e}")
            raise
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Stacking 預測"""
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        
        probas = self.predict_proba(X)
        return np.argmax(probas, axis=1)
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """Stacking 機率預測"""
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        
        # 收集基礎模型的預測
        base_predictions = []
        for model in self.base_models:
            proba = model.predict_proba(X)
            if len(proba.shape) == 1:
                proba = np.column_stack([1 - proba, proba])
            base_predictions.append(proba)
        
        # 堆疊預測結果
        stacked_features = np.hstack(base_predictions)
        
        # 使用元學習器進行最終預測
        meta_proba = self.meta_model.predict_proba(pd.DataFrame(stacked_features))
        
        return meta_proba
