"""Optional sleek Tkinter desktop window powered by weather_service."""

from __future__ import annotations

import threading
import tkinter as tk
from tkinter import ttk
from typing import Any

from weather_service import WeatherAPIError, get_weather_bundle


class WeatherTkApp:
    """Dark-themed Tkinter desktop client for current weather and 5-day forecast."""

    BG = "#0b1120"
    CARD = "#131c31"
    BORDER = "#24324f"
    TEXT = "#f1f5f9"
    MUTED = "#94a3b8"
    ACCENT = "#38bdf8"
    ERROR = "#f87171"

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("AeroCast — Live OpenWeather Desktop")
        self.root.geometry("760x580")
        self.root.minsize(660, 520)
        self.root.configure(bg=self.BG)

        self.units_var = tk.StringVar(value="metric")
        self.city_var = tk.StringVar(value="London")
        self.status_var = tk.StringVar(value="Enter a city and click Search to fetch live weather.")

        self._configure_styles()
        self._build_ui()

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(
            "Weather.Treeview",
            background=self.CARD,
            foreground=self.TEXT,
            fieldbackground=self.CARD,
            rowheight=32,
            borderwidth=0,
            font=("Segoe UI", 10),
        )
        style.configure(
            "Weather.Treeview.Heading",
            background="#1a2742",
            foreground=self.ACCENT,
            font=("Segoe UI", 10, "bold"),
            borderwidth=0,
        )

    def _build_ui(self) -> None:
        container = tk.Frame(self.root, bg=self.BG, padx=24, pady=20)
        container.pack(fill=tk.BOTH, expand=True)

        header = tk.Frame(container, bg=self.BG)
        header.pack(fill=tk.X, pady=(0, 14))

        tk.Label(
            header,
            text="AeroCast Weather",
            font=("Segoe UI", 20, "bold"),
            fg=self.TEXT,
            bg=self.BG,
        ).pack(side=tk.LEFT)

        unit_frame = tk.Frame(header, bg=self.BG)
        unit_frame.pack(side=tk.RIGHT)
        for label, value in (("°C Metric", "metric"), ("°F Imperial", "imperial")):
            tk.Radiobutton(
                unit_frame,
                text=label,
                variable=self.units_var,
                value=value,
                command=self.fetch_weather,
                bg=self.BG,
                fg=self.TEXT,
                selectcolor=self.CARD,
                activebackground=self.BG,
                activeforeground=self.ACCENT,
                font=("Segoe UI", 10),
            ).pack(side=tk.LEFT, padx=6)

        search_row = tk.Frame(container, bg=self.BG)
        search_row.pack(fill=tk.X, pady=(0, 12))

        self.city_entry = tk.Entry(
            search_row,
            textvariable=self.city_var,
            font=("Segoe UI", 12),
            bg=self.CARD,
            fg=self.TEXT,
            insertbackground=self.ACCENT,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=self.BORDER,
            highlightcolor=self.ACCENT,
        )
        self.city_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=8, padx=(0, 10))
        self.city_entry.bind("<Return>", lambda _e: self.fetch_weather())

        self.search_btn = tk.Button(
            search_row,
            text="Search Weather",
            command=self.fetch_weather,
            bg=self.ACCENT,
            fg="#04121f",
            activebackground="#7dd3fc",
            font=("Segoe UI", 10, "bold"),
            relief=tk.FLAT,
            padx=18,
            pady=8,
            cursor="hand2",
        )
        self.search_btn.pack(side=tk.RIGHT)

        self.status_label = tk.Label(
            container,
            textvariable=self.status_var,
            font=("Segoe UI", 10),
            fg=self.MUTED,
            bg=self.BG,
            anchor="w",
        )
        self.status_label.pack(fill=tk.X, pady=(0, 12))

        self.card = tk.Frame(
            container,
            bg=self.CARD,
            padx=20,
            pady=18,
            highlightthickness=1,
            highlightbackground=self.BORDER,
        )
        self.card.pack(fill=tk.X, pady=(0, 16))

        self.city_title = tk.Label(
            self.card,
            text="—",
            font=("Segoe UI", 18, "bold"),
            fg=self.TEXT,
            bg=self.CARD,
            anchor="w",
        )
        self.city_title.pack(fill=tk.X)

        self.temp_label = tk.Label(
            self.card,
            text="--°",
            font=("Segoe UI", 36, "bold"),
            fg=self.ACCENT,
            bg=self.CARD,
            anchor="w",
        )
        self.temp_label.pack(fill=tk.X, pady=(4, 4))

        self.details_label = tk.Label(
            self.card,
            text="Humidity: --  |  Wind: --  |  Pressure: --",
            font=("Segoe UI", 11),
            fg=self.MUTED,
            bg=self.CARD,
            anchor="w",
        )
        self.details_label.pack(fill=tk.X)

        tk.Label(
            container,
            text="5-Day Forecast",
            font=("Segoe UI", 12, "bold"),
            fg=self.TEXT,
            bg=self.BG,
            anchor="w",
        ).pack(fill=tk.X, pady=(0, 6))

        columns = ("date", "day", "temp", "range", "humidity", "description")
        self.tree = ttk.Treeview(
            container,
            columns=columns,
            show="headings",
            style="Weather.Treeview",
            height=6,
        )
        headings = {
            "date": ("Date", 90),
            "day": ("Day", 70),
            "temp": ("Temp", 90),
            "range": ("Min / Max", 120),
            "humidity": ("Humidity", 90),
            "description": ("Condition", 220),
        }
        for col, (title, width) in headings.items():
            self.tree.heading(col, text=title)
            self.tree.column(col, width=width, anchor=tk.W)
        self.tree.pack(fill=tk.BOTH, expand=True)

    def fetch_weather(self) -> None:
        city = self.city_var.get().strip()
        units = self.units_var.get()
        if not city:
            self._set_status("Please enter a city name.", is_error=True)
            return

        self.search_btn.configure(state=tk.DISABLED)
        self._set_status(f"Fetching live weather for {city}...", is_error=False)

        def worker() -> None:
            try:
                bundle = get_weather_bundle(city, units=units)
                self.root.after(0, lambda: self._render_bundle(bundle))
            except WeatherAPIError as exc:
                self.root.after(0, lambda: self._handle_error(exc.message))

        threading.Thread(target=worker, daemon=True).start()

    def _set_status(self, text: str, *, is_error: bool) -> None:
        self.status_var.set(text)
        self.status_label.configure(fg=self.ERROR if is_error else self.MUTED)

    def _handle_error(self, message: str) -> None:
        self.search_btn.configure(state=tk.NORMAL)
        self._set_status(message, is_error=True)

    def _render_bundle(self, bundle: dict[str, Any]) -> None:
        self.search_btn.configure(state=tk.NORMAL)
        cur = bundle["current"]
        unit = bundle["unit_symbol"]
        wind_unit = bundle["wind_unit"]
        location = f"{cur['city']}, {cur['country']}" if cur.get("country") else cur["city"]

        self.city_title.configure(text=f"{location}  •  {cur.get('description', '')}")
        temp_val = cur.get("temp")
        feels_val = cur.get("feels_like")
        self.temp_label.configure(
            text=f"{temp_val:.1f}{unit}" if isinstance(temp_val, (int, float)) else f"--{unit}"
        )
        feels_str = f"{feels_val:.1f}{unit}" if isinstance(feels_val, (int, float)) else "N/A"
        self.details_label.configure(
            text=(
                f"Feels like: {feels_str}  |  "
                f"Humidity: {cur.get('humidity', 'N/A')}%  |  "
                f"Wind: {cur.get('wind_speed', 'N/A')} {wind_unit} ({cur.get('wind_dir', '--')})  |  "
                f"Pressure: {cur.get('pressure', 'N/A')} hPa"
            )
        )

        for row in self.tree.get_children():
            self.tree.delete(row)

        for day in bundle.get("forecast") or []:
            t = day.get("temp")
            tmin = day.get("temp_min")
            tmax = day.get("temp_max")
            self.tree.insert(
                "",
                tk.END,
                values=(
                    day.get("date_label", ""),
                    day.get("day_name", ""),
                    f"{t:.1f}{unit}" if isinstance(t, (int, float)) else "N/A",
                    f"{tmin}° / {tmax}°" if tmin is not None and tmax is not None else "N/A",
                    f"{day.get('humidity', 'N/A')}%",
                    day.get("description", ""),
                ),
            )

        cache_note = (
            f"Loaded from 5-min cache ({bundle['cache_age_seconds']}s old)."
            if bundle.get("cached")
            else "Live OpenWeather API response."
        )
        self._set_status(cache_note, is_error=False)


def run_tkinter() -> None:
    """Launch the Tkinter desktop window."""
    root = tk.Tk()
    WeatherTkApp(root)
    root.mainloop()


if __name__ == "__main__":
    run_tkinter()
