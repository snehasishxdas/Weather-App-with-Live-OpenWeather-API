"""Clean interactive CLI for the Live OpenWeather API application."""

from __future__ import annotations

import argparse
from typing import Any

from weather_service import WeatherAPIError, get_weather_bundle


def _fmt(val: Any, suffix: str = "", fallback: str = "N/A") -> str:
    """Format optional metric value safely."""
    if val is None:
        return fallback
    if isinstance(val, float):
        return f"{val:.1f}{suffix}"
    return f"{val}{suffix}"


def render_weather_report(bundle: dict[str, Any]) -> str:
    """Format current weather and 5-day forecast into a clean CLI report."""
    cur = bundle["current"]
    unit = bundle["unit_symbol"]
    wind_unit = bundle["wind_unit"]
    cache_tag = (
        f"Cached ({bundle['cache_age_seconds']}s ago)"
        if bundle.get("cached")
        else "Live"
    )

    location = f"{cur['city']}, {cur['country']}" if cur.get("country") else cur["city"]
    divider = "=" * 68
    thin = "-" * 68

    lines = [
        "",
        divider,
        f"  {location.upper()}  |  {cur.get('local_time_str', '')}  [{cache_tag}]",
        divider,
        f"  Temperature : {_fmt(cur.get('temp'), unit)} (Feels like {_fmt(cur.get('feels_like'), unit)})",
        f"  Condition   : {cur.get('description', 'N/A')}",
        f"  Humidity    : {_fmt(cur.get('humidity'), '%')}    Pressure: {_fmt(cur.get('pressure'), ' hPa')}",
        f"  Wind        : {_fmt(cur.get('wind_speed'), f' {wind_unit}')} ({cur.get('wind_dir', '--')})",
    ]

    if cur.get("sunrise_local") and cur.get("sunset_local"):
        lines.append(
            f"  Sun         : Sunrise {cur['sunrise_local']}  |  Sunset {cur['sunset_local']}"
        )

    forecast = bundle.get("forecast") or []
    if forecast:
        lines.extend(
            [
                "",
                "  5-DAY FORECAST",
                thin,
                f"  {'Date':<10} {'Day':<5} {'Temp':<10} {'Min / Max':<15} {'Hum':<6} {'Condition'}",
                thin,
            ]
        )
        for day in forecast:
            temp_str = _fmt(day.get("temp"), unit)
            range_str = f"{_fmt(day.get('temp_min'), '°')}/{_fmt(day.get('temp_max'), '°')}"
            hum_str = _fmt(day.get("humidity"), "%")
            lines.append(
                f"  {day.get('date_label', ''):<10} "
                f"{day.get('day_name', ''):<5} "
                f"{temp_str:<10} "
                f"{range_str:<15} "
                f"{hum_str:<6} "
                f"{day.get('description', '')}"
            )

    lines.append(divider)
    return "\n".join(lines)


def run_cli(initial_city: str | None = None, units: str = "metric") -> None:
    """Run the interactive command-line weather loop."""
    current_units = units if units in ("metric", "imperial") else "metric"

    if initial_city:
        try:
            bundle = get_weather_bundle(initial_city, units=current_units)
            print(render_weather_report(bundle))
        except WeatherAPIError as exc:
            print(f"\n[Error] {exc.message}\n")
        return

    print("\nOpenWeather CLI (type a city name, 'metric'/'imperial' to switch units, or blank to quit)")
    while True:
        try:
            city = input("\nCity (blank to quit): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not city:
            print("Goodbye!")
            break

        if city.lower() in ("metric", "imperial"):
            current_units = city.lower()
            print(f"Switched units to {current_units}.")
            continue

        try:
            bundle = get_weather_bundle(city, units=current_units)
            print(render_weather_report(bundle))
        except WeatherAPIError as exc:
            print(f"\n[Error] {exc.message}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Live OpenWeather CLI client")
    parser.add_argument("--city", type=str, default=None, help="Fetch once for a single city")
    parser.add_argument(
        "--units",
        choices=("metric", "imperial"),
        default="metric",
        help="Temperature units (default: metric)",
    )
    args = parser.parse_args()
    run_cli(initial_city=args.city, units=args.units)


if __name__ == "__main__":
    main()
