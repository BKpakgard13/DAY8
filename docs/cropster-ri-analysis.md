# Cropster Roasting Intelligence — สรุปการใช้งาน / Interface และความเป็นไปได้ในการทำ In-House

> **หมายเหตุเรื่องแหล่งข้อมูล:** ในเซสชันนี้ network policy บล็อก `help.cropster.com` และ
> `www.cropster.com` (ตอบ HTTP 403 ที่ egress proxy) จึงไม่สามารถดึงหน้าเอกสารมาอ่านตรง ๆ ได้
> ข้อมูลด้านล่างรวบรวมจากผลการค้นหาสาธารณะของหน้าเอกสาร Cropster เอง + บทความรีวิว
> ถ้าต้องการความละเอียดระดับทุกหน้าจอ ให้ปลดบล็อกโดเมนนี้ หรือส่ง screenshot / export PDF
> ของคู่มือมาให้ แล้วผมเติมส่วนที่ขาดได้ทันที

---

## 1. Cropster แบ่งเป็น 2 ส่วนที่ต้องแยกให้ชัด

| ส่วน | คืออะไร | ทำงานที่ไหน |
|---|---|---|
| **Roasting Intelligence (RI)** | โปรแกรม desktop (Windows/macOS) ที่ต่อกับเครื่องคั่ว อ่านค่าอุณหภูมิแบบ real-time วาดกราฟ และบันทึกแบตช์ | เครื่อง PC ข้างเครื่องคั่ว |
| **Cropster Roast (เว็บ)** | ระบบหลังบ้าน — สต็อกกาแฟสาร, วางแผนการผลิต, โปรไฟล์, รายงาน, QC/cupping | Cloud |

RI คือ "หน้าจอตอนคั่ว" ส่วนเว็บคือ "ระบบจัดการธุรกิจ" — ถ้าจะทำ in-house ต้องตัดสินใจว่าจะทำแค่ส่วนไหน

---

## 2. Workflow การใช้งานจริง (ตั้งแต่ต้นจนจบแบตช์)

1. **เลือก Profile** — พอเลือกโปรไฟล์ ระบบจะเติม *green inventory (ล็อตกาแฟสาร)* และ *start weight* ให้อัตโนมัติ และปุ่ม Start จะ active
2. **โหลดกาแฟเข้า hopper**
3. **กด Start** → ต้อง **charge เมล็ดเข้าเครื่องภายใน 30 วินาที** หลังกด แล้วการบันทึกจะเริ่ม
4. **ระหว่างคั่ว** — ดูกราฟ real-time, ปรับแก๊ส/ลม, กดปุ่ม event (Dry end / First crack ฯลฯ), คลิกบนกราฟเพื่อใส่คอมเมนต์ ณ จุดเวลานั้น
5. **จบแบตช์** — กด Stop แล้วยืนยันภายใน 3 วินาที **หรือ** เปิด *Automatic start and end detection* ให้ระบบจับเองจากอุณหภูมิที่ดิ่งลงตอนเปิด cooling flap
6. **บันทึกผล** — น้ำหนักหลังคั่ว, ค่าสี, โน้ต → sync ขึ้นเว็บ → **ตัดสต็อกกาแฟสารอัตโนมัติ**

---

## 3. องค์ประกอบของหน้าจอคั่ว (Roast screen)

- **กราฟหลัก** — แกน X = เวลา (นาที), แกน Y = อุณหภูมิ, มีแกน RoR แยก ปรับ min/max ของทั้ง เวลา / อุณหภูมิ / RoR ได้เอง
- **เส้นโค้ง** — Bean Temp (BT), Environmental/Exhaust Temp (ET), เส้น **RoR** ของทุกเส้นอุณหภูมิ (เปิด/ปิดได้)
- **Reference curve** — เส้นสีเทาอยู่พื้นหลัง เป็น "เป้าหมาย" ให้คั่วตาม ตั้งแต่ charge จนถึง drop → หัวใจของความสม่ำเสมอ
- **แผงค่าปัจจุบัน** — ตัวเลข real-time ของทุกเส้น อยู่ด้านขวาของกราฟ
- **Machine readouts** — ค่าจากเครื่อง เช่น แก๊ส, ลม, รอบดรัม (ถ้าเครื่องส่งค่ามาได้)
- **Modulation chart** — แถบล่างกราฟ แสดง 3 เฟส **Drying → Maillard → Development** พร้อมเวลาและสัดส่วน ดูได้ทั้งตอนคั่วและตอนรีวิวย้อนหลัง
- **Timer** — เวลารวมของแบตช์ (มุมขวา) + timer แยกรายเฟส
- **Event buttons + auto-marking** — ระบบ auto-mark ได้บางอย่าง เช่น color change, first crack
- **Help → Interface Tour** — ทัวร์สอนใช้ในตัวแอพ

### Preferences ที่ปรับได้ (Preferences → Roasting)
- **วิธีคำนวณ RoR 3 แบบ:** `Recommended` (สมดุล, ค่าเริ่มต้น) / `Sensitive` (ไวต่อการเปลี่ยนแปลง) / `Noise smoothing` (สำหรับ setup ที่สัญญาณรบกวนเยอะ)
- **RoR time expression** — แสดงเป็น °/5s, °/10s ฯลฯ (เปลี่ยนแค่หน่วยที่แสดง ไม่ได้เปลี่ยนความเร็วจริง)
- ขอบเขตแกนกราฟ, หน่วย °C/°F, การเปิด-ปิดเส้นแต่ละเส้น

---

## 4. ฝั่งเว็บ (Cropster Roast)

- **Green inventory** — จัดการล็อตกาแฟสาร กรอง/เรียงได้จาก **32 ตัวแปร** (origin, water activity, screen size ฯลฯ), ตัดสต็อกอัตโนมัติทุกแบตช์ ทั้ง single lot และ pre-roast blend
- **Production planning / Roast schedule** — วางแผนแบตช์ตามล็อต + โปรไฟล์, ระบุวันที่และเครื่อง, เห็นน้ำหนักรวมที่วางแผนไว้และ % ความคืบหน้า
- **Profiles** — โปรไฟล์มาตรฐานที่ผูกกับ reference curve
- **QC / Cupping (Cropster Cup)** — จัด cupping แบบ blind, เชิญ cupper, พิมพ์ label, เก็บคะแนน, จัดการ sample แยกจากสต็อกขาย
- **Reports** — สรุปผลผลิตตามช่วงเวลา, หา trend, รายงานมูลค่าสต็อกข้ามคลัง, ใช้วางแผนการซื้อกาแฟสาร
- **Hardware connectors** — มี plug & play สำหรับเครื่องหลายยี่ห้อ (Loring, Blue King, Opp, Fabrica ฯลฯ)

---

## 5. คำตอบ: ทำเองได้ไหม → **ได้ครับ** แต่ต้องแยกเป็นชั้น ๆ

ระบบแบบนี้แยกได้ 6 ชั้น ความยากไม่เท่ากันเลย

| ชั้น | เนื้องาน | ความยาก | หมายเหตุ |
|---|---|---|---|
| 1. **Data acquisition** | อ่านอุณหภูมิจากเครื่องคั่ว | 🔴 ยากที่สุด | ขึ้นกับฮาร์ดแวร์ล้วน ๆ ไม่ใช่งานเขียนโค้ด |
| 2. **Logging engine** | เก็บ sample 1 ครั้ง/วินาที, คำนวณ RoR, ตรวจจับ event | 🟡 กลาง | ต้อง offline-first ห้ามข้อมูลหายกลางแบตช์ |
| 3. **UI กราฟ real-time** | กราฟ + reference curve + modulation | 🟢 ง่าย–กลาง | งานที่เราถนัดที่สุด |
| 4. **สต็อก + วางแผนผลิต** | ล็อตกาแฟสาร, ตัดสต็อก, ตารางคั่ว | 🟢 ง่าย–กลาง | เป็น CRUD ธรรมดา ปรับให้เข้ากับงานเราได้ดีกว่า Cropster |
| 5. **รายงาน** | yield, shrinkage, ต้นทุน, traceability | 🟢 ง่าย | ต่อกับระบบบัญชีที่เราใช้อยู่ได้ |
| 6. **QC / Cupping** | ฟอร์ม SCA, blind cupping, คะแนน | 🟢 ง่าย | |

### ชั้นที่ 1 คือจุดตัดสินว่างานจะง่ายหรือยาก
ทางเลือกในการต่อกับเครื่องคั่ว:
- **เครื่องมีพอร์ตข้อมูลอยู่แล้ว** (Modbus RTU/TCP, S7, serial) → อ่านค่าได้เลย ง่ายที่สุด
- **ต่อ probe เอง** — thermocouple type K + โมดูลอ่านค่า (เช่น Phidget 1048, MAX31855/31856 บน ESP32/Arduino) → ควบคุมได้เต็มที่ ต้นทุนหลักพันบาท
- **ยืมของที่มีอยู่แล้ว** — ใช้ **Artisan** (open-source ฟรี ใช้เชิงพาณิชย์ได้ รองรับ Modbus / Phidget / PID เพียบ) เป็นตัวอ่านค่า แล้วเราทำชั้นบนเอง

### แนวทางที่ผมแนะนำ: **Hybrid**
> ไม่สร้างชั้นที่ 1 ใหม่ตั้งแต่ศูนย์ — ใช้ Artisan หรือกล่อง ESP32 + thermocouple เป็นตัวป้อนข้อมูล
> แล้วลงแรงกับชั้น 2–6 ที่เป็น "ระบบของเรา" จริง ๆ (ภาษาไทย, ผูกกับสต็อกและบัญชีของเราเอง)

เหตุผล: ชั้น 1 คือส่วนที่เสี่ยงและได้ credit น้อยที่สุด แต่ชั้น 4–6 คือส่วนที่ Cropster ปรับให้เข้ากับวิธีทำงานของเราไม่ได้

---

## 6. สถาปัตยกรรมที่เสนอ

```
[เครื่องคั่ว] --thermocouple/Modbus--> [กล่องอ่านค่า: ESP32 หรือ Phidget]
                                              |
                                        WebSocket 1 Hz
                                              v
                    [Roast Logger  — mini PC ข้างเครื่องคั่ว, ทำงาน offline ได้]
                    Tauri/Electron + React  |  SQLite (local, กันข้อมูลหาย)
                                              |
                                        sync เมื่อมีเน็ต
                                              v
                    [Roast Cloud — Next.js + Postgres]
                    สต็อก / แผนผลิต / โปรไฟล์ / รายงาน / QC
```

**เลือกใช้:** กราฟ real-time ใช้ `uPlot` หรือ Canvas เขียนเอง (เร็วพอสำหรับ streaming), เก็บ sample ทุก 1 วินาที

### Data model แกนหลัก
```
green_lots(id, name, origin, process, weight_kg, cost_per_kg, water_activity, ...)
blends(id, name)  /  blend_components(blend_id, lot_id, ratio)
profiles(id, name, machine_id, target_batch_kg, reference_curve_json)
roast_batches(id, profile_id, lot_id, machine_id, roasted_at,
              green_weight, roasted_weight, weight_loss_pct, operator, notes)
roast_samples(batch_id, t_sec, bt, et, ror, gas, air)     -- 1 แถว/วินาที
roast_events(batch_id, t_sec, type, note)                  -- charge/dry_end/fc/drop
cuppings(batch_id, scorer, aroma, flavor, acidity, body, total_score)
schedule(date, machine_id, profile_id, planned_batches, status)
```

### สูตรที่ต้องใช้
- **RoR** = (BT(t) − BT(t−w)) / w × 60 °C/min โดย w = หน้าต่างเวลา (15s ไว / 30s แนะนำ / 60s เนียน) แล้วค่อย smooth ด้วย EMA
- **Drying** = charge → dry end · **Maillard** = dry end → first crack · **Development** = FC → drop
- **DTR** (Development Time Ratio) = development ÷ เวลารวม × 100
- **Weight loss / Shrinkage** = (น้ำหนักสาร − น้ำหนักคั่ว) ÷ น้ำหนักสาร × 100

---

## 7. ประมาณการงาน

| เฟส | ได้อะไร | เวลา (dev 1–2 คน) |
|---|---|---|
| **Phase 0 — Prototype** | หน้าจอคั่ว + กราฟ + RoR + event + phase bar (ใช้ข้อมูลจำลอง) | ✅ **ทำเสร็จแล้วใน repo นี้** |
| **Phase 1 — MVP ใช้งานจริง** | ต่อฮาร์ดแวร์จริง, บันทึกแบตช์ลง DB, โปรไฟล์ + reference curve, ประวัติแบตช์ | 4–6 สัปดาห์ |
| **Phase 2 — หลังบ้าน** | สต็อกกาแฟสาร, ตัดสต็อกอัตโนมัติ, ตารางคั่ว, รายงาน yield/ต้นทุน | 4–6 สัปดาห์ |
| **Phase 3 — QC + หลายสาขา** | cupping, เทียบแบตช์, หลายเครื่อง/หลายคลัง, สิทธิ์ผู้ใช้ | 6–8 สัปดาห์ |
| **เทียบเท่า Cropster เต็มรูปแบบ** | — | 9–18 เดือน |

---

## 8. ความเสี่ยงที่ต้องรู้ก่อนตัดสินใจ

1. **ข้อมูลหายกลางแบตช์ = เสียกาแฟจริง** — ต้องเขียนลง local storage ทุกวินาที ห้ามพึ่งเน็ต
2. **Real-time reliability** — แอพค้าง 5 วินาทีตอนใกล้ first crack คือของเสีย ต้องแยก process การอ่านค่าออกจาก UI
3. **Calibration** — probe คนละตำแหน่ง/คนละชนิด อ่านค่าไม่เท่ากัน ตัวเลขจาก Cropster เดิมจะย้ายมาตรง ๆ ไม่ได้ ต้องทำ mapping ใหม่
4. **ภาระ support** — ระบบพังตอนตี 5 วันคั่ว ไม่มี vendor ให้โทรหา เราต้องแก้เอง
5. **ROI** — คิดค่าแรง dev เทียบกับค่า subscription จริง ๆ ก่อน จุดคุ้มมักอยู่ที่ "เราต้องการอะไรที่ Cropster ทำให้ไม่ได้" ไม่ใช่แค่ "อยากประหยัดค่ารายเดือน"
6. **ไม่ copy UI/แบรนด์ Cropster** — ทำเป็นระบบของเราเอง ฟีเจอร์ทับกันได้ แต่อย่าลอกหน้าตาและชื่อ

---

## 9. สรุป

**ทำได้ครับ** — เทคนิคไม่ใช่อุปสรรค ส่วนที่ยากจริงมีแค่การต่อกับฮาร์ดแวร์ ซึ่งแก้ได้ด้วยการยืม Artisan
หรือทำกล่อง ESP32 + thermocouple เอง

สิ่งที่อยู่ใน repo นี้แล้ว: `prototype/roast-logger.html` — หน้าจอคั่วที่ทำงานได้จริง
มีกราฟ BT/ET/RoR แบบ real-time, reference curve, ปุ่ม event, modulation bar, auto-detect first crack
และสรุปผลตอนจบแบตช์ ใช้ข้อมูลจำลองจากโมเดลความร้อน (เปิดไฟล์ในเบราว์เซอร์ได้เลย ไม่ต้องติดตั้งอะไร)

**สิ่งที่ต้องการจากทีมเพื่อไปต่อ Phase 1:**
- ยี่ห้อ/รุ่นเครื่องคั่ว + มีพอร์ตข้อมูล (Modbus/serial) หรือไม่
- ตอนนี้ใช้ Cropster อยู่แล้วหรือกำลังเลือกอยู่ (ถ้าใช้อยู่ ขอ export ข้อมูลเดิมมาด้วย)
- จำนวนเครื่อง / สาขา / คนคั่วต่อกะ
- ต้องเชื่อมกับระบบสต็อกหรือบัญชีตัวไหนที่ใช้อยู่
