#!/usr/bin/env python3
"""Weekly myFund report (Mon→Sun snapshot).

Okno: poniedziałek 00:00 → niedziela 08:59 w Europe/Warsaw.

Wymaga: MYFUND_API_KEY (najlepiej przez env). Dla cronów: jeśli zmienna nie jest ustawiona,
skrypt podejmie próbę wczytania jej z ~/.env (KEY=VALUE).

Wyjście:
- jeśli uda się policzyć choć jeden portfel: czytelny raport
- jeśli brak danych: dokładnie [SILENT]
"""

from __future__ import annotations

import math
import os
import sys
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from pathlib import Path

import requests


PORTFOLIOS = ["IKE", "Inwestycyjny", "Poduszka"]
URL = "https://myfund.pl/API/v1/getPortfel.php"


def _load_env_from_file(path: Path) -> None:
    """Minimal KEY=VALUE loader for cron environments."""
    try:
        if not path.exists():
            return
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k = k.strip()
            v = v.strip().strip('"').strip("'")
            if k and k not in os.environ:
                os.environ[k] = v
    except Exception:
        # Never crash report because of env file parsing.
        return


def _get_api_key() -> str:
    key = os.environ.get("MYFUND_API_KEY")
    if key:
        return key

    # best-effort fallback
    home = Path.home()
    _load_env_from_file(home / ".env")
    key = os.environ.get("MYFUND_API_KEY")
    if key:
        return key

    # final hard fail
    raise SystemExit("Missing MYFUND_API_KEY")


def parse_money(x) -> float | None:
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)

    s = str(x).strip()
    if not s or "nbsp" in s.lower():
        return None

    # remove spaces
    s = s.replace(" ", "")

    # handle european strings where comma is decimal separator
    if "," in s and "." not in s:
        s = s.replace(",", ".")
    else:
        # if both separators exist, assume comma is thousands
        if "," in s:
            s = s.replace(",", "")

    try:
        return float(s)
    except Exception:
        return None


def fetch_portfel(portfel: str, api_key: str) -> dict:
    params = {"apiKey": api_key, "portfel": portfel, "format": "json"}
    r = requests.get(URL, params=params, timeout=25)
    r.raise_for_status()
    return r.json()


def pick_latest_le(series: dict[str, object], cutoff: date) -> tuple[date | None, float | None]:
    """Pick latest point with date <= cutoff."""
    best_d = None
    best_v = None
    for d_str, v in series.items():
        try:
            d = date.fromisoformat(str(d_str))
        except Exception:
            continue
        if d <= cutoff:
            if best_d is None or d > best_d:
                best_d = d
                best_v = parse_money(v)
    return best_d, best_v


def list_points_in_range(series: dict[str, object], start_d: date, end_d: date) -> list[tuple[date, float]]:
    pts: list[tuple[date, float]] = []
    for d_str, v in series.items():
        try:
            d = date.fromisoformat(str(d_str))
        except Exception:
            continue
        if start_d <= d <= end_d:
            fv = parse_money(v)
            if fv is not None:
                pts.append((d, fv))
    pts.sort(key=lambda t: t[0])
    return pts


def extract_wartosc_wcza(data: object, portfel: str) -> dict[str, object] | None:
    """Extract wartoscWCzasie regardless of nesting."""
    if not isinstance(data, dict):
        return None

    # common: {"<pf>": {"wartoscWCzasie": {...}}}
    if portfel in data and isinstance(data[portfel], dict):
        wc = data[portfel].get("wartoscWCzasie")
        if isinstance(wc, dict) and wc:
            return wc

    # sometimes: {"portfel": {"wartoscWCzasie": {...}}}
    if isinstance(data.get("portfel"), dict):
        wc = data["portfel"].get("wartoscWCzasie")
        if isinstance(wc, dict) and wc:
            return wc

    # sometimes: wartoscWCzasie directly
    wc = data.get("wartoscWCzasie")
    if isinstance(wc, dict) and wc:
        return wc

    return None


def main() -> None:
    api_key = _get_api_key()

    now = datetime.now(ZoneInfo("Europe/Warsaw"))
    week_monday = now.date() - timedelta(days=now.weekday())
    week_sunday = week_monday + timedelta(days=6)

    start_dt = datetime.combine(week_monday, datetime.min.time(), tzinfo=ZoneInfo("Europe/Warsaw"))
    # Sunday 08:59
    end_dt = datetime.combine(week_sunday, datetime.min.time(), tzinfo=ZoneInfo("Europe/Warsaw")) + timedelta(hours=8, minutes=59)
    if now < end_dt:
        end_dt = now

    start_date = start_dt.date()
    end_date = end_dt.date()

    report_rows: list[tuple[str, float, float, float, float | None, date | None, date | None, str]] = []

    for pf in PORTFOLIOS:
        try:
            data = fetch_portfel(pf, api_key)
        except Exception:
            continue

        wartosc_wcza = extract_wartosc_wcza(data, pf)
        if not isinstance(wartosc_wcza, dict) or not wartosc_wcza:
            continue

        start_d, start_v = pick_latest_le(wartosc_wcza, start_date)
        end_d, end_v = pick_latest_le(wartosc_wcza, end_date)

        if start_v is None or end_v is None or start_d is None or end_d is None:
            continue

        delta = end_v - start_v
        delta_pct = (delta / start_v * 100.0) if start_v != 0 else None

        # For commentary: use points actually within [start_date..end_date]
        series = list_points_in_range(wartosc_wcza, start_date, end_date)

        if len(series) == 0:
            comment = ""
        elif len(series) == 1:
            comment = "W oknie raportu dostępny był tylko jeden punkt wyceny."
        else:
            direction = "wzrosła" if delta > 0 else ("spadła" if delta < 0 else "utrzymała się")

            # compute largest daily move among consecutive points
            daily_moves: list[tuple[date, float, float]] = []  # (d, abs_pln, abs_pct)
            for i in range(1, len(series)):
                d0, v0 = series[i - 1]
                d1, v1 = series[i]
                if v0 == 0:
                    continue
                daily_moves.append((d1, v1 - v0, (v1 - v0) / v0 * 100.0))

            if daily_moves:
                d_move, _, abs_pct = max(daily_moves, key=lambda t: abs(t[2]))
                comment = (
                    f"W tym okresie wartość {direction} o {delta:+.2f} PLN ({(delta_pct if delta_pct is not None else 0.0):+.2f}%). "
                    f"Największy dzienny ruch był w {d_move.isoformat()} ({abs_pct:+.2f}%)."
                )
            else:
                comment = f"W tym okresie wartość {direction} o {delta:+.2f} PLN ({(delta_pct if delta_pct is not None else 0.0):+.2f}%)."

        report_rows.append((pf, start_v, end_v, delta, delta_pct, start_d, end_d, comment))

    if not report_rows:
        print("[SILENT]")
        return

    order = {p: i for i, p in enumerate(PORTFOLIOS)}
    report_rows.sort(key=lambda r: order.get(r[0], 999))

    out: list[str] = []
    out.append(f"Weekly myFund summary ({start_date} 00:00 → {end_date} 08:59 Europe/Warsaw)")
    out.append("")

    for pf, start_v, end_v, delta, delta_pct, _sd, _ed, comment in report_rows:
        if delta_pct is None or (isinstance(delta_pct, float) and math.isnan(delta_pct)):
            dp_str = "—"
        else:
            dp_str = f"{delta_pct:+.2f}%"

        out.append(f"- {pf}: {start_v:.2f} PLN → {end_v:.2f} PLN | zmiana {delta:+.2f} PLN ({dp_str})")
        out.append(f"  {comment}" if comment else "")

    out.append("—")
    out.append("Uwaga: dane są z myFund z chwili generowania raportu.")

    # Remove possible empty lines caused by empty comment
    out = [ln for ln in out if ln != ""]
    print("\n".join(out))


if __name__ == "__main__":
    main()
