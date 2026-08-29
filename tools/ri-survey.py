#!/usr/bin/env python3
"""
ri-survey.py — สำรวจการตั้งค่าของ Roasting Intelligence ที่บันทึกไว้ในเครื่อง

ทำอะไร
------
RI เก็บการตั้งค่าไว้ในเครื่องเป็นไฟล์ ไม่ได้อยู่แค่บนคลาวด์ ตัวนี้ไปอ่าน
"ค่าที่เราตั้งไว้เอง" กลับคืนมา — โดยเฉพาะ 2 อย่างที่ค้างอยู่

    * probe offset ของ Bean / Exhaust   (ไม่มีค่านี้ เทียบกับข้อมูลเก่าไม่ได้)
    * channel ไหนคือ BT ช่องไหนคือ ET   (ถ้าเจอ ข้ามขั้นไปเสียบเครื่องได้เลย)

อ่านอย่างเดียว ไม่แก้ไม่ลบอะไรทั้งสิ้น และปิดบังค่าที่ดูเหมือนรหัสผ่าน
โทเคน หรืออีเมล ก่อนพิมพ์ออกมาเสมอ

วิธีใช้
------
    python3 tools/ri-survey.py                 # สำรวจแล้วพิมพ์รายงาน
    python3 tools/ri-survey.py --deep          # เปิดไฟล์ config อ่านค่าข้างในด้วย
    python3 tools/ri-survey.py --save          # เก็บรายงานลง data/ri-survey/ (ไม่ขึ้น git)

ปิด RI ก่อนรันจะดีที่สุด กันไฟล์ถูกเขียนทับระหว่างอ่าน
"""

import argparse
import json
import os
import platform
import re
import sqlite3
import sys
from datetime import datetime

# คำที่บอกว่าเป็นข้อมูลที่เราตามหา
INTERESTING = re.compile(
    r"offset|channel|thermocouple|probe|serial|phidget|connector|machine|"
    r"bean|exhaust|measurement|slider|ror|rate.?of.?rise|axis|unit|"
    r"temperature|gas|airflow|drum|calibrat",
    re.I)

# คำที่ห้ามพิมพ์ค่าออกมาเด็ดขาด
SECRET = re.compile(r"token|password|passwd|secret|auth|credential|cookie|session|"
                    r"api.?key|refresh|bearer|licen[cs]e|email|mail", re.I)

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
LONG_TOKEN_RE = re.compile(r"[A-Za-z0-9_\-]{32,}")

SKIP_DIRS = {"Cache", "Code Cache", "GPUCache", "blob_storage", "Crashpad",
             "Service Worker", "DawnCache", "ShaderCache", "node_modules"}
TEXT_EXT = {".json", ".plist", ".cfg", ".conf", ".ini", ".xml", ".yaml", ".yml", ".log", ".txt"}
DB_EXT = {".db", ".sqlite", ".sqlite3"}


def candidate_roots():
    """ที่ที่ RI น่าจะเก็บไฟล์ไว้ในแต่ละระบบ"""
    home = os.path.expanduser("~")
    system = platform.system()
    names = ["Cropster", "cropster", "RoastingIntelligence", "Roasting Intelligence",
             "roasting-intelligence", "RI", "C-sar", "csar"]
    bases = []
    if system == "Darwin":
        bases = [os.path.join(home, "Library", "Application Support"),
                 os.path.join(home, "Library", "Preferences"),
                 os.path.join(home, "Library", "Logs"),
                 os.path.join(home, "Library", "Containers")]
    elif system == "Windows":
        for env in ("APPDATA", "LOCALAPPDATA", "PROGRAMDATA"):
            if os.environ.get(env):
                bases.append(os.environ[env])
    else:
        bases = [os.path.join(home, ".config"), os.path.join(home, ".local", "share"), home]

    roots = []
    for base in bases:
        if not os.path.isdir(base):
            continue
        try:
            entries = os.listdir(base)
        except PermissionError:
            continue
        for entry in entries:
            if any(n.lower() in entry.lower() for n in names):
                roots.append(os.path.join(base, entry))
    return sorted(set(roots))


def redact(text):
    text = EMAIL_RE.sub("<อีเมล>", text)
    return LONG_TOKEN_RE.sub(lambda m: m.group(0)[:6] + "…<ตัดออก>", text)


def walk(root):
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            path = os.path.join(dirpath, name)
            try:
                stat = os.stat(path)
            except OSError:
                continue
            found.append((path, stat.st_size, stat.st_mtime))
    return found


def show_json(path, out):
    """พิมพ์เฉพาะคีย์ที่เกี่ยวกับการตั้งค่าเครื่อง ค่าที่เป็นความลับจะถูกปิดบัง"""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            data = json.load(fh)
    except Exception as exc:                                        # noqa: BLE001
        out.append(f"    (อ่านไม่ได้: {exc})")
        return

    hits = []

    def walk_value(node, trail=""):
        if len(hits) >= 60:
            return
        if isinstance(node, dict):
            for key, value in node.items():
                where = f"{trail}.{key}" if trail else key
                if SECRET.search(str(key)):
                    hits.append(f"    {where} = <ซ่อนไว้>")
                    continue
                if isinstance(value, (dict, list)):
                    walk_value(value, where)
                elif INTERESTING.search(where):
                    hits.append(f"    {where} = {redact(str(value))[:120]}")
        elif isinstance(node, list):
            for i, value in enumerate(node[:20]):
                walk_value(value, f"{trail}[{i}]")

    walk_value(data)
    out.extend(hits if hits else ["    (ไม่พบคีย์ที่เกี่ยวข้อง)"])


def show_sqlite(path, out):
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        tables = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        for table in tables:
            try:
                n = con.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            except sqlite3.Error:
                n = "?"
            cols = [r[1] for r in con.execute(f'PRAGMA table_info("{table}")')]
            mark = " <-- น่าสนใจ" if INTERESTING.search(table + " " + " ".join(cols)) else ""
            out.append(f"    {table:<34} {str(n):>8} แถว{mark}")
            if mark:
                out.append(f"        คอลัมน์: {', '.join(cols)[:150]}")
        con.close()
    except sqlite3.Error as exc:
        out.append(f"    (เปิดไม่ได้: {exc})")


def grep_log(path, out, limit=25):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()[-4000:]
    except OSError as exc:
        out.append(f"    (อ่านไม่ได้: {exc})")
        return
    hits = [l.strip() for l in lines
            if re.search(r"phidget|channel|offset|thermocouple|serial|connector|attach", l, re.I)]
    for line in hits[-limit:]:
        out.append("    " + redact(line)[:170])
    if not hits:
        out.append("    (ไม่พบบรรทัดที่เกี่ยวกับอุปกรณ์)")


def main():
    ap = argparse.ArgumentParser(description="สำรวจการตั้งค่า Roasting Intelligence ในเครื่อง")
    ap.add_argument("--deep", action="store_true", help="เปิดไฟล์ config อ่านค่าข้างในด้วย")
    ap.add_argument("--save", action="store_true", help="เก็บรายงานลง data/ri-survey/")
    args = ap.parse_args()

    out = []
    add = out.append
    add("=" * 72)
    add("RI SURVEY — สำรวจการตั้งค่า Roasting Intelligence ที่เก็บไว้ในเครื่อง")
    add("=" * 72)
    add(f"ระบบ: {platform.system()} {platform.release()}   เวลา: {datetime.now():%Y-%m-%d %H:%M}")

    roots = candidate_roots()
    if not roots:
        add("\n[!] ไม่พบโฟลเดอร์ของ Cropster / RI ในที่ที่คาดไว้")
        add("    ถ้ารู้ว่าติดตั้งไว้ที่อื่น บอกพาธมาได้ เดี๋ยวปรับสคริปต์ให้")
        print("\n".join(out))
        return

    add(f"\nพบโฟลเดอร์ที่เกี่ยวข้อง {len(roots)} แห่ง:")
    for root in roots:
        add(f"  {root}")

    for root in roots:
        files = walk(root)
        add("\n" + "-" * 72)
        add(f"{root}   ({len(files)} ไฟล์)")
        add("-" * 72)

        configs = [f for f in files if os.path.splitext(f[0])[1].lower() in TEXT_EXT
                   and not f[0].lower().endswith(".log")]
        dbs = [f for f in files if os.path.splitext(f[0])[1].lower() in DB_EXT]
        logs = [f for f in files if f[0].lower().endswith(".log")]

        for label, group in (("ไฟล์ตั้งค่า", configs), ("ฐานข้อมูล", dbs), ("ไฟล์ log", logs)):
            if not group:
                continue
            add(f"\n  [{label}] {len(group)} ไฟล์ (เรียงตามที่แก้ล่าสุด)")
            for path, size, mtime in sorted(group, key=lambda f: -f[2])[:12]:
                rel = os.path.relpath(path, root)
                add(f"    {datetime.fromtimestamp(mtime):%Y-%m-%d %H:%M}  "
                    f"{size/1024:8.1f} KB  {rel}")

        if not args.deep:
            continue

        for path, size, _ in sorted(dbs, key=lambda f: -f[1])[:5]:
            add(f"\n  >> ตารางใน {os.path.relpath(path, root)}")
            show_sqlite(path, out)

        for path, size, _ in sorted(configs, key=lambda f: -f[2])[:12]:
            if size > 3_000_000 or not path.lower().endswith(".json"):
                continue
            add(f"\n  >> ค่าใน {os.path.relpath(path, root)}")
            show_json(path, out)

        for path, _, _ in sorted(logs, key=lambda f: -f[2])[:3]:
            add(f"\n  >> บรรทัดที่เกี่ยวกับอุปกรณ์ใน {os.path.relpath(path, root)}")
            grep_log(path, out)

    add("\n" + "=" * 72)
    if not args.deep:
        add("รันซ้ำด้วย --deep เพื่อเปิดอ่านค่าข้างในไฟล์")
    add("copy ผลทั้งหมดส่งกลับมาได้เลย (ค่าที่เป็นความลับถูกปิดบังไว้แล้ว)")

    report = "\n".join(out)
    print(report)

    if args.save:
        outdir = os.path.join("data", "ri-survey")
        os.makedirs(outdir, exist_ok=True)
        dest = os.path.join(outdir, f"survey-{datetime.now():%Y%m%d-%H%M}.txt")
        with open(dest, "w", encoding="utf-8") as fh:
            fh.write(report)
        print(f"\nเก็บไว้ที่ {dest}  (อยู่ใน data/ จึงไม่ขึ้น git)")


if __name__ == "__main__":
    main()
