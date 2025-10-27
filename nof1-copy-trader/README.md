# NOF1.AI Copy Trading Bot

Automated copy trading bot that monitors top-performing wallets from [nof1.ai](https://nof1.ai) Alpha Arena and replicates their trades on Hyperliquid DEX.

## Features

- **Real-time Position Monitoring**: Continuously tracks target wallet positions on Hyperliquid
- **Automated Trade Copying**: Automatically replicates all trades including:
  - Opening new positions
  - Closing positions
  - Increasing/decreasing position sizes
  - Reversing positions (long to short or vice versa)
- **Leverage Matching**: Optionally copies the same leverage used by the target trader
- **Position Sizing**: Flexible position size multiplier to scale trades up or down
- **Safety Features**:
  - Maximum position size limits
  - Total exposure caps
  - Minimum position size filters
  - Dry-run mode for testing
- **Comprehensive Logging**: Detailed logs of all actions and decisions

## What is nof1.ai Alpha Arena?

Alpha Arena is a platform where AI models compete in real-time crypto trading with actual capital. Six large language models (DeepSeek, GPT-5, Claude, Gemini, Grok, Qwen) each trade with $10,000 on Hyperliquid DEX. All wallet addresses and trades are publicly visible on-chain, making this a perfect opportunity for copy trading.

## Requirements

- Python 3.8+
- Hyperliquid account with funds
- Wallet private key (for live trading)

## Installation

1. **Clone the repository** (or navigate to the project directory):
```bash
cd nof1-copy-trader
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Configure the bot**:
```bash
# Copy the example config
cp config/config.example.json config/config.json

# Edit config.json with your details
nano config/config.json
```

## Configuration

### Step 1: Get the Top Performer's Wallet

**Option A: Use the helper script**:
```bash
python src/fetch_top_wallet.py
```

This will attempt to fetch the leaderboard and identify the top wallet. If automatic fetching fails, it will guide you through manual entry.

**Option B: Manual lookup**:
1. Visit [nof1.ai/leaderboard](https://nof1.ai/leaderboard)
2. Identify the top performing AI model
3. Copy their wallet address from the page

### Step 2: Configure Your Settings

Edit `config/config.json`:

```json
{
  "target_wallet": "0x...",  // Top performer's wallet address
  "your_wallet_address": "0x...",  // Your Hyperliquid wallet
  "your_private_key": "0x...",  // Your private key (keep secret!)
  "api_url": "https://api.hyperliquid.xyz",
  "testnet": false,
  "poll_interval_seconds": 10,  // How often to check for changes

  "copy_settings": {
    "enabled": true,
    "dry_run": true,  // Set to false for live trading
    "position_size_multiplier": 1.0,  // Scale positions (0.5 = half size, 2.0 = double)
    "max_leverage": 20,  // Maximum leverage to use
    "copy_leverage": true,  // Match target's leverage
    "min_position_size_usd": 10  // Ignore positions smaller than this
  },

  "safety_settings": {
    "max_position_size_usd": 1000,  // Max size per position
    "max_total_exposure_usd": 5000,  // Max total exposure across all positions
    "stop_loss_percentage": 10  // Optional stop loss (not yet implemented)
  }
}
```

### Key Configuration Options:

- **dry_run**: When `true`, the bot logs all actions without executing trades. **Always test with dry_run first!**
- **position_size_multiplier**: Scales position sizes
  - `0.5` = half the size of target's positions
  - `1.0` = same size as target
  - `2.0` = double the size
- **copy_leverage**: If `true`, matches target's leverage (capped at max_leverage)
- **max_position_size_usd**: Prevents any single position from being too large
- **max_total_exposure_usd**: Limits total capital at risk across all positions

## Usage

### Test Run (Dry Run Mode)

Always start with dry-run mode to test without risking funds:

```bash
python src/main.py
```

The bot will:
- Monitor the target wallet
- Log all detected changes
- Show what trades it *would* make
- Not execute any actual trades

### Live Trading

⚠️ **WARNING**: Live trading mode will execute real trades with real money!

1. **Make sure you've tested thoroughly in dry-run mode**
2. **Double-check your configuration**
3. Set `"dry_run": false` in `config/config.json`
4. Run the bot:

```bash
python src/main.py
```

You'll be prompted to confirm before live trading begins.

### Stop the Bot

Press `Ctrl+C` to gracefully stop the bot at any time.

## How It Works

1. **Initial Sync**: Fetches current positions for both target and your wallet
2. **Monitoring Loop**: Every N seconds (poll_interval_seconds):
   - Fetches target wallet's current positions
   - Compares with previous state to detect changes
   - Identifies: new positions, closed positions, size changes, reversals
3. **Trade Execution**:
   - For each detected change, calculates the appropriate action
   - Applies position size multiplier
   - Performs safety checks
   - Executes the trade (or logs it in dry-run mode)
4. **Position Tracking**: Keeps track of your positions for accurate copying

### Trade Types Detected:

- **OPENED**: Target opened a new position → Bot opens same position
- **CLOSED**: Target closed a position → Bot closes matching position
- **INCREASED**: Target increased position size → Bot adds to position
- **DECREASED**: Target reduced position size → Bot reduces position
- **REVERSED**: Target flipped from long to short (or vice versa) → Bot closes and opens new position

## Safety Features

The bot includes multiple safety mechanisms:

1. **Position Size Limits**: Prevents individual positions from being too large
2. **Total Exposure Cap**: Limits aggregate risk across all positions
3. **Minimum Position Filter**: Ignores very small positions to avoid excessive fees
4. **Dry Run Mode**: Test everything before going live
5. **Leverage Caps**: Limits maximum leverage regardless of target's leverage
6. **Error Handling**: Gracefully handles API errors and continues monitoring

## Logging

Logs are saved to `logs/copy_trader.log` and displayed in the console.

Log levels:
- **INFO**: Normal operations, position changes, trades executed
- **WARNING**: Safety check violations, skipped trades
- **ERROR**: Failed trades, API errors

## Monitoring and Management

### Check Current Positions

The bot displays a summary after each polling cycle:

```
CURRENT POSITIONS SUMMARY
──────────────────────────────────────────────────────────

Target Wallet (0xcd5051944...):
  BTC: LONG 0.5 @ $45000.00 (10x)
  ETH: SHORT 2.0 @ $2500.00 (5x)

Your Wallet (0x742d35cc6...):
  BTC: LONG 0.5 @ $45001.20 (10x) | PnL: $15.50
  ETH: SHORT 2.0 @ $2499.80 (5x) | PnL: $8.20

Account Value: $10,543.70
```

### Manual Position Management

If you need to manually close positions, you can use the Hyperliquid interface directly. The bot will detect the change and adjust its tracking.

## Troubleshooting

### "Config file not found"
- Make sure you've copied `config.example.json` to `config.json`
- Check that you're running from the correct directory

### "Failed to initialize exchange"
- Verify your private key is correct
- Ensure your wallet has sufficient funds
- Check that you're using the correct network (mainnet vs testnet)

### "Position too large" warnings
- Adjust `max_position_size_usd` in config
- Reduce `position_size_multiplier` to use smaller positions

### No positions detected
- Verify the target wallet address is correct
- Check that the target wallet actually has open positions
- Ensure you're connected to the correct network

### "Error fetching user state"
- Check your internet connection
- Hyperliquid API may be temporarily unavailable
- Verify the API URL is correct

## Advanced Usage

### Multiple Bots

You can run multiple instances to copy different traders:

1. Create separate config files: `config/trader1.json`, `config/trader2.json`
2. Run with specific config:
```bash
python src/main.py --config config/trader1.json
python src/main.py --config config/trader2.json
```

(Note: You'll need to add command-line argument parsing to main.py for this)

### Custom Position Sizing

Example strategies using `position_size_multiplier`:

- **Conservative**: `0.25` (quarter size)
- **Standard**: `1.0` (same size)
- **Aggressive**: `2.0` (double size)
- **Portfolio based**: Calculate based on your account size vs target's size

### Risk Management

Recommended safety settings based on account size:

**$1,000 account**:
```json
"max_position_size_usd": 200,
"max_total_exposure_usd": 800
```

**$10,000 account**:
```json
"max_position_size_usd": 2000,
"max_total_exposure_usd": 8000
```

**$50,000 account**:
```json
"max_position_size_usd": 10000,
"max_total_exposure_usd": 40000
```

## Limitations

- **Execution Delay**: There's a delay between target's trade and your copy (poll interval + execution time)
- **Slippage**: You may get different prices than the target due to market movement
- **Fees**: Trading fees will affect profitability
- **Partial Fills**: Orders may be partially filled in volatile markets
- **No Stop Loss**: Stop loss feature is not yet implemented

## Disclaimer

⚠️ **IMPORTANT DISCLAIMERS**:

- **No Guarantees**: Past performance does not guarantee future results
- **Risk of Loss**: Trading cryptocurrencies is extremely risky and you can lose all your capital
- **Use at Your Own Risk**: This software is provided as-is without warranties
- **Not Financial Advice**: This is a tool, not investment advice
- **Security**: Keep your private keys secure and never share them
- **Testing**: Always test thoroughly in dry-run mode before live trading
- **Monitor Actively**: Don't run unattended until you're confident in the configuration

The authors are not responsible for any financial losses incurred using this software.

## License

MIT License - See LICENSE file for details

## Support

For issues and questions:
- Check the troubleshooting section above
- Review logs in `logs/copy_trader.log`
- Ensure configuration is correct
- Test in dry-run mode first

## Roadmap

Potential future enhancements:
- [ ] WebSocket support for instant trade detection
- [ ] Stop loss and take profit automation
- [ ] Multiple trader copying with weight allocation
- [ ] Web dashboard for monitoring
- [ ] Backtesting capabilities
- [ ] Performance analytics and reporting
- [ ] Discord/Telegram notifications
- [ ] Dynamic position sizing based on trader confidence
- [ ] Copy only specific assets or trade types

## Credits

Built for the Solana/Hyperliquid trading community.

Data source: [nof1.ai Alpha Arena](https://nof1.ai)
