"""
Data Pooling Agent - 外部批次資料收集器
=====================================
負責接收和處理外部批次資料，包括：
- 公司財報 (Financial Reports)
- 新聞 (News)
- 市場情緒 (Market Sentiment)
- 公告 (Announcements)
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime, date
from enum import Enum
from typing import List, Dict, Any, Optional
import uuid


# ========================================
# 日誌配置
# ========================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ========================================
# 枚舉型別定義
# ========================================
class DataType(Enum):
    """資料類型"""
    FINANCIAL_REPORT = "FINANCIAL_REPORT"
    NEWS = "NEWS"
    MARKET_SENTIMENT = "MARKET_SENTIMENT"
    ANNOUNCEMENT = "ANNOUNCEMENT"
    ECONOMIC_INDICATOR = "ECONOMIC_INDICATOR"
    ANALYST_RATING = "ANALYST_RATING"


class DataPriority(Enum):
    """資料優先級"""
    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


class SentimentScore(Enum):
    """情緒分數"""
    VERY_NEGATIVE = -2
    NEGATIVE = -1
    NEUTRAL = 0
    POSITIVE = 1
    VERY_POSITIVE = 2


class ProcessingStatus(Enum):
    """處理狀態"""
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    VALIDATION_FAILED = "VALIDATION_FAILED"


# ========================================
# 資料模型
# ========================================
@dataclass
class ExternalDataRecord:
    """外部資料記錄基礎類別"""
    record_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    data_type: DataType = DataType.NEWS
    source: str = ""
    symbol: Optional[str] = None  # 證券代號
    title: str = ""
    content: str = ""
    publish_time: datetime = field(default_factory=datetime.now)
    received_time: datetime = field(default_factory=datetime.now)
    priority: DataPriority = DataPriority.MEDIUM
    sentiment_score: Optional[float] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    status: ProcessingStatus = ProcessingStatus.PENDING
    error_message: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """轉換為字典"""
        data = asdict(self)
        data['data_type'] = self.data_type.value
        data['priority'] = self.priority.value
        data['status'] = self.status.value
        if self.publish_time:
            data['publish_time'] = self.publish_time.isoformat()
        if self.received_time:
            data['received_time'] = self.received_time.isoformat()
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ExternalDataRecord':
        """從字典建立物件"""
        if 'data_type' in data and isinstance(data['data_type'], str):
            data['data_type'] = DataType(data['data_type'])
        if 'priority' in data and isinstance(data['priority'], str):
            data['priority'] = DataPriority(data['priority'])
        if 'status' in data and isinstance(data['status'], str):
            data['status'] = ProcessingStatus(data['status'])
        if 'publish_time' in data and isinstance(data['publish_time'], str):
            data['publish_time'] = datetime.fromisoformat(data['publish_time'])
        if 'received_time' in data and isinstance(data['received_time'], str):
            data['received_time'] = datetime.fromisoformat(data['received_time'])
        return cls(**data)


@dataclass
class FinancialReport(ExternalDataRecord):
    """公司財報"""
    data_type: DataType = DataType.FINANCIAL_REPORT
    report_date: Optional[date] = None
    report_type: str = ""  # QUARTERLY, ANNUAL
    revenue: Optional[float] = None
    net_income: Optional[float] = None
    eps: Optional[float] = None
    total_assets: Optional[float] = None
    total_liabilities: Optional[float] = None
    operating_cash_flow: Optional[float] = None
    fiscal_year: Optional[int] = None
    fiscal_quarter: Optional[int] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        # 將財務數據加入 metadata
        if self.revenue:
            self.metadata['revenue'] = self.revenue
        if self.net_income:
            self.metadata['net_income'] = self.net_income
        if self.eps:
            self.metadata['eps'] = self.eps


@dataclass
class NewsArticle(ExternalDataRecord):
    """新聞文章"""
    data_type: DataType = DataType.NEWS
    author: Optional[str] = None
    source_url: Optional[str] = None
    categories: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    language: str = "zh-TW"
    word_count: Optional[int] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        self.metadata['categories'] = self.categories
        self.metadata['tags'] = self.tags


@dataclass
class MarketSentiment(ExternalDataRecord):
    """市場情緒指標"""
    data_type: DataType = DataType.MARKET_SENTIMENT
    sentiment_index: Optional[float] = None  # -1.0 到 1.0
    fear_greed_index: Optional[float] = None  # 0-100
    social_volume: Optional[int] = None  # 社群討論量
    news_sentiment: Optional[float] = None
    analyst_sentiment: Optional[float] = None
    retail_sentiment: Optional[float] = None
    institutional_sentiment: Optional[float] = None
    time_period: str = "DAILY"  # DAILY, WEEKLY, MONTHLY
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        self.metadata['time_period'] = self.time_period


@dataclass
class Announcement(ExternalDataRecord):
    """公司公告"""
    data_type: DataType = DataType.ANNOUNCEMENT
    announcement_type: str = ""  # DIVIDEND, MERGER, LAWSUIT, MANAGEMENT_CHANGE, etc.
    exchange_code: Optional[str] = None
    document_url: Optional[str] = None
    effective_date: Optional[date] = None
    regulatory_body: Optional[str] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        self.metadata['announcement_type'] = self.announcement_type


# ========================================
# 資料來源介面
# ========================================
class DataSource(ABC):
    """資料來源抽象基底類別"""
    
    @abstractmethod
    async def fetch_data(self, **kwargs) -> List[ExternalDataRecord]:
        """抓取資料"""
        pass
    
    @abstractmethod
    def validate_data(self, record: ExternalDataRecord) -> bool:
        """驗證資料"""
        pass
    
    @property
    @abstractmethod
    def source_name(self) -> str:
        """資料來源名稱"""
        pass


# ========================================
# 具體資料來源實作
# ========================================
class FinancialReportDataSource(DataSource):
    """財報資料來源"""
    
    @property
    def source_name(self) -> str:
        return "FinancialReportAPI"
    
    async def fetch_data(self, symbols: List[str] = None, 
                        start_date: date = None,
                        end_date: date = None) -> List[FinancialReport]:
        """
        抓取財報資料
        實際應用中應連接財報 API (如 TEJ, Bloomberg, Reuters)
        """
        logger.info(f"Fetching financial reports for {symbols}")
        
        # 模擬資料
        reports = []
        if symbols:
            for symbol in symbols[:3]:  # 限制數量以示範
                report = FinancialReport(
                    source=self.source_name,
                    symbol=symbol,
                    title=f"{symbol} Q4 2024 Financial Report",
                    content=f"{symbol} announced quarterly earnings...",
                    report_type="QUARTERLY",
                    report_date=date(2024, 12, 31),
                    revenue=1000000000,
                    net_income=150000000,
                    eps=15.5,
                    fiscal_year=2024,
                    fiscal_quarter=4,
                    publish_time=datetime(2025, 1, 15, 9, 0),
                    priority=DataPriority.HIGH
                )
                reports.append(report)
        
        return reports
    
    def validate_data(self, record: ExternalDataRecord) -> bool:
        if not isinstance(record, FinancialReport):
            return False
        if not record.symbol:
            return False
        if not record.report_date:
            return False
        return True


class NewsDataSource(DataSource):
    """新聞資料來源"""
    
    @property
    def source_name(self) -> str:
        return "NewsAPI"
    
    async def fetch_data(self, keywords: List[str] = None,
                        symbols: List[str] = None,
                        limit: int = 10) -> List[NewsArticle]:
        """
        抓取新聞資料
        實際應用中應連接新聞 API (如 Reuters, Bloomberg, 中央社)
        """
        logger.info(f"Fetching news with keywords={keywords}, symbols={symbols}")
        
        # 模擬資料
        articles = []
        sample_news = [
            ("Tech Sector Rallies on Strong Earnings", "Technology stocks surged..."),
            ("Central Bank Announces Rate Decision", "The central bank decided to..."),
            ("Market Volatility Increases Amid Global Concerns", "Investors are cautious...")
        ]
        
        for i, (title, content) in enumerate(sample_news[:limit]):
            article = NewsArticle(
                source=self.source_name,
                symbol=symbols[i % len(symbols)] if symbols else None,
                title=title,
                content=content,
                author="Financial Desk",
                categories=["Markets", "Finance"],
                tags=["stocks", "trading"],
                sentiment_score=0.3,
                priority=DataPriority.MEDIUM,
                publish_time=datetime.now()
            )
            articles.append(article)
        
        return articles
    
    def validate_data(self, record: ExternalDataRecord) -> bool:
        if not isinstance(record, NewsArticle):
            return False
        if not record.title or len(record.title) < 5:
            return False
        return True


class SentimentDataSource(DataSource):
    """市場情緒資料來源"""
    
    @property
    def source_name(self) -> str:
        return "SentimentAnalyzer"
    
    async def fetch_data(self, symbols: List[str] = None,
                        time_period: str = "DAILY") -> List[MarketSentiment]:
        """
        抓取市場情緒資料
        實際應用中應連接情緒分析服務或社群媒體 API
        """
        logger.info(f"Fetching market sentiment for period={time_period}")
        
        # 模擬資料
        sentiments = []
        
        # 整體市場情緒
        market_sentiment = MarketSentiment(
            source=self.source_name,
            title=f"Market Sentiment Index - {time_period}",
            content="Overall market sentiment analysis...",
            sentiment_index=0.25,
            fear_greed_index=65,
            social_volume=15000,
            news_sentiment=0.3,
            analyst_sentiment=0.4,
            retail_sentiment=0.2,
            institutional_sentiment=0.35,
            time_period=time_period,
            priority=DataPriority.MEDIUM,
            publish_time=datetime.now()
        )
        sentiments.append(market_sentiment)
        
        # 個股情緒 (如果有提供代號)
        if symbols:
            for symbol in symbols[:5]:
                stock_sentiment = MarketSentiment(
                    source=self.source_name,
                    symbol=symbol,
                    title=f"{symbol} Sentiment Analysis",
                    content=f"Sentiment analysis for {symbol}...",
                    sentiment_index=0.15,
                    social_volume=2500,
                    time_period=time_period,
                    priority=DataPriority.MEDIUM,
                    publish_time=datetime.now()
                )
                sentiments.append(stock_sentiment)
        
        return sentiments
    
    def validate_data(self, record: ExternalDataRecord) -> bool:
        if not isinstance(record, MarketSentiment):
            return False
        if record.sentiment_index is not None and not (-1.0 <= record.sentiment_index <= 1.0):
            return False
        return True


class AnnouncementDataSource(DataSource):
    """公司公告資料來源"""
    
    @property
    def source_name(self) -> str:
        return "ExchangeAnnouncement"
    
    async def fetch_data(self, symbols: List[str] = None,
                        announcement_types: List[str] = None,
                        start_date: date = None) -> List[Announcement]:
        """
        抓取公司公告
        實際應用中應連接交易所公告系統 (如 TWSE, OTC)
        """
        logger.info(f"Fetching announcements for {symbols}")
        
        # 模擬資料
        announcements = []
        if symbols:
            for symbol in symbols[:3]:
                announcement = Announcement(
                    source=self.source_name,
                    symbol=symbol,
                    title=f"{symbol} Major Announcement",
                    content=f"{symbol} issued an important announcement...",
                    announcement_type="MATERIAL_EVENT",
                    exchange_code="TWSE",
                    regulatory_body="FSC",
                    priority=DataPriority.HIGH,
                    publish_time=datetime.now()
                )
                announcements.append(announcement)
        
        return announcements
    
    def validate_data(self, record: ExternalDataRecord) -> bool:
        if not isinstance(record, Announcement):
            return False
        if not record.symbol:
            return False
        if not record.announcement_type:
            return False
        return True


# ========================================
# 資料處理器
# ========================================
class DataProcessor:
    """資料處理器 - 負責驗證、轉換、豐富化資料"""
    
    def __init__(self):
        self.processed_count = 0
        self.failed_count = 0
    
    async def process(self, record: ExternalDataRecord) -> ExternalDataRecord:
        """處理單筆資料"""
        try:
            record.status = ProcessingStatus.PROCESSING
            
            # 1. 資料驗證
            if not self._validate(record):
                record.status = ProcessingStatus.VALIDATION_FAILED
                record.error_message = "Validation failed"
                self.failed_count += 1
                return record
            
            # 2. 資料豐富化
            await self._enrich(record)
            
            # 3. 資料轉換
            await self._transform(record)
            
            record.status = ProcessingStatus.COMPLETED
            self.processed_count += 1
            logger.info(f"Successfully processed record: {record.record_id}")
            
        except Exception as e:
            record.status = ProcessingStatus.FAILED
            record.error_message = str(e)
            self.failed_count += 1
            logger.error(f"Failed to process record {record.record_id}: {e}")
        
        return record
    
    def _validate(self, record: ExternalDataRecord) -> bool:
        """驗證資料完整性"""
        if not record.title or len(record.title.strip()) == 0:
            return False
        if not record.source:
            return False
        return True
    
    async def _enrich(self, record: ExternalDataRecord):
        """豐富化資料 - 添加額外資訊"""
        # 添加處理時間戳記
        record.metadata['processed_at'] = datetime.now().isoformat()
        record.metadata['processor_version'] = "1.0.0"
        
        # 根據資料類型添加特定豐富化
        if isinstance(record, NewsArticle):
            record.metadata['word_count'] = len(record.content.split())
        
        if isinstance(record, FinancialReport):
            if record.revenue and record.net_income:
                record.metadata['profit_margin'] = round(
                    record.net_income / record.revenue * 100, 2
                )
    
    async def _transform(self, record: ExternalDataRecord):
        """轉換資料格式"""
        # 標準化標題
        if record.title:
            record.title = record.title.strip()
        
        # 標準化內容
        if record.content:
            record.content = record.content.strip()


# ========================================
# 資料儲存介面
# ========================================
class DataStorage(ABC):
    """資料儲存抽象介面"""
    
    @abstractmethod
    async def save(self, record: ExternalDataRecord) -> bool:
        """儲存單筆資料"""
        pass
    
    @abstractmethod
    async def save_batch(self, records: List[ExternalDataRecord]) -> int:
        """批次儲存資料，返回成功數量"""
        pass
    
    @abstractmethod
    async def query(self, **kwargs) -> List[ExternalDataRecord]:
        """查詢資料"""
        pass


class PostgreSQLStorage(DataStorage):
    """PostgreSQL 資料庫儲存實作"""
    
    def __init__(self, connection_string: str = None):
        self.connection_string = connection_string
        self.pool = None
        self._connected = False
    
    async def connect(self):
        """建立資料庫連接"""
        # 實際應用中使用 asyncpg 或 psycopg2
        logger.info("Connecting to PostgreSQL database...")
        self._connected = True
    
    async def disconnect(self):
        """關閉資料庫連接"""
        logger.info("Disconnecting from PostgreSQL database...")
        self._connected = False
    
    async def save(self, record: ExternalDataRecord) -> bool:
        """儲存單筆資料到對應表格"""
        if not self._connected:
            await self.connect()
        
        try:
            # 根據資料類型儲存到不同表格
            if isinstance(record, FinancialReport):
                await self._save_financial_report(record)
            elif isinstance(record, NewsArticle):
                await self._save_news(record)
            elif isinstance(record, MarketSentiment):
                await self._save_sentiment(record)
            elif isinstance(record, Announcement):
                await self._save_announcement(record)
            else:
                await self._save_generic(record)
            
            logger.info(f"Saved record {record.record_id} to database")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save record: {e}")
            return False
    
    async def save_batch(self, records: List[ExternalDataRecord]) -> int:
        """批次儲存"""
        success_count = 0
        for record in records:
            if await self.save(record):
                success_count += 1
        return success_count
    
    async def query(self, **kwargs) -> List[ExternalDataRecord]:
        """查詢資料"""
        # 實作查詢邏輯
        logger.info(f"Querying with parameters: {kwargs}")
        return []
    
    async def _save_financial_report(self, report: FinancialReport):
        """儲存財報到 fundamental_data 表"""
        # SQL: INSERT INTO fundamental_data (...) VALUES (...)
        pass
    
    async def _save_news(self, news: NewsArticle):
        """儲存新聞到 external_news 表"""
        # SQL: INSERT INTO external_news (...) VALUES (...)
        pass
    
    async def _save_sentiment(self, sentiment: MarketSentiment):
        """儲存情緒資料到 market_sentiment 表"""
        # SQL: INSERT INTO market_sentiment (...) VALUES (...)
        pass
    
    async def _save_announcement(self, announcement: Announcement):
        """儲存公告到 external_announcements 表"""
        # SQL: INSERT INTO external_announcements (...) VALUES (...)
        pass
    
    async def _save_generic(self, record: ExternalDataRecord):
        """儲存一般資料到 external_data_raw 表"""
        # SQL: INSERT INTO external_data_raw (...) VALUES (...)
        pass


class InMemoryStorage(DataStorage):
    """記憶體儲存 (用於測試)"""
    
    def __init__(self):
        self.storage: Dict[str, ExternalDataRecord] = {}
    
    async def save(self, record: ExternalDataRecord) -> bool:
        self.storage[record.record_id] = record
        logger.debug(f"Saved record {record.record_id} to memory")
        return True
    
    async def save_batch(self, records: List[ExternalDataRecord]) -> int:
        for record in records:
            self.storage[record.record_id] = record
        return len(records)
    
    async def query(self, **kwargs) -> List[ExternalDataRecord]:
        results = list(self.storage.values())
        
        # 簡單過濾
        if 'data_type' in kwargs:
            results = [r for r in results if r.data_type == kwargs['data_type']]
        if 'symbol' in kwargs:
            results = [r for r in results if r.symbol == kwargs['symbol']]
        if 'status' in kwargs:
            results = [r for r in results if r.status == kwargs['status']]
        
        return results


# ========================================
# Data Pooling Agent 主體
# ========================================
class DataPoolingAgent:
    """
    Data Pooling Agent - 外部批次資料收集器
    
    主要功能:
    1. 從多個資料來源抓取資料
    2. 驗證和處理資料
    3. 儲存到資料庫
    4. 提供查詢介面
    """
    
    def __init__(self, storage: DataStorage = None):
        self.storage = storage or InMemoryStorage()
        self.processor = DataProcessor()
        self.data_sources: Dict[DataType, List[DataSource]] = {
            DataType.FINANCIAL_REPORT: [FinancialReportDataSource()],
            DataType.NEWS: [NewsDataSource()],
            DataType.MARKET_SENTIMENT: [SentimentDataSource()],
            DataType.ANNOUNCEMENT: [AnnouncementDataSource()],
        }
        self.is_running = False
        self.stats = {
            'total_collected': 0,
            'total_processed': 0,
            'total_stored': 0,
            'errors': 0
        }
    
    def register_data_source(self, data_type: DataType, source: DataSource):
        """註冊新的資料來源"""
        if data_type not in self.data_sources:
            self.data_sources[data_type] = []
        self.data_sources[data_type].append(source)
        logger.info(f"Registered data source {source.source_name} for {data_type.value}")
    
    async def collect(self, 
                     data_types: List[DataType] = None,
                     symbols: List[str] = None,
                     **kwargs) -> List[ExternalDataRecord]:
        """
        收集資料
        
        Args:
            data_types: 要收集的資料類型列表
            symbols: 證券代號列表
            **kwargs: 其他參數傳遞給資料來源
        
        Returns:
            收集到的資料記錄列表
        """
        if data_types is None:
            data_types = list(self.data_sources.keys())
        
        all_records = []
        
        for data_type in data_types:
            sources = self.data_sources.get(data_type, [])
            
            for source in sources:
                try:
                    logger.info(f"Collecting {data_type.value} from {source.source_name}")
                    
                    # 準備參數
                    fetch_kwargs = {'symbols': symbols} if symbols else {}
                    fetch_kwargs.update(kwargs)
                    
                    # 抓取資料
                    records = await source.fetch_data(**fetch_kwargs)
                    
                    # 驗證並過濾
                    valid_records = [
                        r for r in records if source.validate_data(r)
                    ]
                    
                    invalid_count = len(records) - len(valid_records)
                    if invalid_count > 0:
                        logger.warning(f"Filtered out {invalid_count} invalid records")
                    
                    all_records.extend(valid_records)
                    self.stats['total_collected'] += len(valid_records)
                    
                except Exception as e:
                    logger.error(f"Error collecting from {source.source_name}: {e}")
                    self.stats['errors'] += 1
        
        logger.info(f"Collected {len(all_records)} records in total")
        return all_records
    
    async def process_and_store(self, records: List[ExternalDataRecord]) -> int:
        """
        處理並儲存資料
        
        Args:
            records: 要處理的資料記錄列表
        
        Returns:
            成功儲存的記錄數量
        """
        if not records:
            return 0
        
        # 平行處理資料
        tasks = [self.processor.process(record) for record in records]
        processed_records = await asyncio.gather(*tasks)
        
        # 統計處理結果
        completed = sum(1 for r in processed_records if r.status == ProcessingStatus.COMPLETED)
        self.stats['total_processed'] += completed
        
        # 儲存到資料庫
        stored_count = await self.storage.save_batch(processed_records)
        self.stats['total_stored'] += stored_count
        
        logger.info(f"Processed {completed}/{len(records)} records, stored {stored_count}")
        return stored_count
    
    async def run_collection_cycle(self, 
                                   data_types: List[DataType] = None,
                                   symbols: List[str] = None,
                                   process_immediately: bool = True) -> Dict[str, int]:
        """
        執行一個完整的收集週期
        
        Args:
            data_types: 要收集的資料類型
            symbols: 證券代號列表
            process_immediately: 是否立即處理
        
        Returns:
            統計資訊
        """
        logger.info("Starting collection cycle...")
        
        # 收集資料
        records = await self.collect(data_types=data_types, symbols=symbols)
        
        # 處理並儲存
        if process_immediately and records:
            await self.process_and_store(records)
        
        logger.info(f"Collection cycle completed. Stats: {self.stats}")
        return self.stats.copy()
    
    async def start_scheduled_collection(self, 
                                         interval_seconds: int = 3600,
                                         data_types: List[DataType] = None,
                                         symbols: List[str] = None):
        """
        啟動定時收集任務
        
        Args:
            interval_seconds: 收集間隔（秒）
            data_types: 要收集的資料類型
            symbols: 證券代號列表
        """
        self.is_running = True
        logger.info(f"Starting scheduled collection every {interval_seconds} seconds")
        
        while self.is_running:
            try:
                await self.run_collection_cycle(
                    data_types=data_types,
                    symbols=symbols
                )
            except Exception as e:
                logger.error(f"Error in collection cycle: {e}")
            
            await asyncio.sleep(interval_seconds)
    
    def stop(self):
        """停止收集任務"""
        self.is_running = False
        logger.info("Stopping DataPoolingAgent...")
    
    def get_stats(self) -> Dict[str, Any]:
        """獲取統計資訊"""
        return self.stats.copy()
    
    async def query_data(self, **kwargs) -> List[ExternalDataRecord]:
        """查詢已儲存的資料"""
        return await self.storage.query(**kwargs)


# ========================================
# 使用範例
# ========================================
async def main():
    """主函數 - 使用範例"""
    
    # 建立 agent
    agent = DataPoolingAgent()
    
    # 指定要收集的證券代號
    symbols = ["2330.TW", "2317.TW", "2454.TW"]
    
    # 執行單次收集
    print("=" * 60)
    print("執行單次資料收集")
    print("=" * 60)
    
    stats = await agent.run_collection_cycle(
        data_types=[
            DataType.FINANCIAL_REPORT,
            DataType.NEWS,
            DataType.MARKET_SENTIMENT,
            DataType.ANNOUNCEMENT
        ],
        symbols=symbols
    )
    
    print(f"\n收集統計: {stats}")
    
    # 查詢已收集的資料
    print("\n" + "=" * 60)
    print("查詢已收集的財報資料")
    print("=" * 60)
    
    financial_reports = await agent.query_data(data_type=DataType.FINANCIAL_REPORT)
    for report in financial_reports:
        print(f"- {report.symbol}: {report.title}")
    
    print("\n" + "=" * 60)
    print("查詢已收集的新聞")
    print("=" * 60)
    
    news_list = await agent.query_data(data_type=DataType.NEWS)
    for news in news_list:
        print(f"- {news.title} (Sentiment: {news.sentiment_score})")
    
    # 如果要啟動定時收集 (註解掉以避免阻塞)
    # await agent.start_scheduled_collection(
    #     interval_seconds=3600,
    #     symbols=symbols
    # )


if __name__ == "__main__":
    asyncio.run(main())
