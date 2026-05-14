"""
機器學習模型模塊
包含 Random Forest, XGBoost, LightGBM, SVM 等模型
"""

import pandas as pd
import numpy as np
from typing import Dict, List
import logging

from .base_model import BaseModel

logger = logging.getLogger(__name__)


class RandomForestModel(BaseModel):
    """Random Forest 分類模型"""
    
    def __init__(self, config: Dict = None):
        super().__init__('RandomForest', config)
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """訓練 Random Forest 模型"""
        try:
            from sklearn.ensemble import RandomForestClassifier
            
            self.model = RandomForestClassifier(
                n_estimators=self.config.get('n_estimators', 100),
                max_depth=self.config.get('max_depth', 10),
                min_samples_split=self.config.get('min_samples_split', 5),
                min_samples_leaf=self.config.get('min_samples_leaf', 2),
                max_features=self.config.get('max_features', 'sqrt'),
                bootstrap=self.config.get('bootstrap', True),
                random_state=self.config.get('random_state', 42),
                n_jobs=self.config.get('n_jobs', -1),
                class_weight='balanced'
            )
            
            self.model.fit(X, y)
            self.is_fitted = True
            self.feature_importance = self.model.feature_importances_
            
            logger.info(f"Random Forest 模型訓練完成，OOB Score={getattr(self.model, 'oob_score_', 'N/A')}")
            
        except Exception as e:
            logger.error(f"Random Forest 模型訓練失敗：{e}")
            raise
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        return self.model.predict(X)
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        return self.model.predict_proba(X)


class XGBoostModel(BaseModel):
    """XGBoost 分類模型"""
    
    def __init__(self, config: Dict = None):
        super().__init__('XGBoost', config)
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """訓練 XGBoost 模型"""
        try:
            import xgboost as xgb
            from sklearn.model_selection import train_test_split
            
            # 準備驗證集用於 early stopping
            if len(y) > 1000:
                X_train, X_val, y_train, y_val = train_test_split(
                    X, y, test_size=0.2, random_state=42, stratify=y
                )
            else:
                X_train, X_val, y_train, y_val = X, X, y, y
            
            self.model = xgb.XGBClassifier(
                objective=self.config.get('objective', 'binary:logistic'),
                eval_metric=self.config.get('eval_metric', 'logloss'),
                learning_rate=self.config.get('learning_rate', 0.01),
                max_depth=self.config.get('max_depth', 6),
                min_child_weight=self.config.get('min_child_weight', 1),
                subsample=self.config.get('subsample', 0.8),
                colsample_bytree=self.config.get('colsample_bytree', 0.8),
                gamma=self.config.get('gamma', 0),
                reg_alpha=self.config.get('reg_alpha', 0),
                reg_lambda=self.config.get('reg_lambda', 1),
                n_estimators=self.config.get('n_estimators', 500),
                random_state=self.config.get('random_state', 42),
                n_jobs=-1,
                use_label_encoder=False
            )
            
            self.model.fit(
                X_train, y_train,
                eval_set=[(X_val, y_val)],
                verbose=False
            )
            
            self.is_fitted = True
            self.feature_importance = self.model.feature_importances_
            
            best_iteration = getattr(self.model, 'best_iteration', 'N/A')
            logger.info(f"XGBoost 模型訓練完成，Best Iteration={best_iteration}")
            
        except Exception as e:
            logger.error(f"XGBoost 模型訓練失敗：{e}")
            raise
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        return self.model.predict(X)
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        return self.model.predict_proba(X)


class LightGBMModel(BaseModel):
    """LightGBM 分類模型"""
    
    def __init__(self, config: Dict = None):
        super().__init__('LightGBM', config)
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """訓練 LightGBM 模型"""
        try:
            import lightgbm as lgb
            from sklearn.model_selection import train_test_split
            
            # 準備驗證集
            if len(y) > 1000:
                X_train, X_val, y_train, y_val = train_test_split(
                    X, y, test_size=0.2, random_state=42, stratify=y
                )
            else:
                X_train, X_val, y_train, y_val = X, X, y, y
            
            self.model = lgb.LGBMClassifier(
                objective=self.config.get('objective', 'binary'),
                metric=self.config.get('metric', 'binary_logloss'),
                learning_rate=self.config.get('learning_rate', 0.01),
                num_leaves=self.config.get('num_leaves', 31),
                max_depth=self.config.get('max_depth', -1),
                min_child_samples=self.config.get('min_child_samples', 20),
                subsample=self.config.get('subsample', 0.8),
                colsample_bytree=self.config.get('colsample_bytree', 0.8),
                reg_alpha=self.config.get('reg_alpha', 0),
                reg_lambda=self.config.get('reg_lambda', 1),
                n_estimators=self.config.get('n_estimators', 500),
                random_state=self.config.get('random_state', 42),
                n_jobs=-1,
                class_weight='balanced',
                verbose=-1
            )
            
            self.model.fit(
                X_train, y_train,
                eval_set=[(X_val, y_val)],
            )
            
            self.is_fitted = True
            self.feature_importance = self.model.feature_importances_
            
            logger.info(f"LightGBM 模型訓練完成，Best Iteration={self.model.best_iteration_}")
            
        except Exception as e:
            logger.error(f"LightGBM 模型訓練失敗：{e}")
            raise
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        return self.model.predict(X)
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        return self.model.predict_proba(X)


class SVMModel(BaseModel):
    """SVM 分類模型"""
    
    def __init__(self, config: Dict = None):
        super().__init__('SVM', config)
    
    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        """訓練 SVM 模型"""
        try:
            from sklearn.svm import SVC
            from sklearn.preprocessing import StandardScaler
            
            # SVM 需要標準化特徵
            self.scaler = StandardScaler()
            X_scaled = self.scaler.fit_transform(X)
            
            self.model = SVC(
                kernel=self.config.get('kernel', 'rbf'),
                C=self.config.get('C', 1.0),
                gamma=self.config.get('gamma', 'scale'),
                probability=self.config.get('probability', True),
                random_state=self.config.get('random_state', 42),
                class_weight='balanced'
            )
            
            self.model.fit(X_scaled, y)
            self.is_fitted = True
            
            logger.info("SVM 模型訓練完成")
            
        except Exception as e:
            logger.error(f"SVM 模型訓練失敗：{e}")
            raise
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        
        X_scaled = self.scaler.transform(X)
        return self.model.predict(X_scaled)
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        if not self.is_fitted:
            raise ValueError("模型尚未訓練")
        
        X_scaled = self.scaler.transform(X)
        return self.model.predict_proba(X_scaled)
