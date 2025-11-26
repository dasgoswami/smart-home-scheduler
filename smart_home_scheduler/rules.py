from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass
from datetime import datetime, time
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class TriggerType(Enum):
    """Types of rule triggers."""
    TIME = "time"
    SENSOR = "sensor"
    WEATHER = "weather"
    ENERGY_PRICE = "energy_price"
    DEVICE_STATE = "device_state"


class ActionType(Enum):
    """Types of rule actions."""
    TURN_ON = "turn_on"
    TURN_OFF = "turn_off"
    SET_ATTRIBUTE = "set_attribute"


@dataclass
class Condition:
    """A condition that must be met for a rule to execute."""
    field: str
    operator: str  # eq, ne, gt, lt, gte, lte, in, not_in
    value: Any
    
    def evaluate(self, context: Dict[str, Any]) -> bool:
        """Evaluate the condition against a context."""
        if self.field not in context:
            return False
        
        field_value = context[self.field]
        
        if self.operator == "eq":
            return field_value == self.value
        elif self.operator == "ne":
            return field_value != self.value
        elif self.operator == "gt":
            return field_value > self.value
        elif self.operator == "lt":
            return field_value < self.value
        elif self.operator == "gte":
            return field_value >= self.value
        elif self.operator == "lte":
            return field_value <= self.value
        elif self.operator == "in":
            return field_value in self.value
        elif self.operator == "not_in":
            return field_value not in self.value
        else:
            logger.warning(f"Unknown operator: {self.operator}")
            return False


@dataclass
class Trigger:
    """A trigger that can activate a rule."""
    trigger_type: TriggerType
    config: Dict[str, Any]


@dataclass
class Action:
    """An action to execute when a rule is triggered."""
    action_type: ActionType
    device_id: str
    parameters: Optional[Dict[str, Any]] = None


@dataclass
class Rule:
    """A rule that defines automated behavior."""
    id: str
    name: str
    description: str
    enabled: bool
    triggers: List[Trigger]
    conditions: List[Condition]
    actions: List[Action]
    last_executed: Optional[datetime] = None
    execution_count: int = 0
    
    def should_execute(self, context: Dict[str, Any]) -> bool:
        """Check if rule should execute given current context."""
        if not self.enabled:
            return False
        
        # All conditions must be met
        for condition in self.conditions:
            if not condition.evaluate(context):
                return False
        
        return True
    
    def mark_executed(self) -> None:
        """Mark rule as executed."""
        self.last_executed = datetime.now()
        self.execution_count += 1


class RuleEngine:
    """Engine for managing and executing automation rules."""
    
    def __init__(self):
        self._rules: Dict[str, Rule] = {}
        self._trigger_handlers: Dict[TriggerType, List[Callable]] = {
            trigger_type: [] for trigger_type in TriggerType
        }
    
    def add_rule(self, rule: Rule) -> None:
        """Add a rule to the engine."""
        self._rules[rule.id] = rule
        logger.info(f"Added rule: {rule.name} ({rule.id})")
    
    def remove_rule(self, rule_id: str) -> None:
        """Remove a rule from the engine."""
        if rule_id in self._rules:
            rule = self._rules.pop(rule_id)
            logger.info(f"Removed rule: {rule.name} ({rule.id})")
    
    def get_rule(self, rule_id: str) -> Optional[Rule]:
        """Get a rule by ID."""
        return self._rules.get(rule_id)
    
    def get_enabled_rules(self) -> List[Rule]:
        """Get all enabled rules."""
        return [rule for rule in self._rules.values() if rule.enabled]
    
    def evaluate_rules(self, context: Dict[str, Any]) -> List[Rule]:
        """Evaluate all rules and return those that should execute."""
        executable_rules = []
        
        for rule in self.get_enabled_rules():
            if rule.should_execute(context):
                executable_rules.append(rule)
        
        return executable_rules
    
    def register_trigger_handler(self, trigger_type: TriggerType, 
                                 handler: Callable) -> None:
        """Register a handler for a specific trigger type."""
        self._trigger_handlers[trigger_type].append(handler)
    
    def get_rules_by_trigger(self, trigger_type: TriggerType) -> List[Rule]:
        """Get all rules that use a specific trigger type."""
        return [rule for rule in self._rules.values() 
                if any(trigger.trigger_type == trigger_type 
                      for trigger in rule.triggers)]
