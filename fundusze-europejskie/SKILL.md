---
name: fundusze-europejskie
description: Umbrella skill for discovering EU funding calls for SMEs (MŚP) without a browser — national browsing, regional scanning, XLSX schedule parsing, keyword filtering, and openness verification.
---

# Fundusze Europejskie dla MŚP — Umbrella Skill

## Purpose

This skill is a unified gateway for finding EU funding opportunities for Polish SMEs (MŚP) entirely from the terminal — no browser, no Playwright, no Selenium, no JavaScript rendering. It combines:

1. **National-level browsing** of `funduszeeuropejskie.gov.pl`
2. **Regional scanning** of `funduszeunijne.gov.pl` for Wielkopolska
3. **XLSX schedule parsing** (ZIP + XML, no openpyxl/pandas)
4. **Keyword-based filtering** (B+R, innowacja, cyfryzacja, etc.)
5. **Openness verification** by date comparison

## When to use

Use this skill when the user wants to:
- Check available support/funding for SMEs (MŚP)
- Browse current or planned EU funding calls (nabory)
- Parse harmonogramy (schedules) in XLSX format
- Filter calls by topic: IT, B+R, innowacja, cyfryzacja, automatyzacja
- Verify if a call is still open based on dates
- Scan regional (Wielkopolska) funding opportunities

## Core principles

- **Never use a browser.** No Playwright, Selenium, Puppeteer, or headless browser.
- **Never render JavaScript.** The JS-driven search on `funduszeunijne.gov.pl` may return 5xx; use static pages instead.
- Prefer `curl`, `python3`, and simple HTML parsing.
- The `#...` fragment in URLs is client-side only — strip it for HTTP requests, parse it locally.
- Treat `funduszeeuropejskie.gov.pl` as the national domain.
- Treat `funduszeunijne.gov.pl` as the regional domain.

## Required tools

- `curl`
- `python3`
- `grep`, `sed`, `perl` (for text processing)

## Environment setup

```bash
export FU_BASE="https://funduszeeuropejskie.gov.pl"
export FU_REGION="https://www.funduszeunijne.gov.pl"
export FU_UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0 Safari/537.36"
```

## Source priority (most to least reliable)

1. Detail page of a specific call or document
2. Harmonogram (schedule) document (XLSX/PDF)
3. List of harmonogramy
4. List of nabory (calls)
5. Search link with `#...` hash

---

## Module 1: National-level browsing

> Full details: `references/national-browsing.md`

### Key pages

| Page | URL |
|------|-----|
| Nabory (calls) | `$FU_BASE/nabory-wnioskow/` |
| Harmonogramy | `$FU_BASE/nabory-wnioskow/harmonogramy-naborow-fe/` |
| FENG program | `$FU_BASE/nabory-wnioskow/harmonogram-naborow-wnioskow/harmonogram-naborow-w-programie-fundusze-europejskie-dla-nowoczesnej-gospodarki/` |

### Quick recipe: browse current calls

```bash
fu_get "$FU_BASE/nabory-wnioskow/" \
  | grep -Eo 'Harmonogram[^<]+|[0-9]{2}\.[0-9]{2}\.[0-9]{4}|zobacz szczegóły'
```

### Quick recipe: list harmonogramy

```bash
fu_get "$FU_BASE/nabory-wnioskow/harmonogramy-naborow-fe/" \
  | grep -Eo 'Fundusze Europejskie[^<]+|[0-9]{2}\.[0-9]{2}\.[0-9]{4}|XLSX|Plik PDF'
```

---

## Module 2: Regional scanning (Wielkopolska)

> Full details: `references/regional-scanning.md`

### Approach

Since the JS-powered search on `funduszeunijne.gov.pl` may fail:
1. Build candidate list via web search (`site:funduszeunijne.gov.pl/nabory ...`)
2. Verify each candidate by fetching its static detail page
3. Extract status and dates
4. Filter by keyword match

### Quick recipe: find open regional calls

```bash
TODAY=$(date +%F)
# Search for candidates, then for each URL:
# 1. Fetch page, strip HTML to text
# 2. Check for status "AKTUALNY" or "Trwa"
# 3. Parse "data naboru wniosków od DD.MM.YYYY do DD.MM.YYYY"
# 4. Verify TODAY is within the date range
# 5. Check keyword matches
```

### Target voivodeship

`WOJEWODZTWO=2825` (Wielkopolskie in search filters)

---

## Module 3: XLSX schedule parsing (no openpyxl)

Harmonogramy are often published as `.xlsx` files. Without pandas/openpyxl, parse them as ZIP archives containing XML.

### How it works

XLSX = ZIP containing:
- `xl/sharedStrings.xml` — shared string table
- `xl/worksheets/sheet1.xml` — cell data

### Recipe: find keyword matches in an XLSX schedule

```bash
fu_xlsx_rows_contains "https://example.com/harmonogram.xlsx" "B+R,innowac,cyfryz"
```

This function (defined below) downloads the XLSX, extracts strings, searches rows, and prints matching rows.

### Recipe: find the latest XLSX from a harmonogram page

```bash
fu_xlsx_latest_from_harmonogram_page "https://funduszeeuropejskie.gov.pl/nabory-wnioskow/harmonogramy-naborow-fe/"
```

This parses `data-url="..."` attributes and selects the latest update by Roman numeral heuristics.

---

## Module 4: Keyword taxonomy

### Default keyword set (TARGET_KEYWORDS)

```
B+R|innowac|cyfryz|automatyz|robot|IT|software|e-usług|wdroż|digital|AI
```

### Priority tiers

| Priority | Keywords | Meaning |
|----------|----------|---------|
| Tier 1 (best) | `B+R`, `badania`, `prace rozwojowe`, `R&D`, `prace badawcze` | Research & development |
| Tier 2 | `innowac`, `innowacyjn`, `produktow`, `procesow` | Innovation (product/process) |
| Tier 3 | `cyfryz`, `transformacja cyfrow`, `digital`, `automatyz` | Digital transformation |
| Tier 4 | `IT`, `software`, `e-usług`, `AI`, `robot` | Technology/software |
| Tier 5 | `wdroż`, `wdrażani` | Implementation of B+R results |

### How to use

```bash
# Match against text
echo "$TEXT" | grep -Eio "B\+R|innowac|cyfryz|automatyz|robot|IT|software|e-usług|wdroż|digital|AI"
```

Multi-word variants to also check in broader scans:
- `zaawansowane technologie produkcji`
- `wytwarzanie przyrostowe`
- `transformacja cyfrowa przedsiębiorstw`
- `wdrażanie wyników prac B+R`

---

## Module 5: Openness verification

### Method 1: Status check

Look for explicit status markers in page text:
- `AKTUALNY` → open
- `Trwa` → in progress
- `Zakończony` → closed
- `Planowany` → planned (not yet open)

### Method 2: Date range comparison

Parse the submission period:
```
data naboru wniosków od DD.MM.YYYY do DD.MM.YYYY
```

Then compare with today:

```bash
TODAY=$(date +%d.%m.%Y)  # dd.mm.yyyy format for comparison

python3 -c "
from datetime import datetime
today = datetime.strptime('$TODAY', '%d.%m.%Y')
start = datetime.strptime('START_DATE', '%d.%m.%Y')
end = datetime.strptime('END_DATE', '%d.%m.%Y')
if start <= today <= end:
    print('OPEN')
elif today < start:
    print('NOT YET OPEN (starts ' + start.strftime('%d.%m.%Y') + ')')
else:
    print('CLOSED (ended ' + end.strftime('%d.%m.%Y') + ')')
"
```

### Method 3: Fallback heuristic

If no explicit dates found, check for keywords like:
- `przyjmowanie wniosków` → likely open
- `nabór wniosków trwa` → open
- `termin składania wniosków upłynął` → closed

---

## Helper functions

### fu_get — fetch a page (normalize domain, strip hash)

```bash
fu_get() {
  local url="$1"
  url="${url/www.funduszeunijne.gov.pl/funduszeeuropejskie.gov.pl}"
  url="${url%%#*}"

  curl -fsSL \
    -A "$FU_UA" \
    -H 'Accept-Language: pl-PL,pl;q=0.9,en;q=0.8' \
    "$url"
}
```

### fu_text — fetch and convert HTML to plain text

```bash
fu_text() {
  fu_get "$1" \
    | perl -0pe '
        s/<script\b.*?<\/script>//gsi;
        s/<style\b.*?<\/style>//gsi;
        s/<[^>]+>/ /g;
        s/&nbsp;/ /g;
        s/&amp;/\&/g;
        s/&quot;/"/g;
        s/&#39;/'"'"'/g;
        s/\s+/ /g;
      ' \
    | sed 's/^ *//; s/ *$//'
}
```

### fu_fragment — parse URL hash fragment filters

```bash
fu_fragment() {
  python3 - "$1" <<'PY'
from urllib.parse import urlsplit, unquote
import sys

url = sys.argv[1]
frag = urlsplit(url).fragment.lstrip('/')

if not frag:
    sys.exit(0)

for part in frag.split('/'):
    if not part:
        continue
    key, _, value = part.partition('=')
    value = unquote(value)
    if '#' in value:
        vals = [v for v in value.split('#') if v]
        print(f"{key}={vals}")
    else:
        print(f"{key}={value}")
PY
}
```

### fu_links — extract all links from a page

```bash
fu_links() {
  fu_get "$1" \
    | grep -Eoi 'href=["'"'"'][^"'"'"']+' \
    | sed -E 's/^href=["'"'"'](.*)["'"'"']$/\1/' \
    | sed "s#^/#$FU_BASE/#" \
    | sed 's#//#/#g; s#https:/#https://#' \
    | awk '!seen[$0]++'
}
```

### fu_xlsx_rows_contains — search XLSX rows by keywords

```bash
fu_xlsx_rows_contains() {
  local xlsx_url="$1"
  local kw_csv="$2"

  python3 - "$xlsx_url" "$kw_csv" <<'PY'
import sys, re, zipfile, io, urllib.request
import xml.etree.ElementTree as ET

xlsx_url = sys.argv[1]
kw_csv = sys.argv[2]
keywords = [k.strip() for k in kw_csv.split(',') if k.strip()]
pat = re.compile('|'.join(re.escape(k) for k in keywords), re.IGNORECASE) if keywords else None

ua = 'Mozilla/5.0'
data = urllib.request.urlopen(urllib.request.Request(xlsx_url, headers={'User-Agent': ua})).read()

z = zipfile.ZipFile(io.BytesIO(data))

# pick first worksheet
sheet_paths = [p for p in z.namelist() if p.startswith('xl/worksheets/') and p.endswith('.xml')]
if not sheet_paths:
    raise SystemExit('No worksheet XML found in XLSX')

sheet_path = sorted(sheet_paths)[0]

# shared strings
shared_list = []
if 'xl/sharedStrings.xml' in z.namelist():
    sroot = ET.fromstring(z.read('xl/sharedStrings.xml'))
    ns = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
    for si in sroot.findall(f'{ns}si'):
        ts = si.findall(f'{ns}t')
        if ts:
            shared_list.append(''.join(t.text or '' for t in ts))
        else:
            ts2 = si.findall(f'.//{ns}t')
            shared_list.append(''.join(t.text or '' for t in ts2))

root = ET.fromstring(z.read(sheet_path))
ns = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'

def col_to_idx(col):
    idx = 0
    for ch in col:
        idx = idx * 26 + (ord(ch) - 64)
    return idx

rows = {}
for row in root.findall(f'{ns}sheetData/{ns}row'):
    rnum = int(row.attrib.get('r','0'))
    cmap = {}
    for c in row.findall(f'{ns}c'):
        ref = c.attrib.get('r','')
        m = re.match(r'([A-Z]+)(\d+)', ref)
        if not m:
            continue
        idx = col_to_idx(m.group(1))
        t = c.attrib.get('t','')
        v_el = c.find(f'{ns}v')
        if v_el is None:
            continue
        v = v_el.text or ''
        val = v
        if t == 's':
            try:
                val = shared_list[int(v)]
            except Exception:
                val = v
        elif t == 'inlineStr':
            is_el = c.find(f'{ns}is/{ns}t')
            val = is_el.text if is_el is not None else v
        cmap[idx] = str(val)
    if cmap:
        rows[rnum] = cmap

# row 1 is header; evaluate others
for rnum in sorted(rows.keys()):
    if rnum == 1:
        continue
    text = ' '.join(v for v in rows[rnum].values() if str(v).strip())
    if pat is None or pat.search(text):
        print(f'ROW {rnum}: {text}')
PY
}
```

### fu_xlsx_latest_from_harmonogram_page — find newest XLSX link

```bash
fu_xlsx_latest_from_harmonogram_page() {
  python3 - "$1" <<'PY'
import sys, re, urllib.request

page = sys.argv[1]
ua = 'Mozilla/5.0'

html = urllib.request.urlopen(urllib.request.Request(page, headers={'User-Agent': ua}), timeout=60).read().decode('utf-8', 'ignore')
xlsx = set(re.findall(r'data-url="([^"]+\.xlsx)"', html))
if not xlsx:
    raise SystemExit('No .xlsx found in page html')

rom = {'I':1,'V':5,'X':10,'L':50,'C':100,'D':500,'M':1000}

def roman_to_int(s):
    total = 0; prev = 0
    for ch in reversed(s):
        v = rom.get(ch, 0)
        if v < prev:
            total -= v
        else:
            total += v
        prev = v
    return total

def score(path):
    m = re.search(r'([IVXLCDM]+)_aktualizacja', path)
    if m:
        return roman_to_int(m.group(1))
    ds = re.findall(r'\d+', path)
    return int(max(ds)) if ds else 0

best = max(xlsx, key=score)
FU_BASE = 'https://funduszeeuropejskie.gov.pl'
if best.startswith('/'):
    best = FU_BASE + best
print(best)
PY
}
```

### fu_parse_status_dates — extract status and date range from text

```bash
fu_parse_status_dates() {
  # stdin: plain text of a page
  # Output: STATUS=... and START=.../END=...
  perl -ne '
    if (/AKTUALNY/) { print "STATUS=AKTUALNY\n" }
    elsif (/Trwa/) { print "STATUS=Trwa\n" }
    elsif (/Zako[ńn]czony/) { print "STATUS=Zakończony\n" }
    elsif (/Planowany/) { print "STATUS=Planowany\n" }
    if (/data naboru wniosk\w+\w+ od\s*([0-9]{2}\.[0-9]{2}\.[0-9]{4})\s*do\s*([0-9]{2}\.[0-9]{2}\.[0-9]{4})/i) {
      print "START=$1\nEND=$2\n"
    }
  '
}
```

---

## End-to-end workflow

### Scenario: "Find open B+R calls for MŚP in Wielkopolska"

```bash
# 1. National level — check current calls
fu_get "$FU_BASE/nabory-wnioskow/" | grep -Eo 'B\+R[^<]*|[0-9]{2}\.[0-9]{2}\.[0-9]{4}'

# 2. National level — check harmonogramy for B+R XLSX
fu_get "$FU_BASE/nabory-wnioskow/harmonogramy-naborow-fe/" \
  | grep -Eoi 'data-url="[^"]*\.xlsx"' \
  | sed 's/data-url="//;s/"//'

# 3. Parse XLSX for B+R keywords
fu_xlsx_rows_contains "https://funduszeeuropejskie.gov.pl/path/to/harmonogram.xlsx" "B+R,badania,prace rozwojowe"

# 4. Regional — find candidates via web search
# site:funduszeunijne.gov.pl/nabory FEWP Wielkopolska B+R MŚP AKTUALNY

# 5. For each candidate URL:
fu_text "https://www.funduszeunijne.gov.pl/nabory/..." | fu_parse_status_dates

# 6. Verify openness
TODAY=$(date +%d.%m.%Y)
# Compare TODAY with START/END from step 5

# 7. Check keyword match
fu_text "https://www.funduszeunijne.gov.pl/nabory/..." \
  | grep -Eio "B\+R|innowac|cyfryz|automatyz|robot|IT|software|e-usług|wdroż|digital|AI"
```

---

## Pitfalls

1. **Hash fragments are client-side only** — never send `#...` in HTTP requests. Parse locally with `fu_fragment`.
2. **JS-driven search may 5xx** — fall back to static pages and web search.
3. **Dates are dd.mm.yyyy** — not ISO format. Convert before comparison.
4. **XLSX may have multiple sheets** — the function picks the first one; if results look wrong, check `xl/worksheets/sheet2.xml`.
5. **Domain normalization** — `www.funduszeunijne.gov.pl` → `funduszeeuropejskie.gov.pl` happens in `fu_get`.
6. **Don't trust status text alone** — always cross-check with date ranges when available.
7. **Roman numerals in XLSX filenames** — `XVIII_aktualizacja` means update #18. The `fu_xlsx_latest_from_harmonogram_page` function handles this.

## What this skill does NOT do

- Does not use browsers (Playwright, Selenium, Puppeteer)
- Does not render JavaScript
- Does not assume a public API exists
- Does not guess meanings of numeric filter IDs
- Does not submit applications — only finds and filters opportunities

## Archive references

This umbrella skill replaces two older skills whose content is preserved as reference documents:
- `references/national-browsing.md` — from `fundusze-europejskie-msp-cli`
- `references/regional-scanning.md` — from `funduszeunijne-wielkopolska-autoscan-msp`
