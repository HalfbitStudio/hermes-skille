---
name: volvo-480-manual
description: "Haynes manual for Volvo 400 series (440/460/480). Search and reference service/repair procedures."
category: automotive
version: 1.0
---

# Volvo 480 Haynes Manual Reference

Source: `/home/hermes/Documents/volvo_480_hayness.pdf` (309 pages)

## Useful section references

| Topic | Section | Pages |
|-------|---------|-------|
| Rear bumper (480 models) | 11§7 | 195 |
| Front bumper (480 models) | 11§7 | 194–195 |
| Bonnet removal/fit/adj | 11§9 | 196–197 |

## Extracting images from PDF

Diagrams and photos in the PDF can be exported for use in Obsidian notes:

```python
import pymupdf
doc = pymupdf.open('/home/hermes/Documents/volvo_480_hayness.pdf')
for pg_num in [195]:  # 1-indexed page number
    pg = doc[pg_num - 1]  # 0-indexed
    imgs = pg.get_images()
    for img_info in imgs:
        xref = img_info[0]
        base = doc.extract_image(xref)
        img_data = base['image']
        with open(f'/tmp/haynes_img.{base["ext"]}', 'wb') as f:
            f.write(img_data)
doc.close()
```

## Known issues / pitfalls

- **PDF path:** Use `/home/hermes/Documents/volvo_480_hayness.pdf` — NOT `/root/Documents/...`
- **pymupdf must be installed:** `pip install --break-system-packages -q pymupdf`
- **Imgur direct links blocked:** imgur.com returns 429 when downloading — use imgbb or direct image hosting instead

## Reference sheets

- `references/rear-bumper.md` — full procedure for rear bumper removal/refitting (Haynes 11§7)

## How to search

Use pymupdf to search the PDF directly for keyword matches:

```python
import pymupdf
doc = pymupdf.open('/home/hermes/Documents/volvo_480_hayness.pdf')
for i in range(doc.page_count):
    results = doc[i].search_for("KEYWORD")
    if results:
        text = doc[i].get_text()
        print(f'Page {i+1}: {len(results)} match(es)')
        # Print relevant context
doc.close()
```

Or search the extracted markdown:
```bash
grep -i "keyword" ~/.hermes/skills/volvo-480-manual/full_text.md -B2 -A5
```

## Manual structure (309 pages)

### Living with your Volvo 400 (p.4-16)
- Introduction, Safety, Roadside repairs, Weekly checks
- Tyre condition/pressure, Battery, Lubricants/fluids

### Maintenance (p.1-1 to 1-7+)
- Routine maintenance and servicing
- Maintenance schedule, Maintenance procedures

### Engine and associated systems
- Engine in-car repair procedures (Ch. 2A)
- Engine removal and overhaul (Ch. 2B)
- Cooling, heating, ventilation (Ch. 3)
- Fuel system - carburettor (Ch. 4A)
- Fuel system - fuel injection (Ch. 4B)
- Emission control and exhaust (Ch. 4C)
- Starting and charging systems (Ch. 5A)
- Ignition system (Ch. 5B)

### Transmission
- Clutch (Ch. 6)
- Manual gearbox (Ch. 7A)
- Automatic transmission (Ch. 7B)
- Driveshafts (Ch. 8)

### Brakes and suspension
- Braking system (Ch. 9)
- Suspension and steering (Ch. 10)

### Body equipment
- Bodywork and fittings (Ch. 11)
- Body electrical systems (Ch. 12)
- Wiring diagrams (Ch. 12, p.22+)

### Reference
- Dimensions, weights, conversion factors
- Vehicle identification numbers
- General repair procedures
- MOT test checks
- Fault finding
- Glossary
- Index

## Models covered
- Volvo 440, 460, 480 (including Turbo and special editions)
- Engines: 1.6L (1596cc), 1.7L (1721cc), 1.8L (1794cc), 2.0L (1998cc) petrol
- **Does NOT cover diesel engines**
- Production codes: 1691-312-ZAGS
