"""
Smart Home Scheduler

Automate smart home devices based on schedules, sensors, and external data sources.
"""

__version__ = "0.1.0"
__author__ = "Smart Home Scheduler Contributors"
__description__ = "Automate smart home devices based on schedules, sensors, and external data sources"

from .scheduler import SmartHomeScheduler
from .config import Config, Rule, Device, Trigger, Action
from .sensors import SensorManager
from .api_clients import WeatherClient, EnergyPriceClient

__all__ = [
    "SmartHomeScheduler",
    "Config",
    "Rule",
    "Device",
    "Trigger",
    "Action",
    "SensorManager",
    "WeatherClient",
    "EnergyPriceClient",
]