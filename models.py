from datetime import datetime, timedelta
from typing import Optional, List
from dataclasses import dataclass
from enum import Enum

class SignalType(Enum):
    CALL = "CALL"
    PUT = "PUT"

class SignalStatus(Enum):
    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"

class TradeStatus(Enum):
    PENDING = "PENDING"
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"

@dataclass
class Signal:
    id: str
    symbol: str
    signal_type: SignalType
    entry_price: float
    target_price: float
    stop_loss: float
    expiry_time: datetime
    investment_amount: float
    status: SignalStatus
    created_at: datetime
    updated_at: datetime
    description: Optional[str] = None
    risk_level: str = "MEDIUM"
    
    def is_expired(self) -> bool:
        return datetime.now() > self.expiry_time
    
    def time_until_expiry(self) -> timedelta:
        return self.expiry_time - datetime.now()

@dataclass
class Trade:
    id: str
    signal_id: str
    user_id: int
    symbol: str
    signal_type: SignalType
    entry_price: float
    investment_amount: float
    status: TradeStatus
    opened_at: datetime
    closed_at: Optional[datetime] = None
    exit_price: Optional[float] = None
    profit_loss: Optional[float] = None
    profit_loss_percentage: Optional[float] = None

@dataclass
class User:
    id: int
    username: Optional[str]
    first_name: str
    last_name: Optional[str]
    is_active: bool
    created_at: datetime
    last_activity: datetime
    total_trades: int = 0
    successful_trades: int = 0
    total_profit_loss: float = 0.0
    
    def success_rate(self) -> float:
        if self.total_trades == 0:
            return 0.0
        return (self.successful_trades / self.total_trades) * 100

@dataclass
class SignalStats:
    total_signals: int
    active_signals: int
    expired_signals: int
    completed_signals: int
    success_rate: float
    average_profit: float
    total_profit: float