import json
import pickle
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from decimal import Decimal
import logging

from src.order import Order, OrderType, OrderSide, OrderStatus
from src.trade import Trade
from src.matching_engine import MatchingEngine

logger = logging.getLogger(__name__)


class PersistenceManager:
    """
    Manages persistence of matching engine state.
    
    Features:
    - Save/restore order book state
    - Save/restore trade history
    - Automatic periodic snapshots
    - Recovery from crashes
    """
    
    def __init__(self, data_dir: str = "data"):
        """Initialize persistence manager."""
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        self.snapshots_dir = self.data_dir / "snapshots"
        self.snapshots_dir.mkdir(parents=True, exist_ok=True)
        
        self.trades_dir = self.data_dir / "trades"
        self.trades_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Persistence manager initialized at {self.data_dir}")
    
    def save_engine_state(self, engine: MatchingEngine, filename: Optional[str] = None) -> str:
        """
        Save complete engine state to JSON file.
        
        Args:
            engine: MatchingEngine instance to save
            filename: Optional custom filename
            
        Returns:
            str: Path to saved file
        """
        if filename is None:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            filename = f"{engine.symbol}_{timestamp}.json"
        
        filepath = self.snapshots_dir / filename
        
        # Collect all state
        state = {
            "metadata": {
                "symbol": engine.symbol,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "version": "1.0.0"
            },
            "statistics": engine.get_statistics(),
            "order_book": self._serialize_order_book(engine),
            "trades": self._serialize_trades(engine.trades),
            "active_orders": self._serialize_orders(engine.order_book.orders)
        }
        
        # Save to file
        with open(filepath, 'w') as f:
            json.dump(state, f, indent=2)
        
        logger.info(f"Saved engine state to {filepath}")
        return str(filepath)
    
    def load_engine_state(self, engine: MatchingEngine, filename: str) -> bool:
        """
        Restore engine state from file.
        
        Args:
            engine: MatchingEngine instance to restore into
            filename: Filename or full path to state file
            
        Returns:
            bool: True if successful
        """
        # Determine filepath
        filepath = Path(filename)
        if not filepath.exists():
            filepath = self.snapshots_dir / filename
        
        if not filepath.exists():
            logger.error(f"State file not found: {filepath}")
            return False
        
        try:
            # Load state
            with open(filepath, 'r') as f:
                state = json.load(f)
            
            # Validate symbol
            if state["metadata"]["symbol"] != engine.symbol:
                logger.error(f"Symbol mismatch: {state['metadata']['symbol']} != {engine.symbol}")
                return False
            
            # Restore orders
            orders = self._deserialize_orders(state["active_orders"])
            for order in orders:
                if order.is_active():
                    engine.order_book.add_order(order)
            
            # Restore trades
            engine.trades = self._deserialize_trades(state["trades"])
            
            # Update statistics
            engine.total_trades = len(engine.trades)
            engine.total_volume = sum(trade.trade_value for trade in engine.trades)
            
            logger.info(f"Restored engine state from {filepath}")
            logger.info(f"  Orders restored: {len(orders)}")
            logger.info(f"  Trades restored: {len(engine.trades)}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error loading state: {e}")
            return False
    
    def save_trades(self, symbol: str, trades: list, filename: Optional[str] = None) -> str:
        """
        Save trade history to file.
        
        Args:
            symbol: Trading pair symbol
            trades: List of Trade objects
            filename: Optional custom filename
            
        Returns:
            str: Path to saved file
        """
        if filename is None:
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
            filename = f"{symbol}_trades_{timestamp}.json"
        
        filepath = self.trades_dir / filename
        
        trades_data = {
            "symbol": symbol,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "count": len(trades),
            "trades": self._serialize_trades(trades)
        }
        
        with open(filepath, 'w') as f:
            json.dump(trades_data, f, indent=2)
        
        logger.info(f"Saved {len(trades)} trades to {filepath}")
        return str(filepath)
    
    def get_latest_snapshot(self, symbol: str) -> Optional[str]:
        """
        Get the most recent snapshot file for a symbol.
        
        Args:
            symbol: Trading pair symbol
            
        Returns:
            Optional[str]: Path to latest snapshot or None
        """
        pattern = f"{symbol}_*.json"
        snapshots = sorted(
            self.snapshots_dir.glob(pattern), 
            key=lambda p: p.stat().st_mtime
        )
        
        if snapshots:
            latest = str(snapshots[-1])
            logger.info(f"Found latest snapshot for {symbol}: {latest}")
            return latest
        return None

    
    def list_snapshots(self, symbol: Optional[str] = None) -> list:
        """
        List all available snapshots.
        
        Args:
            symbol: Optional symbol filter
            
        Returns:
            list: List of snapshot files
        """
        if symbol:
            pattern = f"{symbol}_*.json"
        else:
            pattern = "*.json"
        
        snapshots = sorted(self.snapshots_dir.glob(pattern))
        return [str(s) for s in snapshots]
    
    def cleanup_old_snapshots(self, symbol: str, keep_last: int = 10):
        """
        Remove old snapshot files, keeping only recent ones.
        
        Args:
            symbol: Trading pair symbol
            keep_last: Number of recent snapshots to keep
        """
        pattern = f"{symbol}_*.json"
        snapshots = sorted(self.snapshots_dir.glob(pattern))
        
        if len(snapshots) > keep_last:
            to_delete = snapshots[:-keep_last]
            for snapshot in to_delete:
                snapshot.unlink()
                logger.info(f"Deleted old snapshot: {snapshot}")
    
    def _serialize_order_book(self, engine: MatchingEngine) -> Dict[str, Any]:
        """Serialize order book state."""
        return {
            "symbol": engine.order_book.symbol,
            "best_bid": str(engine.order_book.get_best_bid()) if engine.order_book.get_best_bid() else None,
            "best_ask": str(engine.order_book.get_best_ask()) if engine.order_book.get_best_ask() else None,
            "spread": str(engine.order_book.get_spread()) if engine.order_book.get_spread() else None,
            "mid_price": str(engine.order_book.get_mid_price()) if engine.order_book.get_mid_price() else None,
            "depth": engine.get_order_book_snapshot(100)
        }
    
    def _serialize_orders(self, orders: Dict) -> list:
        """Serialize orders to JSON-compatible format."""
        return [self._serialize_order(order) for order in orders.values()]
    
    def _serialize_order(self, order: Order) -> Dict[str, Any]:
        """Serialize single order."""
        return {
            "order_id": order.order_id,
            "symbol": order.symbol,
            "order_type": order.order_type.value,
            "side": order.side.value,
            "quantity": str(order.quantity),
            "price": str(order.price) if order.price else None,
            "status": order.status.value,
            "filled_quantity": str(order.filled_quantity),
            "remaining_quantity": str(order.remaining_quantity),
            "timestamp": order.timestamp.isoformat(),
            "created_at": order.created_at.isoformat(),
            "updated_at": order.updated_at.isoformat()
        }
    
    def _deserialize_orders(self, orders_data: list) -> list:
        """Deserialize orders from JSON format."""
        orders = []
        for data in orders_data:
            try:
                order = Order(
                    symbol=data["symbol"],
                    order_type=OrderType(data["order_type"]),
                    side=OrderSide(data["side"]),
                    quantity=Decimal(data["quantity"]),
                    price=Decimal(data["price"]) if data["price"] else None
                    # REMOVED: timestamp parameter - not in Order.__init__
                )
            
                # Override the auto-generated order_id and timestamps AFTER creation
                order.order_id = data["order_id"]
                order.timestamp = datetime.fromisoformat(data["timestamp"].replace('Z', '+00:00'))
                order.created_at = datetime.fromisoformat(data["created_at"].replace('Z', '+00:00'))
                order.updated_at = datetime.fromisoformat(data["updated_at"].replace('Z', '+00:00'))
            
                # Restore fill state
                filled = Decimal(data["filled_quantity"])
                order.filled_quantity = filled
                order.remaining_quantity = Decimal(data["remaining_quantity"])
            
                # Restore status
                order.status = OrderStatus(data["status"])
            
                orders.append(order)
                logger.info(f"Successfully deserialized order {order.order_id[:8]}...")
            
            except Exception as e:
                logger.error(f"Error deserializing order {data.get('order_id', 'unknown')}: {e}")
                import traceback
                logger.error(traceback.format_exc())
    
        return orders

    
    def _serialize_trades(self, trades: list) -> list:
        """Serialize trades to JSON-compatible format."""
        return [trade.to_dict() for trade in trades]
    
    def _deserialize_trades(self, trades_data: list) -> list:
        """Deserialize trades from JSON format."""
        trades = []
        for data in trades_data:
            try:
                trade = Trade(
                    symbol=data["symbol"],
                    price=Decimal(data["price"]),
                    quantity=Decimal(data["quantity"]),
                    maker_order_id=data["maker_order_id"],
                    taker_order_id=data["taker_order_id"],
                    aggressor_side=data["aggressor_side"],
                    trade_id=data["trade_id"],
                    timestamp=datetime.fromisoformat(data["timestamp"].replace('Z', '+00:00'))
                )
                trades.append(trade)
            except Exception as e:
                logger.error(f"Error deserializing trade: {e}")
        
        return trades


class AutoPersistence:
    """
    Automatic periodic persistence with configurable intervals.
    """
    
    def __init__(self, manager: PersistenceManager, interval_seconds: int = 300):
        """
        Initialize auto-persistence.
        
        Args:
            manager: PersistenceManager instance
            interval_seconds: Seconds between snapshots (default: 5 minutes)
        """
        self.manager = manager
        self.interval = interval_seconds
        self.last_snapshot = {}
        
        logger.info(f"Auto-persistence enabled (interval: {interval_seconds}s)")
    
    def should_snapshot(self, symbol: str) -> bool:
        """Check if it's time for a snapshot."""
        if symbol not in self.last_snapshot:
            return True
        
        elapsed = (datetime.now(timezone.utc) - self.last_snapshot[symbol]).total_seconds()
        return elapsed >= self.interval
    
    def snapshot_if_needed(self, engine: MatchingEngine):
        """Take snapshot if interval has elapsed."""
        if self.should_snapshot(engine.symbol):
            self.manager.save_engine_state(engine)
            self.last_snapshot[engine.symbol] = datetime.now(timezone.utc)
            
            # Cleanup old snapshots
            self.manager.cleanup_old_snapshots(engine.symbol, keep_last=10)


# Convenience functions

def save_engine(engine: MatchingEngine, filename: Optional[str] = None) -> str:
    """
    Quick save of engine state.
    
    Args:
        engine: MatchingEngine to save
        filename: Optional filename
        
    Returns:
        str: Path to saved file
    """
    manager = PersistenceManager()
    return manager.save_engine_state(engine, filename)


def load_engine(engine: MatchingEngine, filename: str) -> bool:
    """
    Quick load of engine state.
    
    Args:
        engine: MatchingEngine to load into
        filename: Snapshot filename
        
    Returns:
        bool: Success status
    """
    manager = PersistenceManager()
    return manager.load_engine_state(engine, filename)


def get_latest(symbol: str) -> Optional[str]:
    """
    Get latest snapshot for a symbol.
    
    Args:
        symbol: Trading pair symbol
        
    Returns:
        Optional[str]: Path to latest snapshot
    """
    manager = PersistenceManager()
    return manager.get_latest_snapshot(symbol)