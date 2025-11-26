from typing import Any, Dict, List, Optional
from pathlib import Path
import yaml
import logging

logger = logging.getLogger(__name__)


class ConfigError(Exception):
    """Exception raised for configuration errors."""
    pass


class Config:
    """Configuration manager for the smart home scheduler."""
    
    def __init__(self, config_path: Optional[Path] = None):
        self.config_path = config_path or Path("config.yaml")
        self._config: Dict[str, Any] = {}
        self._load_defaults()
    
    def _load_defaults(self) -> None:
        """Load default configuration values."""
        self._config = {
            "scheduler": {
                "check_interval": 60,  # seconds
                "timezone": "UTC"
            },
            "devices": [],
            "rules": [],
            "integrations": {
                "weather": {
                    "enabled": False,
                    "api_key": None,
                    "location": None
                },
                "energy": {
                    "enabled": False,
                    "api_key": None,
                    "provider": None
                },
                "sensors": {
                    "enabled": False,
                    "mqtt_broker": None,
                    "mqtt_port": 1883
                }
            },
            "logging": {
                "level": "INFO",
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            }
        }
    
    def load(self) -> None:
        """Load configuration from file."""
        try:
            if self.config_path.exists():
                with open(self.config_path, 'r') as f:
                    file_config = yaml.safe_load(f) or {}
                self._merge_config(file_config)
                logger.info(f"Loaded configuration from {self.config_path}")
            else:
                logger.info(f"Config file {self.config_path} not found, using defaults")
        except Exception as e:
            raise ConfigError(f"Failed to load config: {e}")
    
    def save(self) -> None:
        """Save current configuration to file."""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, 'w') as f:
                yaml.dump(self._config, f, default_flow_style=False, indent=2)
            logger.info(f"Saved configuration to {self.config_path}")
        except Exception as e:
            raise ConfigError(f"Failed to save config: {e}")
    
    def _merge_config(self, new_config: Dict[str, Any]) -> None:
        """Recursively merge new configuration with existing."""
        for key, value in new_config.items():
            if key in self._config and isinstance(self._config[key], dict) and isinstance(value, dict):
                self._merge_dict(self._config[key], value)
            else:
                self._config[key] = value
    
    def _merge_dict(self, base: Dict[str, Any], update: Dict[str, Any]) -> None:
        """Recursively merge dictionaries."""
        for key, value in update.items():
            if key in base and isinstance(base[key], dict) and isinstance(value, dict):
                self._merge_dict(base[key], value)
            else:
                base[key] = value
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value using dot notation."""
        keys = key.split('.')
        value = self._config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    def set(self, key: str, value: Any) -> None:
        """Set a configuration value using dot notation."""
        keys = key.split('.')
        config = self._config
        
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        
        config[keys[-1]] = value
    
    def get_devices(self) -> List[Dict[str, Any]]:
        """Get device configurations."""
        return self.get("devices", [])
    
    def get_rules(self) -> List[Dict[str, Any]]:
        """Get rule configurations."""
        return self.get("rules", [])
    
    def is_integration_enabled(self, integration: str) -> bool:
        """Check if an integration is enabled."""
        return self.get(f"integrations.{integration}.enabled", False)
    
    @property
    def raw_config(self) -> Dict[str, Any]:
        """Get the raw configuration dictionary."""
        return self._config.copy()
