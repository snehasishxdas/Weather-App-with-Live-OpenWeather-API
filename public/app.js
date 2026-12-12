(() => {
  "use strict";

  const state = {
    city: "London",
    units: "metric",
    forecastView: "cards",
    lastBundle: null,
    recentCities: loadRecentCities(),
    particleMode: "clear-day",
  };

  const els = {
    body: document.body,
    form: document.getElementById("search-form"),
    input: document.getElementById("city-input"),
    searchBtn: document.getElementById("search-btn"),
    refreshBtn: document.getElementById("refresh-btn"),
    unitBtns: document.querySelectorAll(".unit-btn"),
    viewBtns: document.querySelectorAll(".view-btn"),
    presetChips: document.querySelectorAll("#preset-chips .city-chip"),
    recentGroup: document.getElementById("recent-group"),
    recentChips: document.getElementById("recent-chips"),
    sourceBadge: document.getElementById("source-badge"),
    sourceBadgeText: document.getElementById("source-badge-text"),
    errorBanner: document.getElementById("error-banner"),
    errorTitle: document.getElementById("error-title"),
    errorMessage: document.getElementById("error-message"),
    retryBtn: document.getElementById("retry-btn"),
    samplePreviewBtn: document.getElementById("sample-preview-btn"),
    dashboard: document.getElementById("dashboard"),
    cityName: document.getElementById("city-name"),
    countryPill: document.getElementById("country-pill"),
    localTime: document.getElementById("local-time"),
    coordLine: document.getElementById("coord-line"),
    heroIllustration: document.getElementById("hero-illustration"),
    currentTemp: document.getElementById("current-temp"),
    currentUnit: document.getElementById("current-unit"),
    conditionDesc: document.getElementById("condition-desc"),
    feelsLike: document.getElementById("feels-like"),
    tempMax: document.getElementById("temp-max"),
    tempMin: document.getElementById("temp-min"),
    daylightDuration: document.getElementById("daylight-duration"),
    sunriseTime: document.getElementById("sunrise-time"),
    sunsetTime: document.getElementById("sunset-time"),
    sunArcProgress: document.getElementById("sun-arc-progress"),
    sunMarker: document.getElementById("sun-marker"),
    sunMarkerGlow: document.getElementById("sun-marker-glow"),
    humidityTag: document.getElementById("humidity-tag"),
    humidityVal: document.getElementById("humidity-val"),
    humidityBar: document.getElementById("humidity-bar"),
    windDirLabel: document.getElementById("wind-dir-label"),
    windVal: document.getElementById("wind-val"),
    windGust: document.getElementById("wind-gust"),
    compassNeedle: document.getElementById("compass-needle"),
    pressureTag: document.getElementById("pressure-tag"),
    pressureVal: document.getElementById("pressure-val"),
    visibilityTag: document.getElementById("visibility-tag"),
    visibilityVal: document.getElementById("visibility-val"),
    cloudsTag: document.getElementById("clouds-tag"),
    cloudsVal: document.getElementById("clouds-val"),
    cloudsBar: document.getElementById("clouds-bar"),
    popVal: document.getElementById("pop-val"),
    popBar: document.getElementById("pop-bar"),
    hourlyChart: document.getElementById("hourly-chart-container"),
    forecastCards: document.getElementById("forecast-cards"),
    forecastTableWrap: document.getElementById("forecast-table-wrap"),
    forecastTableBody: document.getElementById("forecast-table-body"),
  };

  function loadRecentCities() {
    try {
      const raw = localStorage.getItem("aerocast_recent_cities");
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed.slice(0, 6) : [];
    } catch {
      return [];
    }
  }

  function saveRecentCity(city) {
    const clean = (city || "").trim();
    if (!clean) return;
    const filtered = state.recentCities.filter(
      (item) => item.toLowerCase() !== clean.toLowerCase()
    );
    state.recentCities = [clean, ...filtered].slice(0, 6);
    try {
      localStorage.setItem("aerocast_recent_cities", JSON.stringify(state.recentCities));
    } catch {
      // Ignore storage quota errors
    }
    renderRecentChips();
  }

  function renderRecentChips() {
    if (!state.recentCities.length) {
      els.recentGroup.hidden = true;
      return;
    }
    els.recentGroup.hidden = false;
    els.recentChips.innerHTML = "";
    state.recentCities.forEach((city) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "city-chip";
      if (city.toLowerCase() === state.city.toLowerCase()) {
        btn.classList.add("active");
      }
      btn.textContent = city;
      btn.addEventListener("click", () => loadCity(city));
      els.recentChips.appendChild(btn);
    });
  }

  function highlightActiveChips(cityName) {
    document.querySelectorAll(".city-chip").forEach((chip) => {
      const target = (chip.dataset.city || chip.textContent || "").toLowerCase();
      chip.classList.toggle("active", target === cityName.toLowerCase());
    });
  }

  function formatTemp(val, showDecimal = true) {
    if (val === null || val === undefined || Number.isNaN(Number(val))) return "--";
    return showDecimal ? Number(val).toFixed(1) : Math.round(Number(val)).toString();
  }

  function getWeatherSvg(iconCode = "01d") {
    const code = String(iconCode || "01d");
    const isNight = code.endsWith("n");
    const base = code.slice(0, 2);

    const sun = `<circle cx="32" cy="28" r="11" fill="url(#wSun)" />
      <g stroke="#FDE047" stroke-width="2.5" stroke-linecap="round">
        <line x1="32" y1="9" x2="32" y2="13"/>
        <line x1="32" y1="43" x2="32" y2="47"/>
        <line x1="13" y1="28" x2="17" y2="28"/>
        <line x1="47" y1="28" x2="51" y2="28"/>
        <line x1="19" y1="15" x2="22" y2="18"/>
        <line x1="42" y1="38" x2="45" y2="41"/>
        <line x1="45" y1="15" x2="42" y2="18"/>
        <line x1="22" y1="38" x2="19" y2="41"/>
      </g>`;

    const moon = `<path d="M38 16a14 14 0 1 0 12 20.5A11.5 11.5 0 0 1 38 16Z" fill="url(#wMoon)" />
      <circle cx="46" cy="18" r="1.6" fill="#E0E7FF" />
      <circle cx="20" cy="18" r="1.2" fill="#E0E7FF" />`;

    const cloud = `<path d="M18 46h28a9 9 0 0 0 1-17.94A12 12 0 0 0 23.4 26.5 8 8 0 0 0 18 46Z" fill="url(#wCloud)" />`;
    const darkCloud = `<path d="M18 44h28a9 9 0 0 0 1-17.94A12 12 0 0 0 23.4 24.5 8 8 0 0 0 18 44Z" fill="url(#wDarkCloud)" />`;

    const defs = `<defs>
      <linearGradient id="wSun" x1="21" y1="17" x2="43" y2="39" gradientUnits="userSpaceOnUse">
        <stop stop-color="#FEF08A"/><stop offset="1" stop-color="#F97316"/>
      </linearGradient>
      <linearGradient id="wMoon" x1="24" y1="16" x2="48" y2="42" gradientUnits="userSpaceOnUse">
        <stop stop-color="#E0E7FF"/><stop offset="1" stop-color="#818CF8"/>
      </linearGradient>
      <linearGradient id="wCloud" x1="16" y1="22" x2="48" y2="48" gradientUnits="userSpaceOnUse">
        <stop stop-color="#F8FAFC"/><stop offset="1" stop-color="#CBD5E1"/>
      </linearGradient>
      <linearGradient id="wDarkCloud" x1="16" y1="20" x2="48" y2="46" gradientUnits="userSpaceOnUse">
        <stop stop-color="#CBD5E1"/><stop offset="1" stop-color="#64748B"/>
      </linearGradient>
    </defs>`;

    let body = "";
    if (base === "01") {
      body = isNight ? moon : sun;
    } else if (base === "02") {
      body = `${isNight ? moon : sun}<g transform="translate(2,4)">${cloud}</g>`;
    } else if (base === "03" || base === "04") {
      body = `${darkCloud}<g transform="translate(-4,3) scale(0.92)">${cloud}</g>`;
    } else if (base === "09" || base === "10") {
      body = `${base === "10" ? (isNight ? moon : sun) : ""}${darkCloud}
        <g stroke="#60A5FA" stroke-width="2.6" stroke-linecap="round">
          <line x1="24" y1="49" x2="21" y2="56"/>
          <line x1="33" y1="49" x2="30" y2="56"/>
          <line x1="42" y1="49" x2="39" y2="56"/>
        </g>`;
    } else if (base === "11") {
      body = `${darkCloud}
        <polygon points="33,44 26,53 32,53 29,60 40,49 34,49" fill="#FACC15" />`;
    } else if (base === "13") {
      body = `${cloud}
        <g fill="#E0F2FE">
          <circle cx="24" cy="52" r="2.3"/><circle cx="33" cy="55" r="2.3"/><circle cx="42" cy="52" r="2.3"/>
        </g>`;
    } else {
      body = `${cloud}
        <g stroke="#94A3B8" stroke-width="2.5" stroke-linecap="round">
          <line x1="16" y1="50" x2="48" y2="50"/>
          <line x1="20" y1="56" x2="44" y2="56"/>
        </g>`;
    }

    return `<svg viewBox="0 0 64 64" fill="none">${defs}${body}</svg>`;
  }

  function applyTheme(iconCode = "01d") {
    const code = String(iconCode || "01d");
    const isNight = code.endsWith("n");
    const base = code.slice(0, 2);

    let themeClass = "theme-clear-day";
    let particleMode = "clear-day";

    if (base === "01") {
      themeClass = isNight ? "theme-clear-night" : "theme-clear-day";
      particleMode = isNight ? "stars" : "clear-day";
    } else if (base === "02" || base === "03" || base === "04") {
      themeClass = isNight ? "theme-clear-night" : "theme-clouds";
      particleMode = isNight ? "stars" : "clouds";
    } else if (base === "09" || base === "10") {
      themeClass = "theme-rain";
      particleMode = "rain";
    } else if (base === "11") {
      themeClass = "theme-storm";
      particleMode = "rain";
    } else if (base === "13") {
      themeClass = "theme-snow";
      particleMode = "snow";
    } else {
      themeClass = "theme-mist";
      particleMode = "clouds";
    }

    els.body.className = themeClass;
    state.particleMode = particleMode;
  }

  function updateSunArc(cur) {
    els.sunriseTime.textContent = cur.sunrise_local || "--:--";
    els.sunsetTime.textContent = cur.sunset_local || "--:--";

    if (!cur.sunrise || !cur.sunset || cur.sunset <= cur.sunrise) {
      els.daylightDuration.textContent = "—";
      return;
    }

    const totalSec = cur.sunset - cur.sunrise;
    const hrs = Math.floor(totalSec / 3600);
    const mins = Math.round((totalSec % 3600) / 60);
    els.daylightDuration.textContent = `${hrs}h ${mins}m daylight`;

    const nowSec = cur.dt || Date.now() / 1000;
    const progress = Math.max(0, Math.min(1, (nowSec - cur.sunrise) / totalSec));

    // Quadratic point along arc M 28 74 A 132 108 0 0 1 292 74
    const pathEl = els.sunArcProgress;
    const totalLen = pathEl.getTotalLength();
    pathEl.style.strokeDasharray = `${totalLen}`;
    pathEl.style.strokeDashoffset = `${totalLen * (1 - progress)}`;

    const pt = pathEl.getPointAtLength(totalLen * progress);
    els.sunMarker.setAttribute("cx", pt.x.toFixed(1));
    els.sunMarker.setAttribute("cy", pt.y.toFixed(1));
    els.sunMarkerGlow.setAttribute("cx", pt.x.toFixed(1));
    els.sunMarkerGlow.setAttribute("cy", pt.y.toFixed(1));
  }

  function renderHourlyChart(hourly, unitSymbol) {
    if (!hourly || hourly.length < 2) {
      els.hourlyChart.innerHTML = `<p class="section-sub">Hourly forecast unavailable.</p>`;
      return;
    }

    const width = 760;
    const height = 210;
    const padX = 42;
    const padTop = 34;
    const padBottom = 40;
    const plotW = width - padX * 2;
    const plotH = height - padTop - padBottom;

    const temps = hourly.map((h) => Number(h.temp ?? 0));
    const minT = Math.min(...temps);
    const maxT = Math.max(...temps);
    const spanT = Math.max(maxT - minT, 2);

    const points = hourly.map((item, idx) => {
      const x = padX + (idx / (hourly.length - 1)) * plotW;
      const y = padTop + plotH - ((Number(item.temp ?? minT) - minT) / spanT) * (plotH * 0.78);
      return { x, y, item };
    });

    // Smooth SVG path
    let lineD = `M ${points[0].x.toFixed(1)} ${points[0].y.toFixed(1)}`;
    for (let i = 0; i < points.length - 1; i++) {
      const p0 = points[i];
      const p1 = points[i + 1];
      const cx = ((p0.x + p1.x) / 2).toFixed(1);
      lineD += ` C ${cx} ${p0.y.toFixed(1)}, ${cx} ${p1.y.toFixed(1)}, ${p1.x.toFixed(1)} ${p1.y.toFixed(1)}`;
    }
    const baseY = (padTop + plotH).toFixed(1);
    const areaD = `${lineD} L ${points[points.length - 1].x.toFixed(1)} ${baseY} L ${points[0].x.toFixed(1)} ${baseY} Z`;

    const rainBars = points
      .map(({ x, item }) => {
        const pop = Number(item.pop || 0);
        const barH = (pop / 100) * 34;
        return `<rect x="${(x - 8).toFixed(1)}" y="${(padTop + plotH - barH).toFixed(1)}" width="16" height="${barH.toFixed(1)}" rx="4" fill="rgba(129, 140, 248, 0.28)" />`;
      })
      .join("");

    const nodes = points
      .map(({ x, y, item }) => {
        const tempLabel = `${Math.round(Number(item.temp ?? 0))}${unitSymbol}`;
        const popLabel = item.pop > 0 ? `${item.pop}%` : "";
        return `
          <g>
            <circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4.5" fill="#38bdf8" stroke="#0b1120" stroke-width="2" />
            <text x="${x.toFixed(1)}" y="${(y - 12).toFixed(1)}" text-anchor="middle" fill="#f8fafc" font-size="12" font-weight="700" font-family="Plus Jakarta Sans, sans-serif">${tempLabel}</text>
            <text x="${x.toFixed(1)}" y="${(height - 18).toFixed(1)}" text-anchor="middle" fill="#94a3b8" font-size="11" font-family="JetBrains Mono, monospace">${item.time}</text>
            <text x="${x.toFixed(1)}" y="${(height - 4).toFixed(1)}" text-anchor="middle" fill="#818cf8" font-size="10" font-family="JetBrains Mono, monospace">${popLabel}</text>
          </g>
        `;
      })
      .join("");

    els.hourlyChart.innerHTML = `
      <svg viewBox="0 0 ${width} ${height}" class="hourly-svg" role="img" aria-label="24-hour temperature and rain chart">
        <defs>
          <linearGradient id="tempAreaGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.32" />
            <stop offset="100%" stop-color="#38bdf8" stop-opacity="0.0" />
          </linearGradient>
        </defs>
        <line x1="${padX}" y1="${baseY}" x2="${width - padX}" y2="${baseY}" stroke="rgba(148,163,184,0.16)" />
        ${rainBars}
        <path d="${areaD}" fill="url(#tempAreaGrad)" />
        <path d="${lineD}" fill="none" stroke="#38bdf8" stroke-width="3" stroke-linecap="round" />
        ${nodes}
      </svg>
    `;
  }

  function renderForecast(bundle) {
    const forecast = bundle.forecast || [];
    const unit = bundle.unit_symbol || "°C";
    const windUnit = bundle.wind_unit || "m/s";

    const allMins = forecast.map((d) => Number(d.temp_min ?? d.temp ?? 0));
    const allMaxs = forecast.map((d) => Number(d.temp_max ?? d.temp ?? 0));
    const globalMin = allMins.length ? Math.min(...allMins) : 0;
    const globalMax = allMaxs.length ? Math.max(...allMaxs) : 10;
    const totalSpan = Math.max(globalMax - globalMin, 1);

    els.forecastCards.innerHTML = forecast
      .map((day) => {
        const dMin = Number(day.temp_min ?? day.temp ?? 0);
        const dMax = Number(day.temp_max ?? day.temp ?? 0);
        const leftPct = Math.max(0, ((dMin - globalMin) / totalSpan) * 100);
        const widthPct = Math.max(12, ((dMax - dMin) / totalSpan) * 100);

        return `
          <article class="forecast-day-card">
            <div class="f-day-head">
              <span class="f-day-name">${day.day_name || ""}</span>
              <span class="f-date">${day.date_label || ""}</span>
            </div>
            <div class="f-icon-row">
              <div class="f-icon-wrap">${getWeatherSvg(day.icon)}</div>
              <strong class="f-temp-main">${formatTemp(day.temp, false)}${unit}</strong>
            </div>
            <p class="f-desc">${day.description || ""}</p>
            <div class="f-range-wrap">
              <div class="f-range-labels">
                <span>${formatTemp(dMin, false)}°</span>
                <span>${formatTemp(dMax, false)}°</span>
              </div>
              <div class="f-range-track">
                <div class="f-range-bar" style="left:${leftPct.toFixed(1)}%; width:${Math.min(100 - leftPct, widthPct).toFixed(1)}%;"></div>
              </div>
            </div>
            <div class="f-meta-foot">
              <span>Hum ${day.humidity ?? "--"}%</span>
              <span>Rain ${day.pop ?? 0}%</span>
            </div>
          </article>
        `;
      })
      .join("");

    els.forecastTableBody.innerHTML = forecast
      .map(
        (day) => `
          <tr>
            <td>${day.date_label || ""}</td>
            <td><strong>${day.day_name || ""}</strong></td>
            <td>
              <span class="table-cond-cell">
                <span class="table-icon">${getWeatherSvg(day.icon)}</span>
                <span>${day.description || ""}</span>
              </span>
            </td>
            <td><strong>${formatTemp(day.temp, true)}${unit}</strong></td>
            <td>${formatTemp(day.temp_min, true)}° / ${formatTemp(day.temp_max, true)}°</td>
            <td>${day.humidity ?? "--"}%</td>
            <td>${day.wind_speed ?? "--"} ${windUnit}</td>
            <td>${day.pop ?? 0}%</td>
          </tr>
        `
      )
      .join("");
  }

  function renderBundle(bundle, { isSample = false } = {}) {
    state.lastBundle = bundle;
    const cur = bundle.current || {};
    const unit = bundle.unit_symbol || "°C";
    const windUnit = bundle.wind_unit || "m/s";

    els.errorBanner.hidden = true;
    els.dashboard.hidden = false;

    applyTheme(cur.icon);

    els.cityName.textContent = cur.city || state.city;
    els.countryPill.textContent = cur.country || "--";
    els.localTime.textContent = cur.local_time_str || "";
    const lat = cur.coord?.lat;
    const lon = cur.coord?.lon;
    els.coordLine.textContent =
      lat !== undefined && lon !== undefined ? `${Number(lat).toFixed(2)}°, ${Number(lon).toFixed(2)}°` : "";

    els.heroIllustration.innerHTML = getWeatherSvg(cur.icon);
    els.currentTemp.textContent = formatTemp(cur.temp, true);
    els.currentUnit.textContent = unit;
    els.conditionDesc.textContent = cur.description || "—";
    els.feelsLike.textContent = `${formatTemp(cur.feels_like, true)}${unit}`;
    els.tempMax.textContent = `${formatTemp(cur.temp_max, false)}${unit}`;
    els.tempMin.textContent = `${formatTemp(cur.temp_min, false)}${unit}`;

    updateSunArc(cur);

    // Humidity
    const humidity = Number(cur.humidity ?? 0);
    els.humidityVal.textContent = `${cur.humidity ?? "--"}%`;
    els.humidityBar.style.width = `${Math.max(0, Math.min(100, humidity))}%`;
    els.humidityTag.textContent = humidity >= 75 ? "Humid" : humidity <= 35 ? "Dry" : "Comfortable";

    // Wind
    els.windVal.textContent = `${cur.wind_speed ?? "--"} ${windUnit}`;
    els.windDirLabel.textContent = cur.wind_dir || "--";
    els.windGust.textContent =
      cur.wind_gust !== null && cur.wind_gust !== undefined
        ? `Gusts up to ${cur.wind_gust} ${windUnit}`
        : "Steady flow";
    els.compassNeedle.style.transform = `rotate(${Number(cur.wind_deg || 0)}deg)`;

    // Pressure
    const pressure = cur.pressure;
    els.pressureVal.textContent = `${pressure ?? "--"} hPa`;
    els.pressureTag.textContent =
      pressure >= 1020 ? "High" : pressure && pressure <= 1005 ? "Low" : "Normal";

    // Visibility
    const visKm =
      cur.visibility !== null && cur.visibility !== undefined
        ? (Number(cur.visibility) / 1000).toFixed(1)
        : null;
    els.visibilityVal.textContent = visKm !== null ? `${visKm} km` : "--";
    els.visibilityTag.textContent = visKm >= 8 ? "Clear" : visKm ? "Reduced" : "--";

    // Clouds
    const clouds = Number(cur.clouds ?? 0);
    els.cloudsVal.textContent = `${cur.clouds ?? "--"}%`;
    els.cloudsBar.style.width = `${Math.max(0, Math.min(100, clouds))}%`;
    els.cloudsTag.textContent = clouds >= 70 ? "Overcast" : clouds >= 30 ? "Partly" : "Clear";

    // Next 3h Rain Probability
    const nextPop = Number((bundle.hourly && bundle.hourly[0]?.pop) ?? 0);
    els.popVal.textContent = `${nextPop}%`;
    els.popBar.style.width = `${Math.max(0, Math.min(100, nextPop))}%`;

    renderHourlyChart(bundle.hourly || [], unit);
    renderForecast(bundle);

    // Status badge
    els.sourceBadge.className = "source-badge";
    if (isSample) {
      els.sourceBadge.classList.add("is-sample");
      els.sourceBadgeText.textContent = "SAMPLE PREVIEW (NOT LIVE)";
    } else if (bundle.cached) {
      els.sourceBadge.classList.add("is-cached");
      els.sourceBadgeText.textContent = `Cached (${bundle.cache_age_seconds}s)`;
    } else {
      els.sourceBadge.classList.add("is-live");
      els.sourceBadgeText.textContent = "Live OpenWeather";
    }

    if (!isSample && cur.city) {
      state.city = cur.city;
      saveRecentCity(cur.city);
      highlightActiveChips(cur.city);
    }
  }

  function showError(message, errorType) {
    els.errorBanner.hidden = false;
    els.errorTitle.textContent =
      errorType === "not_found"
        ? "City Not Found (404)"
        : errorType === "invalid_key"
        ? "OpenWeather API Key Returned 401"
        : "Could Not Reach OpenWeather API";
    els.errorMessage.textContent = message;
    els.samplePreviewBtn.hidden = errorType !== "invalid_key" && errorType !== "missing_key";

    els.sourceBadge.className = "source-badge is-error";
    els.sourceBadgeText.textContent =
      errorType === "invalid_key" ? "API Key Inactive (401)" : "API Error";

    if (!state.lastBundle) {
      els.dashboard.hidden = true;
    }
  }

  function setLoading(isLoading) {
    els.searchBtn.disabled = isLoading;
    els.refreshBtn.classList.toggle("spinning", isLoading);
    els.dashboard.classList.toggle("is-loading", isLoading);
  }

  async function loadCity(city, { forceRefresh = false } = {}) {
    const cleanCity = (city || "").trim();
    if (!cleanCity) {
      showError("Please enter a city name.", "validation");
      return;
    }

    state.city = cleanCity;
    els.input.value = cleanCity;
    highlightActiveChips(cleanCity);
    setLoading(true);

    try {
      const params = new URLSearchParams({
        city: cleanCity,
        units: state.units,
        refresh: forceRefresh ? "1" : "0",
      });
      const res = await fetch(`/api/weather?${params.toString()}`);
      const data = await res.json();

      if (!res.ok) {
        showError(data.error || `Request failed with status ${res.status}`, data.error_type);
        return;
      }

      renderBundle(data, { isSample: false });
    } catch {
      showError(
        "Unable to reach the weather API service. Please check your internet connection and try again.",
        "network"
      );
    } finally {
      setLoading(false);
    }
  }

  function buildSamplePreviewBundle() {
    const isMetric = state.units === "metric";
    const t = (c) => (isMetric ? c : Number(((c * 9) / 5 + 32).toFixed(1)));
    const nowSec = Math.floor(Date.now() / 1000);
    return {
      units: state.units,
      unit_symbol: isMetric ? "°C" : "°F",
      wind_unit: isMetric ? "m/s" : "mph",
      current: {
        city: state.city || "London",
        country: "PREVIEW",
        coord: { lat: 51.51, lon: -0.13 },
        temp: t(18.4),
        feels_like: t(17.9),
        temp_min: t(15.2),
        temp_max: t(21.0),
        humidity: 64,
        pressure: 1016,
        description: "Scattered clouds (Sample Preview)",
        condition: "Clouds",
        icon: "02d",
        wind_speed: isMetric ? 4.6 : 10.3,
        wind_deg: 235,
        wind_dir: "SW",
        wind_gust: isMetric ? 6.8 : 15.2,
        clouds: 38,
        visibility: 10000,
        sunrise: nowSec - 18000,
        sunset: nowSec + 21600,
        sunrise_local: "06:14",
        sunset_local: "19:42",
        dt: nowSec,
        local_time_str: "Sample Preview · Activate key in .env for live data",
      },
      hourly: [
        { time: "12:00", temp: t(18.4), pop: 10 },
        { time: "15:00", temp: t(20.6), pop: 15 },
        { time: "18:00", temp: t(19.1), pop: 20 },
        { time: "21:00", temp: t(16.2), pop: 35 },
        { time: "00:00", temp: t(14.0), pop: 45 },
        { time: "03:00", temp: t(13.1), pop: 25 },
        { time: "06:00", temp: t(14.5), pop: 10 },
        { time: "09:00", temp: t(17.3), pop: 5 },
      ],
      forecast: [
        { date_label: "Day 1", day_name: "Mon", temp: t(18.4), temp_min: t(13.1), temp_max: t(21.0), humidity: 64, wind_speed: 4.6, pop: 20, description: "Scattered clouds", icon: "02d" },
        { date_label: "Day 2", day_name: "Tue", temp: t(20.2), temp_min: t(14.0), temp_max: t(22.5), humidity: 55, wind_speed: 3.8, pop: 10, description: "Clear sky", icon: "01d" },
        { date_label: "Day 3", day_name: "Wed", temp: t(16.5), temp_min: t(12.2), temp_max: t(17.8), humidity: 81, wind_speed: 6.4, pop: 75, description: "Moderate rain", icon: "10d" },
        { date_label: "Day 4", day_name: "Thu", temp: t(15.8), temp_min: t(11.4), temp_max: t(18.1), humidity: 72, wind_speed: 5.1, pop: 30, description: "Broken clouds", icon: "04d" },
        { date_label: "Day 5", day_name: "Fri", temp: t(19.7), temp_min: t(13.5), temp_max: t(22.0), humidity: 58, wind_speed: 3.5, pop: 5, description: "Few clouds", icon: "02d" },
      ],
      cached: false,
      cache_age_seconds: 0,
    };
  }

  // Particle Canvas Engine
  function startParticles() {
    const canvas = document.getElementById("weather-particles");
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    let width = 0;
    let height = 0;

    function resize() {
      width = canvas.width = window.innerWidth;
      height = canvas.height = window.innerHeight;
    }
    resize();
    window.addEventListener("resize", resize);

    const particles = Array.from({ length: 75 }, () => ({
      x: Math.random() * window.innerWidth,
      y: Math.random() * window.innerHeight,
      r: Math.random() * 2 + 0.6,
      vx: (Math.random() - 0.5) * 0.4,
      vy: Math.random() * 0.8 + 0.3,
      alpha: Math.random() * 0.55 + 0.15,
    }));

    function frame() {
      ctx.clearRect(0, 0, width, height);
      const mode = state.particleMode;

      for (const p of particles) {
        if (mode === "rain") {
          p.x -= 1.2;
          p.y += 10.5;
          ctx.strokeStyle = `rgba(147, 197, 253, ${p.alpha * 0.65})`;
          ctx.lineWidth = 1.1;
          ctx.beginPath();
          ctx.moveTo(p.x, p.y);
          ctx.lineTo(p.x + 2, p.y - 14);
          ctx.stroke();
        } else if (mode === "snow") {
          p.x += Math.sin(p.y * 0.015) * 0.45;
          p.y += p.vy * 1.4;
          ctx.fillStyle = `rgba(224, 242, 254, ${p.alpha * 0.8})`;
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.r * 1.35, 0, Math.PI * 2);
          ctx.fill();
        } else if (mode === "stars") {
          p.y += 0.04;
          const twinkle = 0.3 + Math.abs(Math.sin(Date.now() * 0.001 + p.x)) * 0.55;
          ctx.fillStyle = `rgba(224, 231, 255, ${twinkle})`;
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.r * 0.9, 0, Math.PI * 2);
          ctx.fill();
        } else {
          p.x += p.vx * 0.6;
          p.y -= 0.18;
          ctx.fillStyle = `rgba(255, 255, 255, ${p.alpha * 0.32})`;
          ctx.beginPath();
          ctx.arc(p.x, p.y, p.r, 0, Math.PI * 2);
          ctx.fill();
        }

        if (p.y > height + 20) p.y = -20;
        if (p.y < -20) p.y = height + 20;
        if (p.x > width + 20) p.x = -20;
        if (p.x < -20) p.x = width + 20;
      }

      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  // Event Wiring
  els.form.addEventListener("submit", (e) => {
    e.preventDefault();
    loadCity(els.input.value);
  });

  els.refreshBtn.addEventListener("click", () => {
    loadCity(state.city, { forceRefresh: true });
  });

  els.retryBtn.addEventListener("click", () => {
    loadCity(state.city, { forceRefresh: true });
  });

  els.samplePreviewBtn.addEventListener("click", () => {
    renderBundle(buildSamplePreviewBundle(), { isSample: true });
  });

  els.presetChips.forEach((chip) => {
    chip.addEventListener("click", () => loadCity(chip.dataset.city));
  });

  els.unitBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const nextUnit = btn.dataset.unit;
      if (nextUnit === state.units) return;
      state.units = nextUnit;
      els.unitBtns.forEach((b) => b.classList.toggle("active", b.dataset.unit === nextUnit));
      loadCity(state.city);
    });
  });

  els.viewBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      const view = btn.dataset.view;
      state.forecastView = view;
      els.viewBtns.forEach((b) => b.classList.toggle("active", b.dataset.view === view));
      els.forecastCards.hidden = view !== "cards";
      els.forecastTableWrap.hidden = view !== "table";
    });
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "/" && document.activeElement !== els.input) {
      e.preventDefault();
      els.input.focus();
      els.input.select();
    }
  });

  // Boot
  renderRecentChips();
  startParticles();
  loadCity("London");
})();
