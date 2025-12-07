"""Weather service integration for smart home scheduling."""

import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import aiohttp


logger = logging.getLogger(__name__)


class WeatherService:
    """Service for fetching weather data from external APIs."""
    
    def __init__(self, api_key: str, location: str, provider: str = "openweathermap"):
        self.api_key = api_key
        self.location = location
        self.provider = provider
        self._cache = {}
        self._cache_ttl = 600  # 10 minutes
        
        if provider == "openweathermap":
            self.base_url = "https://api.openweathermap.org/data/2.5"
        else:
            raise ValueError(f"Unsupported weather provider: {provider}")
    
    async def get_current_weather(self) -> Dict[str, Any]:
        """Fetch current weather conditions."""
        cache_key = "current_weather"
        cached_data = self._get_cached_data(cache_key)
        
        if cached_data:
            return cached_data
        
        url = f"{self.base_url}/weather"
        params = {
            "q": self.location,
            "appid": self.api_key,
            "units": "metric"
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        weather_data = self._parse_current_weather(data)
                        self._cache_data(cache_key, weather_data)
                        return weather_data
                    else:
                        logger.error(f"Weather API error: {response.status}")
                        return {}
        except Exception as e:
            logger.error(f"Failed to fetch weather data: {e}")
            return {}
    
    async def get_forecast(self, hours: int = 24) -> Dict[str, Any]:
        """Fetch weather forecast for specified hours ahead."""
        cache_key = f"forecast_{hours}h"
        cached_data = self._get_cached_data(cache_key)
        
        if cached_data:
            return cached_data
        
        url = f"{self.base_url}/forecast"
        params = {
            "q": self.location,
            "appid": self.api_key,
            "units": "metric",
            "cnt": min(hours // 3, 40)  # API returns 3-hour intervals
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        forecast_data = self._parse_forecast(data, hours)
                        self._cache_data(cache_key, forecast_data)
                        return forecast_data
                    else:
                        logger.error(f"Forecast API error: {response.status}")
                        return {}
        except Exception as e:
            logger.error(f"Failed to fetch forecast data: {e}")
            return {}
    
    def _parse_current_weather(self, data: Dict) -> Dict[str, Any]:
        """Parse current weather API response."""
        try:
            return {
                "temperature": data["main"]["temp"],
                "humidity": data["main"]["humidity"],
                "pressure": data["main"]["pressure"],
                "description": data["weather"][0]["description"],
                "condition": data["weather"][0]["main"].lower(),
                "wind_speed": data["wind"].get("speed", 0),
                "visibility": data.get("visibility", 10000) / 1000,  # Convert to km
                "timestamp": datetime.fromtimestamp(data["dt"])
            }
        except KeyError as e:
            logger.error(f"Failed to parse weather data: {e}")
            return {}
    
    def _parse_forecast(self, data: Dict, hours: int) -> Dict[str, Any]:
        """Parse forecast API response."""
        try:
            forecasts = []
            for item in data["list"][:hours // 3]:
                forecast = {
                    "timestamp": datetime.fromtimestamp(item["dt"]),
                    "temperature": item["main"]["temp"],
                    "humidity": item["main"]["humidity"],
                    "description": item["weather"][0]["description"],
                    "condition": item["weather"][0]["main"].lower(),
                    "precipitation_probability": item.get("pop", 0) * 100
                }
                forecasts.append(forecast)
            
            return {
                "forecasts": forecasts,
                "location": data["city"]["name"],
                "updated_at": datetime.now()
            }
        except KeyError as e:
            logger.error(f"Failed to parse forecast data: {e}")
            return {}
    
    def _get_cached_data(self, key: str) -> Optional[Dict]:
        """Get data from cache if still valid."""
        if key in self._cache:
            data, timestamp = self._cache[key]
            if datetime.now() - timestamp < timedelta(seconds=self._cache_ttl):
                return data
        return None
    
    def _cache_data(self, key: str, data: Dict) -> None:
        """Store data in cache with timestamp."""
        self._cache[key] = (data, datetime.now())
    
    def is_sunny(self, weather_data: Dict) -> bool:
        """Check if weather conditions are sunny."""
        condition = weather_data.get("condition", "").lower()
        return condition in ["clear", "sunny"]
    
    def is_rainy(self, weather_data: Dict) -> bool:
        """Check if weather conditions are rainy."""
        condition = weather_data.get("condition", "").lower()
        return condition in ["rain", "drizzle", "thunderstorm"]
    
    def is_cloudy(self, weather_data: Dict) -> bool:
        """Check if weather conditions are cloudy."""
        condition = weather_data.get("condition", "").lower()
        return condition in ["clouds", "overcast", "partly cloudy"]
