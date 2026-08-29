# การตั้งค่า RI5 ในเครื่องที่ใช้งานจริง (สำรวจ 2026-08-29)

สำรวจจากภาพหน้าจอ **Cropster Roasting Intelligence 5.11.1** บน Mac เครื่องที่ใช้คั่วจริง
(2 รอบ: ชุดแรก 17 ภาพ + ชุดกางแถว Measurements อีก 2 ภาพ)
ตอนแคปภาพ**ยังไม่ได้ต่อเครื่องคั่ว** (แถบล่างขึ้น "The machine is not connected!") —
ค่าที่เห็นคือ config ที่บันทึกไว้ ไม่ใช่ค่าอ่านสด

> ไฟล์นี้ตัดชื่อคน ชื่อร้าน และชื่อล็อต/ฟาร์มออกตามกฎ repo public (ดู CLAUDE.md ข้อ 1)

## Machine & Connector (Preferences → Machine → Configuration)

- Machine ที่เลือก: **[SAPS] Joper 3 kg**
- Connector ที่ตั้งไว้: **Phidgets Thermocouple Sensor (1048)** ต่อ USB
  → ตรงกับแผนของเราเป๊ะ: อ่านผ่าน `Phidget22` ได้เลย (1048 = 4-input thermocouple interface)
- serial ของตัว 1048 ไม่โชว์ในหน้านี้ (อยู่ในไอคอนเฟืองของ connector หรือได้จาก `phidget-scan.py` ตอนเสียบจริง)

## Measurements (Preferences → Machine → Measurements) — ✅ ได้ครบแล้ว

| Measurement | สถานะ | สีเส้น | Connector | Channel | Type | Offset | RoR |
|---|---|---|---|---|---|---|---|
| Bean temp. (BT) | เปิด | น้ำเงิน | Phidget 1048 | **0** | **K** | **0 °C** | ✓ |
| Exhaust (ET) | เปิด | แดง | Phidget 1048 | **1** | **K** | **0 °C** | ✗ |
| Gas | **ปิดอยู่** | – | – | – | – | – | – |

- ทั้งสอง probe: Curve ✓ · Value ✓ (Small) · RoR คำนวณเฉพาะ Bean temp.
- Gas มีในรายการแต่ toggle ปิด → ไม่มี sensor แก๊ส สอดคล้องกับที่แก๊สถูกจดเป็น comment
- 🎯 **ข้อค้นพบสำคัญ: offset = 0 ทั้งสอง probe** — ตัวเลขทั้ง 272 แบตช์ใน Cropster
  คือค่าดิบจาก probe ไม่มีการชดเชยใด ๆ → ระบบใหม่อ่าน channel เดิม type เดิม
  เทียบกับข้อมูลเก่าได้ตรง ๆ เลย (ยังควรมี field offset ต่อ probe ตาม spec เดิม แต่ default 0)
- **mapping ที่ต้องใช้ใน phidget bridge: channel 0 = BT · channel 1 = ET · thermocouple type K**

## Slider controls (Preferences → Machine → Slider controls)

- "No slider control to be displayed" → **ไม่ได้ตั้ง slider แก๊ส/ลมเลย**
  ยืนยันข้อค้นพบเดิม: แก๊ส-ลมบันทึกเป็น comment event เท่านั้น ไม่มีเส้นต่อเนื่อง

## Rate of Rise (Preferences → Roasting → RoR)

- โหมด: **Recommended** (ไม่ใช่ Sensitive / ไม่ใช่ Noise smoothing)
- Time expression: **60s** → เลข RoR ที่ทีมคุ้นคือ °C ต่อ 60 วินาที

## Chart and comments (Preferences → Roasting → Chart and comments)

- แกน X: **17:00** (mm:ss) · แกน Y อุณหภูมิ **45–275 °C** · แกน RoR **0–56 °C**
- Mark or hide by: **Bean Temperature**
- **Auto-mark development events: เปิด** — Color change / First crack / Second crack
  ถูกมาร์คอัตโนมัติจากเส้น BT ของโปรไฟล์อ้างอิง (ตีความ event ในข้อมูลเก่าต้องรู้ข้อนี้:
  บาง event ไม่ได้มาจากคนกด)
- Hide past reference curve comments: เปิด
- Show gas curve as comments เมื่อไม่เกิน 25 จุด: เปิด
- Comments ทุกชนิด (Gas, Airflow, Color change, First crack, Second crack, Text)
  เปิดครบทั้ง sidebar / chart lines / add comments · Gas กับ Airflow เปิด **Pre-fill**
- คีย์ลัดตอนคั่ว: **First crack = Cmd+1 · Second crack = Cmd+2 · Color change = Cmd+3**

## Units (Preferences → System → Units)

- น้ำหนัก **kg** · อุณหภูมิ **°C** · ความดัน **pa**
- Roast value 1 = **Agtron Gourmet** · Roast value 2 = **Agtron Gourmet**

## Interface (Preferences → Roasting → Interface)

- แสดง Between batch curves + timer ช่วง pre/post roast: เปิด
- Roast timers/phases: **Modulation** (Drying / Maillard / Development time)
- Stop roasting ต้องคลิกยืนยันซ้ำ: เปิด
- ปุ่ม −/+ ของ slider: Top · Condense measurement readouts: ปิด

## Smart features (Preferences → Roasting → Smart features)

- Bean temp + RoR prediction curves: เปิด · First crack prediction: เปิด · Flick prediction: เปิด
- Smart replay: เปิด · Smart alerts: ปิด · Reset slider ท้ายรอบ (smart roast completed): ปิด
- **Smart detection — auto start/end ด้วยอุณหภูมิ: เปิด**
  - detect **start** เมื่ออุณหภูมิตก **7 °C** (ต้องถึง threshold ภายใน 30 วิ)
  - detect **end** เมื่ออุณหภูมิตก **3 °C** (ภายใน 5 วิ)
  → ระบบของเราควรใช้ logic เดียวกันตรวจ charge/drop อัตโนมัติ ไม่งั้นเวลาเริ่มแบตช์จะไม่ตรงกับข้อมูลเก่า

## General (Preferences → System → General)

- Language: System default

## สิ่งที่เห็นจากหน้า Next roast ระหว่างสำรวจ (ยืนยัน schema)

- โปรไฟล์ตั้งชื่อรูปแบบ `<ชื่อล็อตย่อ> (W) | MED|2.5g` — มีรหัสระดับคั่ว + โหลดสารฝังในชื่อ
- Green inventory ผูกเป็นรหัสรัน `[PG-00xx] <ชื่อล็อต> <ปี> <น้ำหนักคงเหลือ KG>`
- Reference roast รันเลข `PR-02xx` (ตัวอย่างที่เปิดดู: PR-0219 ลง 5/29/26, โหลด 2.5 กก.)
  - charge BT 209 °C / charge ET 170 °C / ambient 29.57 °C
  - Turning point 88.9 °C @ 1:12 · Color change 162.9 °C @ 5:43 · First crack 195.7 °C @ 9:13
  - End 209.9 °C @ 12:32 · Dev time 3:19 · **DTR 26.5 %** · duration 12:32
  - Start 2.5 kg → End 2 kg = **weight loss −20 % เป๊ะอีกแล้ว** (ยืนยันข้อค้นพบ #2: กรอกเลขกลม)
- อีกแบตช์ที่เห็น: PR-0083 (9/25/25, 2 กก.): charge BT 189.2 / FC 8:38 / DTR 16.3 % / duration 10:19 / loss −20 %
- Comment event รูปแบบจริง: `Gas: 0.8 @ 168.5 °C` · `Airflow: 40 @ 158.2 °C`
  (airflow ใช้สเกลตัวเลข 40 / 70 / 80 · gas ละเอียดระดับ 0.1)
- Green grading ผูกกับ lot: รหัสรัน `QC-00xx` · **moisture 10.33 %** · **density 842.7 g/ml**
  → schema สต็อกของเราควรมี field moisture / density / QC id

## สรุปที่ยังขาด (เหลืออย่างเดียว)

1. **serial ของ Phidget 1048** → เฟืองใน Connector setup หรือรอ `phidget-scan.py` ตอนต่อเครื่องจริง
   (ไม่ blocking — โค้ด bridge เปิดแบบ any-serial แล้วล็อกทีหลังได้)
