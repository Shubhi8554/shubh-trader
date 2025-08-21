import sqlite3
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime
from contextlib import contextmanager
from models import Signal, Trade, User, SignalStatus, TradeStatus, SignalType

logger = logging.getLogger(__name__)

class DatabaseManager:
    def __init__(self, db_path: str = "quotex_signals.db"):
        self.db_path = db_path
        self._connection = None
        self.init_database()
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        if self.db_path == ":memory:":
            # For in-memory databases, use a single connection
            if self._connection is None:
                self._connection = sqlite3.connect(self.db_path)
                self._connection.row_factory = sqlite3.Row
            yield self._connection
        else:
            # For file databases, create new connections
            conn = None
            try:
                conn = sqlite3.connect(self.db_path)
                conn.row_factory = sqlite3.Row
                yield conn
            except sqlite3.Error as e:
                logger.error(f"Database error: {e}")
                raise
            finally:
                if conn:
                    conn.close()
    
    def init_database(self):
        """Initialize database tables"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Create signals table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS signals (
                    id TEXT PRIMARY KEY,
                    symbol TEXT NOT NULL,
                    signal_type TEXT NOT NULL,
                    entry_price REAL NOT NULL,
                    target_price REAL NOT NULL,
                    stop_loss REAL NOT NULL,
                    expiry_time TIMESTAMP NOT NULL,
                    investment_amount REAL NOT NULL,
                    status TEXT NOT NULL,
                    created_at TIMESTAMP NOT NULL,
                    updated_at TIMESTAMP NOT NULL,
                    description TEXT,
                    risk_level TEXT DEFAULT 'MEDIUM'
                )
            ''')
            
            # Create trades table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS trades (
                    id TEXT PRIMARY KEY,
                    signal_id TEXT NOT NULL,
                    user_id INTEGER NOT NULL,
                    symbol TEXT NOT NULL,
                    signal_type TEXT NOT NULL,
                    entry_price REAL NOT NULL,
                    investment_amount REAL NOT NULL,
                    status TEXT NOT NULL,
                    opened_at TIMESTAMP NOT NULL,
                    closed_at TIMESTAMP,
                    exit_price REAL,
                    profit_loss REAL,
                    profit_loss_percentage REAL,
                    FOREIGN KEY (signal_id) REFERENCES signals (id)
                )
            ''')
            
            # Create users table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    username TEXT,
                    first_name TEXT NOT NULL,
                    last_name TEXT,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP NOT NULL,
                    last_activity TIMESTAMP NOT NULL,
                    total_trades INTEGER DEFAULT 0,
                    successful_trades INTEGER DEFAULT 0,
                    total_profit_loss REAL DEFAULT 0.0
                )
            ''')
            
            # Create indexes for better performance
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_signals_status ON signals(status)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_signals_expiry ON signals(expiry_time)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_trades_user_id ON trades(user_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_trades_signal_id ON trades(signal_id)')
            
            conn.commit()
            logger.info("Database initialized successfully")
    
    def add_signal(self, signal: Signal) -> bool:
        """Add a new signal to the database"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO signals VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    signal.id, signal.symbol, signal.signal_type.value,
                    signal.entry_price, signal.target_price, signal.stop_loss,
                    signal.expiry_time.isoformat(), signal.investment_amount,
                    signal.status.value, signal.created_at.isoformat(),
                    signal.updated_at.isoformat(), signal.description, signal.risk_level
                ))
                conn.commit()
                logger.info(f"Signal {signal.id} added successfully")
                return True
        except Exception as e:
            logger.error(f"Error adding signal: {e}")
            return False
    
    def get_active_signals(self) -> List[Signal]:
        """Get all active signals"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT * FROM signals WHERE status = ? ORDER BY created_at DESC
                ''', (SignalStatus.ACTIVE.value,))
                
                signals = []
                for row in cursor.fetchall():
                    signal = Signal(
                        id=row['id'],
                        symbol=row['symbol'],
                        signal_type=SignalType(row['signal_type']),
                        entry_price=row['entry_price'],
                        target_price=row['target_price'],
                        stop_loss=row['stop_loss'],
                        expiry_time=datetime.fromisoformat(row['expiry_time']),
                        investment_amount=row['investment_amount'],
                        status=SignalStatus(row['status']),
                        created_at=datetime.fromisoformat(row['created_at']),
                        updated_at=datetime.fromisoformat(row['updated_at']),
                        description=row['description'],
                        risk_level=row['risk_level']
                    )
                    signals.append(signal)
                
                return signals
        except Exception as e:
            logger.error(f"Error getting active signals: {e}")
            return []
    
    def update_signal_status(self, signal_id: str, status: SignalStatus) -> bool:
        """Update signal status"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE signals SET status = ?, updated_at = ? WHERE id = ?
                ''', (status.value, datetime.now().isoformat(), signal_id))
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error updating signal status: {e}")
            return False
    
    def add_user(self, user: User) -> bool:
        """Add a new user to the database"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT OR REPLACE INTO users VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    user.id, user.username, user.first_name, user.last_name,
                    user.is_active, user.created_at.isoformat(),
                    user.last_activity.isoformat(), user.total_trades,
                    user.successful_trades, user.total_profit_loss
                ))
                conn.commit()
                return True
        except Exception as e:
            logger.error(f"Error adding user: {e}")
            return False
    
    def get_user(self, user_id: int) -> Optional[User]:
        """Get user by ID"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
                row = cursor.fetchone()
                
                if row:
                    return User(
                        id=row['id'],
                        username=row['username'],
                        first_name=row['first_name'],
                        last_name=row['last_name'],
                        is_active=bool(row['is_active']),
                        created_at=datetime.fromisoformat(row['created_at']),
                        last_activity=datetime.fromisoformat(row['last_activity']),
                        total_trades=row['total_trades'],
                        successful_trades=row['successful_trades'],
                        total_profit_loss=row['total_profit_loss']
                    )
                return None
        except Exception as e:
            logger.error(f"Error getting user: {e}")
            return None
    
    def add_trade(self, trade: Trade) -> bool:
        """Add a new trade to the database"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO trades VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    trade.id, trade.signal_id, trade.user_id, trade.symbol,
                    trade.signal_type.value, trade.entry_price, trade.investment_amount,
                    trade.status.value, trade.opened_at.isoformat(),
                    trade.closed_at.isoformat() if trade.closed_at else None,
                    trade.exit_price, trade.profit_loss, trade.profit_loss_percentage
                ))
                conn.commit()
                return True
        except Exception as e:
            logger.error(f"Error adding trade: {e}")
            return False
    
    def get_user_trades(self, user_id: int) -> List[Trade]:
        """Get all trades for a specific user"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    SELECT * FROM trades WHERE user_id = ? ORDER BY opened_at DESC
                ''', (user_id,))
                
                trades = []
                for row in cursor.fetchall():
                    trade = Trade(
                        id=row['id'],
                        signal_id=row['signal_id'],
                        user_id=row['user_id'],
                        symbol=row['symbol'],
                        signal_type=SignalType(row['signal_type']),
                        entry_price=row['entry_price'],
                        investment_amount=row['investment_amount'],
                        status=TradeStatus(row['status']),
                        opened_at=datetime.fromisoformat(row['opened_at']),
                        closed_at=datetime.fromisoformat(row['closed_at']) if row['closed_at'] else None,
                        exit_price=row['exit_price'],
                        profit_loss=row['profit_loss'],
                        profit_loss_percentage=row['profit_loss_percentage']
                    )
                    trades.append(trade)
                
                return trades
        except Exception as e:
            logger.error(f"Error getting user trades: {e}")
            return []
    
    def cleanup_expired_signals(self) -> int:
        """Clean up expired signals and return count of cleaned signals"""
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    UPDATE signals SET status = ? 
                    WHERE status = ? AND expiry_time < ?
                ''', (SignalStatus.EXPIRED.value, SignalStatus.ACTIVE.value, datetime.now().isoformat()))
                
                cleaned_count = cursor.rowcount
                conn.commit()
                logger.info(f"Cleaned up {cleaned_count} expired signals")
                return cleaned_count
        except Exception as e:
            logger.error(f"Error cleaning up expired signals: {e}")
            return 0