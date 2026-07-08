---
name: wttrin-cycle-window-forecast
description: "Fetch wttr.in JSON forecast for a town and assess rain/feels-like/wind for a specific local time window (e.g., 17:00–20:00) for cycling."
category: data-integration
---

Reusable approach: avoid brittle scraping/browser automation when wttr.in blocks automated scraping.

### Goal
For a given location and local time window, determine:
1) whether opady (rain) occur / risk in the window,
2) approximate temperature odczuwalna (feels like) if available,
3) wind and gusts if available,
then output a short Polish recommendation: **TAK / RACZEJ NIE / NIE** + 1–3 sentence rationale and optional clothing suggestion.

### Steps (HTTP + JSON)
1. Fetch JSON from wttr.in:
   - `GET https://wttr.in/{location_query}?format=j1&lang={lang}`
   - Example: `https://wttr.in/Ostrow+Wielkopolski?format=j1&lang=pl`
2. Determine **tomorrow** in local time using:
   - `current_condition[0].localObsDateTime` (e.g. `YYYY-MM-DD HH:MM AM/PM`)
   - Add +1 day to get tomorrow date `YYYY-MM-DD`.
3. In `weather[]`, find the entry whose `date == tomorrow`.
4. Inspect `tomorrow_entry['hourly']` points:
   - `time` is **minutes from midnight** (e.g. `1200` => 20:00).
   - Read per-hour fields:
     - `FeelsLikeC` (fallback: `tempC`)
     - `chanceofrain`
     - `precipMM`
     - `WindGustKmph`, `windspeedKmph`
     - `weatherDesc[0].value` (e.g. “Patchy rain nearby”)
5. Assess rain in [window_start, window_end]:
   - Collect points with `time` inside the window.
   - If none fall inside (coarse bins), use nearest points around the window midpoint as a proxy.
   - Heuristic:
     - **Risk** if any selected point has `chanceofrain >= 60` or description includes “rain”.
     - **Clear rain** if any selected point has `precipMM > 0` (or strong rain descriptor).
6. Output policy:
   - **TAK**: clear rain expected.
   - **RACZEJ NIE**: mixed / high risk but not “sure”.
   - **NIE**: low rain risk.

### Pitfalls
- WTTR can block scraping in some environments; prefer direct HTTP + JSON parsing.
- If JSON scraping fails (empty/blocked response), fallback: open wttr in a browser view for the same location (e.g. `format=4` or another human-readable format) and use visual parsing to extract the hourly table for the target window.
- Hourly bins can be coarse; the exact 17:00–20:00 range may not contain points—use nearest bins.
- `precipMM` may be 0.0 for many bins; use `chanceofrain` + description primarily.

### Verification (dev-time)
Print the selected hourly points (time, chanceofrain, precipMM, weatherDesc, wind/gust, FeelsLikeC) to validate the window logic.
