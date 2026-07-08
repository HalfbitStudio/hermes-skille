---
name: garmin-connect
description: 'Umbrella skill for Garmin Connect data integration via MCP — activities, body composition, bike trends, weight tracking, and activity exports.'
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [garmin, mcp, cycling, health, weight, activities, trends]
    related_skills: [mcporter, native-mcp]
---

# garmin-connect

Umbrella skill for all Garmin Connect data integration via the `garmin_mcp` MCP server. Covers fetching activities, body composition, bike performance trends, weight tracking, and activity/workout exports.

## Prerequisites

- Node.js (for `npx` / mcporter)
- Garmin MCP server: `uvx --python 3.12 --from git+https://github.com/Taxuspt/garmin_mcp garmin-mcp`
- Credentials: Garmin Connect login (handled by the MCP server)

## Accessing Garmin MCP

### Option A: Native MCP (preferred if configured)

If the `garmin` MCP server is registered in Hermes config, tools are available directly as `mcp_garmin_*` — no mcporter needed. Use them directly with tool calls.

### Option B: mcporter CLI (ad-hoc)

STDIO wrapper command for all mcporter calls:

```
GARMIN_MCP="uvx --python 3.12 --from git+https://github.com/Taxuspt/garmin_mcp garmin-mcp"
```

List available tools:
```bash
npx -y mcporter list --stdio "$GARMIN_MCP" --name garmin --output json
```

Call a tool:
```bash
npx -y mcporter call --stdio "$GARMIN_MCP" <tool_name> key=value --output json
```

## MCP Tool Catalog

### Activity Tools

| Tool | Purpose |
|------|---------|
| `get_activities` | Paginated list (newest first). Params: `start`, `limit` (max 100) |
| `get_activities_by_date` | Date-range list. Params: `start_date`, `end_date`, `activity_type` (optional filter) |
| `get_activities_fordate` | Single-day activities. Param: `date` |
| `get_activity` | Full details for one activity. Param: `activity_id` |
| `count_activities` | Total activity count |
| `get_activity_types` | All supported activity types (for filtering) |
| `get_activity_splits` | Distance/time splits |
| `get_activity_split_summaries` | Split summary stats |
| `get_activity_typed_splits` | Typed splits (by sport) |
| `get_activity_hr_in_timezones` | HR zone breakdown for an activity |
| `get_activity_weather` | Weather during activity |
| `get_activity_exercise_sets` | Strength training sets |
| `get_activity_gear` | Gear used in activity |
| `get_training_effect` | Aerobic/anaerobic training effect |

### Workout Tools

| Tool | Purpose |
|------|---------|
| `get_workouts` | List all workouts (IDs + summaries) |
| `get_workout_by_id` | Detailed workout info (accepts numeric ID or UUID) |
| `get_scheduled_workouts` | Workouts on calendar between dates |
| `get_training_plan_workouts` | Training plan workouts for a week |
| `upload_workout` | Create workout from JSON |
| `schedule_workout` | Add workout to calendar |
| `delete_workout` | Remove workout |
| `download_workout` | Download FIT file (**⚠️ see pitfalls below**) |

### Body Composition / Weight Tools

| Tool | Purpose |
|------|---------|
| `get_body_composition` | Body comp for date or range. Params: `start_date`, `end_date` (optional) |
| `get_daily_weigh_ins` | Weigh-in for single date |
| `get_weigh_ins` | Weigh-ins in date range |
| `add_weigh_in` | Add weight. Params: `weight`, `unit_key` (kg/lb) |
| `add_weigh_in_with_timestamps` | Add weight with explicit timestamps |
| `delete_weigh_ins` | Remove weigh-ins for a date |
| `add_body_composition` | Add full body comp entry |
| `get_stats_and_body` | Daily stats + body comp combined |

### Health / Wellness Tools

| Tool | Purpose |
|------|---------|
| `get_stats` | Daily summary (steps, calories, HR, stress, sleep) |
| `get_heart_rates` / `get_heart_rates_summary` | Full HR timeseries / compact summary |
| `get_rhr_day` | Resting heart rate |
| `get_hrv_data` | HRV data |
| `get_sleep_data` / `get_sleep_summary` | Full sleep / compact summary |
| `get_body_battery` | Body battery with events |
| `get_stress_data` / `get_stress_summary` | Stress timeseries / summary |
| `get_daily_steps` / `get_weekly_steps` | Steps in range / weekly aggregates |
| `get_training_status` / `get_training_readiness` | Training load & readiness |
| `get_lactate_threshold` | Lactate threshold data |
| `get_race_predictions` | Predicted race times |
| `get_endurance_score` / `get_hill_score` | Endurance & hill metrics |

---

## Workflow 1: Fetch Recent Activities

### Quick fetch (paginated)
1. Call `get_activities(start=0, limit=10)` — returns newest 10.
2. Iterate `start` in increments of `limit` for older activities.

### Date-range fetch
1. Call `get_activities_by_date(start_date, end_date)`.
2. Optionally filter by `activity_type` (e.g., `"cycling"`, `"running"`).
3. Use `get_activity_types()` first to discover valid type strings.

### Per-activity details
For each activity of interest, call `get_activity(activity_id)` to get full metrics:
- `avg_hr_bpm`, `max_hr_bpm`
- `avg_speed_mps` (convert: `× 3.6` → km/h)
- `avg_power_watts` (only for power-meter activities)
- `distance_meters`, `duration_seconds`, `calories`

---

## Workflow 2: Activity Details & Exports

1. Fetch activity list → pick target `activity_id`.
2. Call `get_activity(activity_id)` for full details.
3. For splits: `get_activity_splits(activity_id)`.
4. For HR zones: `get_activity_hr_in_timezones(activity_id)`.

### Export caveats (see `references/activity-export.md`)
- `download_workout` expects a **workout_id**, NOT an activity_id.
- Use `get_workouts()` to find matching workout IDs.
- Do NOT assume `activity_id == workout_id`.

---

## Workflow 3: Body Composition / Weigh-in Checks

### Check if weigh-in exists for a date
1. Call `get_body_composition(start_date=date, end_date=date)`.
2. If `dateWeightList` is empty → no data for that date.
3. Otherwise → present (extract weight, body fat, etc.).

### Fetch weight trend over time
1. Call `get_weigh_ins(start_date, end_date)` for a range.
2. Plot or summarize: start weight, end weight, delta, trend direction.

### Add a weigh-in
Call `add_weigh_in(weight=<kg>, unit_key="kg")`.

**See `references/weighin-check.md` for the detailed check procedure.**

---

## Workflow 4: Bike Health Trends

1. **Fetch cycling activities**: `get_activities_by_date(start, end, activity_type="cycling")`.
2. **Get details per activity**: `get_activity(activity_id)`.
3. **Extract metrics**: avg HR, avg speed (m/s → km/h), avg power.
4. **Summarize**: median, min, max, trend over time windows.

**See `references/bike-health-trends.md` for the full trend analysis workflow.**

---

## Workflow 5: Weight Trends

1. Call `get_weigh_ins(start_date, end_date)`.
2. Parse entries: each has `weight`, `timestamp`, `dateTimestamp`.
3. Compute: start/end delta, rolling average, overall trend.
4. For body comp details: `get_body_composition(start_date, end_date)` adds body fat %, muscle mass, etc.

---

## Pitfalls

### ⚠️ activity_id vs workout_id
- `get_activities` returns **activity IDs** (e.g., `22249706156`).
- `download_workout` requires a **workout ID** from `get_workouts`.
- These are DIFFERENT namespaces — do not mix them up.
- `download_workout(activity_id)` will return 404.

### ⚠️ String-to-float conversion
- Some MCP responses return numeric values as **strings** (e.g., `"avg_speed_mps": "4.17"`).
- Always cast to float before arithmetic: `float(value) * 3.6`.
- Handle `None` / missing values gracefully.

### ⚠️ Speed units
- Garmin MCP returns speed in **meters per second**.
- Convert to km/h: `speed_mps * 3.6`.
- Convert to mph: `speed_mps * 2.237`.

### ⚠️ Null power data
- `avg_power_watts` is only present for activities with a power meter.
- Filter out `None` values before computing averages.

### ⚠️ Pagination limits
- `get_activities` limit max is 100 per call.
- For large histories, paginate: `start=0`, `start=100`, etc.

### ⚠️ Activity type strings
- Use `get_activity_types()` to discover valid filter strings.
- Common types: `"cycling"`, `"running"`, `"swimming"`, `"strength_training"`.

---

## References

- `references/bike-health-trends.md` — Detailed bike trend analysis workflow
- `references/activity-export.md` — Activity/workout export caveats
- `references/weighin-check.md` — Body composition check procedure

## Verification Checklist

- [ ] Confirm activity IDs match expected sport type
- [ ] Convert speed from m/s to km/h before displaying
- [ ] Handle null/missing power data
- [ ] Use correct ID type (activity vs workout) for exports
- [ ] Cast string numerics to float before computation
