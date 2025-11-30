"""Device management and control module."""

import logging
from typing import Dict, Any, Optional, Union
from datetime import datetime

logger = logging.getLogger(__name__)


class DeviceError(Exception):
    """Custom exception for device-related errors."""
    pass


class Device:
    """Base class for smart home devices."""
    
    def __init__(self, device_id: str, name: str, device_type: str):
        self.id = device_id
        self.name = name
        self.device_type = device_type
        self._state: Dict[str, Any] = {}
        self._last_update: Optional[datetime] = None
        self._available = True
        
    def get_state(self, attribute: str = None) -> Union[Dict[str, Any], Any]:
        """Get device state or specific attribute."""
        if not self._available:
            logger.warning(f"Device {self.name} ({self.id}) is not available")
            return None if attribute else {}
            
        if attribute:
            return self._state.get(attribute)
        return self._state.copy()
    
    def set_state(self, **kwargs) -> bool:
        """Set device state attributes."""
        if not self._available:
            logger.error(f"Cannot set state for unavailable device {self.name} ({self.id})")
            return False
            
        try:
            for key, value in kwargs.items():
                self._state[key] = value
            self._last_update = datetime.now()
            logger.info(f"Updated {self.name} state: {kwargs}")
            return True
        except Exception as e:
            logger.error(f"Failed to update {self.name} state: {e}")
            return False
    
    def is_available(self) -> bool:
        """Check if device is available."""
        return self._available
    
    def set_availability(self, available: bool):
        """Set device availability status."""
        if self._available != available:
            self._available = available
            status = "available" if available else "unavailable"
            logger.info(f"Device {self.name} ({self.id}) is now {status}")


class Light(Device):
    """Light device class."""
    
    def __init__(self, device_id: str, name: str):
        super().__init__(device_id, name, "light")
        self._state = {
            "on": False,
            "brightness": 0,
            "color_temp": 4000
        }
    
    def turn_on(self, brightness: int = 100, color_temp: int = None) -> bool:
        """Turn on the light with optional brightness and color temperature."""
        if not self._available:
            logger.error(f"Cannot turn on unavailable light {self.name}")
            return False
            
        state_update = {"on": True, "brightness": max(1, min(100, brightness))}
        if color_temp:
            state_update["color_temp"] = max(2000, min(6500, color_temp))
            
        return self.set_state(**state_update)
    
    def turn_off(self) -> bool:
        """Turn off the light."""
        return self.set_state(on=False, brightness=0)
    
    def is_on(self) -> bool:
        """Check if light is on."""
        return self.get_state("on") or False


class Thermostat(Device):
    """Thermostat device class."""
    
    def __init__(self, device_id: str, name: str):
        super().__init__(device_id, name, "thermostat")
        self._state = {
            "temperature": 21.0,
            "target_temperature": 21.0,
            "mode": "off",
            "hvac_action": "idle"
        }
    
    def set_temperature(self, temperature: float) -> bool:
        """Set target temperature."""
        if not self._available:
            logger.error(f"Cannot set temperature for unavailable thermostat {self.name}")
            return False
            
        # Validate temperature range
        if not (10 <= temperature <= 35):
            logger.error(f"Temperature {temperature}°C is out of valid range (10-35°C)")
            return False
            
        return self.set_state(target_temperature=temperature)
    
    def set_mode(self, mode: str) -> bool:
        """Set thermostat mode."""
        valid_modes = ["off", "heat", "cool", "auto"]
        if mode not in valid_modes:
            logger.error(f"Invalid thermostat mode: {mode}. Valid modes: {valid_modes}")
            return False
            
        return self.set_state(mode=mode)


class DeviceManager:
    """Manages collection of devices."""
    
    def __init__(self):
        self._devices: Dict[str, Device] = {}
        
    def add_device(self, device: Device):
        """Add a device to the manager."""
        if device.id in self._devices:
            logger.warning(f"Device {device.id} already exists, replacing")
        self._devices[device.id] = device
        logger.info(f"Added device: {device.name} ({device.id})")
        
    def get_device(self, device_id: str) -> Optional[Device]:
        """Get device by ID."""
        device = self._devices.get(device_id)
        if not device:
            logger.error(f"Device not found: {device_id}")
        return device
        
    def remove_device(self, device_id: str) -> bool:
        """Remove device by ID."""
        if device_id in self._devices:
            device = self._devices.pop(device_id)
            logger.info(f"Removed device: {device.name} ({device.id})")
            return True
        logger.error(f"Cannot remove non-existent device: {device_id}")
        return False
        
    def list_devices(self) -> Dict[str, Device]:
        """List all devices."""
        return self._devices.copy()
        
    def get_devices_by_type(self, device_type: str) -> Dict[str, Device]:
        """Get devices filtered by type."""
        return {id: device for id, device in self._devices.items() 
                if device.device_type == device_type}
