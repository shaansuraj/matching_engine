"""
Configuration Settings for Matching Engine
"""

import os
import logging
from decimal import Decimal
from logging.handlers import RotatingFileHandler
from pathlib import Path


class Settings:
    # Performance
    MAX_ORDERS_PER_SECOND = int(os.getenv("ENGINE_MAX_ORDERS_PER_SEC", "10000"))
    MAX_ORDER_BOOK_DEPTH = int(os.getenv("ENGINE_MAX_BOOK_DEPTH", "1000"))
    
    # Fees  
    MAKER_FEE = Decimal(os.getenv("ENGINE_MAKER_FEE", "-0.0001"))
    TAKER_FEE = Decimal(os.getenv("ENGINE_TAKER_FEE", "0.0003"))
    
    # API
    REST_API_HOST = os.getenv("REST_API_HOST", "0.0.0.0")
    REST_API_PORT = int(os.getenv("REST_API_PORT", "8000"))
    WEBSOCKET_HOST = os.getenv("WEBSOCKET_HOST", "0.0.0.0")
    WEBSOCKET_PORT = int(os.getenv("WEBSOCKET_PORT", "8001"))
    
    # CORS
    CORS_ORIGINS = ["*"]
    
    # Logging
    LOG_LEVEL = getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper())
    LOG_DIR = Path("logs")
    LOG_FILE = LOG_DIR / "engine.log"
    LOG_MAX_BYTES = 10 * 1024 * 1024
    LOG_BACKUP_COUNT = 5

    # Persistence Configuration

    PERSISTENCE_ENABLED = True
    PERSISTENCE_DIR = "data"
    PERSISTENCE_INTERVAL = 300  # Auto-save every 5 minutes (300 seconds)
    PERSISTENCE_KEEP_SNAPSHOTS = 10  # Keep last 10 snapshots per symbol
    
    # Symbols
    SUPPORTED_SYMBOLS = [
        "BTC-USDT", "ETH-USDT", "BNB-USDT", "XRP-USDT", "ADA-USDT",
        "SOL-USDT", "DOT-USDT", "DOGE-USDT", "MATIC-USDT", "AVAX-USDT"
    ]


def setup_logging():
    Settings.LOG_DIR.mkdir(exist_ok=True)
    
    logger = logging.getLogger()
    logger.setLevel(Settings.LOG_LEVEL)
    logger.handlers = []
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(Settings.LOG_LEVEL)
    console_formatter = logging.Formatter(
        "%(asctime)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # File handler
    file_handler = RotatingFileHandler(
        Settings.LOG_FILE,
        maxBytes=Settings.LOG_MAX_BYTES,
        backupCount=Settings.LOG_BACKUP_COUNT
    )
    file_handler.setLevel(Settings.LOG_LEVEL)
    file_formatter = logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)
    
    return logger


def print_settings():
    print("\n" + "="*70)
    print("MATCHING ENGINE CONFIGURATION") 
    print("="*70)
    print(f"Performance:")
    print(f"  Max Orders/Sec: {Settings.MAX_ORDERS_PER_SECOND}")
    print(f"Fees:")
    print(f"  Maker: {Settings.MAKER_FEE*100}%")
    print(f"  Taker: {Settings.TAKER_FEE*100}%")
    print(f"API:")
    print(f"  REST: http://{Settings.REST_API_HOST}:{Settings.REST_API_PORT}")
    print(f"  WebSocket: ws://{Settings.WEBSOCKET_HOST}:{Settings.WEBSOCKET_PORT}")
    print("="*70 + "\n")
