#!/usr/bin/env python3
"""
Main entry point for Smart Home Scheduler CLI.
"""

import asyncio
import sys
from pathlib import Path
from typing import Optional

import click
from loguru import logger

from .scheduler import SmartHomeScheduler
from .config import Config


@click.command()
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True, path_type=Path),
    required=True,
    help="Path to YAML configuration file"
)
@click.option(
    "--debug",
    is_flag=True,
    help="Enable debug logging"
)
@click.option(
    "--validate-config",
    "validate_only",
    is_flag=True,
    help="Validate configuration file and exit"
)
def main(
    config: Path,
    debug: bool,
    validate_only: bool
) -> None:
    """Smart Home Scheduler - Automate devices with intelligent rules."""
    
    # Configure logging
    log_level = "DEBUG" if debug else "INFO"
    logger.remove()
    logger.add(
        sys.stderr,
        level=log_level,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
    )
    
    try:
        # Load and validate configuration
        logger.info(f"Loading configuration from {config}")
        app_config = Config.from_yaml(config)
        logger.info(f"Configuration loaded successfully with {len(app_config.rules)} rules")
        
        if validate_only:
            logger.info("Configuration validation passed")
            return
        
        # Start the scheduler
        logger.info("Starting Smart Home Scheduler")
        scheduler = SmartHomeScheduler(app_config)
        
        # Run the scheduler
        asyncio.run(scheduler.run())
        
    except FileNotFoundError:
        logger.error(f"Configuration file not found: {config}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Error: {e}")
        if debug:
            logger.exception("Detailed error information:")
        sys.exit(1)


if __name__ == "__main__":
    main()