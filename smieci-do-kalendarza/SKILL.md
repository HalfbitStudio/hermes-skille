---
name: waste-schedule-to-calendar-reminders
description: Extract colored waste-collection dates for a specific building/zone from a photographed municipal schedule using multi-pass OCR verification (legend extraction, cross-checking, close-ups), map colors to waste categories, then create day-before reminders in Google Calendar by scheduling events at the reminder time (works even if reminder overrides are not supported).
version: 1.0.0
author: Hermes
license: MIT
---

# Waste schedule → Calendar reminders

## When to use
- You have a photo of a municipal waste schedule with:
  - months in a grid
  - a handwritten zone/building number per month
  - colored markings tied to a legend
- You want calendar entries for a specific apartment/zone.

## What this skill does
1) Confirms the “place out by” time from the image.
2) Extracts all collection dates for the requested zone/building for specified months.
3) Maps each colored marker to a waste type using the legend.
4) Creates calendar events at the requested reminder time (e.g. 20:00 the day before).

## Multi-pass OCR verification methodology

When extracting dates from a photographed waste schedule, vision/OCR can misread colored markers and legend mappings. Use this multi-pass verification approach to maximize accuracy:

### Pass 1 — Extract the legend (ground truth)
- Before touching any dates, ask vision to read the legend section and report each waste type with its corresponding color/marker shape (e.g., colored dots, triangles, stripes).
- Store the mapping as a reference table. If colors are ambiguous, request a tight crop of the legend alone.

### Pass 2 — Extract dates per zone/month (one category at a time)
- For each target month, ask vision to list **only** the dates matching a single legend category (e.g., "all dates marked with the blue color = ODPADY ZMIESZANE"). Exclude weekend background shading.
- Repeat the same query with a differently-worded prompt to get a second independent read.

### Pass 3 — Cross-check consistency
- Compare the two reads for each category. Dates that appear in both passes are accepted.
- Dates that disagree are marked "niepewne" (uncertain) and flagged for close-up review.
- Verify the total count of dates per month roughly matches expectations (e.g., 2×/month for mixed waste).

### Pass 4 — Request close-ups when ambiguous
- If any date or color mapping remains uncertain after passes 1–3, stop and ask the user for a tightly-cropped photo of just:
  - The month grid for the relevant zone
  - The legend (if colors are unclear)
- Re-run passes 1–3 on the close-up before proceeding.

### Pass 5 — Final confirmation
- Present the complete date list to the user for approval before creating any calendar events.

## Critical pitfalls / experiential notes
- If the photo is not zoomed enough, vision extraction can be inconsistent across attempts. Fix by asking narrowly-scoped vision questions (month + zone + specific color category), and only accept dates that converge.
- Weekend background colors often exist and can be misread as waste markers — always instruct vision to ignore weekend shading.
- If the Google Calendar API wrapper does not support custom reminder notifications, schedule the event itself at the reminder time and include the actual "wystawić do 6:00" instruction in the description.
- For detailed step-by-step verification procedures, see [references/ocr-verification.md](references/ocr-verification.md).

## Procedure
### A) Vision extraction
1. Ask vision for the exact bottom-right text containing the “worki/pojemniki należy wystawić do godziny HH:MM”.
2. Ask vision which months contain the handwritten number for the requested zone/apartment.
3. For each target month, ask multiple times but narrowly:
   - “Wypisz wszystkie daty oznaczone kolorem odpowiadającym legendzie X (ODPADY ZMIESZANE / ODPADY SEGREGOWANE / …), pomijając tło weekendów.”
4. If any date is not 100% clear, mark it “niepewne” and ask the user for closeups (or omit it until confirmed).

### B) Convert to reminder events
Given:
- collection date D
- reminder time T (e.g. 20:00)
Create events on D-1 at time T with:
- Summary: e.g. “Asia – praca” (or your chosen title)
- Description: “Wystawić: <waste type> (do 6:00)”

### C) Create in Google Calendar
- Use google-workspace skill’s CLI wrapper.
- Prefer `calendar create` with timezone-aware ISO datetimes.
- Pass `--calendar primary` unless you have a known shared calendarId.

## Verification checklist
- Re-list events for the date range to confirm each event exists.
- Spot-check 1–2 events around midnight boundaries.

## Example event description
“Wystawić do 6:00: ODPADY ZMIESZANE + BIO (14.04)”
