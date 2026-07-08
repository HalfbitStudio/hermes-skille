---
name: "youtrack"
description: "Umbrella skill for YouTrack issue management via REST API: list issues, change state, log work time, fetch with full pagination, save locally as JSON. Covers authentication, curl patterns, and pitfalls."
version: "3.0.0"
author: "Hermes Agent"
license: "MIT"
metadata:
  hermes:
    tags: [youtrack, api, curl, pagination, issues, state, time-tracking, workflow, sync]
---

# YouTrack — Complete REST API Reference (Umbrella Skill)

Everything you need to manage YouTrack issues via `curl` + `python3` from the terminal.

---

## 0. Environment & Authentication

YouTrack uses **permanent tokens** (not OAuth). Two env vars control all operations:

```bash
# Required: your permanent token (generate in YouTrack → Profile → Authentication)
export YOUTRACK_TOKEN="your-token-here"

# Required: instance shortname (the part before .youtrack.cloud)
export INSTANCE="twoja-instancja"
```

Convenience aliases (set once per session):

```bash
export YT_BASE="https://${INSTANCE}.youtrack.cloud/api"
export TOKEN="$YOUTRACK_TOKEN"
```

**Never hardcode tokens in scripts or commit them.** Always reference `$YOUTRACK_TOKEN`.

---

## 1. Key API Endpoints

| Operation | Method | Endpoint | Notes |
|---|---|---|---|
| List issues | `GET` | `/api/issues` | Supports `query`, `fields`, `$top`, `$skip` |
| Get single issue | `GET` | `/api/issues/{issueId}` | By `idReadable` (e.g. `HB-42`) or internal ID |
| Update issue | `POST` | `/api/issues/{issueId}` | Body with `customFields` to change state |
| Work items (list) | `GET` | `/api/issues/{issueId}/timeTracking/workItems` | Paginated, fields via `fields` param |
| Work item (create) | `POST` | `/api/issues/{issueId}/timeTracking/workItems` | Body: `date`, `duration`, `text`, `$type` |
| Project custom fields | `GET` | `/api/admin/projects/{projectUUID}/customFields` | Lists available states/values |
| Projects list | `GET` | `/api/admin/projects` | Fields: `id,name,shortName` |

**Base URL pattern**: `https://{INSTANCE}.youtrack.cloud/api`

---

## 2. Common Headers

All requests need:

```bash
-H "Authorization: Bearer $TOKEN"
-H "Accept: application/json"
```

POST/PUT requests also need:

```bash
-H "Content-Type: application/json"
```

---

## 3. Pagination Pattern (`$top` / `$skip`)

YouTrack uses `$top` (page size, max 100) and `$skip` (offset) for pagination.

```bash
TOP=50
SKIP=0

# Each request:
curl -sS -G \
  --data-urlencode "query=assignee: me" \
  --data-urlencode "fields=idReadable,summary,project(id,name),updated,customFields(name,value(name))" \
  --data-urlencode "\$top=$TOP" \
  --data-urlencode "\$skip=$SKIP" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Accept: application/json" \
  "$YT_BASE/issues"
```

**⚠️ `$top`/`$skip` must be URL-encoded** as `\$top`/`\$skip` in shell (the `$` is literal in the query string).

Loop until empty page:

```bash
SKIP=0
while true; do
  curl -sS -G \
    --data-urlencode "query=assignee: me" \
    --data-urlencode "fields=idReadable,summary,customFields(name,value(name))" \
    --data-urlencode "\$top=$TOP" \
    --data-urlencode "\$skip=$SKIP" \
    -H "Authorization: Bearer $TOKEN" \
    -H "Accept: application/json" \
    "$YT_BASE/issues" -o /tmp/yt_page.json

  COUNT=$(python3 -c "import json; print(len(json.load(open('/tmp/yt_page.json'))))")
  [ "$COUNT" -eq 0 ] && break
  # ... process page ...
  SKIP=$((SKIP + TOP))
done
```

---

## 4. Listing Issues Assigned to You (with State Extraction)

### Minimal list

```bash
curl -sS -G \
  --data-urlencode "query=assignee: me" \
  --data-urlencode "fields=idReadable,summary,project(id,name),updated,customFields(name,value(name))" \
  --data-urlencode "\$top=50" \
  --data-urlencode "\$skip=0" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Accept: application/json" \
  "$YT_BASE/issues" \
  -o /tmp/yt_issues.json
```

### Extract state from customFields (Python)

**Critical**: State is stored in `customFields`, NOT in a top-level `state` field.

```python
def get_state(issue):
    for cf in (issue.get("customFields") or []):
        if cf.get("name") in ("State", "Stage"):
            v = cf.get("value")
            if isinstance(v, dict):
                return v.get("name", "")
            if isinstance(v, str):
                return v
    return "(no status)"
```

### Pretty-print issues

```python
import json

with open("/tmp/yt_issues.json") as f:
    issues = json.load(f)

print(f"{'ID':<15} {'State':<20} {'Project':<25} Summary")
print("-" * 90)
for it in issues:
    proj = (it.get("project") or {}).get("name", "")
    print(f"{it['idReadable']:<15} {get_state(it):<20} {proj:<25} {it['summary']}")
```

### Filter by state in query

State names with spaces must use `{}` braces in YouTrack query syntax:

```bash
# Single word states
"query=assignee: me State: Open"

# Multi-word states (must use braces)
"query=assignee: me State: {In Progress}"

# Unresolved only
"query=assignee: me #Unresolved"

# By project + state
"query=assignee: me project: HB State: {In Progress}"
```

---

## 5. Changing Issue State via customFields

**Endpoint**: `POST /api/issues/{issueId}`

```bash
ISSUE_ID="HB-42"
NEW_STATE="In Progress"

curl -sS -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json" \
  "$YT_BASE/issues/$ISSUE_ID" \
  -d "{
    \"customFields\": [
      {
        \"name\": \"State\",
        \"\$type\": \"StateIssueCustomField\",
        \"value\": {
          \"name\": \"$NEW_STATE\",
          \"\$type\": \"StateBundleElement\"
        }
      }
    ]
  }" -o /tmp/yt_state_change.json
```

**Payload structure**:
- `$type` on the field: `"StateIssueCustomField"`
- `$type` on the value: `"StateBundleElement"`
- Both are **required** or the update will fail silently or with an error.

---

## 6. Logging Work Time Items

### Create a work item

```bash
ISSUE_ID="HB-42"
DURATION_MIN=90
TEXT="Implementacja feature X"

# Current timestamp in milliseconds
DATE_MS=$(python3 -c "import time; print(int(time.time()*1000))")

curl -sS -X POST \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -H "Accept: application/json" \
  "$YT_BASE/issues/$ISSUE_ID/timeTracking/workItems" \
  -d "{
    \"date\": $DATE_MS,
    \"duration\": {\"minutes\": $DURATION_MIN},
    \"text\": \"$TEXT\",
    \"\$type\": \"IssueWorkItem\"
  }" -o /tmp/yt_workitem.json
```

**Fields**:
- `date`: Unix timestamp in **milliseconds** (`int(time.time() * 1000)`)
- `duration`: object with `minutes` key (integer, e.g. `90` = 1h30m)
- `$type`: must be `"IssueWorkItem"`

### List work items for an issue

```bash
curl -sS -G \
  --data-urlencode "fields=id,date,duration(minutes,presentation),text,author(name)" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Accept: application/json" \
  "$YT_BASE/issues/$ISSUE_ID/timeTracking/workItems" \
  -o /tmp/yt_workitems.json
```

### Summary of work items

```python
import json, datetime

with open("/tmp/yt_workitems.json") as f:
    items = json.load(f)

total = 0
for item in items:
    dur = item.get("duration") or {}
    mins = dur.get("minutes", 0)
    total += mins
    dt = datetime.datetime.fromtimestamp(item["date"] / 1000).strftime("%Y-%m-%d")
    print(f"  {dt}  {dur.get('presentation', str(mins)+'m'):<8}  {item.get('text','')}")

h, m = divmod(total, 60)
print(f"\nTotal: {h}h {m}m ({total} min)")
```

---

## 7. Fetching All Issues with Full Pagination + Saving Locally

Full script that fetches everything and saves as a timestamped JSON file:

```bash
QUERY="assignee: me"
TOP=50
SKIP=0
OUT_DIR="${OUT_DIR:-$HOME/.hermes/youtrack/data}"
mkdir -p "$OUT_DIR"
STAMP=$(date +%Y%m%d_%H%M%S)
OUT_FILE="$OUT_DIR/issues_${STAMP}.json"

FIELDS="idReadable,summary,project(id,name),updated,created,customFields(name,value(name))"

# Initialize empty array
python3 -c "open('$OUT_FILE','w').write('[]')"

while true; do
  curl -sS -G \
    --data-urlencode "query=$QUERY" \
    --data-urlencode "fields=$FIELDS" \
    --data-urlencode "\$top=$TOP" \
    --data-urlencode "\$skip=$SKIP" \
    -H "Authorization: Bearer $TOKEN" \
    -H "Accept: application/json" \
    "$YT_BASE/issues" \
    -o /tmp/yt_page.json

  COUNT=$(python3 -c "import json; print(len(json.load(open('/tmp/yt_page.json'))))")
  [ "$COUNT" -eq 0 ] && break

  python3 -c "
import json
all_f='$OUT_FILE'
page_f='/tmp/yt_page.json'
a = json.load(open(all_f))
b = json.load(open(page_f))
json.dump(a + b, open(all_f,'w'), ensure_ascii=False)
print(f'appended {len(b)} issues')
"

  SKIP=$((SKIP + TOP))
done

echo "Saved to: $OUT_FILE"
echo "Total issues: $(python3 -c "import json; print(len(json.load(open('$OUT_FILE'))))")"
```

---

## 8. Querying Available States for a Project

States are project-specific. To discover them:

```bash
# Step 1: List projects to get UUID
curl -sS -G \
  --data-urlencode "fields=id,name,shortName" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Accept: application/json" \
  "$YT_BASE/admin/projects" -o /tmp/yt_projects.json

# Step 2: Get states for a specific project
PROJECT_UUID="<paste-uuid-here>"

curl -sS -G \
  --data-urlencode "fields=field(name),bundle(values(name,isResolved))" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Accept: application/json" \
  "$YT_BASE/admin/projects/$PROJECT_UUID/customFields" \
  -o /tmp/yt_project_states.json
```

```python
import json

with open("/tmp/yt_project_states.json") as f:
    fields = json.load(f)

for cf in fields:
    if (cf.get("field") or {}).get("name") == "State":
        for v in (cf.get("bundle") or {}).get("values", []):
            resolved = " [resolved]" if v.get("isResolved") else ""
            print(f"  - {v['name']}{resolved}")
```

---

## 9. Pitfalls & Gotchas

| Pitfall | Detail |
|---|---|
| **State lives in `customFields`** | NOT in a top-level `state` field. Use `customFields(name,value(name))`. |
| **Field name varies** | Some projects use `State`, others use `Stage`. Always check. |
| **Case-sensitive state names** | `"In Progress"` ≠ `"in progress"`. Match exactly as shown in UI. |
| **Spaces in query values** | Use braces: `State: {In Progress}`. Single-word states work without. |
| **`$top`/`$skip` encoding** | Must be `\$top`/`\$skip` in shell to avoid variable expansion. |
| **`$type` in payloads** | Required for state changes (`StateIssueCustomField` + `StateBundleElement`) and work items (`IssueWorkItem`). |
| **Date in work items** | Unix timestamp in **milliseconds** (not seconds). |
| **Duration in work items** | In **minutes** as integer inside `{"minutes": N}`. |
| **Token exposure** | Never log `$TOKEN` or `$YOUTRACK_TOKEN`. Use env vars only. |
| **Max `$top`** | YouTrack caps at 100 per page. |
| **Empty result = `[]`** | When no issues match, API returns `[]` (empty array), not `null`. |

---

## 10. Quick Reference Card

```bash
# Setup
export INSTANCE="twoja-instancja"  # your instance
export YT_BASE="https://${INSTANCE}.youtrack.cloud/api"
export TOKEN="$YOUTRACK_TOKEN"

# List my issues
curl -sS -G \
  --data-urlencode "query=assignee: me" \
  --data-urlencode "fields=idReadable,summary,project(id,name),customFields(name,value(name))" \
  --data-urlencode "\$top=50" --data-urlencode "\$skip=0" \
  -H "Authorization: Bearer $TOKEN" -H "Accept: application/json" \
  "$YT_BASE/issues"

# Change state
curl -sS -X POST \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  "$YT_BASE/issues/ISSUE_ID" \
  -d '{"customFields":[{"name":"State","$type":"StateIssueCustomField","value":{"name":"STATE","$type":"StateBundleElement"}}]}'

# Log work (90 min)
curl -sS -X POST \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  "$YT_BASE/issues/ISSUE_ID/timeTracking/workItems" \
  -d '{"date":TIMESTAMP_MS,"duration":{"minutes":90},"text":"description","$type":"IssueWorkItem"}'

# List work items
curl -sS -G \
  --data-urlencode "fields=id,date,duration(minutes,presentation),text,author(name)" \
  -H "Authorization: Bearer $TOKEN" -H "Accept: application/json" \
  "$YT_BASE/issues/ISSUE_ID/timeTracking/workItems"
```

---

## References

- [List & Update Issues](references/list-and-update.md) — Practical patterns for listing, filtering, changing state, and logging time.
- [Sync & Save Locally](references/sync-save.md) — Full pagination fetch with timestamped local JSON save, state summary report.
- [Create Issues & Assign Users](references/create-issues.md) — Creation payload gotchas, `login` vs `name` for users, description via separate UPDATE, project UUID map.
