from typing import Dict, Any, List, Optional
from datetime import datetime, time
import yaml
from pathlib import Path

from .device import DeviceManager
from .weather import WeatherService, WeatherServiceError
from .logger import logger


class RuleEngine:
    """Rule engine for evaluating conditions and executing device actions."""
    
    def __init__(self, device_manager: DeviceManager, weather_service: Optional[WeatherService] = None):
        self.device_manager = device_manager
        self.weather_service = weather_service
        self.rules = []
    
    def load_rules(self, config_path: str):
        """Load rules from YAML configuration file.
        
        Args:
            config_path: Path to the YAML rules file
            
        Raises:
            FileNotFoundError: If config file doesn't exist
            yaml.YAMLError: If config file is invalid YAML
        """
        try:
            config_file = Path(config_path)
            if not config_file.exists():
                raise FileNotFoundError(f"Rules config file not found: {config_path}")
            
            logger.info(f"Loading rules from {config_path}")
            with open(config_file, 'r') as f:
                config_data = yaml.safe_load(f)
            
            if not isinstance(config_data, dict) or 'rules' not in config_data:
                raise ValueError("Invalid rules config: missing 'rules' section")
            
            self.rules = config_data['rules']
            logger.info(f"Loaded {len(self.rules)} rules from configuration")
            
        except yaml.YAMLError as e:
            logger.error(f"Failed to parse YAML config: {e}")
            raise
        except Exception as e:
            logger.error(f"Error loading rules: {e}")
            raise
    
    def evaluate_rules(self, context: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Evaluate all rules and return actions to execute.
        
        Args:
            context: Additional context data for rule evaluation
            
        Returns:
            List of actions to execute
        """
        if not self.rules:
            logger.warning("No rules loaded")
            return []
        
        current_time = datetime.now()
        actions = []
        
        # Build evaluation context
        eval_context = {
            'time': current_time.time(),
            'hour': current_time.hour,
            'minute': current_time.minute,
            'weekday': current_time.weekday(),  # 0=Monday, 6=Sunday
            'devices': {device.name: device.state for device in self.device_manager.devices.values()}
        }
        
        if context:
            eval_context.update(context)
        
        logger.debug(f"Evaluating {len(self.rules)} rules with context: {eval_context}")
        
        for i, rule in enumerate(self.rules):
            try:
                if self._evaluate_conditions(rule.get('conditions', []), eval_context):
                    rule_actions = rule.get('actions', [])
                    actions.extend(rule_actions)
                    logger.info(f"Rule {i+1} '{rule.get('name', 'unnamed')}' triggered - {len(rule_actions)} actions")
                    
            except Exception as e:
                logger.error(f"Error evaluating rule {i+1}: {e}")
                continue
        
        return actions
    
    def _evaluate_conditions(self, conditions: List[Dict[str, Any]], context: Dict[str, Any]) -> bool:
        """Evaluate a list of conditions.
        
        Args:
            conditions: List of condition dictionaries
            context: Evaluation context
            
        Returns:
            True if all conditions are met
        """
        if not conditions:
            return True
        
        for condition in conditions:
            if not self._evaluate_condition(condition, context):
                return False
        
        return True
    
    def _evaluate_condition(self, condition: Dict[str, Any], context: Dict[str, Any]) -> bool:
        """Evaluate a single condition.
        
        Args:
            condition: Condition dictionary
            context: Evaluation context
            
        Returns:
            True if condition is met
        """
        condition_type = condition.get('type')
        
        try:
            if condition_type == 'time':
                return self._evaluate_time_condition(condition, context)
            elif condition_type == 'device':
                return self._evaluate_device_condition(condition, context)
            elif condition_type == 'weather':
                return self._evaluate_weather_condition(condition, context)
            else:
                logger.warning(f"Unknown condition type: {condition_type}")
                return False
                
        except Exception as e:
            logger.error(f"Error evaluating {condition_type} condition: {e}")
            return False
    
    def _evaluate_time_condition(self, condition: Dict[str, Any], context: Dict[str, Any]) -> bool:
        """Evaluate time-based conditions."""
        current_time = context['time']
        
        if 'after' in condition:
            after_time = time.fromisoformat(condition['after'])
            if current_time < after_time:
                return False
        
        if 'before' in condition:
            before_time = time.fromisoformat(condition['before'])
            if current_time > before_time:
                return False
        
        if 'weekdays' in condition:
            allowed_weekdays = condition['weekdays']
            if context['weekday'] not in allowed_weekdays:
                return False
        
        return True
    
    def _evaluate_device_condition(self, condition: Dict[str, Any], context: Dict[str, Any]) -> bool:
        """Evaluate device state conditions."""
        device_name = condition.get('device')
        expected_state = condition.get('state')
        
        if not device_name or expected_state is None:
            logger.warning(f"Invalid device condition: {condition}")
            return False
        
        current_state = context['devices'].get(device_name)
        return current_state == expected_state
    
    def _evaluate_weather_condition(self, condition: Dict[str, Any], context: Dict[str, Any]) -> bool:
        """Evaluate weather-based conditions."""
        if not self.weather_service:
            logger.warning("Weather condition specified but no weather service configured")
            return False
        
        try:
            city = condition.get('city', 'London')  # Default city
            weather_data = self.weather_service.get_current_weather(city)
            
            # Check temperature condition
            if 'temperature' in condition:
                temp_condition = condition['temperature']
                current_temp = weather_data['main']['temp']
                
                if 'min' in temp_condition and current_temp < temp_condition['min']:
                    return False
                if 'max' in temp_condition and current_temp > temp_condition['max']:
                    return False
            
            # Check weather condition (rain, snow, etc.)
            if 'condition' in condition:
                weather_condition = weather_data['weather'][0]['main'].lower()
                expected_condition = condition['condition'].lower()
                if weather_condition != expected_condition:
                    return False
            
            return True
            
        except WeatherServiceError as e:
            logger.error(f"Weather service error in condition evaluation: {e}")
            return False
    
    def execute_actions(self, actions: List[Dict[str, Any]]) -> bool:
        """Execute a list of actions.
        
        Args:
            actions: List of action dictionaries
            
        Returns:
            True if all actions executed successfully
        """
        if not actions:
            return True
        
        success = True
        logger.info(f"Executing {len(actions)} actions")
        
        for action in actions:
            try:
                action_type = action.get('type')
                
                if action_type == 'device':
                    device_name = action.get('device')
                    new_state = action.get('state')
                    
                    if device_name and new_state is not None:
                        if self.device_manager.set_device_state(device_name, new_state):
                            logger.info(f"Set device '{device_name}' to state: {new_state}")
                        else:
                            logger.error(f"Failed to set device '{device_name}' to state: {new_state}")
                            success = False
                    else:
                        logger.error(f"Invalid device action: {action}")
                        success = False
                else:
                    logger.warning(f"Unknown action type: {action_type}")
                    success = False
                    
            except Exception as e:
                logger.error(f"Error executing action {action}: {e}")
                success = False
        
        return success
