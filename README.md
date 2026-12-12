# AeroCast — Weather App with Live OpenWeather API

A Python capstone project built for **Project 05: Weather App with Live OpenWeather API**. It integrates OpenWeatherMap's **Current Weather** and **5-Day / 3-Hour Forecast** REST endpoints with safe `.get()` JSON parsing, 5-minute TTL caching, graceful error handling (`404`, `401`, network timeouts), and three user interfaces:

1. **Modern Web Dashboard** (`python app.py`) — Atmospheric glassmorphic UI served by Python's built-in HTTP server with live weather-reactive themes, daylight arc, 24-hour temperature/rain chart, and 5-day forecast (cards + table view).
2. **Interactive CLI** (`python app.py --cli`) — Clean terminal loop (`City (blank to quit):`) with a formatted 5-day forecast table.
3. **Tkinter Desktop GUI** (`python app.py --tk`) — Dark-themed desktop window for quick city lookups.

---

## Project Structure

```text
.
├── api/
│   ├── weather.py             # Vercel Python serverless function (/api/weather)
│   └── health.py              # Vercel Python serverless function (/api/health)
├── public/
│   ├── index.html             # Web dashboard markup (served at /)
│   ├── styles.css             # Glassmorphism & weather-reactive themes
│   └── app.js                 # Frontend logic, SVG charts, weather particle canvas
├── app.py                     # Unified local entry point (--web, --cli, --tk)
├── weather_service.py         # OpenWeather REST client, .env loader, JSON parser, TTL cache
├── cli.py                     # Interactive command-line interface
├── gui_tk.py                  # Optional Tkinter desktop interface
├── server.py                  # Local Python dev server for public/ + /api/*
├── tests/
│   └── test_weather_service.py # Unit tests for parsing, caching, and error handling
├── vercel.json                # Vercel HTTP header config
├── .vercelignore              # Excludes .env, tests, and local artifacts on deploy
├── .env                       # Local API key (ignored by git & Vercel)
├── .env.example               # Safe template showing required env variable
├── .gitignore                 # Excludes .env, __pycache__, .venv
└── requirements.txt           # Python dependencies (requests, python-dotenv)
```

---

## Setup & Installation

### 1. Get an OpenWeather API Key
1. Sign up for a free account at [openweathermap.org](https://openweathermap.org/).
2. Copy your API key from the **API Keys** tab in your dashboard.
   > **Note:** Newly generated OpenWeather API keys can take up to a couple of hours to activate. If you receive `HTTP 401`, wait briefly and retry.

### 2. Configure `.env`
Create a `.env` file in the project root (never commit this file):

```env
OPENWEATHER_KEY=your_key_here
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

---

## Running the App

- **Web Dashboard (recommended, default):**
  ```bash
  python app.py
  ```
  Opens `http://127.0.0.1:8000` in your browser.

- **Interactive CLI:**
  ```bash
  python app.py --cli
  ```
  Or single-city lookup:
  ```bash
  python app.py --cli --city London --units metric
  ```

- **Tkinter Desktop Window:**
  ```bash
  python app.py --tk
  ```

---

## Deploying to Vercel

This project is structured natively for **Vercel** (`public/` static frontend + `api/*.py` Python Serverless Functions + root `requirements.txt`):

### Option A: Deploy via GitHub + Vercel Dashboard
1. Push your repository to GitHub (`.gitignore` ensures `.env` is never committed).
2. In the Vercel Dashboard, click **Add New → Project** and import your GitHub repository.
3. Leave **Framework Preset** as `Other` (no build command needed).
4. Under **Environment Variables**, add:
   - Name: `OPENWEATHER_KEY`
   - Value: your active OpenWeather API key
5. Click **Deploy**.

### Option B: Deploy via Vercel CLI
```bash
npm i -g vercel
vercel
vercel env add OPENWEATHER_KEY
vercel --prod
```

---

## How the API Key Is Protected

- **Stored in `.env`, never in source code:** `weather_service.py` loads `OPENWEATHER_KEY` at runtime using `python-dotenv` (`load_dotenv()` + `os.getenv("OPENWEATHER_KEY")`).
- **Excluded from version control:** `.gitignore` explicitly ignores `.env` and `.env.local`. Verify with `git status` before pushing so the key is never committed.
- **Server-side isolation in Web mode:** All OpenWeatherMap HTTP requests run inside Python (`server.py` -> `weather_service.py`). The browser only calls `/api/weather?city=...`, so your API key is never exposed in HTML, CSS, JavaScript, or browser network traffic.
- **Rate-limit protection:** Successful city responses are cached in memory for 5 minutes (`CACHE_TTL_SECONDS = 300`) to avoid exceeding OpenWeather's free-tier request limits.

---

## Running Tests

```bash
python -m unittest discover -s tests -v
```
