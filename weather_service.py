"""Shared OpenWeatherMap REST API client with safe JSON parsing and TTL caching."""

from __future__ import annotations

import os
import threading
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs

import requests
from dotenv import load_dotenv

CURRENT_WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"
REQUEST_TIMEOUT_SECONDS = 10
CACHE_TTL_SECONDS = 300  # 5-minute cache to respect free-tier rate limits

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"

_cache_lock = threading.Lock()
_weather_cache: dict[tuple[str, str], tuple[float, dict[str, Any]]] = {}


class WeatherAPIError(Exception):
    """Structured error raised when fetching or parsing OpenWeather data fails."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        error_type: str = "api_error",
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.error_type = error_type


def get_api_key() -> str:
    """Load and return OPENWEATHER_KEY from .env without hardcoding secrets."""
    load_dotenv(dotenv_path=ENV_PATH, override=True)
    key = (os.getenv("OPENWEATHER_KEY") or "").strip()
    if not key or key == "your_key_here":
        raise WeatherAPIError(
            "Missing OpenWeather API key. Set OPENWEATHER_KEY in your .env file.",
            error_type="missing_key",
        )
    return key


def _fetch_json(url: str, params: dict[str, Any]) -> dict[str, Any]:
    """Perform a GET request with timeout and translate HTTP/network failures."""
    try:
        response = requests.get(url, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
    except requests.exceptions.Timeout as exc:
        raise WeatherAPIError(
            "Request timed out while contacting OpenWeather. Please try again.",
            error_type="network",
        ) from exc
    except requests.exceptions.RequestException as exc:
        raise WeatherAPIError(
            "Network problem. Check your internet connection.",
            error_type="network",
        ) from exc

    if response.status_code == 404:
        raise WeatherAPIError(
            "City not found. Check the city name and try again.",
            status_code=404,
            error_type="not_found",
        )
    if response.status_code == 401:
        raise WeatherAPIError(
            "Invalid or inactive OpenWeather API key (401). New keys can take up to 2 hours to activate.",
            status_code=401,
            error_type="invalid_key",
        )
    if response.status_code == 429:
        raise WeatherAPIError(
            "OpenWeather API rate limit exceeded (429). Please wait briefly before retrying.",
            status_code=429,
            error_type="rate_limit",
        )
    if response.status_code != 200:
        raise WeatherAPIError(
            f"OpenWeather API error (HTTP {response.status_code}).",
            status_code=response.status_code,
            error_type="api_error",
        )

    try:
        payload = response.json()
    except ValueError as exc:
        raise WeatherAPIError(
            "Received invalid JSON from OpenWeather API.",
            status_code=response.status_code,
            error_type="parse_error",
        ) from exc

    if not isinstance(payload, dict):
        raise WeatherAPIError(
            "Unexpected response format from OpenWeather API.",
            status_code=response.status_code,
            error_type="parse_error",
        )
    return payload


def _format_local_time(timestamp: int | float | None, tz_offset_sec: int) -> str | None:
    """Format a UTC Unix timestamp into local HH:MM using city timezone offset."""
    if timestamp is None:
        return None
    tz = timezone(timedelta(seconds=tz_offset_sec))
    return datetime.fromtimestamp(float(timestamp), tz=tz).strftime("%H:%M")


def _wind_direction_label(degrees: int | float | None) -> str:
    """Convert wind bearing in degrees to a 16-point compass label."""
    if degrees is None:
        return "--"
    directions = [
        "N", "NNE", "NE", "ENE",
        "E", "ESE", "SE", "SSE",
        "S", "SSW", "SW", "WSW",
        "W", "WNW", "NW", "NNW",
    ]
    index = round((float(degrees) % 360) / 22.5) % 16
    return directions[index]


def _parse_current_weather(raw: dict[str, Any]) -> dict[str, Any]:
    """Safely extract current weather fields using .get() defaults."""
    main = raw.get("main") or {}
    weather_items = raw.get("weather") or []
    weather = weather_items[0] if isinstance(weather_items, list) and weather_items else {}
    wind = raw.get("wind") or {}
    sys_info = raw.get("sys") or {}
    clouds = raw.get("clouds") or {}
    coord = raw.get("coord") or {}
    tz_offset = int(raw.get("timezone") or 0)

    dt_val = raw.get("dt")
    city_tz = timezone(timedelta(seconds=tz_offset))
    local_dt = (
        datetime.fromtimestamp(float(dt_val), tz=city_tz)
        if dt_val is not None
        else datetime.now(tz=city_tz)
    )

    return {
        "city": raw.get("name") or "Unknown",
        "country": sys_info.get("country") or "",
        "coord": {
            "lat": coord.get("lat"),
            "lon": coord.get("lon"),
        },
        "temp": main.get("temp"),
        "feels_like": main.get("feels_like"),
        "temp_min": main.get("temp_min"),
        "temp_max": main.get("temp_max"),
        "humidity": main.get("humidity"),
        "pressure": main.get("pressure"),
        "description": (weather.get("description") or "No description").capitalize(),
        "condition": weather.get("main") or "Clear",
        "condition_id": weather.get("id"),
        "icon": weather.get("icon") or "01d",
        "wind_speed": wind.get("speed"),
        "wind_deg": wind.get("deg"),
        "wind_dir": _wind_direction_label(wind.get("deg")),
        "wind_gust": wind.get("gust"),
        "clouds": clouds.get("all"),
        "visibility": raw.get("visibility"),
        "sunrise": sys_info.get("sunrise"),
        "sunset": sys_info.get("sunset"),
        "sunrise_local": _format_local_time(sys_info.get("sunrise"), tz_offset),
        "sunset_local": _format_local_time(sys_info.get("sunset"), tz_offset),
        "timezone_offset": tz_offset,
        "dt": dt_val,
        "local_time_str": local_dt.strftime("%a, %d %b %Y · %H:%M"),
        "local_hour": local_dt.hour,
    }


def _parse_forecast(raw: dict[str, Any], tz_offset_override: int | None = None) -> dict[str, Any]:
    """Extract one representative entry per day (up to 5 days) plus next-24h slots."""
    city_info = raw.get("city") or {}
    tz_offset = int(
        tz_offset_override
        if tz_offset_override is not None
        else (city_info.get("timezone") or 0)
    )
    city_tz = timezone(timedelta(seconds=tz_offset))
    entries = raw.get("list") or []

    hourly: list[dict[str, Any]] = []
    grouped_by_date: dict[str, list[tuple[datetime, dict[str, Any]]]] = {}

    for item in entries:
        if not isinstance(item, dict):
            continue
        dt_val = item.get("dt")
        if dt_val is None:
            continue

        local_dt = datetime.fromtimestamp(float(dt_val), tz=city_tz)
        date_key = local_dt.strftime("%Y-%m-%d")
        grouped_by_date.setdefault(date_key, []).append((local_dt, item))

        if len(hourly) < 8:
            main = item.get("main") or {}
            weather_items = item.get("weather") or []
            weather = weather_items[0] if isinstance(weather_items, list) and weather_items else {}
            wind = item.get("wind") or {}
            hourly.append(
                {
                    "dt": dt_val,
                    "time": local_dt.strftime("%H:%M"),
                    "day": local_dt.strftime("%a"),
                    "temp": main.get("temp"),
                    "feels_like": main.get("feels_like"),
                    "humidity": main.get("humidity"),
                    "pop": round(float(item.get("pop") or 0) * 100),
                    "description": (weather.get("description") or "").capitalize(),
                    "condition": weather.get("main") or "Clear",
                    "icon": weather.get("icon") or "01d",
                    "wind_speed": wind.get("speed"),
                }
            )

    daily: list[dict[str, Any]] = []
    for date_key in sorted(grouped_by_date.keys()):
        day_slots = grouped_by_date[date_key]
        temps = [
            float((slot_item.get("main") or {}).get("temp"))
            for _, slot_item in day_slots
            if (slot_item.get("main") or {}).get("temp") is not None
        ]
        # Prefer the slot closest to midday (12:00 local) for the daily summary
        rep_dt, rep_item = min(day_slots, key=lambda pair: abs(pair[0].hour - 12))
        rep_main = rep_item.get("main") or {}
        rep_weather_list = rep_item.get("weather") or []
        rep_weather = (
            rep_weather_list[0]
            if isinstance(rep_weather_list, list) and rep_weather_list
            else {}
        )
        rep_wind = rep_item.get("wind") or {}
        max_pop = max(
            (round(float(slot_item.get("pop") or 0) * 100) for _, slot_item in day_slots),
            default=0,
        )

        daily.append(
            {
                "date": date_key,
                "day_name": rep_dt.strftime("%a"),
                "date_label": rep_dt.strftime("%d %b"),
                "temp": rep_main.get("temp"),
                "temp_min": round(min(temps), 1) if temps else rep_main.get("temp_min"),
                "temp_max": round(max(temps), 1) if temps else rep_main.get("temp_max"),
                "humidity": rep_main.get("humidity"),
                "wind_speed": rep_wind.get("speed"),
                "pop": max_pop,
                "description": (rep_weather.get("description") or "No description").capitalize(),
                "condition": rep_weather.get("main") or "Clear",
                "icon": rep_weather.get("icon") or "01d",
            }
        )
        if len(daily) >= 5:
            break

    return {
        "daily": daily,
        "hourly": hourly,
    }


def get_weather_bundle(
    city: str,
    units: str = "metric",
    *,
    force_refresh: bool = False,
) -> dict[str, Any]:
    """Fetch current weather and 5-day forecast for a city with brief TTL caching."""
    clean_city = (city or "").strip()
    if not clean_city:
        raise WeatherAPIError("Please enter a city name.", error_type="validation")

    clean_units = units if units in ("metric", "imperial") else "metric"
    cache_key = (clean_city.lower(), clean_units)
    now = time.time()

    if not force_refresh:
        with _cache_lock:
            cached_entry = _weather_cache.get(cache_key)
            if cached_entry is not None:
                cached_at, cached_payload = cached_entry
                age = now - cached_at
                if age < CACHE_TTL_SECONDS:
                    result = dict(cached_payload)
                    result["cached"] = True
                    result["cache_age_seconds"] = round(age)
                    return result

    api_key = get_api_key()
    params = {
        "q": clean_city,
        "appid": api_key,
        "units": clean_units,
    }

    raw_current = _fetch_json(CURRENT_WEATHER_URL, params)
    current = _parse_current_weather(raw_current)

    raw_forecast = _fetch_json(FORECAST_URL, params)
    forecast = _parse_forecast(raw_forecast, tz_offset_override=current["timezone_offset"])

    bundle: dict[str, Any] = {
        "units": clean_units,
        "unit_symbol": "°C" if clean_units == "metric" else "°F",
        "wind_unit": "m/s" if clean_units == "metric" else "mph",
        "current": current,
        "forecast": forecast["daily"],
        "hourly": forecast["hourly"],
        "fetched_at": int(now),
        "cached": False,
        "cache_age_seconds": 0,
    }

    with _cache_lock:
        _weather_cache[cache_key] = (now, bundle)
        # Also store under canonical resolved city name so repeat lookups hit cache
        resolved_name = str(current.get("city") or "").strip().lower()
        if resolved_name and resolved_name != clean_city.lower():
            _weather_cache[(resolved_name, clean_units)] = (now, bundle)

    return dict(bundle)


def clear_cache() -> None:
    """Clear the in-memory weather cache."""
    with _cache_lock:
        _weather_cache.clear()


def build_health_http_response() -> tuple[int, dict[str, Any]]:
    """Build status code and JSON body for /api/health."""
    has_key = True
    try:
        get_api_key()
    except WeatherAPIError:
        has_key = False
    return 200, {"ok": True, "has_key": has_key}


def build_weather_http_response(query_string: str) -> tuple[int, dict[str, Any]]:
    """Build status code and JSON body for /api/weather from a URL query string."""
    query = parse_qs(query_string or "")
    city = (query.get("city") or [""])[0]
    units = (query.get("units") or ["metric"])[0]
    refresh = (query.get("refresh") or ["0"])[0] in ("1", "true", "yes")

    try:
        bundle = get_weather_bundle(city, units=units, force_refresh=refresh)
        return 200, bundle
    except WeatherAPIError as exc:
        http_status = exc.status_code or (400 if exc.error_type == "validation" else 502)
        return http_status, {
            "error": exc.message,
            "error_type": exc.error_type,
            "status_code": exc.status_code,
        }

