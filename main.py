import sys
import signal
import logging
from multiprocessing import Process
from pathlib import Path
import time

sys.path.append(str(Path(__file__).parent))

from src.matching_engine import MatchingEngine
from src.fee_model import FeeModel
from src.persistence import PersistenceManager, AutoPersistence
from config.settings import Settings, setup_logging

# Setup logging
logger = setup_logging()

# Global state
engines = {}
persistence_manager = None
auto_persistence = None


def print_banner():
    """Print startup banner."""
    print("\n" + "="*70)
    print("CRYPTOCURRENCY MATCHING ENGINE")
    print("="*70 + "\n")


def print_config():
    """Print configuration."""
    print("="*70)
    print("MATCHING ENGINE CONFIGURATION")
    print("="*70)
    print("Performance:")
    print(f"  Max Orders/Sec: {Settings.MAX_ORDERS_PER_SECOND}")
    print("Fees:")
    print(f"  Maker: {Settings.MAKER_FEE * 100}%")
    print(f"  Taker: {Settings.TAKER_FEE * 100}%")
    print("Persistence:")
    print(f"  Auto-save: Every {Settings.PERSISTENCE_INTERVAL} seconds")
    print(f"  Data directory: {Settings.PERSISTENCE_DIR}")
    print("API:")
    print(f"  REST: http://{Settings.REST_API_HOST}:{Settings.REST_API_PORT}")
    print(f"  WebSocket: ws://{Settings.WEBSOCKET_HOST}:{Settings.WEBSOCKET_PORT}")
    print("="*70 + "\n")


def initialize_engines():
    """Initialize matching engines with persistence."""
    global engines, persistence_manager, auto_persistence
    
    logger.info("Initializing engines with persistence...")
    
    # Create persistence manager
    persistence_manager = PersistenceManager(data_dir=Settings.PERSISTENCE_DIR)
    auto_persistence = AutoPersistence(
        persistence_manager, 
        interval_seconds=Settings.PERSISTENCE_INTERVAL
    )
    
    logger.info(f"Initializing engines for {len(Settings.SUPPORTED_SYMBOLS)} symbols...")
    
    for symbol in Settings.SUPPORTED_SYMBOLS:
        # Create engine
        engine = MatchingEngine(
            symbol=symbol,
            fee_model=FeeModel(
                maker_fee=Settings.MAKER_FEE,
                taker_fee=Settings.TAKER_FEE
            )
        )
        
        # Try to restore previous state
        latest = persistence_manager.get_latest_snapshot(symbol)
        if latest:
            success = persistence_manager.load_engine_state(engine, latest)
            if success:
                stats = engine.get_statistics()
                logger.info(
                    f" Restored {symbol}: {stats['total_orders']} orders, "
                    f"{stats['total_trades']} trades"
                )
                print(f" Restored state for {symbol}")
            else:
                logger.warning(f"Failed to restore state for {symbol}")
        else:
            logger.info(f"No previous state found for {symbol}, starting fresh")
        
        engines[symbol] = engine
    
    # Share engines with REST API only
    from api.order_submission import engines as api_engines
    api_engines.clear()
    api_engines.update(engines)
    
    print(f"✓ Initialized {len(engines)} matching engines")
    print("✓ Automatic persistence enabled")


def auto_save_worker():
    """Background worker for periodic saves."""
    logger.info("Auto-save worker started")
    
    while True:
        try:
            time.sleep(Settings.PERSISTENCE_INTERVAL)
            
            # Save each engine if needed
            for symbol, engine in engines.items():
                auto_persistence.snapshot_if_needed(engine)
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            logger.error(f"Error in auto-save worker: {e}")


def run_auto_save():
    """Run auto-save in separate process."""
    auto_save_worker()


def run_rest_api():
    """Run REST API server in separate process."""
    import uvicorn
    from api.order_submission import app, engines as api_engines
    import logging
    
    logger = logging.getLogger(__name__)
    logger.info("REST API process starting...")
    
    pm = PersistenceManager(data_dir=Settings.PERSISTENCE_DIR)
    
    # Restore state for each engine
    for symbol in Settings.SUPPORTED_SYMBOLS:
        engine = MatchingEngine(
            symbol=symbol,
            fee_model=FeeModel(
                maker_fee=Settings.MAKER_FEE,
                taker_fee=Settings.TAKER_FEE
            )
        )
        
        # Try to restore from latest snapshot
        latest = pm.get_latest_snapshot(symbol)
        if latest:
            success = pm.load_engine_state(engine, latest)
            if success:
                stats = engine.get_statistics()
                logger.info(
                    f"REST API: Restored {symbol} - "
                    f"{stats['total_orders']} orders in book"
                )
                print(f"  REST API:  Restored {symbol} with {stats['total_orders']} orders")
            else:
                logger.warning(f"REST API: Failed to restore {symbol}")
        else:
            logger.info(f"REST API: No snapshot for {symbol}, starting fresh")
        
        api_engines[symbol] = engine
    
    logger.info("REST API: All engines initialized, starting server...")
    
    uvicorn.run(
        app,
        host=Settings.REST_API_HOST,
        port=Settings.REST_API_PORT,
        log_level="info",
        access_log=True
    )



def run_websocket_server():
    """Run WebSocket server in separate process."""
    import uvicorn
    from api.websocket_server import app
    
    uvicorn.run(
        app,
        host=Settings.WEBSOCKET_HOST,
        port=Settings.WEBSOCKET_PORT,
        log_level="info",
        access_log=True
    )


def save_all_states():
    """Save all engine states before shutdown."""
    print("\nSaving engine states...")
    for symbol, engine in engines.items():
        try:
            persistence_manager.save_engine_state(engine)
            logger.info(f"✓ Saved final state for {symbol}")
        except Exception as e:
            logger.error(f"Error saving {symbol}: {e}")
    print("✓ All states saved")


def signal_handler(sig, frame):
    """Handle shutdown signals gracefully."""
    print("\n\nShutdown initiated...")
    save_all_states()
    print("All services stopped. Goodbye!")
    sys.exit(0)


def main():
    """Main function - start all services."""
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    print_banner()
    print_config()
    
    # Initialize engines with persistence
    initialize_engines()
    
    print("\n" + "="*70)
    print("STARTING SERVICES")
    print("="*70 + "\n")
    
    logger.info("Starting REST API server...")
    rest_api_process = Process(target=run_rest_api, name="REST-API")
    rest_api_process.start()
    print(f"✓ REST API started on http://{Settings.REST_API_HOST}:{Settings.REST_API_PORT}")
    
    logger.info("Starting WebSocket server...")
    websocket_process = Process(target=run_websocket_server, name="WebSocket")
    websocket_process.start()
    print(f"✓ WebSocket server started on ws://{Settings.WEBSOCKET_HOST}:{Settings.WEBSOCKET_PORT}")
    
    logger.info("Starting auto-save worker...")
    autosave_process = Process(target=run_auto_save, name="AutoSave")
    autosave_process.start()
    print(f"✓ Auto-save enabled (every {Settings.PERSISTENCE_INTERVAL} seconds)")
    
    print("\n" + "="*70)
    print("All services running. Press Ctrl+C to stop.")
    print("="*70 + "\n")
    
    try:
        rest_api_process.join()
        websocket_process.join()
        autosave_process.join()
    except KeyboardInterrupt:
        logger.info("\nReceived shutdown signal...")
    finally:
        logger.info("Terminating services...")
        save_all_states()
        
        rest_api_process.terminate()
        websocket_process.terminate()
        autosave_process.terminate()
        
        rest_api_process.join(timeout=5)
        websocket_process.join(timeout=5)
        autosave_process.join(timeout=5)
        
        logger.info("All services stopped. Goodbye!")


if __name__ == "__main__":
    main()