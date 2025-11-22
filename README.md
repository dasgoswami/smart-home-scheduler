# Smart Home Scheduler

Automate smart home devices based on schedules, sensors, and external data sources. Eliminates manual device management by creating intelligent automation rules that respond to time, weather, occupancy, and energy prices.

## Features

- Rule-based device scheduling with YAML configuration
- Weather and energy price API integration
- Motion sensor and occupancy detection support
- Flexible condition-based automation

## Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/smart-home-scheduler.git
cd smart-home-scheduler

# Install dependencies
pip install -r requirements.txt

# Or install in development mode
pip install -e .
```

## Configuration

Create a `config.yaml` file with your automation rules:

```yaml
api_keys:
  weather_api: "your-weather-api-key"
  energy_api: "your-energy-api-key"

devices:
  - name: "living_room_lights"
    type: "light"
    endpoint: "http://192.168.1.100/api/lights/1"

rules:
  - name: "morning_routine"
    triggers:
      - type: "time"
        value: "07:00"
      - type: "occupancy"
        sensor: "motion_sensor_1"
    actions:
      - device: "living_room_lights"
        state: "on"
        brightness: 80
```

## Usage

```bash
# Start the scheduler
python -m smart_home_scheduler --config config.yaml

# Run with debug logging
python -m smart_home_scheduler --config config.yaml --debug

# Validate configuration
python -m smart_home_scheduler --validate-config config.yaml
```

## Development

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run tests
python -m pytest

# Format code
black smart_home_scheduler/
flake8 smart_home_scheduler/
```

## License

MIT License