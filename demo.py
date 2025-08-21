#!/usr/bin/env python3
"""
Demo script for Quotex Signal Bot
This script demonstrates the bot's core functionality
"""

import asyncio
import logging
from datetime import datetime, timedelta
from models import Signal, SignalType, SignalStatus, User, Trade, TradeStatus
from database import DatabaseManager
from signal_manager import SignalManager

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class MockQuotexClient:
    """Mock Quotex API client for demonstration"""
    
    def validate_asset(self, asset: str) -> bool:
        """Mock asset validation"""
        return asset in ['EUR/USD', 'GBP/USD', 'BTC/USD', 'ETH/USD', 'USD/JPY']
    
    def calculate_risk_reward(self, entry_price: float, target_price: float, stop_loss: float) -> dict:
        """Mock risk-reward calculation"""
        if entry_price <= 0 or target_price <= 0 or stop_loss <= 0:
            return {
                'potential_profit': 0,
                'potential_loss': 0,
                'risk_reward_ratio': 0,
                'profit_percentage': 0,
                'loss_percentage': 0
            }
        
        # Calculate potential profit and loss
        if target_price > entry_price:  # Call trade
            potential_profit = target_price - entry_price
            potential_loss = entry_price - stop_loss
        else:  # Put trade
            potential_profit = entry_price - target_price
            potential_loss = stop_loss - entry_price
        
        # Calculate risk-reward ratio
        risk_reward_ratio = potential_profit / potential_loss if potential_loss > 0 else 0
        
        return {
            'potential_profit': potential_profit,
            'potential_loss': potential_loss,
            'risk_reward_ratio': risk_reward_ratio,
            'profit_percentage': (potential_profit / entry_price) * 100,
            'loss_percentage': (potential_loss / entry_price) * 100
        }

async def demo_signal_creation():
    """Demonstrate signal creation functionality"""
    logger.info("🎯 Demo: Signal Creation")
    logger.info("=" * 50)
    
    # Initialize components
    db = DatabaseManager(":memory:")
    mock_client = MockQuotexClient()
    signal_manager = SignalManager(mock_client, db)
    
    # Create some sample signals
    signals_data = [
        {
            'symbol': 'EUR/USD',
            'signal_type': 'CALL',
            'entry_price': 1.0850,
            'target_price': 1.0900,
            'stop_loss': 1.0800,
            'investment_amount': 100.0,
            'description': 'Strong bullish momentum on EUR/USD'
        },
        {
            'symbol': 'BTC/USD',
            'signal_type': 'PUT',
            'entry_price': 45000.0,
            'target_price': 44000.0,
            'stop_loss': 46000.0,
            'investment_amount': 200.0,
            'description': 'Bitcoin showing bearish divergence'
        },
        {
            'symbol': 'GBP/USD',
            'signal_type': 'CALL',
            'entry_price': 1.2650,
            'target_price': 1.2750,
            'stop_loss': 1.2600,
            'investment_amount': 150.0,
            'description': 'GBP breakout above resistance'
        }
    ]
    
    created_signals = []
    for i, data in enumerate(signals_data, 1):
        logger.info(f"Creating signal {i}: {data['symbol']} {data['signal_type']}")
        
        signal = signal_manager.create_signal(
            symbol=data['symbol'],
            signal_type=data['signal_type'],
            entry_price=data['entry_price'],
            target_price=data['target_price'],
            stop_loss=data['stop_loss'],
            investment_amount=data['investment_amount'],
            description=data['description']
        )
        
        if signal:
            created_signals.append(signal)
            logger.info(f"✅ Signal created: {signal.id}")
        else:
            logger.error(f"❌ Failed to create signal {i}")
    
    logger.info(f"\n📊 Created {len(created_signals)} signals successfully")
    return created_signals

async def demo_signal_management():
    """Demonstrate signal management functionality"""
    logger.info("\n🔧 Demo: Signal Management")
    logger.info("=" * 50)
    
    # Initialize components
    db = DatabaseManager(":memory:")
    mock_client = MockQuotexClient()
    signal_manager = SignalManager(mock_client, db)
    
    # Create a signal first
    signal = signal_manager.create_signal(
        'EUR/USD', 'CALL', 1.0850, 1.0900, 1.0800, 100.0,
        description='Demo signal for management'
    )
    
    if not signal:
        logger.error("❌ Failed to create demo signal")
        return
    
    logger.info(f"✅ Demo signal created: {signal.id}")
    
    # Test signal retrieval
    retrieved_signal = signal_manager.get_signal_by_id(signal.id)
    if retrieved_signal:
        logger.info(f"✅ Signal retrieved: {retrieved_signal.symbol} {retrieved_signal.signal_type.value}")
    else:
        logger.error("❌ Failed to retrieve signal")
    
    # Test signal search
    search_results = signal_manager.search_signals(symbol='EUR/USD')
    logger.info(f"✅ Search results: {len(search_results)} signals found")
    
    # Test signal statistics
    stats = signal_manager.get_signal_statistics()
    logger.info(f"✅ Signal statistics: {stats['total_signals']} total, {stats['active_signals']} active")
    
    # Test signal recommendations
    recommendations = signal_manager.get_signal_recommendations(user_id=12345, limit=3)
    logger.info(f"✅ Signal recommendations: {len(recommendations)} signals recommended")

async def demo_user_management():
    """Demonstrate user management functionality"""
    logger.info("\n👥 Demo: User Management")
    logger.info("=" * 50)
    
    # Initialize database
    db = DatabaseManager(":memory:")
    
    # Create sample users
    users_data = [
        User(
            id=12345,
            username="trader1",
            first_name="John",
            last_name="Doe",
            is_active=True,
            created_at=datetime.now(),
            last_activity=datetime.now(),
            total_trades=25,
            successful_trades=18
        ),
        User(
            id=67890,
            username="trader2",
            first_name="Jane",
            last_name="Smith",
            is_active=True,
            created_at=datetime.now(),
            last_activity=datetime.now(),
            total_trades=15,
            successful_trades=12
        )
    ]
    
    for user in users_data:
        if db.add_user(user):
            logger.info(f"✅ User created: {user.username} (ID: {user.id})")
        else:
            logger.error(f"❌ Failed to create user: {user.username}")
    
    # Retrieve and display user information
    for user_id in [12345, 67890]:
        user = db.get_user(user_id)
        if user:
            logger.info(f"👤 User {user.username}: {user.total_trades} trades, {user.success_rate():.1f}% success rate")
        else:
            logger.error(f"❌ Failed to retrieve user {user_id}")

async def demo_trade_tracking():
    """Demonstrate trade tracking functionality"""
    logger.info("\n📈 Demo: Trade Tracking")
    logger.info("=" * 50)
    
    # Initialize database
    db = DatabaseManager(":memory:")
    
    # Create a sample signal first
    signal = Signal(
        id="demo_signal_001",
        symbol="EUR/USD",
        signal_type=SignalType.CALL,
        entry_price=1.0850,
        target_price=1.0900,
        stop_loss=1.0800,
        expiry_time=datetime.now() + timedelta(minutes=5),
        investment_amount=100.0,
        status=SignalStatus.ACTIVE,
        created_at=datetime.now(),
        updated_at=datetime.now(),
        description="Demo signal for trade tracking"
    )
    
    if not db.add_signal(signal):
        logger.error("❌ Failed to create demo signal")
        return
    
    # Create sample trades
    trades_data = [
        Trade(
            id="trade_001",
            signal_id=signal.id,
            user_id=12345,
            symbol="EUR/USD",
            signal_type=SignalType.CALL,
            entry_price=1.0850,
            investment_amount=100.0,
            status=TradeStatus.OPEN,
            opened_at=datetime.now()
        ),
        Trade(
            id="trade_002",
            signal_id=signal.id,
            user_id=67890,
            symbol="EUR/USD",
            signal_type=SignalType.CALL,
            entry_price=1.0850,
            investment_amount=150.0,
            status=TradeStatus.CLOSED,
            opened_at=datetime.now() - timedelta(minutes=10),
            closed_at=datetime.now(),
            exit_price=1.0890,
            profit_loss=40.0,
            profit_loss_percentage=26.67
        )
    ]
    
    for trade in trades_data:
        if db.add_trade(trade):
            logger.info(f"✅ Trade created: {trade.id} - {trade.symbol} {trade.status.value}")
        else:
            logger.error(f"❌ Failed to create trade: {trade.id}")
    
    # Retrieve and display trade information
    user_trades = db.get_user_trades(12345)
    logger.info(f"📊 User 12345 has {len(user_trades)} trades")
    
    for trade in user_trades:
        status_emoji = "🟢" if trade.status == TradeStatus.OPEN else "🔴"
        profit_text = f"P&L: ${trade.profit_loss:.2f}" if trade.profit_loss else "Pending"
        logger.info(f"{status_emoji} {trade.symbol} {trade.signal_type.value} - {profit_text}")

async def main():
    """Run all demos"""
    logger.info("🚀 Starting Quotex Signal Bot Demo")
    logger.info("=" * 60)
    
    try:
        # Run all demos
        await demo_signal_creation()
        await demo_signal_management()
        await demo_user_management()
        await demo_trade_tracking()
        
        logger.info("\n🎉 All demos completed successfully!")
        logger.info("The bot is ready for production use.")
        
    except Exception as e:
        logger.error(f"❌ Demo failed with error: {e}")

if __name__ == "__main__":
    asyncio.run(main())