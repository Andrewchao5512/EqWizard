"""
系統配置設定
"""
import os
from pathlib import Path

# 基礎路徑
BASE_DIR = Path(__file__).resolve().parent.parent

# 數據庫配置
DATABASE_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', 5432)),
    'database': os.getenv('DB_NAME', 'trading_system'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', 'postgres'),
}

# 數據路徑
DATA_DIR = BASE_DIR / 'data'
HISTORICAL_DATA_PATH = DATA_DIR / 'historical'
MODEL_SAVE_PATH = BASE_DIR / 'models' / 'saved'

# 模型配置
MODEL_CONFIG = {
    'random_seed': 42,
    'test_size': 0.2,
    'validation_size': 0.1,
    'n_folds': 5,
}

# 交易日誌配置
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'

# 交易參數
TRADING_CONFIG = {
    'initial_capital': 1000000,  # 初始資金
    'commission_rate': 0.001,    # 手續費率
    'slippage': 0.001,           # 滑價
    'max_position_pct': 0.3,     # 單一標的最大部位占比
}

# 風險管理參數
RISK_CONFIG = {
    'max_drawdown': 0.15,        # 最大回撤限制
    'var_confidence': 0.95,      # VaR 信賴水準
    'stop_loss_pct': 0.05,       # 停損百分比
    'take_profit_pct': 0.10,     # 停利百分比
}
