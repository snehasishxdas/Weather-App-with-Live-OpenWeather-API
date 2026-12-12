"""Unit tests for weather_service parsing, caching, and error handling."""

from __future__ import annotations

import unittest
from unittest.mock import Mock, patch

import requests

import weather_service


SAMPLE_CURRENT = {
    "name": "London",
    "sys": {"country": "GB", "sunrise": 1700030000, "sunset": 1700062000},
    "coord": {"lat": 51.51, "lon": -0.13},
    "main": {
        "temp": 14.5,
        "feels_like": 13.8,
        "temp_min": 12.0,
        "temp_max": 16.0,
        "humidity": 72,
        "pressure": 1015,
    },
    "weather": [{"id": 802, "main": "Clouds", "description": "scattered clouds", "icon": "03d"}],
    "wind": {"speed": 4.2, "deg": 225},
    "clouds": {"all": 40},
    "visibility": 10000,
    "timezone": 0,
    "dt": 1700046000,
}

SAMPLE_FORECAST = {
    "city": {"timezone": 0},
    "list": [
        {
            "dt": 1700049600,
            "main": {"temp": 15.0, "feels_like": 14.2, "humidity": 70},
            "weather": [{"main": "Clouds", "description": "broken clouds", "icon": "04d"}],
            "wind": {"speed": 4.0},
            "pop": 0.2,
        },
        {
            "dt": 1700136000,
            "main": {"temp": 16.5, "feels_like": 15.9, "humidity": 65},
            "weather": [{"main": "Clear", "description": "clear sky", "icon": "01d"}],
            "wind": {"speed": 3.1},
            "pop": 0.0,
        },
    ],
}


class TestWeatherService(unittest.TestCase):
    def setUp(self) -> None:
        weather_service.clear_cache()

    def test_empty_city_raises_validation_error(self) -> None:
        with self.assertRaises(weather_service.WeatherAPIError) as ctx:
            weather_service.get_weather_bundle("   ")
        self.assertEqual(ctx.exception.error_type, "validation")

    @patch("weather_service.get_api_key", return_value="dummy_key")
    @patch("weather_service.requests.get")
    def test_404_city_not_found(self, mock_get: Mock, _mock_key: Mock) -> None:
        resp = Mock(status_code=404)
        mock_get.return_value = resp

        with self.assertRaises(weather_service.WeatherAPIError) as ctx:
            weather_service.get_weather_bundle("NoSuchCityXYZ")
        self.assertEqual(ctx.exception.status_code, 404)
        self.assertEqual(ctx.exception.error_type, "not_found")

    @patch("weather_service.get_api_key", return_value="dummy_key")
    @patch("weather_service.requests.get")
    def test_401_invalid_key(self, mock_get: Mock, _mock_key: Mock) -> None:
        resp = Mock(status_code=401)
        mock_get.return_value = resp

        with self.assertRaises(weather_service.WeatherAPIError) as ctx:
            weather_service.get_weather_bundle("London")
        self.assertEqual(ctx.exception.status_code, 401)
        self.assertEqual(ctx.exception.error_type, "invalid_key")

    @patch("weather_service.get_api_key", return_value="dummy_key")
    @patch("weather_service.requests.get", side_effect=requests.exceptions.ConnectionError("offline"))
    def test_network_error(self, _mock_get: Mock, _mock_key: Mock) -> None:
        with self.assertRaises(weather_service.WeatherAPIError) as ctx:
            weather_service.get_weather_bundle("London")
        self.assertEqual(ctx.exception.error_type, "network")

    @patch("weather_service.get_api_key", return_value="dummy_key")
    @patch("weather_service.requests.get")
    def test_success_and_ttl_cache(self, mock_get: Mock, _mock_key: Mock) -> None:
        cur_resp = Mock(status_code=200)
        cur_resp.json.return_value = SAMPLE_CURRENT
        fc_resp = Mock(status_code=200)
        fc_resp.json.return_value = SAMPLE_FORECAST
        mock_get.side_effect = [cur_resp, fc_resp]

        first = weather_service.get_weather_bundle("London", units="metric")
        self.assertFalse(first["cached"])
        self.assertEqual(first["current"]["city"], "London")
        self.assertEqual(first["current"]["temp"], 14.5)
        self.assertEqual(first["current"]["wind_dir"], "SW")
        self.assertEqual(len(first["forecast"]), 2)
        self.assertEqual(mock_get.call_count, 2)

        # Second call should come from cache without additional HTTP requests
        second = weather_service.get_weather_bundle("london", units="metric")
        self.assertTrue(second["cached"])
        self.assertEqual(mock_get.call_count, 2)

    @patch("weather_service.get_api_key", return_value="dummy_key")
    @patch("weather_service.requests.get")
    def test_http_response_builders(self, mock_get: Mock, _mock_key: Mock) -> None:
        cur_resp = Mock(status_code=200)
        cur_resp.json.return_value = SAMPLE_CURRENT
        fc_resp = Mock(status_code=200)
        fc_resp.json.return_value = SAMPLE_FORECAST
        mock_get.side_effect = [cur_resp, fc_resp]

        health_status, health_body = weather_service.build_health_http_response()
        self.assertEqual(health_status, 200)
        self.assertTrue(health_body["ok"])
        self.assertTrue(health_body["has_key"])

        weather_status, weather_body = weather_service.build_weather_http_response("city=London&units=metric")
        self.assertEqual(weather_status, 200)
        self.assertEqual(weather_body["current"]["city"], "London")


if __name__ == "__main__":
    unittest.main()
