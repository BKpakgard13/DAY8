#!/usr/bin/env python3
"""
parse-cropster-pdf.py — แปลง "Full export" ของแบตช์จาก Cropster (PDF) เป็น CSV + JSON

ทำไมต้องมีตัวนี้
----------------
หน้า Full export ของ Cropster มีข้อมูลครบทั้งแบตช์อยู่แล้ว รวมถึง time-series
ทุก 30 วินาที (Bean temp, RoR, Exhaust temp, Exhaust RoR, Gas, Airflow)
ตัวนี้ดึงออกมาเป็นไฟล์ที่ระบบเราอ่านได้ โดยไม่ต้องรอ bulk export จาก support

วิธีใช้
-------
    python3 -m pip install pdfplumber
    python3 tools/parse-cropster-pdf.py ไฟล์.pdf [ไฟล์อื่น...] -o data/roast-profiles

ได้ 2 ไฟล์ต่อ 1 แบตช์ — PR-xxxx.json (หัวแบตช์ + event) และ PR-xxxx.csv (time-series)

เก็บ PDF ทีละแบตช์ยังไง
----------------------
หน้าแบตช์ของ Cropster มี URL สำหรับพิมพ์รูปแบบนี้
    https://c-sar.cropster.com/apps/lots/show-full?isPrinting=true&lots=<ROAST_ID>&settings=...
ถ้ารวบรวม <ROAST_ID> ของทุกแบตช์ได้ ก็วนบันทึกเป็น PDF แล้วโยนเข้าตัวนี้ทีเดียวทั้งหมด
ตอน export ต้องเปิดหัวข้อ "Measurements per 30 seconds" ด้วย ไม่งั้นจะไม่มี time-series
"""

import argparse
import csv
import json
import os
import re
import sys

try:
    import pdfplumber
except ImportError:
    sys.exit("ต้องติดตั้งก่อน:  python3 -m pip install pdfplumber")

TIME_RE = re.compile(r"^\d{1,2}:\d{2}$")

# pdfplumber รวมตัวอักษรเป็นคำโดยยอมให้ baseline ต่างกันได้ 3px เป็นค่าเริ่มต้น
# แต่แถวสุดท้ายของตารางในบางหน้าพิมพ์ทับ footer โดยห่างกันแค่ 1.5px
# ถ้าไม่บีบค่านี้ ตัวเลขจะถูกถักสลับกับข้อความ footer จนอ่านไม่ออกและข้อมูลหายเงียบ ๆ
WORD_TOLERANCE = {"y_tolerance": 1}
COLUMN_BANDS = ((0, 200), (200, 400), (400, 10_000))


# ---------------------------------------------------------------- utilities
def to_seconds(text):
    minutes, seconds = text.split(":")
    return int(minutes) * 60 + int(seconds)


def to_float(text):
    if text is None:
        return None
    cleaned = text.replace("°C", "").replace("%", "").replace(",", "").strip()
    try:
        return float(cleaned)
    except ValueError:
        return None


def group_lines(words, tol=1.0):
    """จับคำให้เป็นบรรทัดตามพิกัด top

    tolerance ต้องแคบ (1px) เพราะแถวสุดท้ายของตารางในบางหน้าพิมพ์ทับกับ footer
    โดยห่างกันแค่ 1.5px — ถ้าใช้ค่ากว้างกว่านี้ ตัวเลขจะถูกรวมกับข้อความ footer
    จนอ่านไม่ออก และข้อมูลแถวนั้นจะหายไปเงียบ ๆ"""
    lines = []
    for word in sorted(words, key=lambda w: (w["top"], w["x0"])):
        if lines and abs(lines[-1]["top"] - word["top"]) <= tol:
            lines[-1]["words"].append(word)
        else:
            lines.append({"top": word["top"], "words": [word]})
    for line in lines:
        line["words"].sort(key=lambda w: w["x0"])
    return lines


def banded_text(page):
    """หน้าแรกของ Cropster วางเป็น 3 คอลัมน์ซ้อนกัน การอ่าน text ตรง ๆ จะเอา
    label ของคอลัมน์หนึ่งไปต่อกับ value ของอีกคอลัมน์ จึงต้องแยก band ตามพิกัด x ก่อน"""
    out = []
    words = page.extract_words(**WORD_TOLERANCE)
    for low, high in COLUMN_BANDS:
        band = [w for w in words if low <= w["x0"] < high]
        for line in group_lines(band):
            out.append(" ".join(w["text"] for w in line["words"]))
    return "\n".join(out)


# ---------------------------------------------------------------- metadata
FIELDS = [
    ("cropster_id",      r"^Cropster ID\s+(\S+)$",                 str),
    ("roasted_at",       r"^Date\s+(\d{2}/\d{2}/\d{4}\s*-\s*[\d:]+\s*[AP]M)$", str),
    ("location",         r"^Location\s+(.+)$",                     str),
    ("crop_year",        r"^Crop year\s+(\d{4})$",                 int),
    ("processing",       r"^Processing\s+(.+)$",                   str),
    ("country",          r"^Country\s+(.+)$",                      str),
    ("roast_type",       r"^Type\s+(.+)$",                         str),
    ("technician",       r"^Roast technician\s+(.+)$",             str),
    ("machine",          r"^Machine\s+(.+)$",                      str),
    ("weight_loss_reported", r"^Weight loss\s+(-?[\d.]+)%$",       float),
    ("duration",         r"^Duration\s+(\d{1,2}:\d{2})$",          str),
    ("dev_time",         r"^Dev\. time\s+(\d{1,2}:\d{2})$",        str),
    ("dev_time_ratio",   r"^Dev\. time ratio\s+([\d.]+)%$",        float),
    ("roast_value",      r"^Roast value\s+([\d.]+)$",              float),
    ("roast_area_index", r"^Roast area index\s+([\d,.]+)°C$",      float),
    ("start_temp",       r"^Start temp\.\s+([\d.]+)°C$",           float),
    ("end_temp",         r"^End temp\.\s+([\d.]+)°C$",             float),
]

MARKS = [("color_change", r"^Color change\s+(\d{1,2}:\d{2})-\s*([\d.]+)°C$"),
         ("first_crack",  r"^First crack\s+(\d{1,2}:\d{2})-\s*([\d.]+)°C$")]


def parse_metadata(page):
    text = banded_text(page)
    meta = {}

    for key, pattern, cast in FIELDS:
        m = re.search(pattern, text, re.MULTILINE)
        if not m:
            meta[key] = None
            continue
        raw = m.group(1).strip()
        meta[key] = to_float(raw) if cast is float else int(raw) if cast is int else raw

    for key, pattern in MARKS:
        m = re.search(pattern, text, re.MULTILINE)
        meta[key] = {"time": m.group(1), "t_sec": to_seconds(m.group(1)),
                     "temp": to_float(m.group(2))} if m else None

    m = re.search(r"^Start-/End weight\s+([\d.]+)\s*kg/\s*([\d.]+)\s*kg$", text, re.MULTILINE)
    if m:
        green, roasted = float(m.group(1)), float(m.group(2))
        meta["green_kg"], meta["roasted_kg"] = green, roasted
        meta["weight_loss_pct"] = round((green - roasted) / green * 100, 2) if green else None

    # ชื่อโปรไฟล์กินความกว้างเต็มหน้า การแบ่ง band จะตัดชื่อขาดกลาง จึงอ่านจาก text ดิบ
    # และเลี่ยงบรรทัดหัวกระดาษของเบราว์เซอร์ซึ่งลงท้ายด้วย "| Cropster"
    meta.setdefault("profile_name", None)
    for line in (page.extract_text() or "").split("\n"):
        line = line.strip()
        m = re.match(r"^\[(PR-\d+)\]\s+(.+)$", line)
        if m and not line.endswith("| Cropster"):
            meta["cropster_id"] = meta.get("cropster_id") or m.group(1)
            meta["profile_name"] = m.group(2).strip()
            break

    m = re.search(r"\[(PG-\d+)\]", text)
    meta["green_lot_id"] = m.group(1) if m else None

    for key in ("duration", "dev_time"):
        if meta.get(key):
            meta[key + "_sec"] = to_seconds(meta[key])
    return meta


# ---------------------------------------------------------------- time series
def series_anchors(line):
    """พิกัด x ของแต่ละคอลัมน์ อ่านจากคำในหัวตารางโดยตรง
    หัวตารางคือ Time | Bean Temperature °C | Bean Temperature °C RoR |
                Exhaust Temperature °C | Exhaust Temperature °C RoR |
                Gas Comments % | Airflow Comments %
    จึงยึดจาก Time / Bean(ที่ 1,2) / Exhaust(ที่ 1,2) / Gas / Airflow ซึ่งตรงกับพิกัดของค่าพอดี
    (วัดระยะห่างระหว่างคำใช้ไม่ได้ เพราะช่องว่างระหว่างคอลัมน์แคบกว่าในวลีเดียวกันเสียอีก)"""
    text = " ".join(w["text"] for w in line["words"])
    if not (text.startswith("Time") and "Bean" in text and "Exhaust" in text):
        return None
    picks = {"Time": [], "Bean": [], "Exhaust": [], "Gas": [], "Airflow": []}
    for word in line["words"]:
        if word["text"] in picks:
            picks[word["text"]].append(word["x0"])
    if len(picks["Bean"]) < 2 or len(picks["Exhaust"]) < 2 or not picks["Time"] \
            or not picks["Gas"] or not picks["Airflow"]:
        return None
    return [("time", picks["Time"][0]),
            ("bean_c", picks["Bean"][0]), ("bean_ror", picks["Bean"][1]),
            ("exhaust_c", picks["Exhaust"][0]), ("exhaust_ror", picks["Exhaust"][1]),
            ("gas", picks["Gas"][0]), ("airflow", picks["Airflow"][0])]


NOISE_RE = re.compile(r"^(©|https?://|\d{1,2}/\d{1,2}/\d{2},)")


def is_noise(line):
    return bool(NOISE_RE.match(" ".join(w["text"] for w in line["words"]).strip()))


def parse_series(pdf):
    anchors, rows = None, []
    for page in pdf.pages:
        start_top = 0 if anchors else None
        for line in group_lines(page.extract_words(**WORD_TOLERANCE)):
            found = series_anchors(line)
            if found:
                anchors, start_top = found, line["top"]
                continue
            if anchors is None or start_top is None or line["top"] <= start_top:
                continue
            if is_noise(line) or not TIME_RE.match(line["words"][0]["text"]):
                continue
            cells = {name: [] for name, _ in anchors}
            for word in line["words"]:
                nearest = min(anchors, key=lambda a: abs(a[1] - word["x0"]))[0]
                cells[nearest].append(word["text"])
            values = {k: (" ".join(v) if v else None) for k, v in cells.items()}
            stamp, bean = values.get("time"), to_float(values.get("bean_c"))
            # แถวจริงต้องมีเวลาและอุณหภูมิเมล็ดที่สมเหตุสมผล
            # กันแกนเวลาของกราฟที่ก็ขึ้นต้นด้วย 00:00 01:00 ... เหมือนกัน
            if not stamp or not TIME_RE.match(stamp) or bean is None or not 20 <= bean <= 300:
                continue
            rows.append({
                "t_sec": to_seconds(stamp), "time": stamp, "bean_c": bean,
                "bean_ror": to_float(values.get("bean_ror")),
                "exhaust_c": to_float(values.get("exhaust_c")),
                "exhaust_ror": to_float(values.get("exhaust_ror")),
                "gas": to_float(values.get("gas")),
                "airflow": to_float(values.get("airflow")),
            })
    seen, uniq = set(), []
    for row in sorted(rows, key=lambda r: r["t_sec"]):
        if row["t_sec"] not in seen:
            seen.add(row["t_sec"])
            uniq.append(row)
    return uniq


# ---------------------------------------------------------------- events
EVENT_RE = re.compile(
    r"^(?P<time>\d{1,2}:\d{2})\s+(?P<temp>[\d.]+)°C\s*(?P<ror>[\d.]+)?\s*(?P<comment>.*)$")


def parse_events(pdf):
    """ตารางเหตุการณ์: เวลา / อุณหภูมิเมล็ด / RoR 30 / คอมเมนต์
    Cropster เขียนคอมเมนต์ติดกันเป็น 'Gas0.6' — แยกชนิดกับค่าออกจากกัน"""
    events, seen = [], set()
    for page in pdf.pages:
        for line in group_lines(page.extract_words(**WORD_TOLERANCE)):
            if is_noise(line):
                continue
            m = EVENT_RE.match(" ".join(w["text"] for w in line["words"]))
            if not m:
                continue
            comment = (m.group("comment") or "").strip()
            kind, value = comment.lower().replace(" ", "_") or None, None
            cm = re.match(r"^(Gas|Airflow)\s*([\d.]+)$", comment)
            if cm:
                kind, value = cm.group(1).lower(), float(cm.group(2))
            key = (to_seconds(m.group("time")), comment)
            if key in seen:
                continue
            seen.add(key)
            events.append({"t_sec": key[0], "time": m.group("time"),
                           "bean_c": to_float(m.group("temp")),
                           "bean_ror": to_float(m.group("ror")),
                           "kind": kind, "value": value, "raw": comment or None})
    return sorted(events, key=lambda e: e["t_sec"])


# ---------------------------------------------------------------- output
def parse_pdf(path):
    with pdfplumber.open(path) as pdf:
        meta = parse_metadata(pdf.pages[0])
        meta["source_file"] = os.path.basename(path)
        return {"batch": meta, "events": parse_events(pdf), "series": parse_series(pdf)}


CSV_COLUMNS = ["t_sec", "time", "bean_c", "bean_ror",
               "exhaust_c", "exhaust_ror", "gas", "airflow"]


def write_outputs(data, outdir):
    os.makedirs(outdir, exist_ok=True)
    name = data["batch"].get("cropster_id") or \
        os.path.splitext(data["batch"]["source_file"])[0]

    with open(os.path.join(outdir, name + ".json"), "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)

    csv_path = os.path.join(outdir, name + ".csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(data["series"])
    return csv_path


def main():
    ap = argparse.ArgumentParser(description="แปลง Cropster full-export PDF เป็น CSV + JSON")
    ap.add_argument("pdfs", nargs="+")
    ap.add_argument("-o", "--outdir", default="data/roast-profiles")
    args = ap.parse_args()

    for path in args.pdfs:
        try:
            data = parse_pdf(path)
        except Exception as exc:                                   # noqa: BLE001
            print(f"[ข้าม] {path}: {exc}")
            continue
        batch, series = data["batch"], data["series"]
        csv_path = write_outputs(data, args.outdir)
        fc = batch.get("first_crack") or {}
        print(f"{batch.get('cropster_id')}  {batch.get('profile_name')}")
        print(f"   ล็อต {batch.get('green_lot_id')} · {batch.get('green_kg')} -> "
              f"{batch.get('roasted_kg')} kg ({batch.get('weight_loss_pct')}%)")
        print(f"   ใช้เวลา {batch.get('duration')} · FC {fc.get('time')} {fc.get('temp')}°C · "
              f"DTR {batch.get('dev_time_ratio')}%")
        print(f"   {len(series)} จุดข้อมูล · {len(data['events'])} เหตุการณ์  ->  {csv_path}")
        if not series:
            print("   [เตือน] ไม่พบ time-series — ตอน export ต้องติ๊ก "
                  "'Measurements per 30 seconds' ด้วย")


if __name__ == "__main__":
    main()
