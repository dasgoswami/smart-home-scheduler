from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class DeviceState(Enum):
    """Possible states for a smart home device."""
    ON = "on"
    OFF = "off"
    UNKNOWN = "unknown"


class DeviceType(Enum):
    """Supported device types."""
    LIGHT = "light"
    SWITCH = "switch"
    THERMOSTAT = "thermostat"
    SENSOR = "sensor"


@dataclass
class DeviceInfo:
    """Information about a smart home device."""
    id: str
    name: str
    device_type: DeviceType
    location: str
    metadata: Optional[Dict[str, Any]] = None


class Device(ABC):
    """Base class for all smart home devices."""
    
    def __init__(self, info: DeviceInfo):
        self.info = info
        self._state = DeviceState.UNKNOWN
        self._attributes: Dict[str, Any] = {}
    
    @property
    def id(self) -> str:
        return self.info.id
    
    @property
    def name(self) -> str:
        return self.info.name
    
    @property
    def state(self) -> DeviceState:
        return self._state
    
    @property
    def attributes(self) -> Dict[str, Any]:
        return self._attributes.copy()
    
    @abstractmethod
    async def turn_on(self) -> bool:
        """Turn the device on."""
        pass
    
    @abstractmethod
    async def turn_off(self) -> bool:
        """Turn the device off."""
        pass
    
    @abstractmethod
    async def get_status(self) -> Dict[str, Any]:
        """Get current device status."""
        pass
    
    def __str__(self) -> str:
        return f"{self.info.device_type.value}:{self.name}({self.id})"


class DeviceManager:
    """Manages collection of smart home devices."""
    
    def __init__(self):
        self._devices: Dict[str, Device] = {}
    
    def add_device(self, device: Device) -> None:
        """Add a device to the manager."""
        self._devices[device.id] = device
        logger.info(f"Added device: {device}")
    
    def remove_device(self, device_id: str) -> None:
        """Remove a device from the manager."""
        if device_id in self._devices:
            device = self._devices.pop(device_id)
            logger.info(f"Removed device: {device}")
    
    def get_device(self, device_id: str) -> Optional[Device]:
        """Get a device by ID."""
        return self._devices.get(device_id)
    
    def get_devices_by_type(self, device_type: DeviceType) -> List[Device]:
        """Get all devices of a specific type."""
        return [device for device in self._devices.values() 
                if device.info.device_type == device_type]
    
    def get_devices_by_location(self, location: str) -> List[Device]:
        """Get all devices in a specific location."""
        return [device for device in self._devices.values() 
                if device.info.location == location]
    
    def get_all_devices(self) -> List[Device]:
        """Get all managed devices."""
        return list(self._devices.values())
    
    async def refresh_all_status(self) -> None:
        """Refresh status for all devices."""
        for device in self._devices.values():
            try:
                await device.get_status()
            except Exception as e:
                logger.error(f"Failed to refresh status for {device}: {e}")
