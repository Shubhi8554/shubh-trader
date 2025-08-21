import logging
import asyncio
from datetime import datetime
from typing import Dict, List, Optional
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from telegram.constants import ParseMode

from config import Config
from models import User, Signal, Trade, SignalType, SignalStatus, TradeStatus
from database import DatabaseManager
from signal_manager import SignalManager
from quotex_api import QuotexAPIClient

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=getattr(logging, Config.LOG_LEVEL),
    filename=Config.LOG_FILE
)
logger = logging.getLogger(__name__)

class QuotexSignalBot:
    def __init__(self):
        self.config = Config()
        self.config.validate()
        
        # Initialize components
        self.db_manager = DatabaseManager()
        self.quotex_client = QuotexAPIClient(
            self.config.QUOTEX_API_KEY,
            self.config.QUOTEX_API_SECRET,
            self.config.QUOTEX_BASE_URL
        )
        self.signal_manager = SignalManager(self.quotex_client, self.db_manager)
        
        # Initialize bot
        self.application = Application.builder().token(self.config.TELEGRAM_BOT_TOKEN).build()
        self.setup_handlers()
        
        # User session management
        self.user_sessions: Dict[int, Dict] = {}
        
    def setup_handlers(self):
        """Setup bot command and message handlers"""
        # Command handlers
        self.application.add_handler(CommandHandler("start", self.start_command))
        self.application.add_handler(CommandHandler("help", self.help_command))
        self.application.add_handler(CommandHandler("signals", self.signals_command))
        self.application.add_handler(CommandHandler("create_signal", self.create_signal_command))
        self.application.add_handler(CommandHandler("my_trades", self.my_trades_command))
        self.application.add_handler(CommandHandler("stats", self.stats_command))
        self.application.add_handler(CommandHandler("settings", self.settings_command))
        self.application.add_handler(CommandHandler("cancel", self.cancel_command))
        
        # Callback query handler for inline keyboards
        self.application.add_handler(CallbackQueryHandler(self.button_callback))
        
        # Message handler for text input
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_text_input))
        
        # Error handler
        self.application.add_error_handler(self.error_handler)
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        try:
            user = update.effective_user
            if not user:
                return
            
            # Check if user is allowed
            if not self.is_user_authorized(user.id):
                await update.message.reply_text(
                    "❌ Access denied. You are not authorized to use this bot.\n"
                    "Please contact the administrator for access."
                )
                return
            
            # Create or update user in database
            db_user = User(
                id=user.id,
                username=user.username,
                first_name=user.first_name,
                last_name=user.last_name,
                is_active=True,
                created_at=datetime.now(),
                last_activity=datetime.now()
            )
            self.db_manager.add_user(db_user)
            
            # Initialize user session
            self.user_sessions[user.id] = {
                'state': 'idle',
                'data': {}
            }
            
            welcome_message = (
                f"🎯 Welcome to Quotex Signal Bot, {user.first_name}!\n\n"
                "This bot provides real-time trading signals for Quotex platform.\n\n"
                "📋 Available commands:\n"
                "/signals - View active signals\n"
                "/create_signal - Create a new signal\n"
                "/my_trades - View your trading history\n"
                "/stats - View trading statistics\n"
                "/settings - Configure your preferences\n"
                "/help - Show detailed help\n\n"
                "⚠️ Risk Warning: Trading involves risk. Only invest what you can afford to lose."
            )
            
            await update.message.reply_text(welcome_message)
            
        except Exception as e:
            logger.error(f"Error in start command: {e}")
            await update.message.reply_text("❌ An error occurred. Please try again later.")
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        try:
            if not self.is_user_authorized(update.effective_user.id):
                return
            
            help_text = (
                "📚 **Quotex Signal Bot Help**\n\n"
                "**Commands:**\n"
                "• `/start` - Initialize the bot\n"
                "• `/signals` - View all active trading signals\n"
                "• `/create_signal` - Create a new trading signal\n"
                "• `/my_trades` - View your trading history\n"
                "• `/stats` - View trading statistics\n"
                "• `/settings` - Configure bot settings\n"
                "• `/cancel` - Cancel current operation\n\n"
                "**Signal Types:**\n"
                "• **CALL** - Bet that price will go UP\n"
                "• **PUT** - Bet that price will go DOWN\n\n"
                "**Risk Levels:**\n"
                "• **LOW** - Conservative, lower risk\n"
                "• **MEDIUM** - Balanced risk/reward\n"
                "• **HIGH** - Aggressive, higher risk\n\n"
                "**Important Notes:**\n"
                "• Always verify signal details before trading\n"
                "• Set appropriate stop-loss levels\n"
                "• Never invest more than you can afford to lose\n"
                "• Monitor your positions regularly\n\n"
                "For support, contact the administrator."
            )
            
            await update.message.reply_text(help_text, parse_mode=ParseMode.MARKDOWN)
            
        except Exception as e:
            logger.error(f"Error in help command: {e}")
            await update.message.reply_text("❌ An error occurred. Please try again later.")
    
    async def signals_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /signals command"""
        try:
            if not self.is_user_authorized(update.effective_user.id):
                return
            
            # Get active signals
            active_signals = self.signal_manager.get_active_signals()
            
            if not active_signals:
                await update.message.reply_text(
                    "📊 No active signals available at the moment.\n"
                    "Check back later for new trading opportunities!"
                )
                return
            
            # Create inline keyboard for signal selection
            keyboard = []
            for signal in active_signals[:10]:  # Limit to 10 signals
                button_text = f"{signal.symbol} {signal.signal_type.value} - ${signal.investment_amount}"
                callback_data = f"signal_{signal.id}"
                keyboard.append([InlineKeyboardButton(button_text, callback_data=callback_data)])
            
            # Add navigation buttons
            if len(active_signals) > 10:
                keyboard.append([
                    InlineKeyboardButton("◀️ Previous", callback_data="signals_prev_0"),
                    InlineKeyboardButton("Next ▶️", callback_data="signals_next_10")
                ])
            
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                f"📊 **Active Trading Signals** ({len(active_signals)} available)\n\n"
                "Select a signal to view details:",
                reply_markup=reply_markup,
                parse_mode=ParseMode.MARKDOWN
            )
            
        except Exception as e:
            logger.error(f"Error in signals command: {e}")
            await update.message.reply_text("❌ An error occurred while fetching signals.")
    
    async def create_signal_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /create_signal command"""
        try:
            if not self.is_user_authorized(update.effective_user.id):
                return
            
            user_id = update.effective_user.id
            
            # Check if user is admin (you can customize this logic)
            if not self.is_user_admin(user_id):
                await update.message.reply_text(
                    "❌ Only administrators can create signals.\n"
                    "Please contact an admin if you need to create a signal."
                )
                return
            
            # Initialize signal creation session
            self.user_sessions[user_id] = {
                'state': 'creating_signal',
                'data': {
                    'step': 'symbol',
                    'signal_data': {}
                }
            }
            
            await update.message.reply_text(
                "📝 **Create New Signal**\n\n"
                "Please enter the trading symbol (e.g., EUR/USD, BTC/USD):"
            )
            
        except Exception as e:
            logger.error(f"Error in create_signal command: {e}")
            await update.message.reply_text("❌ An error occurred. Please try again later.")
    
    async def my_trades_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /my_trades command"""
        try:
            if not self.is_user_authorized(update.effective_user.id):
                return
            
            user_id = update.effective_user.id
            trades = self.db_manager.get_user_trades(user_id)
            
            if not trades:
                await update.message.reply_text(
                    "📈 **Your Trading History**\n\n"
                    "No trades found. Start trading to see your history here!"
                )
                return
            
            # Group trades by status
            open_trades = [t for t in trades if t.status == TradeStatus.OPEN]
            closed_trades = [t for t in trades if t.status == TradeStatus.CLOSED]
            
            # Calculate statistics
            total_trades = len(trades)
            successful_trades = len([t for t in closed_trades if t.profit_loss and t.profit_loss > 0])
            total_profit = sum([t.profit_loss or 0 for t in closed_trades])
            
            stats_text = (
                f"📈 **Your Trading History**\n\n"
                f"📊 **Statistics:**\n"
                f"• Total Trades: {total_trades}\n"
                f"• Open Trades: {len(open_trades)}\n"
                f"• Closed Trades: {len(closed_trades)}\n"
                f"• Success Rate: {(successful_trades/len(closed_trades)*100):.1f}%\n"
                f"• Total P&L: ${total_profit:.2f}\n\n"
            )
            
            # Show recent trades
            recent_trades = trades[:5]
            trades_text = "📋 **Recent Trades:**\n"
            for trade in recent_trades:
                status_emoji = "🟢" if trade.status == TradeStatus.OPEN else "🔴"
                profit_text = f"P&L: ${trade.profit_loss:.2f}" if trade.profit_loss else "Pending"
                trades_text += f"{status_emoji} {trade.symbol} {trade.signal_type.value} - {profit_text}\n"
            
            full_text = stats_text + trades_text
            
            # Create inline keyboard for detailed view
            keyboard = [
                [InlineKeyboardButton("📊 View All Trades", callback_data="trades_all")],
                [InlineKeyboardButton("📈 Performance Chart", callback_data="trades_chart")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                full_text,
                reply_markup=reply_markup,
                parse_mode=ParseMode.MARKDOWN
            )
            
        except Exception as e:
            logger.error(f"Error in my_trades command: {e}")
            await update.message.reply_text("❌ An error occurred while fetching your trades.")
    
    async def stats_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stats command"""
        try:
            if not self.is_user_authorized(update.effective_user.id):
                return
            
            # Get signal statistics
            signal_stats = self.signal_manager.get_signal_statistics()
            
            # Get user statistics
            user_id = update.effective_user.id
            user = self.db_manager.get_user(user_id)
            trades = self.db_manager.get_user_trades(user_id)
            
            stats_text = (
                "📊 **Trading Statistics**\n\n"
                "🎯 **Signal Statistics:**\n"
                f"• Total Signals: {signal_stats.get('total_signals', 0)}\n"
                f"• Active Signals: {signal_stats.get('active_signals', 0)}\n"
                f"• Expired Signals: {signal_stats.get('expired_signals', 0)}\n"
                f"• Total Investment: ${signal_stats.get('total_investment', 0):.2f}\n"
                f"• Average Investment: ${signal_stats.get('average_investment', 0):.2f}\n\n"
            )
            
            if user and trades:
                closed_trades = [t for t in trades if t.status == TradeStatus.CLOSED]
                successful_trades = len([t for t in closed_trades if t.profit_loss and t.profit_loss > 0])
                
                user_stats = (
                    "👤 **Your Statistics:**\n"
                    f"• Total Trades: {user.total_trades}\n"
                    f"• Successful Trades: {user.successful_trades}\n"
                    f"• Success Rate: {user.success_rate():.1f}%\n"
                    f"• Total P&L: ${user.total_profit_loss:.2f}\n"
                    f"• Member Since: {user.created_at.strftime('%Y-%m-%d')}\n\n"
                )
                stats_text += user_stats
            
            await update.message.reply_text(stats_text, parse_mode=ParseMode.MARKDOWN)
            
        except Exception as e:
            logger.error(f"Error in stats command: {e}")
            await update.message.reply_text("❌ An error occurred while fetching statistics.")
    
    async def settings_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /settings command"""
        try:
            if not self.is_user_authorized(update.effective_user.id):
                return
            
            user_id = update.effective_user.id
            user = self.db_manager.get_user(user_id)
            
            settings_text = (
                "⚙️ **Bot Settings**\n\n"
                "🔐 **Account Information:**\n"
                f"• User ID: {user_id}\n"
                f"• Username: @{user.username if user and user.username else 'N/A'}\n"
                f"• Name: {user.first_name if user else 'N/A'}\n"
                f"• Status: {'🟢 Active' if user and user.is_active else '🔴 Inactive'}\n\n"
                "📱 **Notification Settings:**\n"
                "• Signal Alerts: ✅ Enabled\n"
                "• Trade Updates: ✅ Enabled\n"
                "• Market News: ✅ Enabled\n\n"
                "💼 **Trading Preferences:**\n"
                "• Default Investment: $100\n"
                "• Risk Tolerance: Medium\n"
                "• Preferred Assets: All\n\n"
                "Use the buttons below to customize your settings:"
            )
            
            keyboard = [
                [InlineKeyboardButton("🔔 Notifications", callback_data="settings_notifications")],
                [InlineKeyboardButton("💼 Trading Preferences", callback_data="settings_trading")],
                [InlineKeyboardButton("🔐 Account Security", callback_data="settings_security")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await update.message.reply_text(
                settings_text,
                reply_markup=reply_markup,
                parse_mode=ParseMode.MARKDOWN
            )
            
        except Exception as e:
            logger.error(f"Error in settings command: {e}")
            await update.message.reply_text("❌ An error occurred while fetching settings.")
    
    async def cancel_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /cancel command"""
        try:
            if not self.is_user_authorized(update.effective_user.id):
                return
            
            user_id = update.effective_user.id
            
            if user_id in self.user_sessions:
                self.user_sessions[user_id] = {'state': 'idle', 'data': {}}
                await update.message.reply_text("✅ Operation cancelled. You can start a new command.")
            else:
                await update.message.reply_text("ℹ️ No active operation to cancel.")
                
        except Exception as e:
            logger.error(f"Error in cancel command: {e}")
            await update.message.reply_text("❌ An error occurred. Please try again later.")
    
    async def button_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle button callbacks"""
        try:
            query = update.callback_query
            await query.answer()
            
            if not self.is_user_authorized(query.from_user.id):
                return
            
            callback_data = query.data
            
            if callback_data.startswith("signal_"):
                await self.handle_signal_selection(query)
            elif callback_data.startswith("trades_"):
                await self.handle_trades_callback(query)
            elif callback_data.startswith("settings_"):
                await self.handle_settings_callback(query)
            elif callback_data.startswith("signals_"):
                await self.handle_signals_navigation(query)
            else:
                await query.edit_message_text("❌ Unknown callback action.")
                
        except Exception as e:
            logger.error(f"Error in button callback: {e}")
            await update.callback_query.edit_message_text("❌ An error occurred. Please try again.")
    
    async def handle_signal_selection(self, query):
        """Handle signal selection from inline keyboard"""
        try:
            signal_id = query.data.replace("signal_", "")
            signal = self.signal_manager.get_signal_by_id(signal_id)
            
            if not signal:
                await query.edit_message_text("❌ Signal not found or has expired.")
                return
            
            # Format signal details
            time_remaining = signal.time_until_expiry()
            if time_remaining.total_seconds() > 0:
                minutes = int(time_remaining.total_seconds() // 60)
                seconds = int(time_remaining.total_seconds() % 60)
                time_remaining_str = f"{minutes}m {seconds}s"
            else:
                time_remaining_str = "Expired"
            
            signal_text = (
                f"🎯 **Signal Details**\n\n"
                f"📊 **Asset:** {signal.symbol}\n"
                f"📈 **Type:** {signal.signal_type.value}\n"
                f"💰 **Entry Price:** ${signal.entry_price:.4f}\n"
                f"🎯 **Target Price:** ${signal.target_price:.4f}\n"
                f"🛑 **Stop Loss:** ${signal.stop_loss:.4f}\n"
                f"💵 **Investment:** ${signal.investment_amount:.2f}\n"
                f"⏰ **Expires:** {signal.expiry_time.strftime('%H:%M:%S')}\n"
                f"⚠️ **Risk Level:** {signal.risk_level}\n"
                f"📝 **Description:** {signal.description or 'No description'}\n\n"
                f"⏳ **Time Remaining:** {time_remaining_str}\n\n"
                "⚠️ **Risk Warning:** Trading involves risk. Only invest what you can afford to lose."
            )
            
            # Create action buttons
            keyboard = [
                [InlineKeyboardButton("📊 Place Trade", callback_data=f"trade_{signal_id}")],
                [InlineKeyboardButton("📈 Market Analysis", callback_data=f"analysis_{signal_id}")],
                [InlineKeyboardButton("🔙 Back to Signals", callback_data="signals_back")]
            ]
            reply_markup = InlineKeyboardMarkup(keyboard)
            
            await query.edit_message_text(
                signal_text,
                reply_markup=reply_markup,
                parse_mode=ParseMode.MARKDOWN
            )
            
        except Exception as e:
            logger.error(f"Error handling signal selection: {e}")
            await query.edit_message_text("❌ An error occurred while displaying signal details.")
    
    async def handle_text_input(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text input for multi-step operations"""
        try:
            if not self.is_user_authorized(update.effective_user.id):
                return
            
            user_id = update.effective_user.id
            text = update.message.text.strip()
            
            if user_id not in self.user_sessions:
                return
            
            session = self.user_sessions[user_id]
            
            if session['state'] == 'creating_signal':
                await self.handle_signal_creation_step(update, session, text)
            else:
                # Handle other text inputs
                await update.message.reply_text("ℹ️ Use commands to interact with the bot.")
                
        except Exception as e:
            logger.error(f"Error handling text input: {e}")
            await update.message.reply_text("❌ An error occurred. Please try again later.")
    
    async def handle_signal_creation_step(self, update: Update, session: Dict, text: str):
        """Handle signal creation step by step"""
        try:
            step = session['data']['step']
            signal_data = session['data']['signal_data']
            
            if step == 'symbol':
                # Validate symbol
                if not text or len(text) < 2:
                    await update.message.reply_text("❌ Please enter a valid trading symbol (e.g., EUR/USD):")
                    return
                
                signal_data['symbol'] = text.upper()
                session['data']['step'] = 'signal_type'
                
                await update.message.reply_text(
                    "📈 **Signal Type**\n\n"
                    "Please select the signal type:\n"
                    "• CALL - Price will go UP\n"
                    "• PUT - Price will go DOWN\n\n"
                    "Reply with CALL or PUT:"
                )
                
            elif step == 'signal_type':
                if text.upper() not in ['CALL', 'PUT']:
                    await update.message.reply_text("❌ Please enter CALL or PUT:")
                    return
                
                signal_data['signal_type'] = text.upper()
                session['data']['step'] = 'entry_price'
                
                await update.message.reply_text(
                    "💰 **Entry Price**\n\n"
                    "Please enter the entry price (e.g., 1.0850):"
                )
                
            elif step == 'entry_price':
                try:
                    entry_price = float(text)
                    if entry_price <= 0:
                        await update.message.reply_text("❌ Entry price must be positive. Please try again:")
                        return
                    
                    signal_data['entry_price'] = entry_price
                    session['data']['step'] = 'target_price'
                    
                    await update.message.reply_text(
                        "🎯 **Target Price**\n\n"
                        f"Please enter the target price for {signal_data['signal_type']} signal:"
                    )
                    
                except ValueError:
                    await update.message.reply_text("❌ Please enter a valid number for entry price:")
                    return
                    
            elif step == 'target_price':
                try:
                    target_price = float(text)
                    if target_price <= 0:
                        await update.message.reply_text("❌ Target price must be positive. Please try again:")
                        return
                    
                    signal_data['target_price'] = target_price
                    session['data']['step'] = 'stop_loss'
                    
                    await update.message.reply_text(
                        "🛑 **Stop Loss**\n\n"
                        "Please enter the stop loss price:"
                    )
                    
                except ValueError:
                    await update.message.reply_text("❌ Please enter a valid number for target price:")
                    return
                    
            elif step == 'stop_loss':
                try:
                    stop_loss = float(text)
                    if stop_loss <= 0:
                        await update.message.reply_text("❌ Stop loss must be positive. Please try again:")
                        return
                    
                    signal_data['stop_loss'] = stop_loss
                    session['data']['step'] = 'investment'
                    
                    await update.message.reply_text(
                        "💵 **Investment Amount**\n\n"
                        "Please enter the investment amount in USD:"
                    )
                    
                except ValueError:
                    await update.message.reply_text("❌ Please enter a valid number for stop loss:")
                    return
                    
            elif step == 'investment':
                try:
                    investment = float(text)
                    if investment < self.config.MIN_INVESTMENT or investment > self.config.MAX_INVESTMENT:
                        await update.message.reply_text(
                            f"❌ Investment amount must be between ${self.config.MIN_INVESTMENT} and ${self.config.MAX_INVESTMENT}. Please try again:"
                        )
                        return
                    
                    signal_data['investment_amount'] = investment
                    session['data']['step'] = 'description'
                    
                    await update.message.reply_text(
                        "📝 **Description (Optional)**\n\n"
                        "Please enter a description for this signal (or type 'skip' to skip):"
                    )
                    
                except ValueError:
                    await update.message.reply_text("❌ Please enter a valid number for investment amount:")
                    return
                    
            elif step == 'description':
                if text.lower() != 'skip':
                    signal_data['description'] = text
                
                # Create the signal
                signal = self.signal_manager.create_signal(
                    symbol=signal_data['symbol'],
                    signal_type=signal_data['signal_type'],
                    entry_price=signal_data['entry_price'],
                    target_price=signal_data['target_price'],
                    stop_loss=signal_data['stop_loss'],
                    investment_amount=signal_data['investment_amount'],
                    description=signal_data.get('description')
                )
                
                if signal:
                    # Reset session
                    session['state'] = 'idle'
                    session['data'] = {}
                    
                    await update.message.reply_text(
                        f"✅ **Signal Created Successfully!**\n\n"
                        f"🎯 **Signal ID:** {signal.id}\n"
                        f"📊 **Asset:** {signal.symbol}\n"
                        f"📈 **Type:** {signal.signal_type.value}\n"
                        f"💰 **Entry:** ${signal.entry_price:.4f}\n"
                        f"🎯 **Target:** ${signal.target_price:.4f}\n"
                        f"🛑 **Stop Loss:** ${signal.stop_loss:.4f}\n"
                        f"💵 **Investment:** ${signal.investment_amount:.2f}\n"
                        f"⏰ **Expires:** {signal.expiry_time.strftime('%H:%M:%S')}\n\n"
                        "The signal has been broadcasted to all users!"
                    )
                else:
                    await update.message.reply_text(
                        "❌ Failed to create signal. Please check your input and try again with /create_signal"
                    )
                    session['state'] = 'idle'
                    session['data'] = {}
                    
        except Exception as e:
            logger.error(f"Error in signal creation step: {e}")
            await update.message.reply_text("❌ An error occurred. Please start over with /create_signal")
            session['state'] = 'idle'
            session['data'] = {}
    
    def is_user_authorized(self, user_id: int) -> bool:
        """Check if user is authorized to use the bot"""
        if not self.config.ALLOWED_USERS or not self.config.ALLOWED_USERS[0]:
            return True  # Allow all users if no restrictions set
        
        return str(user_id) in self.config.ALLOWED_USERS
    
    def is_user_admin(self, user_id: int) -> bool:
        """Check if user is an admin (you can customize this logic)"""
        # For now, allow all authorized users to create signals
        # You can implement more sophisticated admin logic here
        return self.is_user_authorized(user_id)
    
    async def error_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle errors in the bot"""
        logger.error(f"Exception while handling an update: {context.error}")
        
        # Try to send error message to user
        try:
            if update and update.effective_message:
                await update.effective_message.reply_text(
                    "❌ An unexpected error occurred. Please try again later or contact support."
                )
        except Exception as e:
            logger.error(f"Error sending error message: {e}")
    
    async def run(self):
        """Run the bot"""
        try:
            logger.info("Starting Quotex Signal Bot...")
            
            # Start signal monitoring task
            asyncio.create_task(self.signal_manager.monitor_signals())
            
            # Start the bot
            await self.application.initialize()
            await self.application.start()
            await self.application.updater.start_polling()
            
            logger.info("Bot started successfully!")
            
            # Keep the bot running
            await asyncio.Event().wait()
            
        except Exception as e:
            logger.error(f"Error running bot: {e}")
        finally:
            await self.application.stop()
            await self.application.shutdown()

async def main():
    """Main function to run the bot"""
    bot = QuotexSignalBot()
    await bot.run()

if __name__ == "__main__":
    asyncio.run(main())