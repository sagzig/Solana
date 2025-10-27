"""
Position Tracker
Monitors target wallet positions and detects changes
"""

import logging
from typing import Dict, List, Set, Tuple, Optional
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class Position:
    """Represents a trading position"""
    coin: str
    size: float
    entry_price: float
    leverage: float
    unrealized_pnl: float = 0.0
    liquidation_price: float = 0.0
    margin_used: float = 0.0
    position_value: float = 0.0

    def __hash__(self):
        return hash(self.coin)

    def __eq__(self, other):
        if not isinstance(other, Position):
            return False
        return self.coin == other.coin


@dataclass
class PositionChange:
    """Represents a change in position"""
    action: str  # 'OPENED', 'CLOSED', 'INCREASED', 'DECREASED', 'REVERSED'
    coin: str
    old_position: Optional[Position] = None
    new_position: Optional[Position] = None
    size_change: float = 0.0


class PositionTracker:
    """Tracks positions for a wallet and detects changes"""

    def __init__(self):
        self.current_positions: Dict[str, Position] = {}
        self.previous_positions: Dict[str, Position] = {}

    def update_positions(self, positions_data: List[Dict]) -> List[PositionChange]:
        """
        Update tracked positions and detect changes

        Args:
            positions_data: List of position dictionaries from API

        Returns:
            List of detected position changes
        """
        # Store current positions as previous
        self.previous_positions = self.current_positions.copy()

        # Parse new positions
        new_positions = {}
        for pos_data in positions_data:
            position = Position(
                coin=pos_data['coin'],
                size=pos_data['size'],
                entry_price=pos_data['entry_price'],
                leverage=pos_data['leverage'],
                unrealized_pnl=pos_data.get('unrealized_pnl', 0),
                liquidation_price=pos_data.get('liquidation_price', 0),
                margin_used=pos_data.get('margin_used', 0),
                position_value=pos_data.get('position_value', 0)
            )
            new_positions[position.coin] = position

        self.current_positions = new_positions

        # Detect changes
        changes = self._detect_changes()

        if changes:
            logger.info(f"Detected {len(changes)} position changes")
            for change in changes:
                logger.info(f"  {change.action}: {change.coin} (size change: {change.size_change})")

        return changes

    def _detect_changes(self) -> List[PositionChange]:
        """
        Detect changes between previous and current positions

        Returns:
            List of position changes
        """
        changes = []

        # Get all coins that appear in either previous or current positions
        all_coins = set(self.previous_positions.keys()) | set(self.current_positions.keys())

        for coin in all_coins:
            old_pos = self.previous_positions.get(coin)
            new_pos = self.current_positions.get(coin)

            # New position opened
            if new_pos and not old_pos:
                changes.append(PositionChange(
                    action='OPENED',
                    coin=coin,
                    new_position=new_pos,
                    size_change=new_pos.size
                ))

            # Position closed
            elif old_pos and not new_pos:
                changes.append(PositionChange(
                    action='CLOSED',
                    coin=coin,
                    old_position=old_pos,
                    size_change=-old_pos.size
                ))

            # Position modified
            elif old_pos and new_pos:
                # Check if position was reversed (long to short or vice versa)
                if (old_pos.size > 0 and new_pos.size < 0) or (old_pos.size < 0 and new_pos.size > 0):
                    changes.append(PositionChange(
                        action='REVERSED',
                        coin=coin,
                        old_position=old_pos,
                        new_position=new_pos,
                        size_change=new_pos.size - old_pos.size
                    ))

                # Check if size changed significantly (more than 1% difference)
                elif abs(new_pos.size - old_pos.size) / abs(old_pos.size) > 0.01:
                    size_change = new_pos.size - old_pos.size

                    if abs(new_pos.size) > abs(old_pos.size):
                        action = 'INCREASED'
                    else:
                        action = 'DECREASED'

                    changes.append(PositionChange(
                        action=action,
                        coin=coin,
                        old_position=old_pos,
                        new_position=new_pos,
                        size_change=size_change
                    ))

        return changes

    def get_current_positions(self) -> Dict[str, Position]:
        """Get current tracked positions"""
        return self.current_positions.copy()

    def has_position(self, coin: str) -> bool:
        """Check if currently has a position in coin"""
        return coin in self.current_positions

    def get_position(self, coin: str) -> Optional[Position]:
        """Get specific position by coin"""
        return self.current_positions.get(coin)
