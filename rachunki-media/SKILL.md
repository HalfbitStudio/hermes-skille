---
name: rachunki-media
description: Parse monthly utility bills (gas, electricity, water) from images/PDFs and save structured summaries to Obsidian vault.
trigger: User requests saving utility bills, media bills, "rachunki za media", uploading a bill to vault.
---

# Rachunki za media — Obsidian workflow

## When to use
- User sends an image or PDF of a monthly utility bill (gaz, prąd, woda, śmieci/czynsz)
- User asks to "zapisz rachunki", "wrzuć do Obsidiana", "zrzuć fakturę za media"

## Steps
1. **Extract data**: Use `vision_analyze` (for images) or `read_file` (for PDFs/text files) to get all line items, subtotals, totals, billing period, payer details, and bank info.
2. **Determine filename**: Parse billing period dates (e.g. `01.04.2026–30.04.2026`). Extract the month/year for the filename: `YYYY-MM`.
   - Target path: `~/Documents/Obsidian Vault/Rachunki/YYYY-MM Mieszkanie X — gaz woda prąd.md`
3. **Create Markdown note**: Use `write_file` to save the structured content.
   - **Header**: Billing period, Wynajmujący, Najemca, Odbiorca płatności, NIP/Bank/IBAN, Tituł przelewu.
   - **Sections**: Gaz, Prąd, Woda, Śmieci (or other applicable media).
   - **Tables**: Use standard Markdown pipe tables for line items (Pozycja, Ilość, j.m., Cena netto, VAT%, Netto, VAT, Brutto).
   - **Summary**: Table at bottom with subtotals per medium + combined `RAZEM`.
4. **Confirm**: Reply with file path and the total amount.

## Image uploads
- When the source is a photo/screenshot, embed the original file in the note and copy it to `Rachunki/assets/YYYY-MM/`.
- If OCR is incomplete, keep the note usable but mark uncertain fields with a short warning instead of guessing.
- Use the billing period from the document, not the camera capture date, for the month-based filename.
- See `references/image-ocr-fallback.md` for the compact OCR workflow.

## Pitfalls
- **Tables in Telegram**: Markdown tables are fine inside the Obsidian `.md` file. If the user asks for a Telegram summary, prefer bullet lists or compact key-value pairs.
- **Totals check**: Subtotals sometimes split fees (e.g., śmieci separate from water). Explicitly sum them in the summary table to match the bill's visible RAZEM.
- **Year discrepancy**: If the bill shows a future year (e.g., 2026 when current date is earlier), save it anyway but add a brief `> Uwaga: data na dokumencie może być nieaktualna` note.
- **Missing folder**: Ensure `~/Documents/Obsidian Vault/Rachunki/` exists; `write_file` creates it automatically.

## Verification
- Confirm file exists at expected path using `search_files`.
- Verify that the calculated RAZEM matches the amount printed on the document.
