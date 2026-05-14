# 股票指數量化分析系統框架

## 系統概述

本系統旨在建立一個完整的量化分析框架，從歷史資料導入到各類型財務工程統計模型應用，目的是分析研判股票指數的上漲或下跌機率。

## 目錄結構

```
quant_system/
├── config/                 # 配置文件
│   ├── __init__.py
│   ├── settings.py        # 系統設定
│   └── model_config.py    # 模型參數配置
├── data/                   # 數據處理模塊
│   ├── __init__.py
│   ├── data_loader.py     # 歷史資料導入
│   ├── data_cleaner.py    # 數據清洗
│   ├── feature_engine.py  # 特徵工程
│   └── data_store.py      # 數據存儲
├── models/                 # 模型模塊
│   ├── __init__.py
│   ├── base_model.py      # 基礎模型類
│   ├── statistical_models.py  # 統計模型 (ARIMA, GARCH)
│   ├── ml_models.py       # 機器學習模型 (RF, XGBoost)
│   ├── deep_learning_models.py  # 深度學習模型 (LSTM, Transformer)
│   └── ensemble_models.py # 集成模型
├── strategies/             # 交易策略
│   ├── __init__.py
│   ├── signal_generator.py # 信號產生器
│   └── probability_calculator.py # 機率計算器
├── backtest/               # 回測模塊
│   ├── __init__.py
│   ├── backtester.py      # 回測引擎
│   └── performance_metrics.py # 績效評估
├── utils/                  # 工具函數
│   ├── __init__.py
│   ├── visualization.py   # 可視化
│   ├── risk_metrics.py    # 風險指標計算
│   └── helpers.py         # 輔助函數
└── main.py                # 主程式入口
```

## 核心功能模塊

### 1. 數據處理模塊 (data/)
- **data_loader.py**: 支援多種數據來源 (CSV, Database, API)
- **data_cleaner.py**: 處理缺失值、異常值、數據標準化
- **feature_engine.py**: 技術指標、統計特徵、時間序列特徵
- **data_store.py**: 與 PostgreSQL 資料庫整合

### 2. 模型模塊 (models/)
#### 統計模型
- ARIMA/SARIMA: 時間序列預測
- GARCH: 波動率建模
- Logistic Regression: 漲跌機率分類
- HMM (Hidden Markov Model): 市場狀態識別

#### 機器學習模型
- Random Forest: 非線性分類
- XGBoost/LightGBM: 梯度提升樹
- SVM: 支持向量機

#### 深度學習模型
- LSTM/GRU: 序列建模
- Transformer: 注意力機制
- CNN: 特徵提取

#### 集成模型
- Voting Classifier
- Stacking Ensemble
- Bayesian Model Averaging

### 3. 策略模塊 (strategies/)
- **signal_generator.py**: 基於模型輸出產生交易信號
- **probability_calculator.py**: 計算上漲/下跌機率，提供信心水準

### 4. 回測模塊 (backtest/)
- **backtester.py**: 事件驅動回測引擎
- **performance_metrics.py**: 
  - 報酬率指標 (年化報酬、累積報酬)
  - 風險指標 (最大回撤、VaR、CVaR)
  - 風險調整後報酬 (Sharpe Ratio、Sortino Ratio、Calmar Ratio)
  - 勝率、盈虧比

### 5. 風險管理
- 部位大小計算 (Kelly Criterion、Fixed Fractional)
- 停損停利機制
- 投資組合風險監控

## 工作流程

1. **數據導入**: 從資料庫或檔案載入歷史價格數據
2. **數據预处理**: 清洗、標準化、處理缺失值
3. **特徵工程**: 計算技術指標、統計特徵
4. **模型訓練**: 使用歷史數據訓練多個模型
5. **模型驗證**: 交叉驗證、樣本外測試
6. **信號產生**: 整合模型預測結果，產生交易信號
7. **回測**: 在歷史數據上測試策略表現
8. **績效評估**: 分析策略的風險與報酬特性

## 技術棧

- Python 3.9+
- 數據處理: pandas, numpy
- 機器學習: scikit-learn, xgboost, lightgbm
- 深度學習: PyTorch / TensorFlow
- 時間序列: statsmodels, arch
- 數據庫: PostgreSQL (已有完整 schema)
- 可視化: matplotlib, seaborn, plotly

## 與現有資料庫整合

本系統將利用已有的 `trading_system_schema.sql` 中的以下表:
- `market_candles`: K 線數據
- `market_ticks`: 即時行情
- `instruments`: 證券標的資料
- `strategies`: 策略定義
- `strategy_signals`: 策略信號存儲

## 下一步

1. 實現各模塊的核心代碼
2. 配置模型參數
3. 建立數據管道
4. 進行回測驗證
5. 優化模型性能
