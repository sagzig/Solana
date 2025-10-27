"""
Check Positions Utility
Quick script to check current positions for any wallet
"""

import json
import sys
from pathlib import Path
from hyperliquid_client import HyperliquidClient


def format_position(pos, index=None):
    """Format position for display"""
    direction = "LONG" if pos['size'] > 0 else "SHORT"
    size = abs(pos['size'])
    pnl = pos.get('unrealized_pnl', 0)
    pnl_str = f"+${pnl:.2f}" if pnl >= 0 else f"-${abs(pnl):.2f}"
    leverage = pos.get('leverage', 1)

    if index:
        return f"{index}. {pos['coin']}: {direction} {size:.4f} @ ${pos['entry_price']:.2f} | {leverage:.1f}x | PnL: {pnl_str}"
    else:
        return f"{pos['coin']}: {direction} {size:.4f} @ ${pos['entry_price']:.2f} | {leverage:.1f}x | PnL: {pnl_str}"


def check_wallet(wallet_address: str, testnet: bool = False):
    """
    Check positions for a wallet

    Args:
        wallet_address: Wallet address to check
        testnet: Use testnet instead of mainnet
    """
    print(f"\n{'=' * 80}")
    print(f"CHECKING WALLET: {wallet_address}")
    print(f"{'=' * 80}\n")

    # Initialize client
    client = HyperliquidClient(testnet=testnet)

    # Get account balance
    print("Fetching account data...")
    balance = client.get_account_balance(wallet_address)
    print(f"Account Value: ${balance:,.2f}\n")

    # Get positions
    positions = client.get_open_positions(wallet_address)

    if not positions:
        print("No open positions")
        return

    print(f"Open Positions ({len(positions)}):")
    print("-" * 80)

    total_value = 0
    total_pnl = 0

    for i, pos in enumerate(positions, 1):
        print(f"  {format_position(pos, i)}")
        total_value += abs(pos.get('position_value', 0))
        total_pnl += pos.get('unrealized_pnl', 0)

    print("-" * 80)
    print(f"Total Position Value: ${total_value:,.2f}")
    print(f"Total Unrealized PnL: ${total_pnl:,.2f}")
    print(f"{'=' * 80}\n")


def compare_wallets(wallet1: str, wallet2: str, testnet: bool = False):
    """
    Compare positions between two wallets

    Args:
        wallet1: First wallet (target)
        wallet2: Second wallet (yours)
        testnet: Use testnet
    """
    print(f"\n{'=' * 80}")
    print(f"COMPARING WALLETS")
    print(f"{'=' * 80}\n")

    client = HyperliquidClient(testnet=testnet)

    # Get positions for both
    print(f"Target Wallet: {wallet1[:10]}...{wallet1[-8:]}")
    pos1 = client.get_open_positions(wallet1)
    balance1 = client.get_account_balance(wallet1)

    print(f"Your Wallet:   {wallet2[:10]}...{wallet2[-8:]}\n")
    pos2 = client.get_open_positions(wallet2)
    balance2 = client.get_account_balance(wallet2)

    # Create position maps
    pos1_map = {p['coin']: p for p in pos1}
    pos2_map = {p['coin']: p for p in pos2}

    all_coins = set(pos1_map.keys()) | set(pos2_map.keys())

    print(f"{'Coin':<8} | {'Target Position':<30} | {'Your Position':<30} | {'Match'}")
    print("-" * 100)

    for coin in sorted(all_coins):
        p1 = pos1_map.get(coin)
        p2 = pos2_map.get(coin)

        if p1 and p2:
            # Both have position
            p1_dir = "LONG" if p1['size'] > 0 else "SHORT"
            p2_dir = "LONG" if p2['size'] > 0 else "SHORT"

            p1_str = f"{p1_dir} {abs(p1['size']):.4f} ({p1['leverage']:.1f}x)"
            p2_str = f"{p2_dir} {abs(p2['size']):.4f} ({p2['leverage']:.1f}x)"

            # Check if directions match
            match = "✓" if (p1['size'] > 0) == (p2['size'] > 0) else "✗ MISMATCH"

            print(f"{coin:<8} | {p1_str:<30} | {p2_str:<30} | {match}")

        elif p1:
            # Only target has position
            p1_dir = "LONG" if p1['size'] > 0 else "SHORT"
            p1_str = f"{p1_dir} {abs(p1['size']):.4f} ({p1['leverage']:.1f}x)"
            print(f"{coin:<8} | {p1_str:<30} | {'(none)':<30} | ✗ MISSING")

        elif p2:
            # Only you have position
            p2_dir = "LONG" if p2['size'] > 0 else "SHORT"
            p2_str = f"{p2_dir} {abs(p2['size']):.4f} ({p2['leverage']:.1f}x)"
            print(f"{coin:<8} | {'(none)':<30} | {p2_str:<30} | ✗ EXTRA")

    print("-" * 100)
    print(f"\nTarget Balance: ${balance1:,.2f}")
    print(f"Your Balance:   ${balance2:,.2f}")
    print(f"{'=' * 80}\n")


def main():
    """Main entry point"""
    if len(sys.argv) < 2:
        print("\nUsage:")
        print("  Check single wallet:")
        print("    python check_positions.py <wallet_address>")
        print("\n  Compare two wallets:")
        print("    python check_positions.py <wallet1> <wallet2>")
        print("\n  Use config file:")
        print("    python check_positions.py --config\n")
        sys.exit(1)

    # Load from config
    if sys.argv[1] == '--config':
        config_path = Path(__file__).parent.parent / 'config' / 'config.json'

        if not config_path.exists():
            print("Config file not found. Please create config/config.json")
            sys.exit(1)

        with open(config_path, 'r') as f:
            config = json.load(f)

        target = config.get('target_wallet')
        yours = config.get('your_wallet_address')
        testnet = config.get('testnet', False)

        if not target or not yours:
            print("Please set target_wallet and your_wallet_address in config.json")
            sys.exit(1)

        compare_wallets(target, yours, testnet)

    elif len(sys.argv) == 2:
        # Single wallet check
        check_wallet(sys.argv[1])

    elif len(sys.argv) == 3:
        # Compare two wallets
        compare_wallets(sys.argv[1], sys.argv[2])


if __name__ == '__main__':
    main()
