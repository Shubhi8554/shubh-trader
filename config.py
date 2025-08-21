import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    # Telegram Bot Configuration
    TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
    ALLOWED_USERS = os.getenv('ALLOWED_USERS', '').split(',')
    
    # Quotex API Configuration
    QUOTEX_API_KEY = os.getenv('QUOTEX_API_KEY')
    QUOTEX_API_SECRET = os.getenv('QUOTEX_API_SECRET')
    QUOTEX_BASE_URL = os.getenv('QUOTEX_BASE_URL', 'https://api.quotex.com')
    
    # Trading Configuration
    DEFAULT_INVESTMENT = float(os.getenv('DEFAULT_INVESTMENT', '100'))
    MAX_INVESTMENT = float(os.getenv('MAX_INVESTMENT', '1000'))
    MIN_INVESTMENT = float(os.getenv('MIN_INVESTMENT', '10'))
    
    # Signal Configuration
    SIGNAL_EXPIRY_MINUTES = int(os.getenv('SIGNAL_EXPIRY_MINUTES', '5'))
    MAX_ACTIVE_SIGNALS = int(os.getenv('MAX_ACTIVE_SIGNALS', '10'))
    
    # Database Configuration
    DATABASE_URL = os.getenv('DATABASE_URL', 'sqlite:///quotex_signals.db')
    
    # Logging Configuration
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'bot.log')
    
    @classmethod
    def validate(cls):
        """Validate required configuration values"""
        required_fields = ['TELEGRAM_BOT_TOKEN']
        missing_fields = [field for field in required_fields if not getattr(cls, field)]
        
        if missing_fields:
            raise ValueError(f"Missing required configuration: {', '.join(missing_fields)}")
        
        return True