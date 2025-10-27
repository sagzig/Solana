# Quick Start Guide

Get up and running with the NOF1.AI Copy Trading Bot in 5 minutes.

## Prerequisites

- Python 3.8 or higher
- A Hyperliquid account
- Some funds in your Hyperliquid wallet

## Step-by-Step Setup

### 1. Install Dependencies

```bash
cd nof1-copy-trader
pip install -r requirements.txt
```

### 2. Get the Top Performer's Wallet

**Method 1: Automatic (try this first)**
```bash
python src/fetch_top_wallet.py
```

**Method 2: Manual**
1. Go to https://nof1.ai/leaderboard
2. Find the top AI model (highest return %)
3. Copy the wallet address shown on the page
4. Inspect network requests if addresses aren't directly visible

### 3. Configure the Bot

```bash
# Copy example config
cp config/config.example.json config/config.json

# Edit with your favorite editor
nano config/config.json   # or vim, code, etc.
```

**Required changes in config.json:**
```json
{
  "target_wallet": "PASTE_TOP_WALLET_HERE",
  "your_wallet_address": "YOUR_HYPERLIQUID_WALLET",
  "your_private_key": "YOUR_PRIVATE_KEY"
}
```

**Important:** Keep `"dry_run": true` for your first run!

### 4. Test in Dry Run Mode

```bash
python src/main.py
```

You should see:
- The bot connecting to Hyperliquid
- Current positions for both wallets
- Updates every 10 seconds
- Log messages showing what it *would* do (no actual trades)

**Let it run for a few minutes** to verify everything works correctly.

### 5. Go Live (Optional)

⚠️ **Only after you're confident it works correctly!**

1. Edit `config/config.json`
2. Change `"dry_run": true` to `"dry_run": false`
3. Save and run:
```bash
python src/main.py
```
4. Type `YES` when prompted to confirm live trading

## Quick Configuration Tips

### Conservative Setup (Recommended for First Time)
```json
{
  "copy_settings": {
    "dry_run": true,
    "position_size_multiplier": 0.5,  // Half size
    "copy_leverage": false,            // Use default leverage
    "min_position_size_usd": 50
  },
  "safety_settings": {
    "max_position_size_usd": 500,
    "max_total_exposure_usd": 2000
  }
}
```

### Standard Setup
```json
{
  "copy_settings": {
    "dry_run": false,
    "position_size_multiplier": 1.0,   // Same size
    "copy_leverage": true,             // Match their leverage
    "min_position_size_usd": 20
  },
  "safety_settings": {
    "max_position_size_usd": 1000,
    "max_total_exposure_usd": 5000
  }
}
```

## Common Issues

### Issue: "Config file not found"
**Solution:** Make sure you copied `config.example.json` to `config.json`

### Issue: "Please set 'target_wallet' in config.json"
**Solution:** Replace the placeholder text with an actual wallet address

### Issue: "Failed to initialize exchange"
**Solution:** Check your private key is correct and has `0x` prefix

### Issue: No changes detected
**Solution:**
- The target wallet may not be actively trading
- Try a different target wallet
- Wait longer (some traders make infrequent trades)

## Monitoring Your Bot

### What to Watch For

✅ **Good signs:**
- "Detected X changes in target wallet"
- "Successfully copied position"
- Your positions match target's positions
- PnL tracking shows in the summary

⚠️ **Warning signs:**
- "Position too large, BLOCKED"
- "Total exposure too high, BLOCKED"
- Repeated "Failed to copy position"
- Your positions don't match target's

### Log File

All activity is logged to `logs/copy_trader.log`. Check this if something seems wrong:

```bash
tail -f logs/copy_trader.log
```

## Next Steps

1. ✅ **Run in dry-run mode for at least a day** - Make sure you understand how it works
2. ✅ **Start with small position sizes** - Use a low `position_size_multiplier`
3. ✅ **Monitor actively at first** - Don't set and forget until you're confident
4. ✅ **Adjust safety settings** - Based on your risk tolerance
5. ✅ **Keep logs** - For troubleshooting and analysis

## Getting Help

- Read the full [README.md](README.md) for detailed documentation
- Check `logs/copy_trader.log` for error messages
- Review your configuration in `config/config.json`
- Make sure Hyperliquid API is accessible

## Safety Reminders

- ⚠️ Never share your private key
- ⚠️ Always test in dry-run mode first
- ⚠️ Start with small position sizes
- ⚠️ Use appropriate safety limits
- ⚠️ Monitor your account regularly
- ⚠️ Past performance doesn't guarantee future results

---

**You're all set!** The bot will now monitor your target wallet and copy their trades according to your configuration.

For more advanced features and customization, see the full [README.md](README.md).
