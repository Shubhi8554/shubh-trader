import logging
import uuid
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from models import Signal, SignalType, SignalStatus
from quotex_api import QuotexAPIClient, QuotexAPIError
from database import DatabaseManager
import asyncio

logger = logging.getLogger(__name__)

class SignalManager:
    def __init__(self, quotex_client: QuotexAPIClient, db_manager: DatabaseManager):
        self.quotex_client = quotex_client
        self.db_manager = db_manager
        self.active_signals: Dict[str, Signal] = {}
        self.signal_generators = []
        
    def generate_signal_id(self) -> str:
        """Generate a unique signal ID"""
        return str(uuid.uuid4())
    
    def validate_signal_data(self, symbol: str, signal_type: str, entry_price: float,
                           target_price: float, stop_loss: float, investment_amount: float) -> Dict[str, Any]:
        """Validate signal data and return validation result"""
        errors = []
        warnings = []
        
        # Basic validation
        if not symbol or not symbol.strip():
            errors.append("Symbol is required")
        
        if signal_type not in [SignalType.CALL.value, SignalType.PUT.value]:
            errors.append("Invalid signal type. Must be CALL or PUT")
        
        if entry_price <= 0:
            errors.append("Entry price must be positive")
        
        if target_price <= 0:
            errors.append("Target price must be positive")
        
        if stop_loss <= 0:
            errors.append("Stop loss must be positive")
        
        if investment_amount <= 0:
            errors.append("Investment amount must be positive")
        
        # Price logic validation
        if signal_type == SignalType.CALL.value:
            if target_price <= entry_price:
                errors.append("For CALL signals, target price must be above entry price")
            if stop_loss >= entry_price:
                errors.append("For CALL signals, stop loss must be below entry price")
        else:  # PUT signal
            if target_price >= entry_price:
                errors.append("For PUT signals, target price must be below entry price")
            if stop_loss <= entry_price:
                errors.append("For PUT signals, stop loss must be above entry price")
        
        # Risk management validation
        risk_reward = self.quotex_client.calculate_risk_reward(entry_price, target_price, stop_loss)
        if risk_reward['risk_reward_ratio'] < 1.5:
            warnings.append("Risk-reward ratio is below 1.5, consider adjusting targets")
        
        if risk_reward['loss_percentage'] > 20:
            warnings.append("Potential loss is above 20%, consider reducing position size")
        
        # Asset validation
        try:
            if not self.quotex_client.validate_asset(symbol):
                errors.append(f"Asset {symbol} is not available for trading")
        except Exception as e:
            logger.warning(f"Could not validate asset {symbol}: {e}")
            warnings.append(f"Could not validate asset availability for {symbol}")
        
        return {
            'is_valid': len(errors) == 0,
            'errors': errors,
            'warnings': warnings,
            'risk_reward': risk_reward
        }
    
    def create_signal(self, symbol: str, signal_type: str, entry_price: float,
                     target_price: float, stop_loss: float, investment_amount: float,
                     expiry_minutes: int = 5, description: str = None,
                     risk_level: str = "MEDIUM") -> Optional[Signal]:
        """Create and store a new signal"""
        try:
            # Validate signal data
            validation = self.validate_signal_data(
                symbol, signal_type, entry_price, target_price, stop_loss, investment_amount
            )
            
            if not validation['is_valid']:
                logger.error(f"Signal validation failed: {validation['errors']}")
                return None
            
            # Create signal
            signal_id = self.generate_signal_id()
            now = datetime.now()
            expiry_time = now + timedelta(minutes=expiry_minutes)
            
            signal = Signal(
                id=signal_id,
                symbol=symbol.upper(),
                signal_type=SignalType(signal_type),
                entry_price=entry_price,
                target_price=target_price,
                stop_loss=stop_loss,
                expiry_time=expiry_time,
                investment_amount=investment_amount,
                status=SignalStatus.ACTIVE,
                created_at=now,
                updated_at=now,
                description=description,
                risk_level=risk_level
            )
            
            # Store in database
            if self.db_manager.add_signal(signal):
                self.active_signals[signal_id] = signal
                logger.info(f"Signal {signal_id} created successfully for {symbol}")
                
                # Log warnings if any
                if validation['warnings']:
                    logger.warning(f"Signal {signal_id} warnings: {validation['warnings']}")
                
                return signal
            else:
                logger.error(f"Failed to store signal {signal_id} in database")
                return None
                
        except Exception as e:
            logger.error(f"Error creating signal: {e}")
            return None
    
    def get_active_signals(self) -> List[Signal]:
        """Get all active signals"""
        try:
            # Get from database
            db_signals = self.db_manager.get_active_signals()
            
            # Update local cache
            self.active_signals = {signal.id: signal for signal in db_signals}
            
            return db_signals
        except Exception as e:
            logger.error(f"Error getting active signals: {e}")
            return list(self.active_signals.values())
    
    def get_signal_by_id(self, signal_id: str) -> Optional[Signal]:
        """Get a specific signal by ID"""
        try:
            # Check local cache first
            if signal_id in self.active_signals:
                return self.active_signals[signal_id]
            
            # If not in cache, get from database
            signals = self.db_manager.get_active_signals()
            for signal in signals:
                if signal.id == signal_id:
                    self.active_signals[signal_id] = signal
                    return signal
            
            return None
        except Exception as e:
            logger.error(f"Error getting signal {signal_id}: {e}")
            return None
    
    def update_signal_status(self, signal_id: str, status: SignalStatus) -> bool:
        """Update signal status"""
        try:
            if self.db_manager.update_signal_status(signal_id, status):
                # Update local cache
                if signal_id in self.active_signals:
                    self.active_signals[signal_id].status = status
                    self.active_signals[signal_id].updated_at = datetime.now()
                
                logger.info(f"Signal {signal_id} status updated to {status.value}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error updating signal {signal_id} status: {e}")
            return False
    
    def cleanup_expired_signals(self) -> int:
        """Clean up expired signals"""
        try:
            cleaned_count = self.db_manager.cleanup_expired_signals()
            
            # Update local cache
            expired_signals = [
                signal_id for signal_id, signal in self.active_signals.items()
                if signal.is_expired()
            ]
            
            for signal_id in expired_signals:
                del self.active_signals[signal_id]
            
            if cleaned_count > 0:
                logger.info(f"Cleaned up {cleaned_count} expired signals")
            
            return cleaned_count
        except Exception as e:
            logger.error(f"Error cleaning up expired signals: {e}")
            return 0
    
    def get_signal_statistics(self) -> Dict[str, Any]:
        """Get signal statistics"""
        try:
            active_signals = self.get_active_signals()
            
            total_signals = len(active_signals)
            expired_signals = len([s for s in active_signals if s.is_expired()])
            valid_signals = total_signals - expired_signals
            
            # Calculate average investment
            total_investment = sum(s.investment_amount for s in active_signals)
            avg_investment = total_investment / total_signals if total_signals > 0 else 0
            
            # Calculate risk distribution
            risk_distribution = {}
            for signal in active_signals:
                risk = signal.risk_level
                risk_distribution[risk] = risk_distribution.get(risk, 0) + 1
            
            return {
                'total_signals': total_signals,
                'active_signals': valid_signals,
                'expired_signals': expired_signals,
                'total_investment': total_investment,
                'average_investment': avg_investment,
                'risk_distribution': risk_distribution
            }
        except Exception as e:
            logger.error(f"Error getting signal statistics: {e}")
            return {}
    
    def search_signals(self, symbol: str = None, signal_type: str = None,
                      risk_level: str = None, min_investment: float = None) -> List[Signal]:
        """Search signals based on criteria"""
        try:
            active_signals = self.get_active_signals()
            filtered_signals = []
            
            for signal in active_signals:
                # Skip expired signals
                if signal.is_expired():
                    continue
                
                # Apply filters
                if symbol and signal.symbol.upper() != symbol.upper():
                    continue
                
                if signal_type and signal.signal_type.value != signal_type.upper():
                    continue
                
                if risk_level and signal.risk_level.upper() != risk_level.upper():
                    continue
                
                if min_investment and signal.investment_amount < min_investment:
                    continue
                
                filtered_signals.append(signal)
            
            return filtered_signals
        except Exception as e:
            logger.error(f"Error searching signals: {e}")
            return []
    
    def get_signal_recommendations(self, user_id: int, limit: int = 5) -> List[Signal]:
        """Get personalized signal recommendations for a user"""
        try:
            # This could be enhanced with user preference analysis
            active_signals = self.get_active_signals()
            
            # Filter out expired signals and calculate risk-reward ratios
            valid_signals_with_ratio = []
            for signal in active_signals:
                if not signal.is_expired():
                    risk_reward = self.quotex_client.calculate_risk_reward(
                        signal.entry_price, signal.target_price, signal.stop_loss
                    )
                    # Store signal with its risk-reward ratio in a tuple
                    valid_signals_with_ratio.append((signal, risk_reward['risk_reward_ratio']))
            
            # Sort by risk-reward ratio (descending) and return top signals
            sorted_signals = sorted(
                valid_signals_with_ratio, 
                key=lambda x: x[1],  # Sort by risk-reward ratio
                reverse=True
            )
            
            # Return only the signal objects, not the tuples
            return [signal for signal, _ in sorted_signals[:limit]]
        except Exception as e:
            logger.error(f"Error getting signal recommendations: {e}")
            return []
    
    async def monitor_signals(self):
        """Background task to monitor and update signal statuses"""
        while True:
            try:
                self.cleanup_expired_signals()
                
                # Update signal statuses based on current market conditions
                active_signals = self.get_active_signals()
                for signal in active_signals:
                    if signal.is_expired():
                        self.update_signal_status(signal.id, SignalStatus.EXPIRED)
                
                # Wait before next check
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error in signal monitoring: {e}")
                await asyncio.sleep(60)