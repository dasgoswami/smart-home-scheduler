"""Rule engine for device automation."""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, time
from dataclasses import dataclass

from .device import DeviceManager, Device

logger = logging.getLogger(__name__)


@dataclass
class Condition:
    """Represents a rule condition."""
    type: str  # 'time', 'device_state', 'sensor', 'weather'
    parameters: Dict[str, Any]
    
    def evaluate(self, context: Dict[str, Any]) -> bool:
        """Evaluate the condition against current context."""
        try:
            if self.type == "time":
                return self._evaluate_time_condition()
            elif self.type == "device_state":
                return self._evaluate_device_condition(context.get("devices"))
            elif self.type == "sensor":
                return self._evaluate_sensor_condition(context.get("sensors", {}))
            else:
                logger.warning(f"Unknown condition type: {self.type}")
                return False
        except Exception as e:
            logger.error(f"Error evaluating condition {self.type}: {e}")
            return False
    
    def _evaluate_time_condition(self) -> bool:
        """Evaluate time-based condition."""
        now = datetime.now()
        
        if "time_range" in self.parameters:
            start_str, end_str = self.parameters["time_range"]
            try:
                start_time = datetime.strptime(start_str, "%H:%M").time()
                end_time = datetime.strptime(end_str, "%H:%M").time()
                current_time = now.time()
                
                if start_time <= end_time:
                    return start_time <= current_time <= end_time
                else:  # Crosses midnight
                    return current_time >= start_time or current_time <= end_time
            except ValueError as e:
                logger.error(f"Invalid time format in condition: {e}")
                return False
        
        if "weekdays" in self.parameters:
            weekdays = self.parameters["weekdays"]
            return now.weekday() in weekdays
            
        return True
    
    def _evaluate_device_condition(self, device_manager: Optional[DeviceManager]) -> bool:
        """Evaluate device state condition."""
        if not device_manager:
            logger.error("No device manager provided for device condition")
            return False
            
        device_id = self.parameters.get("device_id")
        attribute = self.parameters.get("attribute")
        operator = self.parameters.get("operator", "==")
        value = self.parameters.get("value")
        
        if not all([device_id, attribute is not None, value is not None]):
            logger.error(f"Missing required parameters for device condition: {self.parameters}")
            return False
            
        device = device_manager.get_device(device_id)
        if not device or not device.is_available():
            logger.warning(f"Device {device_id} not available for condition evaluation")
            return False
            
        device_value = device.get_state(attribute)
        if device_value is None:
            logger.warning(f"Attribute {attribute} not found for device {device_id}")
            return False
            
        try:
            if operator == "==":
                return device_value == value
            elif operator == "!=":
                return device_value != value
            elif operator == ">":
                return float(device_value) > float(value)
            elif operator == "<":
                return float(device_value) < float(value)
            elif operator == ">=":
                return float(device_value) >= float(value)
            elif operator == "<=":
                return float(device_value) <= float(value)
            else:
                logger.error(f"Unknown operator: {operator}")
                return False
        except (ValueError, TypeError) as e:
            logger.error(f"Error comparing values in device condition: {e}")
            return False
    
    def _evaluate_sensor_condition(self, sensors: Dict[str, Any]) -> bool:
        """Evaluate sensor-based condition."""
        sensor_id = self.parameters.get("sensor_id")
        operator = self.parameters.get("operator", "==")
        value = self.parameters.get("value")
        
        if not all([sensor_id, value is not None]):
            logger.error(f"Missing required parameters for sensor condition: {self.parameters}")
            return False
            
        if sensor_id not in sensors:
            logger.warning(f"Sensor {sensor_id} not found")
            return False
            
        sensor_value = sensors[sensor_id]
        
        try:
            if operator == "==":
                return sensor_value == value
            elif operator == ">":
                return float(sensor_value) > float(value)
            elif operator == "<":
                return float(sensor_value) < float(value)
            else:
                logger.error(f"Unknown sensor operator: {operator}")
                return False
        except (ValueError, TypeError) as e:
            logger.error(f"Error comparing sensor values: {e}")
            return False


@dataclass
class Action:
    """Represents a rule action."""
    type: str  # 'device_control', 'notify'
    parameters: Dict[str, Any]
    
    def execute(self, device_manager: DeviceManager) -> bool:
        """Execute the action."""
        try:
            if self.type == "device_control":
                return self._execute_device_action(device_manager)
            elif self.type == "notify":
                return self._execute_notify_action()
            else:
                logger.warning(f"Unknown action type: {self.type}")
                return False
        except Exception as e:
            logger.error(f"Error executing action {self.type}: {e}")
            return False
    
    def _execute_device_action(self, device_manager: DeviceManager) -> bool:
        """Execute device control action."""
        device_id = self.parameters.get("device_id")
        command = self.parameters.get("command")
        
        if not all([device_id, command]):
            logger.error(f"Missing required parameters for device action: {self.parameters}")
            return False
            
        device = device_manager.get_device(device_id)
        if not device:
            return False
            
        if not device.is_available():
            logger.warning(f"Skipping action for unavailable device {device_id}")
            return False
            
        if command == "turn_on" and hasattr(device, 'turn_on'):
            kwargs = {k: v for k, v in self.parameters.items() 
                     if k not in ['device_id', 'command']}
            return device.turn_on(**kwargs)
        elif command == "turn_off" and hasattr(device, 'turn_off'):
            return device.turn_off()
        elif command == "set_temperature" and hasattr(device, 'set_temperature'):
            temp = self.parameters.get("temperature")
            if temp is not None:
                return device.set_temperature(temp)
        elif command == "set_state":
            kwargs = {k: v for k, v in self.parameters.items() 
                     if k not in ['device_id', 'command']}
            return device.set_state(**kwargs)
        else:
            logger.error(f"Unknown or unsupported command: {command} for device {device_id}")
            return False
    
    def _execute_notify_action(self) -> bool:
        """Execute notification action."""
        message = self.parameters.get("message", "Rule triggered")
        level = self.parameters.get("level", "info")
        
        if level == "error":
            logger.error(f"Rule notification: {message}")
        elif level == "warning":
            logger.warning(f"Rule notification: {message}")
        else:
            logger.info(f"Rule notification: {message}")
            
        return True


class Rule:
    """Represents an automation rule."""
    
    def __init__(self, rule_id: str, name: str, conditions: List[Condition], 
                 actions: List[Action], enabled: bool = True):
        self.id = rule_id
        self.name = name
        self.conditions = conditions
        self.actions = actions
        self.enabled = enabled
        self._last_triggered: Optional[datetime] = None
    
    def evaluate_and_execute(self, context: Dict[str, Any]) -> bool:
        """Evaluate conditions and execute actions if all conditions are met."""
        if not self.enabled:
            return False
            
        try:
            # All conditions must be true
            if not all(condition.evaluate(context) for condition in self.conditions):
                return False
                
            logger.info(f"Rule '{self.name}' conditions met, executing actions")
            
            device_manager = context.get("devices")
            if not device_manager:
                logger.error("No device manager provided for rule execution")
                return False
                
            success = True
            for action in self.actions:
                if not action.execute(device_manager):
                    success = False
                    
            if success:
                self._last_triggered = datetime.now()
                
            return success
            
        except Exception as e:
            logger.error(f"Error evaluating/executing rule '{self.name}': {e}")
            return False
    
    def get_last_triggered(self) -> Optional[datetime]:
        """Get the last time this rule was triggered."""
        return self._last_triggered


class RuleEngine:
    """Manages and executes automation rules."""
    
    def __init__(self, device_manager: DeviceManager):
        self.device_manager = device_manager
        self._rules: Dict[str, Rule] = {}
        
    def add_rule(self, rule: Rule):
        """Add a rule to the engine."""
        if rule.id in self._rules:
            logger.warning(f"Rule {rule.id} already exists, replacing")
        self._rules[rule.id] = rule
        logger.info(f"Added rule: {rule.name} ({rule.id})")
        
    def remove_rule(self, rule_id: str) -> bool:
        """Remove a rule from the engine."""
        if rule_id in self._rules:
            rule = self._rules.pop(rule_id)
            logger.info(f"Removed rule: {rule.name} ({rule.id})")
            return True
        logger.error(f"Cannot remove non-existent rule: {rule_id}")
        return False
        
    def execute_rules(self, context: Dict[str, Any] = None) -> Dict[str, bool]:
        """Execute all enabled rules with current context."""
        if context is None:
            context = {}
            
        # Always include device manager in context
        context["devices"] = self.device_manager
        
        results = {}
        for rule_id, rule in self._rules.items():
            try:
                results[rule_id] = rule.evaluate_and_execute(context)
            except Exception as e:
                logger.error(f"Failed to execute rule {rule_id}: {e}")
                results[rule_id] = False
                
        return results
        
    def get_rule(self, rule_id: str) -> Optional[Rule]:
        """Get rule by ID."""
        return self._rules.get(rule_id)
        
    def list_rules(self) -> Dict[str, Rule]:
        """List all rules."""
        return self._rules.copy()
        
    def enable_rule(self, rule_id: str) -> bool:
        """Enable a rule."""
        rule = self._rules.get(rule_id)
        if rule:
            rule.enabled = True
            logger.info(f"Enabled rule: {rule.name}")
            return True
        return False
        
    def disable_rule(self, rule_id: str) -> bool:
        """Disable a rule."""
        rule = self._rules.get(rule_id)
        if rule:
            rule.enabled = False
            logger.info(f"Disabled rule: {rule.name}")
            return True
        return False
