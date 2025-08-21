#!/usr/bin/env python3
"""
Test script for Quotex Signal Bot
This script tests the basic functionality of the bot components
"""

import asyncio
import logging
from datetime import datetime, timedelta
from models import Signal, SignalType, SignalStatus, User, Trade, TradeStatus
from database import DatabaseManager
from signal_manager import SignalManager
from quotex_api import QuotexAPIClient

# Configure logging for testing
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MockQuotexClient:
    """Mock Quotex API client for testing"""
    
    def validate_asset(self, asset: str) -> bool:
        """Mock asset validation"""
        return asset in ['EUR/USD', 'GBP/USD', 'BTC/USD', 'ETH/USD']
    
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

async def test_database():
    """Test database operations"""
    logger.info("Testing database operations...")
    
    try:
        db = DatabaseManager(":memory:")  # Use in-memory database for testing
        
        # Test user creation
        user = User(
            id=12345,
            username="testuser",
            first_name="Test",
            last_name="User",
            is_active=True,
            created_at=datetime.now(),
            last_activity=datetime.now()
        )
        
        assert db.add_user(user), "Failed to add user"
        logger.info("✅ User creation test passed")
        
        # Test user retrieval
        retrieved_user = db.get_user(12345)
        assert retrieved_user is not None, "Failed to retrieve user"
        assert retrieved_user.username == "testuser", "User data mismatch"
        logger.info("✅ User retrieval test passed")
        
        # Test signal creation
        signal = Signal(
            id="test_signal_001",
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
            description="Test signal"
        )
        
        assert db.add_signal(signal), "Failed to add signal"
        logger.info("✅ Signal creation test passed")
        
        # Test signal retrieval
        active_signals = db.get_active_signals()
        assert len(active_signals) == 1, "Failed to retrieve active signals"
        assert active_signals[0].symbol == "EUR/USD", "Signal data mismatch"
        logger.info("✅ Signal retrieval test passed")
        
        # Test trade creation
        trade = Trade(
            id="test_trade_001",
            signal_id="test_signal_001",
            user_id=12345,
            symbol="EUR/USD",
            signal_type=SignalType.CALL,
            entry_price=1.0850,
            investment_amount=100.0,
            status=TradeStatus.OPEN,
            opened_at=datetime.now()
        )
        
        assert db.add_trade(trade), "Failed to add trade"
        logger.info("✅ Trade creation test passed")
        
        # Test trade retrieval
        user_trades = db.get_user_trades(12345)
        assert len(user_trades) == 1, "Failed to retrieve user trades"
        assert user_trades[0].symbol == "EUR/USD", "Trade data mismatch"
        logger.info("✅ Trade retrieval test passed")
        
        logger.info("🎉 All database tests passed!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Database test failed: {e}")
        return False

async def test_signal_manager():
    """Test signal manager operations"""
    logger.info("Testing signal manager operations...")
    
    try:
        # Create mock components
        mock_client = MockQuotexClient()
        db = DatabaseManager(":memory:")
        signal_manager = SignalManager(mock_client, db)
        
        # Test signal validation
        validation = signal_manager.validate_signal_data(
            "EUR/USD", "CALL", 1.0850, 1.0900, 1.0800, 100.0
        )
        
        assert validation['is_valid'], f"Signal validation failed: {validation['errors']}"
        logger.info("✅ Signal validation test passed")
        
        # Test invalid signal validation
        invalid_validation = signal_manager.validate_signal_data(
            "INVALID", "INVALID", -1, -1, -1, -100
        )
        
        assert not invalid_validation['is_valid'], "Invalid signal should not pass validation"
        logger.info("✅ Invalid signal validation test passed")
        
        # Test signal creation
        signal = signal_manager.create_signal(
            "EUR/USD", "CALL", 1.0850, 1.0900, 1.0800, 100.0,
            description="Test signal from manager"
        )
        
        assert signal is not None, "Failed to create signal through manager"
        assert signal.symbol == "EUR/USD", "Signal symbol mismatch"
        logger.info("✅ Signal creation through manager test passed")
        
        # Test signal retrieval
        active_signals = signal_manager.get_active_signals()
        assert len(active_signals) == 1, "Failed to retrieve signals from manager"
        logger.info("✅ Signal retrieval from manager test passed")
        
        # Test signal search
        search_results = signal_manager.search_signals(symbol="EUR/USD")
        assert len(search_results) == 1, "Signal search failed"
        logger.info("✅ Signal search test passed")
        
        logger.info("🎉 All signal manager tests passed!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Signal manager test failed: {e}")
        return False

async def test_models():
    """Test data models"""
    logger.info("Testing data models...")
    
    try:
        # Test Signal model
        now = datetime.now()
        signal = Signal(
            id="test_001",
            symbol="EUR/USD",
            signal_type=SignalType.CALL,
            entry_price=1.0850,
            target_price=1.0900,
            stop_loss=1.0800,
            expiry_time=now + timedelta(minutes=5),
            investment_amount=100.0,
            status=SignalStatus.ACTIVE,
            created_at=now,
            updated_at=now
        )
        
        assert signal.symbol == "EUR/USD", "Signal symbol mismatch"
        assert signal.signal_type == SignalType.CALL, "Signal type mismatch"
        assert not signal.is_expired(), "New signal should not be expired"
        logger.info("✅ Signal model test passed")
        
        # Test User model
        user = User(
            id=12345,
            username="testuser",
            first_name="Test",
            last_name="User",
            is_active=True,
            created_at=now,
            last_activity=now,
            total_trades=10,
            successful_trades=7
        )
        
        assert user.success_rate() == 70.0, "Success rate calculation error"
        logger.info("✅ User model test passed")
        
        # Test Trade model
        trade = Trade(
            id="trade_001",
            signal_id="signal_001",
            user_id=12345,
            symbol="EUR/USD",
            signal_type=SignalType.CALL,
            entry_price=1.0850,
            investment_amount=100.0,
            status=TradeStatus.OPEN,
            opened_at=now
        )
        
        assert trade.symbol == "EUR/USD", "Trade symbol mismatch"
        assert trade.status == TradeStatus.OPEN, "Trade status mismatch"
        logger.info("✅ Trade model test passed")
        
        logger.info("🎉 All model tests passed!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Model test failed: {e}")
        return False

async def run_all_tests():
    """Run all tests"""
    logger.info("🚀 Starting Quotex Signal Bot tests...")
    
    tests = [
        test_models,
        test_database,
        test_signal_manager
    ]
    
    results = []
    for test in tests:
        try:
            result = await test()
            results.append(result)
        except Exception as e:
            logger.error(f"Test {test.__name__} failed with exception: {e}")
            results.append(False)
    
    passed = sum(results)
    total = len(results)
    
    logger.info(f"\n📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        logger.info("🎉 All tests passed! The bot is ready to use.")
        return True
    else:
        logger.error("❌ Some tests failed. Please check the errors above.")
        return False

if __name__ == "__main__":
    asyncio.run(run_all_tests())