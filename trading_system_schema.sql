-- 程式交易系統資料庫設計 (PostgreSQL)
-- 適用於中型投資銀行，包含帳務、策略、下單、風險管理

-- ========================================
-- 1. 基礎資料表 (Reference Data)
-- ========================================

-- 證券標的資料
CREATE TABLE instruments (
    instrument_id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    instrument_type VARCHAR(20) NOT NULL, -- STOCK, BOND, OPTION, FUTURE
    exchange VARCHAR(50),
    currency VARCHAR(3) DEFAULT 'TWD',
    lot_size INTEGER DEFAULT 1000,
    tick_size DECIMAL(10,4),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 交易對手/證券商資料
CREATE TABLE counterparties (
    counterparty_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    type VARCHAR(20) NOT NULL, -- BROKER, EXCHANGE, CUSTODIAN
    fix_sender_comp_id VARCHAR(50),
    fix_target_comp_id VARCHAR(50),
    api_endpoint VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 客戶/帳戶資料
CREATE TABLE accounts (
    account_id SERIAL PRIMARY KEY,
    account_code VARCHAR(20) NOT NULL UNIQUE,
    account_name VARCHAR(100) NOT NULL,
    account_type VARCHAR(20) NOT NULL, -- PROPRIETARY, CLIENT, MARGIN
    currency VARCHAR(3) DEFAULT 'TWD',
    initial_capital DECIMAL(18,2) NOT NULL,
    current_equity DECIMAL(18,2),
    status VARCHAR(20) DEFAULT 'ACTIVE', -- ACTIVE, SUSPENDED, CLOSED
    risk_profile VARCHAR(20), -- CONSERVATIVE, MODERATE, AGGRESSIVE
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ========================================
-- 2. 市場數據 (Market Data) - 時序數據
-- ========================================

-- 即時行情 (高頻數據，建議使用時序數據庫或分區表)
CREATE TABLE market_ticks (
    tick_id BIGSERIAL PRIMARY KEY,
    instrument_id INTEGER NOT NULL REFERENCES instruments(instrument_id),
    timestamp TIMESTAMPTZ NOT NULL,
    bid_price DECIMAL(18,4),
    ask_price DECIMAL(18,4),
    bid_size INTEGER,
    ask_size INTEGER,
    last_price DECIMAL(18,4),
    last_size INTEGER,
    volume BIGINT,
    source VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- K線數據 (分鐘/小時/日線)
CREATE TABLE market_candles (
    candle_id BIGSERIAL PRIMARY KEY,
    instrument_id INTEGER NOT NULL REFERENCES instruments(instrument_id),
    timeframe VARCHAR(10) NOT NULL, -- 1M, 5M, 1H, 1D
    open_time TIMESTAMPTZ NOT NULL,
    close_time TIMESTAMPTZ NOT NULL,
    open_price DECIMAL(18,4) NOT NULL,
    high_price DECIMAL(18,4) NOT NULL,
    low_price DECIMAL(18,4) NOT NULL,
    close_price DECIMAL(18,4) NOT NULL,
    volume BIGINT,
    turnover DECIMAL(18,2),
    UNIQUE(instrument_id, timeframe, open_time)
);

-- 基本財務數據
CREATE TABLE fundamental_data (
    fundamental_id SERIAL PRIMARY KEY,
    instrument_id INTEGER NOT NULL REFERENCES instruments(instrument_id),
    report_date DATE NOT NULL,
    report_type VARCHAR(20), -- QUARTERLY, ANNUAL
    revenue DECIMAL(18,2),
    net_income DECIMAL(18,2),
    total_assets DECIMAL(18,2),
    total_liabilities DECIMAL(18,2),
    shareholders_equity DECIMAL(18,2),
    operating_cash_flow DECIMAL(18,2),
    eps DECIMAL(10,4),
    pe_ratio DECIMAL(10,2),
    pb_ratio DECIMAL(10,2),
    roe DECIMAL(8,4),
    debt_to_equity DECIMAL(8,4),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(instrument_id, report_date, report_type)
);

-- ========================================
-- 3. 交易策略 (Trading Strategies)
-- ========================================

-- 策略定義
CREATE TABLE strategies (
    strategy_id SERIAL PRIMARY KEY,
    strategy_code VARCHAR(20) NOT NULL UNIQUE,
    strategy_name VARCHAR(100) NOT NULL,
    strategy_type VARCHAR(20) NOT NULL, -- FUNDAMENTAL, TECHNICAL, RISK_BASED, HYBRID
    description TEXT,
    parameters JSONB, -- 策略參數配置
    is_active BOOLEAN DEFAULT TRUE,
    min_capital DECIMAL(18,2),
    max_position_pct DECIMAL(5,2), -- 最大部位占比
    created_by INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 策略信號
CREATE TABLE strategy_signals (
    signal_id BIGSERIAL PRIMARY KEY,
    strategy_id INTEGER NOT NULL REFERENCES strategies(strategy_id),
    instrument_id INTEGER NOT NULL REFERENCES instruments(instrument_id),
    account_id INTEGER REFERENCES accounts(account_id),
    signal_type VARCHAR(10) NOT NULL, -- BUY, SELL, HOLD
    signal_strength DECIMAL(5,2), -- 0-100
    target_price DECIMAL(18,4),
    stop_loss_price DECIMAL(18,4),
    take_profit_price DECIMAL(18,4),
    quantity INTEGER,
    confidence_score DECIMAL(5,2),
    generated_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ,
    status VARCHAR(20) DEFAULT 'PENDING', -- PENDING, EXECUTED, CANCELLED, EXPIRED
    metadata JSONB, -- 額外分析數據
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ========================================
-- 4. 訂單管理 (Order Management)
-- ========================================

-- 訂單主表
CREATE TABLE orders (
    order_id BIGSERIAL PRIMARY KEY,
    order_ref VARCHAR(50) UNIQUE NOT NULL, -- 外部系統參考號
    account_id INTEGER NOT NULL REFERENCES accounts(account_id),
    strategy_id INTEGER REFERENCES strategies(strategy_id),
    instrument_id INTEGER NOT NULL REFERENCES instruments(instrument_id),
    counterparty_id INTEGER REFERENCES counterparties(counterparty_id),
    side VARCHAR(10) NOT NULL, -- BUY, SELL
    order_type VARCHAR(20) NOT NULL, -- MARKET, LIMIT, STOP, STOP_LIMIT
    quantity INTEGER NOT NULL,
    filled_quantity INTEGER DEFAULT 0,
    limit_price DECIMAL(18,4),
    stop_price DECIMAL(18,4),
    avg_fill_price DECIMAL(18,4),
    status VARCHAR(20) DEFAULT 'NEW', -- NEW, PENDING, PARTIALLY_FILLED, FILLED, CANCELLED, REJECTED
    time_in_force VARCHAR(20) DEFAULT 'DAY', -- DAY, GTC, IOC, FOK
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ,
    submitted_at TIMESTAMPTZ,
    filled_at TIMESTAMPTZ,
    cancelled_at TIMESTAMPTZ,
    reject_reason TEXT,
    fix_order_id VARCHAR(100), -- FIX協議訂單ID
    broker_order_id VARCHAR(100), -- 證券商訂單ID
    metadata JSONB
);

-- 訂單成交明細
CREATE TABLE order_fills (
    fill_id BIGSERIAL PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(order_id),
    fill_ref VARCHAR(50) UNIQUE NOT NULL,
    instrument_id INTEGER NOT NULL REFERENCES instruments(instrument_id),
    account_id INTEGER NOT NULL REFERENCES accounts(account_id),
    side VARCHAR(10) NOT NULL,
    quantity INTEGER NOT NULL,
    price DECIMAL(18,4) NOT NULL,
    commission DECIMAL(18,2),
    taxes DECIMAL(18,2),
    fees DECIMAL(18,2),
    net_amount DECIMAL(18,2),
    trade_date DATE NOT NULL,
    settle_date DATE NOT NULL,
    fill_time TIMESTAMPTZ NOT NULL,
    counterparty_id INTEGER REFERENCES counterparties(counterparty_id),
    broker_trade_id VARCHAR(100),
    fix_exec_id VARCHAR(100),
    liquidity_flag VARCHAR(10), -- ADDED, REMOVED
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ========================================
-- 5. 持倉與帳務 (Positions & Accounting)
-- ========================================

-- 當前持倉
CREATE TABLE positions (
    position_id SERIAL PRIMARY KEY,
    account_id INTEGER NOT NULL REFERENCES accounts(account_id),
    instrument_id INTEGER NOT NULL REFERENCES instruments(instrument_id),
    strategy_id INTEGER REFERENCES strategies(strategy_id),
    quantity INTEGER NOT NULL,
    avg_cost DECIMAL(18,4) NOT NULL,
    current_price DECIMAL(18,4),
    market_value DECIMAL(18,2),
    unrealized_pnl DECIMAL(18,2),
    realized_pnl DECIMAL(18,2),
    last_updated TIMESTAMPTZ NOT NULL,
    UNIQUE(account_id, instrument_id, strategy_id)
);

-- 現金帳戶
CREATE TABLE cash_accounts (
    cash_account_id SERIAL PRIMARY KEY,
    account_id INTEGER NOT NULL REFERENCES accounts(account_id),
    currency VARCHAR(3) NOT NULL,
    available_balance DECIMAL(18,2) NOT NULL DEFAULT 0,
    locked_balance DECIMAL(18,2) NOT NULL DEFAULT 0, -- 用於未結訂單
    total_balance DECIMAL(18,2) NOT NULL DEFAULT 0,
    last_updated TIMESTAMPTZ NOT NULL,
    UNIQUE(account_id, currency)
);

-- 會計分录 (雙向記帳)
CREATE TABLE accounting_entries (
    entry_id BIGSERIAL PRIMARY KEY,
    transaction_id VARCHAR(50) NOT NULL,
    account_id INTEGER NOT NULL REFERENCES accounts(account_id),
    entry_type VARCHAR(20) NOT NULL, -- DEBIT, CREDIT
    account_category VARCHAR(50) NOT NULL, -- ASSET, LIABILITY, EQUITY, REVENUE, EXPENSE
    sub_category VARCHAR(50), -- CASH, SECURITIES, COMMISSION, PNL
    amount DECIMAL(18,2) NOT NULL,
    balance_after DECIMAL(18,2),
    related_fill_id INTEGER REFERENCES order_fills(fill_id),
    related_order_id INTEGER REFERENCES orders(order_id),
    description TEXT,
    value_date DATE NOT NULL,
    booking_date DATE NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    metadata JSONB
);

-- 每日損益彙總
CREATE TABLE daily_pnl (
    pnl_id SERIAL PRIMARY KEY,
    account_id INTEGER NOT NULL REFERENCES accounts(account_id),
    strategy_id INTEGER REFERENCES strategies(strategy_id),
    trade_date DATE NOT NULL,
    opening_equity DECIMAL(18,2),
    closing_equity DECIMAL(18,2),
    realized_pnl DECIMAL(18,2),
    unrealized_pnl DECIMAL(18,2),
    total_pnl DECIMAL(18,2),
    commission_paid DECIMAL(18,2),
    fees_paid DECIMAL(18,2),
    net_pnl DECIMAL(18,2),
    return_pct DECIMAL(8,4),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(account_id, strategy_id, trade_date)
);

-- ========================================
-- 6. 風險管理 (Risk Management)
-- ========================================

-- 風險限額設定
CREATE TABLE risk_limits (
    limit_id SERIAL PRIMARY KEY,
    account_id INTEGER NOT NULL REFERENCES accounts(account_id),
    strategy_id INTEGER REFERENCES strategies(strategy_id),
    limit_type VARCHAR(30) NOT NULL, -- POSITION, LOSS, VAR, EXPOSURE
    instrument_id INTEGER REFERENCES instruments(instrument_id),
    currency VARCHAR(3),
    limit_value DECIMAL(18,2) NOT NULL,
    warning_threshold DECIMAL(5,2) DEFAULT 80.00, -- 警告閾值百分比
    is_hard_limit BOOLEAN DEFAULT TRUE,
    time_horizon_days INTEGER, -- VaR時間範圍
    confidence_level DECIMAL(5,2), -- VaR信賴水準
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(account_id, strategy_id, limit_type, instrument_id)
);

-- 風險指標快照
CREATE TABLE risk_metrics_snapshots (
    snapshot_id BIGSERIAL PRIMARY KEY,
    account_id INTEGER NOT NULL REFERENCES accounts(account_id),
    strategy_id INTEGER REFERENCES strategies(strategy_id),
    snapshot_time TIMESTAMPTZ NOT NULL,
    total_exposure DECIMAL(18,2),
    net_exposure DECIMAL(18,2),
    gross_exposure DECIMAL(18,2),
    var_1d_95 DECIMAL(18,2), -- 1天95% VaR
    var_1d_99 DECIMAL(18,2), -- 1天99% VaR
    var_10d_95 DECIMAL(18,2),
    max_drawdown DECIMAL(18,2),
    current_drawdown DECIMAL(18,2),
    sharpe_ratio DECIMAL(8,4),
    beta DECIMAL(8,4),
    volatility_30d DECIMAL(8,4),
    concentration_top5 DECIMAL(5,2), -- 前5大部位占比
    margin_used DECIMAL(18,2),
    margin_available DECIMAL(18,2),
    breach_count INTEGER DEFAULT 0,
    metadata JSONB
);

-- 風險事件/違規記錄
CREATE TABLE risk_breaches (
    breach_id BIGSERIAL PRIMARY KEY,
    account_id INTEGER NOT NULL REFERENCES accounts(account_id),
    strategy_id INTEGER REFERENCES strategies(strategy_id),
    limit_id INTEGER REFERENCES risk_limits(limit_id),
    breach_type VARCHAR(30) NOT NULL,
    breach_value DECIMAL(18,2) NOT NULL,
    limit_value DECIMAL(18,2) NOT NULL,
    breach_pct DECIMAL(8,2),
    severity VARCHAR(20) NOT NULL, -- LOW, MEDIUM, HIGH, CRITICAL
    description TEXT,
    detected_at TIMESTAMPTZ NOT NULL,
    resolved_at TIMESTAMPTZ,
    resolution_action TEXT,
    resolved_by INTEGER,
    status VARCHAR(20) DEFAULT 'OPEN', -- OPEN, ACKNOWLEDGED, RESOLVED, ESCALATED
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 壓力測試情境
CREATE TABLE stress_test_scenarios (
    scenario_id SERIAL PRIMARY KEY,
    scenario_name VARCHAR(100) NOT NULL,
    scenario_type VARCHAR(30), -- HISTORICAL, HYPOTHETICAL
    description TEXT,
    parameters JSONB, -- 情境參數
    shock_values JSONB, -- 各資產類別衝擊值
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 壓力測試結果
CREATE TABLE stress_test_results (
    result_id BIGSERIAL PRIMARY KEY,
    scenario_id INTEGER NOT NULL REFERENCES stress_test_scenarios(scenario_id),
    account_id INTEGER NOT NULL REFERENCES accounts(account_id),
    run_date TIMESTAMPTZ NOT NULL,
    base_equity DECIMAL(18,2),
    stressed_equity DECIMAL(18,2),
    pnl_impact DECIMAL(18,2),
    pnl_impact_pct DECIMAL(8,2),
    var_increase DECIMAL(18,2),
    margin_call_risk BOOLEAN,
    breaches_count INTEGER,
    details JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ========================================
-- 7. 系統與審計 (System & Audit)
-- ========================================

-- 用戶管理
CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(30) NOT NULL, -- TRADER, RISK_MANAGER, COMPLIANCE, ADMIN
    department VARCHAR(50),
    is_active BOOLEAN DEFAULT TRUE,
    last_login TIMESTAMPTZ,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- API金鑰管理
CREATE TABLE api_keys (
    key_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id),
    key_name VARCHAR(50),
    api_key VARCHAR(255) NOT NULL UNIQUE,
    api_secret VARCHAR(255) NOT NULL,
    permissions JSONB, -- 權限配置
    rate_limit INTEGER DEFAULT 1000, -- 每分鐘請求限制
    is_active BOOLEAN DEFAULT TRUE,
    expires_at TIMESTAMPTZ,
    last_used_at TIMESTAMPTZ,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 審計日誌
CREATE TABLE audit_logs (
    log_id BIGSERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(user_id),
    action VARCHAR(50) NOT NULL,
    resource_type VARCHAR(50),
    resource_id INTEGER,
    old_values JSONB,
    new_values JSONB,
    ip_address INET,
    user_agent TEXT,
    status VARCHAR(20), -- SUCCESS, FAILURE
    error_message TEXT,
    created_at TIMESTAMPTZ NOT NULL
);

-- 系統配置
CREATE TABLE system_config (
    config_id SERIAL PRIMARY KEY,
    config_key VARCHAR(100) NOT NULL UNIQUE,
    config_value JSONB NOT NULL,
    description TEXT,
    category VARCHAR(50),
    is_sensitive BOOLEAN DEFAULT FALSE,
    updated_by INTEGER REFERENCES users(user_id),
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ========================================
-- 8. 索引優化 (Indexes)
-- ========================================

-- 市場數據索引
CREATE INDEX idx_market_ticks_instrument_time ON market_ticks(instrument_id, timestamp DESC);
CREATE INDEX idx_market_candles_instrument_time ON market_candles(instrument_id, timeframe, open_time DESC);
CREATE INDEX idx_fundamental_data_instrument_date ON fundamental_data(instrument_id, report_date DESC);

-- 訂單相關索引
CREATE INDEX idx_orders_account_status ON orders(account_id, status);
CREATE INDEX idx_orders_instrument_time ON orders(instrument_id, created_at DESC);
CREATE INDEX idx_orders_strategy ON orders(strategy_id);
CREATE INDEX idx_order_fills_order ON order_fills(order_id);
CREATE INDEX idx_order_fills_account_date ON order_fills(account_id, trade_date DESC);

-- 持倉與帳務索引
CREATE INDEX idx_positions_account ON positions(account_id);
CREATE INDEX idx_positions_instrument ON positions(instrument_id);
CREATE INDEX idx_cash_accounts_account ON cash_accounts(account_id);
CREATE INDEX idx_accounting_entries_account_date ON accounting_entries(account_id, value_date DESC);
CREATE INDEX idx_daily_pnl_account_date ON daily_pnl(account_id, trade_date DESC);

-- 風險管理索引
CREATE INDEX idx_risk_limits_account ON risk_limits(account_id);
CREATE INDEX idx_risk_metrics_account_time ON risk_metrics_snapshots(account_id, snapshot_time DESC);
CREATE INDEX idx_risk_breaches_account_status ON risk_breaches(account_id, status);

-- 策略相關索引
CREATE INDEX idx_strategy_signals_strategy_time ON strategy_signals(strategy_id, generated_at DESC);
CREATE INDEX idx_strategy_signals_instrument ON strategy_signals(instrument_id);

-- 審計索引
CREATE INDEX idx_audit_logs_user_time ON audit_logs(user_id, created_at DESC);
CREATE INDEX idx_audit_logs_resource ON audit_logs(resource_type, resource_id);

-- ========================================
-- 9. 視圖 (Views) - 常用查詢
-- ========================================

-- 當前持倉總覽
CREATE VIEW v_current_positions AS
SELECT 
    p.position_id,
    a.account_code,
    a.account_name,
    i.symbol,
    i.name AS instrument_name,
    s.strategy_name,
    p.quantity,
    p.avg_cost,
    p.current_price,
    p.market_value,
    p.unrealized_pnl,
    p.unrealized_pnl / NULLIF(p.avg_cost * p.quantity, 0) * 100 AS unrealized_pnl_pct,
    p.last_updated
FROM positions p
JOIN accounts a ON p.account_id = a.account_id
JOIN instruments i ON p.instrument_id = i.instrument_id
LEFT JOIN strategies s ON p.strategy_id = s.strategy_id
WHERE p.quantity != 0;

-- 當日交易彙總
CREATE VIEW v_today_trading_summary AS
SELECT 
    a.account_code,
    a.account_name,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(CASE WHEN o.status IN ('FILLED', 'PARTIALLY_FILLED') THEN o.filled_quantity ELSE 0 END) AS total_filled_qty,
    SUM(CASE WHEN o.status IN ('FILLED', 'PARTIALLY_FILLED') THEN o.filled_quantity * o.avg_fill_price ELSE 0 END) AS total_turnover,
    SUM(CASE WHEN o.side = 'BUY' THEN o.filled_quantity ELSE 0 END) AS buy_qty,
    SUM(CASE WHEN o.side = 'SELL' THEN o.filled_quantity ELSE 0 END) AS sell_qty,
    COUNT(CASE WHEN o.status = 'NEW' OR o.status = 'PENDING' THEN 1 END) AS pending_orders
FROM orders o
JOIN accounts a ON o.account_id = a.account_id
WHERE DATE(o.created_at) = CURRENT_DATE
GROUP BY a.account_id, a.account_code, a.account_name;

-- 風險限額使用情況
CREATE VIEW v_risk_limit_utilization AS
SELECT 
    rl.limit_id,
    a.account_code,
    s.strategy_name,
    rl.limit_type,
    i.symbol,
    rl.limit_value,
    CASE 
        WHEN rl.limit_type = 'POSITION' THEN ABS(p.quantity * p.current_price)
        WHEN rl.limit_type = 'LOSS' THEN COALESCE(dp.net_pnl, 0)
        ELSE 0
    END AS current_value,
    (CASE 
        WHEN rl.limit_type = 'POSITION' THEN ABS(p.quantity * p.current_price)
        WHEN rl.limit_type = 'LOSS' THEN COALESCE(dp.net_pnl, 0)
        ELSE 0
    END / NULLIF(rl.limit_value, 0) * 100) AS utilization_pct,
    rl.warning_threshold,
    rl.is_hard_limit,
    CASE 
        WHEN (CASE 
                WHEN rl.limit_type = 'POSITION' THEN ABS(p.quantity * p.current_price)
                WHEN rl.limit_type = 'LOSS' THEN COALESCE(dp.net_pnl, 0)
                ELSE 0
              END / NULLIF(rl.limit_value, 0) * 100) >= rl.warning_threshold 
        THEN 'WARNING'
        ELSE 'OK'
    END AS status
FROM risk_limits rl
JOIN accounts a ON rl.account_id = a.account_id
LEFT JOIN strategies s ON rl.strategy_id = s.strategy_id
LEFT JOIN instruments i ON rl.instrument_id = i.instrument_id
LEFT JOIN positions p ON rl.account_id = p.account_id AND rl.instrument_id = p.instrument_id
LEFT JOIN daily_pnl dp ON rl.account_id = dp.account_id AND dp.trade_date = CURRENT_DATE
WHERE rl.is_active = TRUE;

-- ========================================
-- 10. 觸發函數 (Trigger Functions)
-- ========================================

-- 自動更新 updated_at 時間戳
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 應用到相關表
CREATE TRIGGER trg_accounts_updated_at BEFORE UPDATE ON accounts
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_strategies_updated_at BEFORE UPDATE ON strategies
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_risk_limits_updated_at BEFORE UPDATE ON risk_limits
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_system_config_updated_at BEFORE UPDATE ON system_config
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ========================================
-- 註解說明
-- ========================================

COMMENT ON DATABASE trading_system IS '中型投資銀行程式交易系統資料庫';
COMMENT ON TABLE market_ticks IS '即時行情數據，建議使用時序數據庫或定期歸檔';
COMMENT ON TABLE orders IS '訂單生命週期管理，支援FIX協議對接';
COMMENT ON TABLE accounting_entries IS '雙向記帳系統，符合會計準則';
COMMENT ON TABLE risk_limits IS '多維度風險限額控制';
COMMENT ON TABLE stress_test_results IS '壓力測試與情境分析結果';

-- ========================================
-- 10. 外部資料表 (External Data) - Data Pooling Agent 專用
-- ========================================

-- 外部新聞資料表
CREATE TABLE external_news (
    news_id BIGSERIAL PRIMARY KEY,
    record_id VARCHAR(100) UNIQUE NOT NULL,
    symbol VARCHAR(20),
    title VARCHAR(500) NOT NULL,
    content TEXT,
    source VARCHAR(100) NOT NULL,
    author VARCHAR(100),
    source_url VARCHAR(500),
    publish_time TIMESTAMPTZ NOT NULL,
    received_time TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    sentiment_score DECIMAL(5,2),
    priority VARCHAR(20) DEFAULT 'MEDIUM',
    categories TEXT[],
    tags TEXT[],
    language VARCHAR(10) DEFAULT 'zh-TW',
    status VARCHAR(20) DEFAULT 'PENDING',
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 公司公告資料表
CREATE TABLE external_announcements (
    announcement_id BIGSERIAL PRIMARY KEY,
    record_id VARCHAR(100) UNIQUE NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    title VARCHAR(500) NOT NULL,
    content TEXT,
    source VARCHAR(100) NOT NULL,
    announcement_type VARCHAR(50) NOT NULL,
    exchange_code VARCHAR(20),
    document_url VARCHAR(500),
    effective_date DATE,
    regulatory_body VARCHAR(100),
    publish_time TIMESTAMPTZ NOT NULL,
    received_time TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    priority VARCHAR(20) DEFAULT 'HIGH',
    status VARCHAR(20) DEFAULT 'PENDING',
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 市場情緒指標表
CREATE TABLE market_sentiment (
    sentiment_id BIGSERIAL PRIMARY KEY,
    record_id VARCHAR(100) UNIQUE NOT NULL,
    symbol VARCHAR(20),
    title VARCHAR(500),
    content TEXT,
    source VARCHAR(100) NOT NULL,
    sentiment_index DECIMAL(5,2),
    fear_greed_index DECIMAL(5,2),
    social_volume BIGINT,
    news_sentiment DECIMAL(5,2),
    analyst_sentiment DECIMAL(5,2),
    retail_sentiment DECIMAL(5,2),
    institutional_sentiment DECIMAL(5,2),
    time_period VARCHAR(20) DEFAULT 'DAILY',
    publish_time TIMESTAMPTZ NOT NULL,
    received_time TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    priority VARCHAR(20) DEFAULT 'MEDIUM',
    status VARCHAR(20) DEFAULT 'PENDING',
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 外部原始資料表 (保留原始資料)
CREATE TABLE external_data_raw (
    raw_id BIGSERIAL PRIMARY KEY,
    record_id VARCHAR(100) UNIQUE NOT NULL,
    data_type VARCHAR(50) NOT NULL,
    source VARCHAR(100) NOT NULL,
    raw_data JSONB NOT NULL,
    received_time TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    processed BOOLEAN DEFAULT FALSE,
    processing_status VARCHAR(20) DEFAULT 'PENDING',
    error_message TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Data Pooling Agent 處理日誌
CREATE TABLE data_pooling_logs (
    log_id BIGSERIAL PRIMARY KEY,
    collection_cycle_id VARCHAR(100),
    data_type VARCHAR(50) NOT NULL,
    source VARCHAR(100) NOT NULL,
    records_collected INTEGER DEFAULT 0,
    records_processed INTEGER DEFAULT 0,
    records_stored INTEGER DEFAULT 0,
    records_failed INTEGER DEFAULT 0,
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ,
    status VARCHAR(20) DEFAULT 'RUNNING',
    error_message TEXT,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ========================================
-- 外部資料表索引
-- ========================================

-- 新聞索引
CREATE INDEX idx_external_news_symbol_time ON external_news(symbol, publish_time DESC);
CREATE INDEX idx_external_news_source_time ON external_news(source, publish_time DESC);
CREATE INDEX idx_external_news_sentiment ON external_news(sentiment_score);
CREATE INDEX idx_external_news_status ON external_news(status);
CREATE INDEX idx_external_news_categories ON external_news USING GIN(categories);

-- 公告索引
CREATE INDEX idx_external_announcements_symbol_time ON external_announcements(symbol, publish_time DESC);
CREATE INDEX idx_external_announcements_type ON external_announcements(announcement_type);
CREATE INDEX idx_external_announcements_status ON external_announcements(status);

-- 情緒索引
CREATE INDEX idx_market_sentiment_symbol_time ON market_sentiment(symbol, publish_time DESC);
CREATE INDEX idx_market_sentiment_time_period ON market_sentiment(time_period, publish_time DESC);
CREATE INDEX idx_market_sentiment_index ON market_sentiment(sentiment_index);

-- 原始資料索引
CREATE INDEX idx_external_data_raw_type_time ON external_data_raw(data_type, received_time DESC);
CREATE INDEX idx_external_data_raw_processed ON external_data_raw(processed);

-- 處理日誌索引
CREATE INDEX idx_data_pooling_logs_cycle ON data_pooling_logs(collection_cycle_id);
CREATE INDEX idx_data_pooling_logs_source_time ON data_pooling_logs(source, start_time DESC);

-- ========================================
-- 外部資料視圖
-- ========================================

-- 最新新聞彙總
CREATE VIEW v_latest_news AS
SELECT 
    symbol,
    COUNT(*) as news_count,
    AVG(sentiment_score) as avg_sentiment,
    MAX(publish_time) as latest_news_time
FROM external_news
WHERE status = 'COMPLETED'
GROUP BY symbol;

-- 最新公告彙總
CREATE VIEW v_latest_announcements AS
SELECT 
    symbol,
    announcement_type,
    COUNT(*) as announcement_count,
    MAX(publish_time) as latest_announcement_time
FROM external_announcements
WHERE status = 'COMPLETED'
GROUP BY symbol, announcement_type;

-- 市場情緒趨勢
CREATE VIEW v_sentiment_trend AS
SELECT 
    symbol,
    time_period,
    DATE(publish_time) as sentiment_date,
    AVG(sentiment_index) as avg_sentiment_index,
    AVG(fear_greed_index) as avg_fear_greed,
    AVG(analyst_sentiment) as avg_analyst_sentiment,
    AVG(retail_sentiment) as avg_retail_sentiment
FROM market_sentiment
WHERE status = 'COMPLETED'
GROUP BY symbol, time_period, DATE(publish_time);

-- Data Pooling 統計
CREATE VIEW v_data_pooling_stats AS
SELECT 
    DATE(start_time) as collection_date,
    data_type,
    source,
    SUM(records_collected) as total_collected,
    SUM(records_processed) as total_processed,
    SUM(records_stored) as total_stored,
    SUM(records_failed) as total_failed,
    AVG(EXTRACT(EPOCH FROM (end_time - start_time))) as avg_processing_time_seconds
FROM data_pooling_logs
WHERE status = 'COMPLETED'
GROUP BY DATE(start_time), data_type, source;

-- ========================================
-- 外部資料表註解
-- ========================================
COMMENT ON TABLE external_news IS '外部新聞資料，由 Data Pooling Agent 收集';
COMMENT ON TABLE external_announcements IS '公司公告資料，由 Data Pooling Agent 收集';
COMMENT ON TABLE market_sentiment IS '市場情緒指標，由 Data Pooling Agent 收集';
COMMENT ON TABLE external_data_raw IS '外部原始資料保留表';
COMMENT ON TABLE data_pooling_logs IS 'Data Pooling Agent 處理日誌';
COMMENT ON VIEW v_latest_news IS '最新新聞彙總視圖';
COMMENT ON VIEW v_latest_announcements IS '最新公告彙總視圖';
COMMENT ON VIEW v_sentiment_trend IS '市場情緒趨勢視圖';
COMMENT ON VIEW v_data_pooling_stats IS 'Data Pooling 統計視圖';
