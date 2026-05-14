"""
股票指數量化分析系統 - 主程式入口

此系統整合了：
1. 數據導入與處理
2. 特徵工程
3. 多種統計與機器學習模型
4. 上漲/下跌機率預測
5. 回測與績效評估
"""

import pandas as pd
import numpy as np
import logging
from pathlib import Path
from typing import Dict, List, Optional

# 導入自定義模塊
from config.settings import DATABASE_CONFIG, MODEL_CONFIG, TRADING_CONFIG
from config.model_config import (
    LOGISTIC_CONFIG, RANDOM_FOREST_CONFIG, XGBOOST_CONFIG, 
    LIGHTGBM_CONFIG, ENSEMBLE_CONFIG, THRESHOLD_CONFIG
)
from data.data_loader import DatabaseLoader, CSVLoder, APILoader
from data.data_cleaner import DataCleaner
from data.feature_engine import FeatureEngineer
from models.statistical_models import LogisticRegressionModel
from models.ml_models import RandomForestModel, XGBoostModel, LightGBMModel
from models.ensemble_models import EnsembleModel

# 設置日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class QuantAnalysisSystem:
    """量化分析系統主類"""
    
    def __init__(self, config: Dict = None):
        """
        初始化量化分析系統
        
        Args:
            config: 系統配置字典
        """
        self.config = config or {}
        self.models = {}
        self.ensemble_model = None
        self.feature_names = []
        self.is_trained = False
    
    def load_data(self, symbol: str, start_date: str, end_date: str,
                  source: str = 'csv', **kwargs) -> pd.DataFrame:
        """
        載入歷史數據
        
        Args:
            symbol: 證券代碼
            start_date: 開始日期
            end_date: 結束日期
            source: 數據來源 ('csv', 'database', 'api')
            
        Returns:
            原始價格數據 DataFrame
        """
        logger.info(f"載入 {symbol} 從 {start_date} 到 {end_date} 的數據")
        
        if source == 'database':
            loader = DatabaseLoader(DATABASE_CONFIG)
            df = loader.load(symbol, start_date, end_date)
            loader.close()
        elif source == 'api':
            api_provider = kwargs.get('api_provider', 'yahoo')
            loader = APILoader(api_provider=api_provider)
            df = loader.load(symbol, start_date, end_date)
        else:  # csv
            data_dir = kwargs.get('data_dir', 'data/historical')
            loader = CSVLoder(data_dir)
            df = loader.load(symbol, start_date, end_date)
        
        logger.info(f"成功載入 {len(df)} 筆數據")
        return df
    
    def preprocess_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        數據預處理
        
        Args:
            df: 原始數據
            
        Returns:
            清洗後的數據
        """
        logger.info("開始數據預處理...")
        
        cleaner = DataCleaner(
            fill_method='forward_fill',
            outlier_method='iqr',
            normalize=False
        )
        
        df_clean = cleaner.clean(df)
        
        # 驗證數據質量
        report = cleaner.validate_data(df_clean)
        logger.info(f"數據驗證報告：{report['total_rows']} 筆記錄，"
                   f"缺失值：{sum(report['missing_values'].values())}")
        
        return df_clean
    
    def generate_features(self, df: pd.DataFrame, 
                          horizon: int = 5) -> tuple:
        """
        生成特徵和目標變量
        
        Args:
            df: 清洗後的數據
            horizon: 預測週期 (天)
            
        Returns:
            (特徵 DataFrame, 目標 Series, 特徵名稱列表)
        """
        logger.info("開始特徵工程...")
        
        feature_engineer = FeatureEngineer(lookback_periods=[5, 10, 20, 60])
        df_features = feature_engineer.generate_features(df)
        df_features = feature_engineer.create_target(
            df_features, horizon=horizon, threshold=0.0
        )
        
        # 獲取特徵名稱 (排除目標變量)
        self.feature_names = [f for f in feature_engineer.get_feature_list() 
                              if not f.startswith('target_')]
        
        # 移除包含 NaN 的行
        df_features = df_features.dropna()
        
        # 分離特徵和目標
        X = df_features[self.feature_names]
        y = df_features['target_class']
        
        logger.info(f"生成 {len(self.feature_names)} 個特徵，有效樣本數：{len(X)}")
        
        return X, y, self.feature_names
    
    def train_models(self, X: pd.DataFrame, y: pd.Series) -> Dict:
        """
        訓練多個模型
        
        Args:
            X: 特徵數據
            y: 目標標籤
            
        Returns:
            訓練好的模型字典
        """
        logger.info("開始訓練模型...")
        
        # 分割訓練集和測試集
        from sklearn.model_selection import train_test_split
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=MODEL_CONFIG['test_size'], 
            random_state=MODEL_CONFIG['random_seed'],
            stratify=y
        )
        
        logger.info(f"訓練集：{len(X_train)} 樣本，測試集：{len(X_test)} 樣本")
        
        # 初始化模型
        models = {
            'logistic': LogisticRegressionModel(LOGISTIC_CONFIG),
            'random_forest': RandomForestModel(RANDOM_FOREST_CONFIG),
            'xgboost': XGBoostModel(XGBOOST_CONFIG),
            'lightgbm': LightGBMModel(LIGHTGBM_CONFIG),
        }
        
        # 訓練每個模型
        results = {}
        for name, model in models.items():
            logger.info(f"\n訓練 {name} 模型...")
            try:
                model.fit(X_train, y_train)
                
                # 評估
                metrics = model.evaluate(X_test, y_test)
                results[name] = metrics
                
                logger.info(f"{name} - Accuracy: {metrics['accuracy']:.4f}, "
                           f"F1: {metrics['f1']:.4f}, AUC: {metrics['roc_auc']:.4f}")
                
            except Exception as e:
                logger.error(f"{name} 模型訓練失敗：{e}")
                results[name] = {'error': str(e)}
        
        self.models = models
        self.is_trained = True
        
        # 創建集成模型
        self._create_ensemble(X_train, y_train, X_test, y_test)
        
        return results
    
    def _create_ensemble(self, X_train, y_train, X_test, y_test):
        """創建並訓練集成模型"""
        logger.info("\n創建集成模型...")
        
        # 選擇表現最好的幾個模型
        working_models = [
            model for name, model in self.models.items() 
            if model.is_fitted
        ]
        
        if len(working_models) >= 2:
            ensemble_config = {
                'voting': 'soft',
                'weights': None  # 可以根據模型表現設置權重
            }
            
            self.ensemble_model = EnsembleModel(working_models, ensemble_config)
            
            try:
                self.ensemble_model.fit(X_train, y_train)
                metrics = self.ensemble_model.evaluate(X_test, y_test)
                
                logger.info(f"集成模型 - Accuracy: {metrics['accuracy']:.4f}, "
                           f"F1: {metrics['f1']:.4f}, AUC: {metrics['roc_auc']:.4f}")
                
            except Exception as e:
                logger.error(f"集成模型訓練失敗：{e}")
                self.ensemble_model = None
    
    def predict_probability(self, X: pd.DataFrame) -> pd.DataFrame:
        """
        預測上漲/下跌機率
        
        Args:
            X: 特徵數據
            
        Returns:
            包含機率預測的 DataFrame
        """
        if not self.is_trained:
            raise ValueError("模型尚未訓練")
        
        results = []
        
        # 使用各單一模型預測
        for name, model in self.models.items():
            if model.is_fitted:
                proba = model.predict_proba(X)
                if len(proba.shape) > 1:
                    prob_up = proba[:, 1]
                else:
                    prob_up = proba
                
                results.append({
                    'model': name,
                    'prob_up': prob_up,
                    'prob_down': 1 - prob_up,
                    'prediction': (prob_up > THRESHOLD_CONFIG['up_probability_threshold']).astype(int)
                })
        
        # 使用集成模型預測
        if self.ensemble_model and self.ensemble_model.is_fitted:
            proba = self.ensemble_model.predict_proba(X)
            prob_up = proba[:, 1]
            
            results.append({
                'model': 'ensemble',
                'prob_up': prob_up,
                'prob_down': 1 - prob_up,
                'prediction': (prob_up > THRESHOLD_CONFIG['up_probability_threshold']).astype(int)
            })
        
        return pd.DataFrame(results)
    
    def get_signal(self, prob_up: float, 
                   confidence_threshold: float = 0.7) -> Dict:
        """
        根據預測機率產生交易信號
        
        Args:
            prob_up: 上漲機率
            confidence_threshold: 信心水準閾值
            
        Returns:
            交易信號字典
        """
        prob_down = 1 - prob_up
        
        if prob_up >= confidence_threshold:
            signal = 'BUY'
            strength = min((prob_up - 0.5) * 200, 100)  # 轉換為 0-100 的強度
        elif prob_down >= confidence_threshold:
            signal = 'SELL'
            strength = min((prob_down - 0.5) * 200, 100)
        else:
            signal = 'HOLD'
            strength = 0
        
        return {
            'signal': signal,
            'strength': strength,
            'prob_up': prob_up,
            'prob_down': prob_down,
            'confidence': max(prob_up, prob_down)
        }
    
    def run_analysis(self, symbol: str, start_date: str, end_date: str,
                     source: str = 'csv', **kwargs) -> Dict:
        """
        執行完整的分析流程
        
        Args:
            symbol: 證券代碼
            start_date: 開始日期
            end_date: 結束日期
            source: 數據來源
            
        Returns:
            分析結果字典
        """
        logger.info(f"\n{'='*60}")
        logger.info(f"開始分析 {symbol}")
        logger.info(f"{'='*60}\n")
        
        # 1. 載入數據
        df_raw = self.load_data(symbol, start_date, end_date, source, **kwargs)
        
        # 2. 預處理
        df_clean = self.preprocess_data(df_raw)
        
        # 3. 特徵工程
        X, y, feature_names = self.generate_features(df_clean, horizon=5)
        
        # 4. 訓練模型
        model_results = self.train_models(X, y)
        
        # 5. 最新預測
        latest_X = X.iloc[-1:].copy()
        predictions = self.predict_probability(latest_X)
        
        # 6. 產生信號
        if not predictions.empty:
            ensemble_pred = predictions[predictions['model'] == 'ensemble']
            if not ensemble_pred.empty:
                prob_up = ensemble_pred['prob_up'].values[0]
                signal_info = self.get_signal(prob_up)
            else:
                prob_up = predictions['prob_up'].mean()
                signal_info = self.get_signal(prob_up)
        else:
            signal_info = {'signal': 'ERROR', 'strength': 0}
        
        # 整理結果
        analysis_result = {
            'symbol': symbol,
            'analysis_date': pd.Timestamp.now().isoformat(),
            'data_range': f"{start_date} ~ {end_date}",
            'num_samples': len(X),
            'num_features': len(feature_names),
            'model_performance': model_results,
            'current_signal': signal_info,
            'predictions': predictions.to_dict('records') if not predictions.empty else []
        }
        
        logger.info(f"\n{'='*60}")
        logger.info(f"分析完成")
        logger.info(f"當前信號：{signal_info['signal']} (強度：{signal_info['strength']:.1f})")
        logger.info(f"上漲機率：{signal_info['prob_up']:.2%}")
        logger.info(f"{'='*60}\n")
        
        return analysis_result


def main():
    """主函數 - 示範如何使用系統"""
    
    # 初始化系統
    system = QuantAnalysisSystem()
    
    # 設定分析參數
    symbol = '0050.TW'  # 台灣 50 ETF (範例)
    start_date = '2020-01-01'
    end_date = '2024-12-31'
    
    try:
        # 執行分析
        results = system.run_analysis(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
            source='api',  # 使用 Yahoo Finance API
            api_provider='yahoo'
        )
        
        # 輸出結果摘要
        print("\n" + "="*60)
        print("分析結果摘要")
        print("="*60)
        print(f"標的：{results['symbol']}")
        print(f"數據範圍：{results['data_range']}")
        print(f"樣本數：{results['num_samples']}")
        print(f"特徵數：{results['num_features']}")
        print(f"\n當前信號：{results['current_signal']['signal']}")
        print(f"信號強度：{results['current_signal']['strength']:.1f}/100")
        print(f"上漲機率：{results['current_signal']['prob_up']:.2%}")
        print(f"信心水準：{results['current_signal']['confidence']:.2%}")
        
        print("\n模型表現:")
        for model_name, metrics in results['model_performance'].items():
            if 'error' not in metrics:
                print(f"  {model_name}: AUC={metrics['roc_auc']:.4f}, "
                      f"Accuracy={metrics['accuracy']:.4f}")
        
        print("="*60 + "\n")
        
        return results
        
    except Exception as e:
        logger.error(f"分析過程發生錯誤：{e}")
        raise


if __name__ == '__main__':
    main()
