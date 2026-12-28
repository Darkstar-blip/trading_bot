import os
from dataclasses import dataclass

@dataclass(frozen=True)
class BotConfig:
    # API & Network
    api_key: str = os.getenv("BINANCE_API_KEY", "")
    api_secret: str = os.getenv("BINANCE_API_SECRET", "")
    base_url: str = os.getenv("BINANCE_BASE_URL", "https://testnet.binancefuture.com")
    timeout: int = int(os.getenv("REQUEST_TIMEOUT", "10"))
    recv_window: int = int(os.getenv("RECV_WINDOW", "5000"))
    max_retries: int = int(os.getenv("MAX_RETRIES", "3"))
    retry_backoff_seconds: int = int(os.getenv("RETRY_BACKOFF_SECONDS", "2"))

    # Execution
    default_symbol: str = os.getenv("DEFAULT_SYMBOL", "BTCUSDT")
    default_side: str = os.getenv("DEFAULT_SIDE", "BUY")
    default_order_type: str = os.getenv("DEFAULT_ORDER_TYPE", "MARKET")
    time_in_force: str = os.getenv("DEFAULT_TIME_IN_FORCE", "GTC")
    default_leverage: int = int(os.getenv("DEFAULT_LEVERAGE", "5"))
    margin_type: str = os.getenv("MARGIN_TYPE", "ISOLATED")
    quantity_precision: int = int(os.getenv("QUANTITY_PRECISION", "3"))
    price_precision: int = int(os.getenv("PRICE_PRECISION", "2"))
    dry_run: bool = os.getenv("DRY_RUN", "true").lower() == "true"

    # Risk limits
    max_order_qty: float = float(os.getenv("MAX_ORDER_QTY", "0.1"))
    min_order_notional_usdt: float = float(os.getenv("MIN_ORDER_NOTIONAL_USDT", "5.0"))
    max_position_usdt: float = float(os.getenv("MAX_POSITION_SIZE_USDT", "1000.0"))
    stop_loss_pct: float = float(os.getenv("STOP_LOSS_PCT", "1.5"))
    take_profit_pct: float = float(os.getenv("TAKE_PROFIT_PCT", "3.0"))
    trailing_stop_callback_rate: float = float(os.getenv("TRAILING_STOP_CALLBACK_RATE", "1.0"))
    max_daily_loss_usdt: float = float(os.getenv("MAX_DAILY_LOSS_USDT", "50.0"))
    max_open_orders: int = int(os.getenv("MAX_OPEN_ORDERS", "5"))

    # Logging
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_file: str = os.getenv("LOG_FILE", "logs/trading_bot.log")
    log_max_bytes: int = int(os.getenv("LOG_MAX_BYTES", "5242880"))
    log_backup_count: int = int(os.getenv("LOG_BACKUP_COUNT", "3"))
    enable_console_log: bool = os.getenv("ENABLE_CONSOLE_LOG", "true").lower() == "true"
