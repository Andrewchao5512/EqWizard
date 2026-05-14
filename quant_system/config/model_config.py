"""
模型參數配置
"""

# ARIMA 模型參數
ARIMA_CONFIG = {
    'order_range': [(1,0,1), (2,0,2), (3,0,3), (1,1,1), (2,1,2)],
    'seasonal_order': (1, 0, 1, 5),  # 週期性參數 (週線)
    'enforce_stationarity': True,
    'enforce_invertibility': True,
}

# GARCH 模型參數
GARCH_CONFIG = {
    'p': 1,  # ARCH 項階數
    'q': 1,  # GARCH 項階數
    'mean': 'Constant',
    'vol': 'GARCH',
    'dist': 'normal',  # 或 't', 'skewt'
}

# Logistic Regression 參數
LOGISTIC_CONFIG = {
    'penalty': 'l2',
    'C': 1.0,
    'solver': 'lbfgs',
    'max_iter': 1000,
    'class_weight': 'balanced',
}

# Random Forest 參數
RANDOM_FOREST_CONFIG = {
    'n_estimators': 100,
    'max_depth': 10,
    'min_samples_split': 5,
    'min_samples_leaf': 2,
    'max_features': 'sqrt',
    'bootstrap': True,
    'random_state': 42,
    'n_jobs': -1,
}

# XGBoost 參數
XGBOOST_CONFIG = {
    'objective': 'binary:logistic',
    'eval_metric': 'logloss',
    'learning_rate': 0.01,
    'max_depth': 6,
    'min_child_weight': 1,
    'subsample': 0.8,
    'colsample_bytree': 0.8,
    'gamma': 0,
    'reg_alpha': 0,
    'reg_lambda': 1,
    'n_estimators': 500,
    'early_stopping_rounds': 50,
    'random_state': 42,
}

# LightGBM 參數
LIGHTGBM_CONFIG = {
    'objective': 'binary',
    'metric': 'binary_logloss',
    'learning_rate': 0.01,
    'num_leaves': 31,
    'max_depth': -1,
    'min_child_samples': 20,
    'subsample': 0.8,
    'colsample_bytree': 0.8,
    'reg_alpha': 0,
    'reg_lambda': 1,
    'n_estimators': 500,
    'early_stopping_rounds': 50,
    'random_state': 42,
}

# SVM 參數
SVM_CONFIG = {
    'kernel': 'rbf',
    'C': 1.0,
    'gamma': 'scale',
    'probability': True,
    'random_state': 42,
}

# LSTM 參數
LSTM_CONFIG = {
    'sequence_length': 60,  # 輸入序列長度
    'hidden_size': 64,
    'num_layers': 2,
    'dropout': 0.2,
    'bidirectional': True,
    'batch_size': 32,
    'learning_rate': 0.001,
    'epochs': 100,
    'early_stop_patience': 10,
}

# Transformer 參數
TRANSFORMER_CONFIG = {
    'sequence_length': 60,
    'd_model': 64,
    'nhead': 4,
    'num_encoder_layers': 3,
    'dim_feedforward': 128,
    'dropout': 0.1,
    'batch_size': 32,
    'learning_rate': 0.0005,
    'epochs': 100,
    'early_stop_patience': 10,
}

# HMM 參數
HMM_CONFIG = {
    'n_components': 3,  # 市場狀態數 (多頭、空頭、盤整)
    'covariance_type': 'diag',
    'n_iter': 100,
    'random_state': 42,
}

# 集成學習參數
ENSEMBLE_CONFIG = {
    'voting': 'soft',  # soft 或 hard
    'n_estimators': 10,
    'stacking_method': 'stacking',  # stacking 或 blending
}

# 預測閾值配置
THRESHOLD_CONFIG = {
    'up_probability_threshold': 0.55,   # 上漲機率閾值
    'down_probability_threshold': 0.45, # 下跌機率閾值
    'confidence_threshold': 0.7,        # 信心水準閾值
}
