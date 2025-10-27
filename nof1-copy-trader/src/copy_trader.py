"""
Copy Trader Bot
Main bot that monitors target wallet and copies trades
"""

import time
import logging
from typing import Dict, List, Optional
from hyperliquid_client import HyperliquidClient
from position_tracker import PositionTracker, PositionChange, Position

logger = logging.getLogger(__name__)


class CopyTrader:
    """Main copy trading bot"""

    def __init__(self, config: Dict):
        """
        Initialize copy trader

        Args:
            config: Configuration dictionary
        """
        self.config = config
        self.target_wallet = config['target_wallet']
        self.your_wallet = config['your_wallet_address']

        # Initialize Hyperliquid client
        self.client = HyperliquidClient(
            api_url=config.get('api_url'),
            testnet=config.get('testnet', False)
        )

        # Initialize exchange for trading (if not in dry run mode)
        if not config['copy_settings']['dry_run']:
            self.client.init_exchange(
                wallet_address=self.your_wallet,
                private_key=config['your_private_key']
            )

        # Initialize position trackers
        self.target_tracker = PositionTracker()
        self.your_tracker = PositionTracker()

        # Settings
        self.dry_run = config['copy_settings']['dry_run']
        self.position_multiplier = config['copy_settings']['position_size_multiplier']
        self.copy_leverage = config['copy_settings']['copy_leverage']
        self.max_leverage = config['copy_settings']['max_leverage']
        self.min_position_size = config['copy_settings']['min_position_size_usd']

        # Safety settings
        self.max_position_size = config['safety_settings']['max_position_size_usd']
        self.max_total_exposure = config['safety_settings']['max_total_exposure_usd']

        logger.info(f"Initialized CopyTrader")
        logger.info(f"  Target: {self.target_wallet}")
        logger.info(f"  Your wallet: {self.your_wallet}")
        logger.info(f"  Dry run: {self.dry_run}")

    def start(self, poll_interval: int = 10):
        """
        Start the copy trading bot

        Args:
            poll_interval: Seconds between polling for changes
        """
        logger.info("=" * 80)
        logger.info("STARTING COPY TRADER BOT")
        logger.info("=" * 80)

        # Initial position fetch
        logger.info("Fetching initial positions...")
        target_positions = self.client.get_open_positions(self.target_wallet)
        your_positions = self.client.get_open_positions(self.your_wallet)

        self.target_tracker.update_positions(target_positions)
        self.your_tracker.update_positions(your_positions)

        logger.info(f"Target wallet has {len(target_positions)} open positions")
        logger.info(f"Your wallet has {len(your_positions)} open positions")

        # Main monitoring loop
        try:
            iteration = 0
            while True:
                iteration += 1
                logger.info(f"\n{'=' * 80}")
                logger.info(f"Iteration {iteration} - Checking for changes...")
                logger.info(f"{'=' * 80}")

                try:
                    # Fetch target wallet positions
                    target_positions = self.client.get_open_positions(self.target_wallet)
                    changes = self.target_tracker.update_positions(target_positions)

                    if changes:
                        logger.info(f"Detected {len(changes)} changes in target wallet")
                        self._process_changes(changes)
                    else:
                        logger.info("No changes detected")

                    # Update your positions for tracking
                    your_positions = self.client.get_open_positions(self.your_wallet)
                    self.your_tracker.update_positions(your_positions)

                    # Display summary
                    self._display_summary()

                except Exception as e:
                    logger.error(f"Error in monitoring loop: {e}", exc_info=True)

                # Wait before next poll
                time.sleep(poll_interval)

        except KeyboardInterrupt:
            logger.info("\n\nStopping bot (Ctrl+C received)...")
            logger.info("=" * 80)

    def _process_changes(self, changes: List[PositionChange]):
        """
        Process detected position changes and copy them

        Args:
            changes: List of position changes to process
        """
        for change in changes:
            logger.info(f"\n{'─' * 60}")
            logger.info(f"Processing: {change.action} {change.coin}")
            logger.info(f"{'─' * 60}")

            try:
                if change.action == 'OPENED':
                    self._copy_open_position(change.new_position)

                elif change.action == 'CLOSED':
                    self._copy_close_position(change.old_position)

                elif change.action == 'INCREASED':
                    self._copy_increase_position(change.new_position, change.size_change)

                elif change.action == 'DECREASED':
                    self._copy_decrease_position(change.new_position, change.size_change)

                elif change.action == 'REVERSED':
                    self._copy_reverse_position(change.old_position, change.new_position)

            except Exception as e:
                logger.error(f"Error processing change: {e}", exc_info=True)

    def _copy_open_position(self, position: Position):
        """
        Copy a newly opened position

        Args:
            position: Position to copy
        """
        logger.info(f"Copying NEW position: {position.coin}")
        logger.info(f"  Size: {position.size}")
        logger.info(f"  Leverage: {position.leverage}x")
        logger.info(f"  Entry: ${position.entry_price}")

        # Calculate position size for copying
        copy_size = abs(position.size) * self.position_multiplier

        # Calculate position value
        position_value_usd = copy_size * position.entry_price

        # Safety checks
        if not self._safety_check(position_value_usd):
            return

        if position_value_usd < self.min_position_size:
            logger.warning(f"Position too small (${position_value_usd:.2f} < ${self.min_position_size}), skipping")
            return

        is_buy = position.size > 0

        if self.dry_run:
            logger.info(f"[DRY RUN] Would open {position.coin}: size={copy_size}, buy={is_buy}, leverage={position.leverage}x")
            return

        # Set leverage if copying leverage
        if self.copy_leverage:
            leverage = min(int(position.leverage), self.max_leverage)
            logger.info(f"Setting leverage to {leverage}x")
            self.client.modify_leverage(position.coin, leverage)

        # Place market order
        logger.info(f"Placing market order: {position.coin} size={copy_size} buy={is_buy}")
        result = self.client.place_market_order(position.coin, copy_size, is_buy)

        if result:
            logger.info(f"✓ Successfully copied position: {result}")
        else:
            logger.error(f"✗ Failed to copy position")

    def _copy_close_position(self, position: Position):
        """
        Copy closing a position

        Args:
            position: Position that was closed
        """
        logger.info(f"Copying CLOSE position: {position.coin}")

        # Check if we have this position
        your_position = self.your_tracker.get_position(position.coin)
        if not your_position:
            logger.warning(f"You don't have a position in {position.coin} to close")
            return

        logger.info(f"  Your position size: {your_position.size}")

        if self.dry_run:
            logger.info(f"[DRY RUN] Would close {position.coin} position: size={your_position.size}")
            return

        # Close position
        logger.info(f"Closing position: {position.coin}")
        result = self.client.close_position(position.coin, your_position.size)

        if result:
            logger.info(f"✓ Successfully closed position: {result}")
        else:
            logger.error(f"✗ Failed to close position")

    def _copy_increase_position(self, position: Position, size_change: float):
        """
        Copy increasing a position

        Args:
            position: Updated position
            size_change: Change in size
        """
        logger.info(f"Copying INCREASE position: {position.coin}")
        logger.info(f"  Size change: {size_change}")

        copy_size = abs(size_change) * self.position_multiplier
        position_value_usd = copy_size * position.entry_price

        if not self._safety_check(position_value_usd):
            return

        is_buy = size_change > 0

        if self.dry_run:
            logger.info(f"[DRY RUN] Would increase {position.coin}: size={copy_size}, buy={is_buy}")
            return

        logger.info(f"Increasing position: {position.coin} size={copy_size}")
        result = self.client.place_market_order(position.coin, copy_size, is_buy)

        if result:
            logger.info(f"✓ Successfully increased position: {result}")
        else:
            logger.error(f"✗ Failed to increase position")

    def _copy_decrease_position(self, position: Position, size_change: float):
        """
        Copy decreasing a position

        Args:
            position: Updated position
            size_change: Change in size (negative)
        """
        logger.info(f"Copying DECREASE position: {position.coin}")
        logger.info(f"  Size change: {size_change}")

        copy_size = abs(size_change) * self.position_multiplier
        is_buy = size_change < 0  # To decrease a long, we sell (is_buy=False), to decrease short, we buy

        if self.dry_run:
            logger.info(f"[DRY RUN] Would decrease {position.coin}: size={copy_size}, reduce_only=True")
            return

        logger.info(f"Decreasing position: {position.coin} size={copy_size}")
        result = self.client.place_market_order(position.coin, copy_size, is_buy, reduce_only=True)

        if result:
            logger.info(f"✓ Successfully decreased position: {result}")
        else:
            logger.error(f"✗ Failed to decrease position")

    def _copy_reverse_position(self, old_position: Position, new_position: Position):
        """
        Copy reversing a position (long to short or vice versa)

        Args:
            old_position: Old position
            new_position: New position
        """
        logger.info(f"Copying REVERSE position: {old_position.coin}")
        logger.info(f"  Old size: {old_position.size}")
        logger.info(f"  New size: {new_position.size}")

        # First close the old position
        self._copy_close_position(old_position)

        # Then open the new position
        time.sleep(1)  # Brief delay
        self._copy_open_position(new_position)

    def _safety_check(self, position_value_usd: float) -> bool:
        """
        Perform safety checks before placing order

        Args:
            position_value_usd: USD value of position

        Returns:
            True if safe to proceed
        """
        # Check max position size
        if position_value_usd > self.max_position_size:
            logger.warning(f"Position too large (${position_value_usd:.2f} > ${self.max_position_size}), BLOCKED")
            return False

        # Check total exposure
        your_balance = self.client.get_account_balance(self.your_wallet)
        total_exposure = sum(
            abs(pos.position_value) for pos in self.your_tracker.get_current_positions().values()
        )

        if total_exposure + position_value_usd > self.max_total_exposure:
            logger.warning(
                f"Total exposure too high (${total_exposure + position_value_usd:.2f} > ${self.max_total_exposure}), BLOCKED"
            )
            return False

        return True

    def _display_summary(self):
        """Display current status summary"""
        target_positions = self.target_tracker.get_current_positions()
        your_positions = self.your_tracker.get_current_positions()

        logger.info(f"\n{'─' * 60}")
        logger.info("CURRENT POSITIONS SUMMARY")
        logger.info(f"{'─' * 60}")

        logger.info(f"\nTarget Wallet ({self.target_wallet[:10]}...):")
        if target_positions:
            for coin, pos in target_positions.items():
                direction = "LONG" if pos.size > 0 else "SHORT"
                logger.info(f"  {coin}: {direction} {abs(pos.size)} @ ${pos.entry_price:.2f} ({pos.leverage}x)")
        else:
            logger.info("  No open positions")

        logger.info(f"\nYour Wallet ({self.your_wallet[:10]}...):")
        if your_positions:
            for coin, pos in your_positions.items():
                direction = "LONG" if pos.size > 0 else "SHORT"
                pnl_str = f"PnL: ${pos.unrealized_pnl:.2f}"
                logger.info(f"  {coin}: {direction} {abs(pos.size)} @ ${pos.entry_price:.2f} ({pos.leverage}x) | {pnl_str}")
        else:
            logger.info("  No open positions")

        # Account value
        your_balance = self.client.get_account_balance(self.your_wallet)
        logger.info(f"\nAccount Value: ${your_balance:.2f}")
