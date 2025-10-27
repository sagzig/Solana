"""
Main Entry Point for Copy Trader Bot
"""

import json
import logging
import sys
import os
from pathlib import Path
from copy_trader import CopyTrader


def setup_logging():
    """Setup logging configuration"""
    log_dir = Path(__file__).parent.parent / 'logs'
    log_dir.mkdir(exist_ok=True)

    # Create formatter
    formatter = logging.Formatter(
        '%(asctime)s | %(levelname)-8s | %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    # File handler
    file_handler = logging.FileHandler(log_dir / 'copy_trader.log')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)


def load_config(config_path: str = None) -> dict:
    """
    Load configuration from JSON file

    Args:
        config_path: Path to config file (default: config/config.json)

    Returns:
        Configuration dictionary
    """
    if config_path is None:
        config_path = Path(__file__).parent.parent / 'config' / 'config.json'
    else:
        config_path = Path(config_path)

    if not config_path.exists():
        raise FileNotFoundError(
            f"Config file not found: {config_path}\n"
            f"Please copy config/config.example.json to config/config.json and fill in your details."
        )

    with open(config_path, 'r') as f:
        config = json.load(f)

    # Validate required fields
    required_fields = ['target_wallet', 'your_wallet_address']
    for field in required_fields:
        if not config.get(field) or 'PASTE' in config.get(field, '').upper() or 'YOUR' in config.get(field, '').upper():
            raise ValueError(
                f"Please set '{field}' in config.json. "
                f"Copy config.example.json to config.json and fill in your details."
            )

    # Validate private key if not in dry run mode
    if not config['copy_settings'].get('dry_run', True):
        if not config.get('your_private_key') or 'YOUR' in config.get('your_private_key', '').upper():
            raise ValueError(
                "Private key is required when dry_run is False. "
                "Please set 'your_private_key' in config.json or enable dry_run mode."
            )

    return config


def main():
    """Main entry point"""
    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)

    try:
        # Load configuration
        logger.info("Loading configuration...")
        config = load_config()

        # Display startup info
        logger.info("\n" + "=" * 80)
        logger.info("NOF1.AI COPY TRADER BOT")
        logger.info("=" * 80)
        logger.info(f"Target wallet: {config['target_wallet']}")
        logger.info(f"Your wallet: {config['your_wallet_address']}")
        logger.info(f"Mode: {'DRY RUN' if config['copy_settings']['dry_run'] else 'LIVE TRADING'}")
        logger.info(f"Poll interval: {config['poll_interval_seconds']}s")
        logger.info(f"Position multiplier: {config['copy_settings']['position_size_multiplier']}x")
        logger.info(f"Copy leverage: {config['copy_settings']['copy_leverage']}")
        logger.info(f"Max position size: ${config['safety_settings']['max_position_size_usd']}")
        logger.info(f"Max total exposure: ${config['safety_settings']['max_total_exposure_usd']}")
        logger.info("=" * 80 + "\n")

        if config['copy_settings']['dry_run']:
            logger.warning("⚠️  DRY RUN MODE - No actual trades will be placed")
        else:
            logger.warning("🔴 LIVE TRADING MODE - Real trades will be placed!")
            response = input("Type 'YES' to confirm you want to proceed: ")
            if response != 'YES':
                logger.info("Exiting...")
                return

        # Initialize and start bot
        bot = CopyTrader(config)
        bot.start(poll_interval=config['poll_interval_seconds'])

    except FileNotFoundError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)
    except KeyboardInterrupt:
        logger.info("\nBot stopped by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
