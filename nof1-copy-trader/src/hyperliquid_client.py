"""
Hyperliquid API Client
Handles all interactions with Hyperliquid API for monitoring and trading
"""

import time
from typing import Dict, List, Optional, Any
from hyperliquid.info import Info
from hyperliquid.exchange import Exchange
from hyperliquid.utils import constants
import logging

logger = logging.getLogger(__name__)


class HyperliquidClient:
    """Client for interacting with Hyperliquid API"""

    def __init__(self, api_url: str = None, testnet: bool = False):
        """
        Initialize Hyperliquid client

        Args:
            api_url: Custom API URL (optional)
            testnet: Use testnet instead of mainnet
        """
        if api_url is None:
            api_url = constants.TESTNET_API_URL if testnet else constants.MAINNET_API_URL

        self.api_url = api_url
        self.info = Info(api_url, skip_ws=True)
        self.exchange = None  # Will be initialized with private key
        logger.info(f"Initialized Hyperliquid client with URL: {api_url}")

    def init_exchange(self, wallet_address: str, private_key: str):
        """
        Initialize exchange client for trading

        Args:
            wallet_address: Your wallet address
            private_key: Your private key for signing transactions
        """
        try:
            self.exchange = Exchange(
                wallet_address=wallet_address,
                private_key=private_key,
                base_url=self.api_url
            )
            logger.info(f"Exchange initialized for wallet: {wallet_address}")
        except Exception as e:
            logger.error(f"Failed to initialize exchange: {e}")
            raise

    def get_user_state(self, wallet_address: str) -> Dict[str, Any]:
        """
        Get current state for a wallet address

        Args:
            wallet_address: Wallet address to query

        Returns:
            Dictionary containing user state including positions, balance, etc.
        """
        try:
            state = self.info.user_state(wallet_address)
            return state
        except Exception as e:
            logger.error(f"Error fetching user state for {wallet_address}: {e}")
            return {}

    def get_open_positions(self, wallet_address: str) -> List[Dict[str, Any]]:
        """
        Get all open positions for a wallet

        Args:
            wallet_address: Wallet address to query

        Returns:
            List of position dictionaries
        """
        try:
            state = self.get_user_state(wallet_address)
            if not state or 'assetPositions' not in state:
                return []

            positions = []
            for pos in state.get('assetPositions', []):
                position_data = pos.get('position', {})
                if position_data and float(position_data.get('szi', 0)) != 0:
                    positions.append({
                        'coin': position_data.get('coin'),
                        'size': float(position_data.get('szi', 0)),
                        'entry_price': float(position_data.get('entryPx', 0)),
                        'unrealized_pnl': float(position_data.get('unrealizedPnl', 0)),
                        'leverage': float(position_data.get('leverage', {}).get('value', 1)),
                        'liquidation_price': float(position_data.get('liquidationPx', 0)),
                        'margin_used': float(position_data.get('marginUsed', 0)),
                        'position_value': float(position_data.get('positionValue', 0)),
                    })

            logger.info(f"Found {len(positions)} open positions for {wallet_address}")
            return positions

        except Exception as e:
            logger.error(f"Error fetching positions for {wallet_address}: {e}")
            return []

    def get_account_balance(self, wallet_address: str) -> float:
        """
        Get account balance

        Args:
            wallet_address: Wallet address to query

        Returns:
            Account balance in USD
        """
        try:
            state = self.get_user_state(wallet_address)
            if not state or 'marginSummary' not in state:
                return 0.0

            balance = float(state['marginSummary'].get('accountValue', 0))
            return balance

        except Exception as e:
            logger.error(f"Error fetching balance for {wallet_address}: {e}")
            return 0.0

    def place_market_order(
        self,
        coin: str,
        size: float,
        is_buy: bool,
        reduce_only: bool = False
    ) -> Optional[Dict]:
        """
        Place a market order

        Args:
            coin: Asset symbol (e.g., 'BTC', 'ETH')
            size: Order size (positive number)
            is_buy: True for long, False for short
            reduce_only: If True, only reduce existing position

        Returns:
            Order response or None if failed
        """
        if not self.exchange:
            logger.error("Exchange not initialized. Call init_exchange() first.")
            return None

        try:
            # Hyperliquid uses signed size: positive for long, negative for short
            signed_size = size if is_buy else -size

            order = {
                "coin": coin,
                "is_buy": is_buy,
                "sz": size,
                "limit_px": None,  # Market order
                "order_type": {"limit": {"tif": "Ioc"}},
                "reduce_only": reduce_only
            }

            logger.info(f"Placing market order: {coin} size={signed_size} buy={is_buy}")
            response = self.exchange.market_open(coin, is_buy, size, None, reduce_only)

            logger.info(f"Order response: {response}")
            return response

        except Exception as e:
            logger.error(f"Error placing market order: {e}")
            return None

    def modify_leverage(self, coin: str, leverage: int, is_cross: bool = True) -> bool:
        """
        Modify leverage for a specific asset

        Args:
            coin: Asset symbol
            leverage: Leverage value (1-50)
            is_cross: True for cross margin, False for isolated

        Returns:
            True if successful
        """
        if not self.exchange:
            logger.error("Exchange not initialized")
            return False

        try:
            response = self.exchange.update_leverage(leverage, coin, is_cross)
            logger.info(f"Updated leverage for {coin} to {leverage}x: {response}")
            return True
        except Exception as e:
            logger.error(f"Error modifying leverage: {e}")
            return False

    def close_position(self, coin: str, size: float) -> Optional[Dict]:
        """
        Close an existing position

        Args:
            coin: Asset symbol
            size: Position size to close (positive for long, negative for short)

        Returns:
            Order response or None if failed
        """
        # To close a long, we sell (is_buy=False)
        # To close a short, we buy (is_buy=True)
        is_buy = size < 0  # If size is negative (short), we buy to close
        abs_size = abs(size)

        return self.place_market_order(coin, abs_size, is_buy, reduce_only=True)

    def get_all_assets(self) -> List[Dict[str, Any]]:
        """
        Get all available trading assets

        Returns:
            List of asset information
        """
        try:
            meta = self.info.meta()
            return meta.get('universe', [])
        except Exception as e:
            logger.error(f"Error fetching assets: {e}")
            return []
