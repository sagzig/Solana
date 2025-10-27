"""
Fetch Top Wallet from nof1.ai
Helper script to get the top performing wallet from the leaderboard
"""

import requests
import json
import sys
from typing import Dict, List, Optional


def fetch_nof1_leaderboard() -> Optional[List[Dict]]:
    """
    Fetch leaderboard data from nof1.ai

    Note: If the website has protection, you may need to manually extract
    wallet addresses from https://nof1.ai/leaderboard

    Returns:
        List of wallet data or None
    """
    try:
        # Try to fetch from API endpoint (may need adjustment based on actual API)
        api_urls = [
            'https://api.nof1.ai/leaderboard',
            'https://nof1.ai/api/leaderboard',
            'https://nof1.ai/api/v1/alpha-arena/leaderboard'
        ]

        for url in api_urls:
            try:
                print(f"Trying: {url}")
                response = requests.get(url, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    print(f"✓ Successfully fetched data from {url}")
                    return data
            except Exception as e:
                print(f"  Failed: {e}")
                continue

        print("\n❌ Could not automatically fetch leaderboard data")
        return None

    except Exception as e:
        print(f"Error fetching leaderboard: {e}")
        return None


def parse_leaderboard_data(data: List[Dict]) -> List[Dict]:
    """
    Parse leaderboard data and extract relevant information

    Args:
        data: Raw leaderboard data

    Returns:
        Parsed and sorted list of traders
    """
    traders = []

    for entry in data:
        trader = {
            'wallet': entry.get('wallet', entry.get('address', 'unknown')),
            'name': entry.get('name', entry.get('model', 'unknown')),
            'return_pct': float(entry.get('return', entry.get('pnl_pct', 0))),
            'balance': float(entry.get('balance', entry.get('account_value', 0))),
            'trades': entry.get('trades', entry.get('trade_count', 0))
        }
        traders.append(trader)

    # Sort by return percentage (descending)
    traders.sort(key=lambda x: x['return_pct'], reverse=True)

    return traders


def display_leaderboard(traders: List[Dict]):
    """
    Display leaderboard in a formatted table

    Args:
        traders: List of trader dictionaries
    """
    print("\n" + "=" * 100)
    print("NOF1.AI LEADERBOARD - TOP PERFORMERS")
    print("=" * 100)
    print(f"{'Rank':<6} {'Name':<20} {'Wallet':<45} {'Return':<12} {'Balance':<12}")
    print("-" * 100)

    for i, trader in enumerate(traders[:10], 1):
        wallet_short = trader['wallet'][:10] + "..." + trader['wallet'][-8:] if len(trader['wallet']) > 20 else trader['wallet']
        return_str = f"+{trader['return_pct']:.2f}%" if trader['return_pct'] >= 0 else f"{trader['return_pct']:.2f}%"
        balance_str = f"${trader['balance']:,.2f}"

        print(f"{i:<6} {trader['name']:<20} {wallet_short:<45} {return_str:<12} {balance_str:<12}")

    print("=" * 100)


def manual_entry_mode():
    """
    Manual mode for entering wallet information

    Returns:
        Wallet address entered by user
    """
    print("\n" + "=" * 80)
    print("MANUAL WALLET ENTRY MODE")
    print("=" * 80)
    print("\nTo get the top wallet:")
    print("1. Visit https://nof1.ai/leaderboard")
    print("2. Find the top performing AI model")
    print("3. Copy the wallet address")
    print("4. Paste it below")
    print("\nAlternatively, you can inspect the page source or network requests")
    print("to find the wallet addresses.\n")

    wallet = input("Enter the wallet address of the top performer: ").strip()

    if wallet and len(wallet) > 20:
        print(f"\n✓ Wallet address: {wallet}")
        return wallet
    else:
        print("❌ Invalid wallet address")
        return None


def save_to_config(wallet: str, config_path: str = '../config/config.json'):
    """
    Save wallet address to config file

    Args:
        wallet: Wallet address to save
        config_path: Path to config file
    """
    try:
        # Try to load existing config
        try:
            with open(config_path, 'r') as f:
                config = json.load(f)
        except FileNotFoundError:
            # Load from example
            with open(config_path.replace('.json', '.example.json'), 'r') as f:
                config = json.load(f)

        # Update target wallet
        config['target_wallet'] = wallet

        # Save
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)

        print(f"\n✓ Saved wallet to {config_path}")
        print("\nNext steps:")
        print("1. Add your wallet address to config.json")
        print("2. Add your private key to config.json (for live trading)")
        print("3. Run the bot: python src/main.py")

    except Exception as e:
        print(f"\n❌ Error saving to config: {e}")
        print(f"\nManually add this wallet to your config.json:")
        print(f'"target_wallet": "{wallet}"')


def main():
    """Main entry point"""
    print("\n" + "=" * 80)
    print("NOF1.AI TOP WALLET FETCHER")
    print("=" * 80)

    # Try to fetch automatically
    print("\nAttempting to fetch leaderboard automatically...")
    data = fetch_nof1_leaderboard()

    if data:
        try:
            traders = parse_leaderboard_data(data)
            display_leaderboard(traders)

            if traders:
                top_wallet = traders[0]['wallet']
                print(f"\n🏆 Top Performer: {traders[0]['name']}")
                print(f"   Wallet: {top_wallet}")
                print(f"   Return: +{traders[0]['return_pct']:.2f}%")

                # Ask to save
                response = input("\nSave this wallet to config.json? (y/n): ").strip().lower()
                if response == 'y':
                    save_to_config(top_wallet)
                return

        except Exception as e:
            print(f"Error parsing data: {e}")

    # Manual entry mode
    print("\nSwitching to manual entry mode...")
    wallet = manual_entry_mode()

    if wallet:
        response = input("\nSave this wallet to config.json? (y/n): ").strip().lower()
        if response == 'y':
            save_to_config(wallet)


if __name__ == '__main__':
    main()
