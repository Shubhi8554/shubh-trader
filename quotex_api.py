import requests
import logging
import time
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from models import Signal, SignalType, SignalStatus
import hashlib
import hmac
import json

logger = logging.getLogger(__name__)

class QuotexAPIError(Exception):
    """Custom exception for Quotex API errors"""
    pass

class QuotexAPIClient:
    def __init__(self, api_key: str, api_secret: str, base_url: str = "https://api.quotex.com"):
        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'QuotexSignalBot/1.0',
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        })
        
        # Rate limiting
        self.last_request_time = 0
        self.min_request_interval = 0.1  # 100ms between requests
        
        # Retry configuration
        self.max_retries = 3
        self.retry_delay = 1
    
    def _rate_limit(self):
        """Implement rate limiting"""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        if time_since_last < self.min_request_interval:
            sleep_time = self.min_request_interval - time_since_last
            time.sleep(sleep_time)
        self.last_request_time = time.time()
    
    def _make_request(self, method: str, endpoint: str, data: Optional[Dict] = None, 
                     params: Optional[Dict] = None) -> Dict[str, Any]:
        """Make HTTP request with retry logic and error handling"""
        url = f"{self.base_url}{endpoint}"
        
        for attempt in range(self.max_retries):
            try:
                self._rate_limit()
                
                if method.upper() == 'GET':
                    response = self.session.get(url, params=params, timeout=30)
                elif method.upper() == 'POST':
                    response = self.session.post(url, json=data, timeout=30)
                else:
                    raise ValueError(f"Unsupported HTTP method: {method}")
                
                # Check HTTP status
                response.raise_for_status()
                
                # Parse JSON response
                try:
                    result = response.json()
                except json.JSONDecodeError as e:
                    logger.error(f"Failed to parse JSON response: {e}")
                    raise QuotexAPIError("Invalid JSON response from API")
                
                # Check API-level errors
                if 'error' in result and result['error']:
                    error_msg = result.get('message', 'Unknown API error')
                    logger.error(f"API error: {error_msg}")
                    raise QuotexAPIError(f"API error: {error_msg}")
                
                return result
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"Request attempt {attempt + 1} failed: {e}")
                if attempt == self.max_retries - 1:
                    raise QuotexAPIError(f"Request failed after {self.max_retries} attempts: {e}")
                
                # Exponential backoff
                time.sleep(self.retry_delay * (2 ** attempt))
        
        raise QuotexAPIError("Unexpected error in request handling")
    
    def _sign_request(self, data: Dict[str, Any]) -> str:
        """Sign request data with API secret"""
        message = json.dumps(data, sort_keys=True)
        signature = hmac.new(
            self.api_secret.encode('utf-8'),
            message.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        return signature
    
    def get_account_info(self) -> Dict[str, Any]:
        """Get account information"""
        try:
            endpoint = "/v1/account/info"
            params = {
                'api_key': self.api_key,
                'timestamp': int(time.time())
            }
            
            # Add signature
            params['signature'] = self._sign_request(params)
            
            return self._make_request('GET', endpoint, params=params)
        except Exception as e:
            logger.error(f"Failed to get account info: {e}")
            raise
    
    def get_available_assets(self) -> List[Dict[str, Any]]:
        """Get list of available trading assets"""
        try:
            endpoint = "/v1/assets"
            params = {
                'api_key': self.api_key,
                'timestamp': int(time.time())
            }
            
            params['signature'] = self._sign_request(params)
            
            response = self._make_request('GET', endpoint, params=params)
            return response.get('assets', [])
        except Exception as e:
            logger.error(f"Failed to get available assets: {e}")
            raise
    
    def get_asset_price(self, asset: str) -> Optional[float]:
        """Get current price for a specific asset"""
        try:
            endpoint = f"/v1/price/{asset}"
            params = {
                'api_key': self.api_key,
                'timestamp': int(time.time())
            }
            
            params['signature'] = self._sign_request(params)
            
            response = self._make_request('GET', endpoint, params=params)
            return response.get('price')
        except Exception as e:
            logger.error(f"Failed to get price for {asset}: {e}")
            return None
    
    def place_trade(self, asset: str, amount: float, direction: str, 
                    expiry_time: int) -> Optional[str]:
        """Place a trade and return trade ID"""
        try:
            endpoint = "/v1/trade"
            data = {
                'asset': asset,
                'amount': amount,
                'direction': direction.upper(),
                'expiry_time': expiry_time,
                'api_key': self.api_key,
                'timestamp': int(time.time())
            }
            
            # Add signature
            data['signature'] = self._sign_request(data)
            
            response = self._make_request('POST', endpoint, data=data)
            return response.get('trade_id')
        except Exception as e:
            logger.error(f"Failed to place trade: {e}")
            return None
    
    def get_trade_status(self, trade_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a specific trade"""
        try:
            endpoint = f"/v1/trade/{trade_id}"
            params = {
                'api_key': self.api_key,
                'timestamp': int(time.time())
            }
            
            params['signature'] = self._sign_request(params)
            
            return self._make_request('GET', endpoint, params=params)
        except Exception as e:
            logger.error(f"Failed to get trade status for {trade_id}: {e}")
            return None
    
    def get_trade_history(self, limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """Get trade history"""
        try:
            endpoint = "/v1/trades/history"
            params = {
                'api_key': self.api_key,
                'limit': limit,
                'offset': offset,
                'timestamp': int(time.time())
            }
            
            params['signature'] = self._sign_request(params)
            
            response = self._make_request('GET', endpoint, params=params)
            return response.get('trades', [])
        except Exception as e:
            logger.error(f"Failed to get trade history: {e}")
            return []
    
    def get_market_analysis(self, asset: str, timeframe: str = "1h") -> Dict[str, Any]:
        """Get market analysis for an asset"""
        try:
            endpoint = "/v1/analysis/market"
            params = {
                'asset': asset,
                'timeframe': timeframe,
                'api_key': self.api_key,
                'timestamp': int(time.time())
            }
            
            params['signature'] = self._sign_request(params)
            
            return self._make_request('GET', endpoint, params=params)
        except Exception as e:
            logger.error(f"Failed to get market analysis for {asset}: {e}")
            return {}
    
    def validate_asset(self, asset: str) -> bool:
        """Validate if an asset is available for trading"""
        try:
            assets = self.get_available_assets()
            return any(a['symbol'] == asset for a in assets)
        except Exception as e:
            logger.error(f"Failed to validate asset {asset}: {e}")
            return False
    
    def calculate_risk_reward(self, entry_price: float, target_price: float, 
                            stop_loss: float) -> Dict[str, float]:
        """Calculate risk-reward ratio for a trade"""
        try:
            if entry_price <= 0 or target_price <= 0 or stop_loss <= 0:
                raise ValueError("Invalid price values")
            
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
        except Exception as e:
            logger.error(f"Failed to calculate risk-reward: {e}")
            return {
                'potential_profit': 0,
                'potential_loss': 0,
                'risk_reward_ratio': 0,
                'profit_percentage': 0,
                'loss_percentage': 0
            }