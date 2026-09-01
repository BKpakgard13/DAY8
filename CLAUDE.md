# โปรเจกต์: ระบบคั่วกาแฟ in-house (แทน Cropster)

## เป้าหมาย
สร้างระบบบันทึกการคั่ว + จัดการสต็อกกาแฟสารของเราเอง เพื่อเลิกใช้ Cropster
โดยไม่เสียข้อมูลและโปรไฟล์ที่สะสมมา 272 แบตช์

## หน้างานจริง
- เครื่อง **Joper 3 kg** ระบบแก๊ส **LPG ปรับด้วยมือ** · **เช่าเครื่องคั่ว** ไม่ได้มีเอง
- ต่อ **Phidget ผ่าน USB เข้า Mac** ← จุดนี้สำคัญ: Phidget มี API เปิด (`Phidget22`)
  เราจึงอ่าน probe ตัวเดียวกับที่ Cropster อ่านได้เลย ไม่ต้อง reverse engineer
- โหลดสารจริง **~2.5 kg ต่อแบตช์** (ต้องเลือกได้ ไม่ผูกกับขนาดเครื่อง)
- คั่วรวดเดียว 6–7 แบตช์ต่อรอบ ห่างกันแบตช์ละ ~24 นาที
- คนคั่วคนเดียว · single origin ล้วน ยังไม่มีเบลนด์

## ⚠️ กฎที่ห้ามพลาด

1. **repo นี้เป็น public** — `data/` และ `*.csv` ถูก `.gitignore` ไว้เพราะมีชื่อซัพพลายเออร์
   ราคาต้นทุน และมูลค่าสต็อก **ห้าม commit ข้อมูลธุรกิจ ห้ามใส่ชื่อฟาร์ม ชื่อคน หรืออีเมล
   ลงในไฟล์ที่ขึ้น git** (รวมถึงใน prototype และเอกสาร) ถ้าจะเก็บข้อมูลจริงถาวร
   ต้องย้ายไป repo private ก่อน
2. **เอกสารและ UI เขียนภาษาไทย** โค้ดกับ commit message เป็นอังกฤษ
3. **อย่าลอกหน้าตาหรือแบรนด์ Cropster** ฟีเจอร์ทับกันได้ แต่ทำเป็นระบบของเราเอง

## สถานะปัจจุบัน

```
docs/    cropster-ri-analysis.md      ภาพรวม Cropster + ความเป็นไปได้ + สถาปัตยกรรม
         discovery-checklist.md       สิ่งที่ต้องขอจากทีม (ยังค้างอยู่หลายข้อ)
         data-model-green-lots.md     schema สต็อกกาแฟสาร (จาก lots export)
         data-model-roast-batches.md  schema การคั่ว + ข้อค้นพบจากข้อมูลจริง
         ri-preferences-spec.md       Preferences ทั้ง 11 หน้า + ตัดสินใจทำ/ไม่ทำ
         ri5-machine-config.md        ค่าที่ตั้งจริงใน RI5 ครบแล้ว: BT=ch0 ET=ch1 · type K · offset 0 ทั้งคู่
tools/   parse-cropster-pdf.py        Cropster full-export PDF -> CSV + JSON (ทดสอบผ่าน 24/24 แถว)
         phidget-scan.py              สแกน Phidget บน Mac หา channel BT/ET  ** ยังไม่ได้รัน **
         ri-survey.py                 สำรวจไฟล์ตั้งค่าของ RI ในเครื่อง (อ่านอย่างเดียว)
apps/    bridge/phidget_bridge.py     อ่าน Phidget -> WebSocket + CSV ทุกวินาที · มี --simulate
prototype/roast-logger.html           หน้าจอคั่ว ต่อ bridge ได้แล้ว
docs/    roast-day-runbook.md         ⭐ ขั้นตอนวันไปคั่วจริง
         ui-feedback.md               feedback หน้าจอ 2 รอบ + ที่แก้ไปแล้ว
data/    (gitignore) ไฟล์จาก Cropster · ผลแปลง · roast-logs/ จาก bridge
```

## ข้อค้นพบสำคัญจากข้อมูลจริง (อย่าลืมเวลาออกแบบ)

1. **charge temperature คือตัวแปรที่คุมความสม่ำเสมอ และตอนนี้ไม่มีใครเฝ้า**
   6 แบตช์ติดกันโปรไฟล์เดียวกัน charge เหวี่ยง 16.3°C → duration ต่างกัน 1:37, DTR เหวี่ยง 5 จุด
   วัดได้ว่า charge เย็นลง 1°C = คั่วนานขึ้น 3.18 วินาที
2. **weight loss ที่บันทึกอยู่ใช้ไม่ได้** — ทุกแบตช์ −20% เป๊ะทั้ง dark และ light
   = กรอกเลขกลม ไม่ได้ชั่งจริง → ต้นทุนต่อกิโลคั่วผิด ระบบเราต้องบังคับชั่งจริง
3. **timezone เพี้ยน 7 ชม.** เว็บโชว์ UTC / PDF โชว์เวลาไทย → เก็บ UTC แสดง Asia/Bangkok เสมอ
4. **แก๊สเป็น event ไม่ใช่เส้นต่อเนื่อง** · airflow ตั้งครั้งเดียวตอน charge
5. **ต้องมี offset ต่อ probe** (Cropster มี) ไม่งั้นเทียบตัวเลขกับข้อมูลเก่าไม่ได้

## ติดตั้งเครื่องใหม่
`docs/setup-vscode.html` — คู่มือติดตั้งทีละขั้นสำหรับ Windows และ Mac (เปิดในเบราว์เซอร์)

## คำสั่งที่ใช้บ่อย

```bash
# แปลง full-export PDF ของ Cropster เป็น CSV + JSON
python3 -m pip install pdfplumber
python3 tools/parse-cropster-pdf.py data/cropster-export/*.pdf -o data/roast-profiles

# หา Phidget ที่ต่ออยู่ (รันบน Mac ที่ต่อเครื่องคั่ว ปิด Cropster RI ก่อน)
python3 -m pip install Phidget22
python3 tools/phidget-scan.py

# เปิด prototype — ไฟล์เดียว ไม่ต้อง build
open prototype/roast-logger.html
```

## โมเดลจำลองใน prototype
ค่าคงที่ fit กับแบตช์อ้างอิงจริง (คลาด 0.96°C) — `K_BEAN=0.00268` `PROBE_TAU=39`
`ET_DIP=200` `BEAN0=28` และ charge temp มีผลผ่าน `DRUM_GAIN` + ค่าชดเชยที่ ET target
ถ้าแก้ค่าพวกนี้ ต้องเช็คกลับกับตารางในท้าย `docs/data-model-roast-batches.md`

## ขั้นถัดไป (ตามลำดับ)
1. ~~หา channel BT/ET~~ **ได้แล้ว: ch0=BT ch1=ET type K offset 0** (จาก RI5)
2. ~~เขียน phidget bridge~~ **เสร็จแล้ว** `apps/bridge/phidget_bridge.py`
   ทดสอบครบด้วย `--simulate` + เบราว์เซอร์จริง แต่ **ยังไม่เคยเจอฮาร์ดแวร์**
3. ~~เสียบ bridge เข้าหน้าจอ~~ **เสร็จแล้ว** — charge/drop มาจาก bridge · ต่อกลางแบตช์ได้
4. 🔴 **ทดสอบกับ Phidget จริงที่โรงคั่ว** ← อยู่ตรงนี้ ดู `docs/roast-day-runbook.md`
5. เก็บลง SQLite ในเครื่อง (offline-first) + หน้าประวัติแบตช์
6. Import ประวัติเก่าจาก Cropster ด้วย `parse-cropster-pdf.py`
7. สต็อกกาแฟสาร + ตัดสต็อกอัตโนมัติ + รายงานต้นทุน

## bridge ทำงานยังไง (สรุปสั้น)
- อ่าน channel 0 = BT · channel 1 = ET · type K · 8 Hz เฉลี่ยเหลือ 1 Hz
- เขียน CSV ลง `data/roast-logs/` **ทุกวินาทีแล้ว flush ทันที** — UI ดับข้อมูลไม่หาย
- ส่ง WebSocket ที่ `ws://127.0.0.1:8765` (stdlib ล้วน ไม่ต้องลงไลบรารีเพิ่ม)
- ตรวจจับเองด้วยเกณฑ์เดียวกับ RI5: **charge = BT ตก 7°C ใน 30 วิ · drop = ตก 3°C ใน 5 วิ**
  - drop จะเริ่มเฝ้าก็ต่อเมื่อ BT ไต่ขึ้นจาก turning point แล้ว 20°C
    (ไม่งั้นจะดังทันทีหลัง charge เพราะช่วงดิ่งตกเกิน 3°C ตลอด)
  - charge ยึด "ตัวอย่างสุดท้ายที่ยังอยู่ระดับก่อนเท" ไม่ใช่จุดสูงสุดในหน้าต่าง
- จอที่ต่อกลางแบตช์จะได้ snapshot ย้อนหลังทั้งแบตช์

## ยังค้างจากทีม
- ผล `phidget-scan.py` (ตอนต่อเครื่องจริง — เพื่อยืนยัน mapping + **เก็บ serial**)
- full export อีก 5–10 แบตช์ (คนละโปรไฟล์ยิ่งดี)
- วันที่จะยกเลิก Cropster = deadline ของงาน migration
- ~~ค่า offset ใน RI~~ **ได้แล้ว: offset 0 ทั้ง BT/ET** (docs/ri5-machine-config.md)
  → เทียบตัวเลขเก่า-ใหม่ได้ตรง ๆ ไม่ต้องชดเชย
- ไฟล์สต็อกที่จดอยู่ตอนนี้ (Excel / Sheets)
