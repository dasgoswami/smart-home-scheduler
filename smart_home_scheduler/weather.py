import requests
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

from .logger import logger


class WeatherServiceError(Exception):
    """Custom exception for weather service errors."""
    pass


class WeatherService:
    """Service for fetching weather data from external APIs."""
    
    def __init__(self, api_key: str, base_url: str = "http://api.openweathermap.org/data/2.5"):
        self.api_key = api_key
        self.base_url = base_url
        self._cache = {}
        self._cache_duration = timedelta(minutes=30)
    
    def get_current_weather(self, city: str) -> Dict[str, Any]:
        """Get current weather for a city.
        
        Args:
            city: City name
            
        Returns:
            Dictionary containing weather data
            
        Raises:
            WeatherServiceError: If API request fails
        """
        cache_key = f"current_{city}"
        
        # Check cache
        if self._is_cached(cache_key):
            logger.debug(f"Returning cached weather data for {city}")
            return self._cache[cache_key]["data"]
        
        try:
            url = f"{self.base_url}/weather"
            params = {
                "q": city,
                "appid": self.api_key,
                "units": "metric"
            }
            
            logger.info(f"Fetching current weather for {city}")
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            weather_data = response.json()
            
            # Cache the result
            self._cache[cache_key] = {
                "data": weather_data,
                "timestamp": datetime.now()
            }
            
            logger.debug(f"Successfully fetched weather for {city}: {weather_data['main']['temp']}°C")
            return weather_data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch weather data for {city}: {e}")
            raise WeatherServiceError(f"Weather API request failed: {e}")
        except KeyError as e:
            logger.error(f"Unexpected weather API response format: {e}")
            raise WeatherServiceError(f"Invalid weather API response: {e}")
    
    def get_forecast(self, city: str, days: int = 5) -> Dict[str, Any]:
        """Get weather forecast for a city.
        
        Args:
            city: City name
            days: Number of days to forecast (1-5)
            
        Returns:
            Dictionary containing forecast data
            
        Raises:
            WeatherServiceError: If API request fails
        """
        if not 1 <= days <= 5:
            raise ValueError("Forecast days must be between 1 and 5")
        
        cache_key = f"forecast_{city}_{days}"
        
        # Check cache
        if self._is_cached(cache_key):
            logger.debug(f"Returning cached forecast data for {city}")
            return self._cache[cache_key]["data"]
        
        try:
            url = f"{self.base_url}/forecast"
            params = {
                "q": city,
                "appid": self.api_key,
                "units": "metric",
                "cnt": days * 8  # 8 forecasts per day (3-hour intervals)
            }
            
            logger.info(f"Fetching {days}-day forecast for {city}")
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            forecast_data = response.json()
            
            # Cache the result
            self._cache[cache_key] = {
                "data": forecast_data,
                "timestamp": datetime.now()
            }
            
            logger.debug(f"Successfully fetched forecast for {city}: {len(forecast_data['list'])} entries")
            return forecast_data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to fetch forecast for {city}: {e}")
            raise WeatherServiceError(f"Forecast API request failed: {e}")
        except KeyError as e:
            logger.error(f"Unexpected forecast API response format: {e}")
            raise WeatherServiceError(f"Invalid forecast API response: {e}")
    
    def _is_cached(self, key: str) -> bool:
        """Check if data is cached and still valid."""
        if key not in self._cache:
            return False
        
        cached_time = self._cache[key]["timestamp"]
        return datetime.now() - cached_time < self._cache_duration
    
    def clear_cache(self):
        """Clear the weather data cache."""
        logger.info("Clearing weather data cache")
        self._cache.clear()
