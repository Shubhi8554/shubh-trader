# Quotex Signal Bot

A comprehensive Telegram bot for providing real-time trading signals for the Quotex platform. This bot features signal management, user tracking, trade history, and comprehensive risk management tools.

## 🚀 Features

- **Real-time Signal Broadcasting**: Send trading signals to all authorized users
- **Interactive Signal Creation**: Step-by-step signal creation with validation
- **User Management**: Track user activity and trading performance
- **Risk Management**: Built-in risk-reward calculations and validation
- **Trade History**: Comprehensive tracking of user trades and performance
- **Security**: User authorization and admin controls
- **Database Storage**: SQLite database for persistent data storage
- **Logging**: Comprehensive logging for monitoring and debugging

## 📋 Prerequisites

- Python 3.8 or higher
- Telegram Bot Token (from [@BotFather](https://t.me/botfather))
- Quotex API credentials
- Linux/Windows/macOS

## 🛠️ Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd quotex-signal-bot
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your actual credentials
   ```

4. **Set up your environment variables**
   - `TELEGRAM_BOT_TOKEN`: Your Telegram bot token
   - `QUOTEX_API_KEY`: Your Quotex API key
   - `QUOTEX_API_SECRET`: Your Quotex API secret
   - `ALLOWED_USERS`: Comma-separated list of authorized user IDs

## 🚀 Usage

### Starting the Bot

```bash
python telegram_bot.py
```

### Bot Commands

- `/start` - Initialize the bot and welcome message
- `/help` - Show detailed help and command list
- `/signals` - View all active trading signals
- `/create_signal` - Create a new trading signal (admin only)
- `/my_trades` - View your trading history
- `/stats` - View trading statistics
- `/settings` - Configure bot settings
- `/cancel` - Cancel current operation

### Signal Types

- **CALL**: Bet that price will go UP
- **PUT**: Bet that price will go DOWN

### Risk Levels

- **LOW**: Conservative, lower risk
- **MEDIUM**: Balanced risk/reward
- **HIGH**: Aggressive, higher risk

## 🏗️ Architecture

The bot is built with a modular architecture:

- **`config.py`**: Configuration management
- **`models.py`**: Data models and enums
- **`database.py`**: Database operations and management
- **`quotex_api.py`**: Quotex API client with rate limiting
- **`signal_manager.py`**: Signal creation and management
- **`telegram_bot.py`**: Main bot logic and command handlers

## 🔒 Security Features

- User authorization system
- Input validation and sanitization
- Rate limiting for API calls
- Secure API key handling
- Admin-only signal creation

## 📊 Database Schema

The bot uses SQLite with the following tables:

- **signals**: Trading signal information
- **trades**: User trade records
- **users**: User account information

## 🚨 Risk Warning

⚠️ **IMPORTANT**: Trading involves substantial risk of loss and is not suitable for all investors. The high degree of leverage can work against you as well as for you. Before deciding to trade, you should carefully consider your investment objectives, level of experience, and risk appetite. The possibility exists that you could sustain a loss of some or all of your initial investment and therefore you should not invest money that you cannot afford to lose.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## 📝 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🆘 Support

For support and questions:
- Create an issue in the repository
- Contact the bot administrator
- Check the logs for error details

## 🔄 Updates

The bot automatically:
- Monitors signal expiration
- Updates signal statuses
- Cleans up expired signals
- Tracks user activity

## 📱 Telegram Bot Setup

1. Message [@BotFather](https://t.me/botfather) on Telegram
2. Use `/newbot` command
3. Follow the setup instructions
4. Copy the bot token to your `.env` file
5. Start a chat with your bot and use `/start`

## 🔧 Configuration Options

### Trading Limits
- `MIN_INVESTMENT`: Minimum investment amount ($10)
- `MAX_INVESTMENT`: Maximum investment amount ($1000)
- `DEFAULT_INVESTMENT`: Default investment amount ($100)

### Signal Settings
- `SIGNAL_EXPIRY_MINUTES`: How long signals remain active (5 minutes)
- `MAX_ACTIVE_SIGNALS`: Maximum number of active signals (10)

### Logging
- `LOG_LEVEL`: Logging level (INFO, DEBUG, WARNING, ERROR)
- `LOG_FILE`: Log file name (bot.log)

## 🚀 Deployment

### Local Development
```bash
python telegram_bot.py
```

### Production Deployment
1. Set up a Linux server
2. Install Python and dependencies
3. Use systemd or supervisor for process management
4. Set up proper logging and monitoring
5. Configure firewall and security settings

### Docker Deployment (Optional)
```dockerfile
FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["python", "telegram_bot.py"]
```

## 📈 Performance Monitoring

The bot includes built-in monitoring:
- Signal expiration tracking
- User activity monitoring
- API rate limiting
- Error logging and reporting
- Performance statistics

## 🔐 API Security

- HMAC-SHA256 request signing
- Rate limiting (100ms between requests)
- Retry logic with exponential backoff
- Request timeout handling
- Error handling and logging

## 📋 Changelog

### Version 1.0.0
- Initial release
- Basic signal management
- User authentication
- Telegram bot integration
- SQLite database
- Risk management features

## 🎯 Future Features

- [ ] Web dashboard
- [ ] Advanced analytics
- [ ] Multiple exchange support
- [ ] Automated trading
- [ ] Mobile app
- [ ] Social trading features
- [ ] Advanced risk management
- [ ] Performance backtesting