# สิ่งที่เรียนรู้จาก Cropster "Full export" ของแบตช์ → data model การคั่วของเรา

อ้างอิงไฟล์จริงที่เก็บไว้ใน `data/` (ไม่ถูก commit) — เอกสารนี้เก็บ **โครงสร้างและข้อค้นพบ**
ไม่มีชื่อซัพพลายเออร์ ราคา หรือชื่อบุคคล

---

## 1. ข่าวใหญ่: full export มี time-series ครบอยู่แล้ว

หน้า Full export ของแบตช์ (PDF 3 หน้า) มี **ทุกอย่างที่เราต้องใช้ย้ายระบบ**

| หน้า | มีอะไร |
|---|---|
| 1 | ข้อมูลหัวแบตช์ + กราฟ + จุด event บนกราฟ |
| 2 | ตารางเหตุการณ์ (เวลา / bean temp / RoR30 / คอมเมนต์) + กราฟแก๊ส + กราฟลม + modulation |
| 2–3 | **ตาราง time-series ทุก 30 วินาที** — Bean °C, Bean RoR, Exhaust °C, Exhaust RoR, Gas, Airflow |

แปลว่า **ไม่ต้องรอ bulk export จาก support ก็ย้ายข้อมูลได้** — จึงเขียน
`tools/parse-cropster-pdf.py` ไว้แปลง PDF เป็น CSV + JSON ทดสอบกับไฟล์จริงแล้วได้ครบ 24/24 แถว

URL สำหรับพิมพ์เป็นรูปแบบคงที่:
`.../apps/lots/show-full?isPrinting=true&lots=<ROAST_ID>&settings=<json>`
ถ้ารวบรวม `<ROAST_ID>` ทุกแบตช์ได้ ก็วนบันทึกเป็น PDF แล้วแปลงทีเดียวทั้งหมด

### จุดที่ทำให้การอ่าน PDF พังถ้าไม่ระวัง (แก้แล้วในตัวแปลง)
1. **หน้าแรกวางเป็น 3 คอลัมน์ซ้อนกัน** — อ่าน text ตรง ๆ จะได้ label ของคอลัมน์หนึ่ง
   ต่อกับ value ของอีกคอลัมน์ ต้องแยก band ตามพิกัด x ก่อน
2. **หัวตาราง time-series มีช่องว่างระหว่างคอลัมน์แคบกว่าช่องว่างในวลีเดียวกัน**
   จึงต้องยึดพิกัดจากคำ (`Time` / `Bean`×2 / `Exhaust`×2 / `Gas` / `Airflow`) ไม่ใช่วัดระยะห่าง
3. **แถวสุดท้ายของตารางพิมพ์ทับ footer โดยห่างกันแค่ 1.5 px** — ค่า tolerance ปกติของ
   pdfplumber (3 px) จะถักตัวเลขปนกับข้อความ footer จนข้อมูลแถวนั้นหายเงียบ ๆ

---

## 2. ฟิลด์ที่ Cropster เก็บต่อ 1 แบตช์

```
ตัวตน        Cropster ID · Profile · Type (single origin / blend) · Green lot · Location
เวลา/คน      Roast date · Roast technician · Machine
น้ำหนัก      Start weight · End weight · Weight loss %
จุดสำคัญ     Color change (เวลา+°C) · First crack (เวลา+°C) · Turning point (เวลา+°C)
สรุป         Duration · Dev. time · Dev. time ratio · Start temp · End temp
คุณภาพ       Roast value 1 (เมล็ด) · Roast value 2 (บด) · Roast area index · Roast notes
เส้นโค้ง     Bean °C · Bean RoR · Exhaust °C · Exhaust RoR ทุก 30 วินาที
คอมเมนต์     Gas (มีค่า) · Airflow (มีค่า) · ข้อความอิสระ ผูกกับเวลาและอุณหภูมิ
between      Time between batches · Lowest/Highest temp · Time to start temperature
```

**Roast value** = ค่าสี วัดจากเครื่องวัด (Agtron / Tonino / Lighttells ฯลฯ เลือกได้ใน Preferences)
**Roast area index** = พื้นที่ใต้เส้นโค้งอุณหภูมิ ใช้แทน "พลังงานรวมที่ใส่เข้าไป" — คำนวณเองได้

---

## 3. ข้อค้นพบจากข้อมูลจริง (ตัวเลขอยู่ใน `data/`)

### 3.1 ตัวแปรที่ทำให้แต่ละแบตช์ไม่เหมือนกันคือ **charge temperature**
โปรไฟล์เดียวกัน กาแฟเดียวกัน วันเดียวกัน 6 แบตช์ติดกัน:
- **charge temp เหวี่ยงกว้างที่สุดในบรรดาตัวแปรทั้งหมด** เพราะไม่ได้ถูกควบคุม —
  เป็นแค่ "ดรัมบังเอิญร้อนเท่าไหร่ตอนเทเมล็ดลง"
- charge เย็นลง 1°C → เวลาคั่วยืดออก **~3.2 วินาที** (r = −0.62)
- ผลปลายทาง: duration ต่างกันเกิน 1 นาทีครึ่ง และ **dev time ratio เหวี่ยง 5 จุด**

**สิ่งที่ระบบเราต้องทำ:** โชว์ charge temp เด่น ๆ ก่อนกด start พร้อมช่วงเป้าหมายของโปรไฟล์
และเตือนเมื่อหลุดช่วง — ตัวนี้คือ lever ที่ให้ผลมากที่สุดต่อความสม่ำเสมอ และปัจจุบันไม่มีใครเฝ้า

### 3.2 ช่วงก่อน first crack นิ่งมาก ความเหวี่ยงอยู่ที่ development ล้วน ๆ
- color change และ first crack ตรงกันแทบทุกแบตช์ (ต่างกันไม่กี่วินาที และไม่ถึง 2°C)
- แต่ **dev time ต่างกันได้ถึง ~30%** ขณะที่ drop temp กลับนิ่ง
- แปลว่าคนคั่ว "drop ที่อุณหภูมิ" ได้แม่น แต่ **เวลาที่ใช้ไปถึงอุณหภูมินั้นคุมไม่ได้**
  เพราะ RoR หลัง FC ขึ้นกับ charge temp ที่ไม่เท่ากันตั้งแต่ต้น

### 3.3 ⚠️ ตัวเลข weight loss ใช้ไม่ได้
ทุกแบตช์รายงาน **−20% เท่ากันเป๊ะ** ทั้งโปรไฟล์ Dark (drop สูง) และ Light (drop ต่ำกว่า ~18°C)
ซึ่งเป็นไปไม่ได้ทางกายภาพ — light roast ต้องเสียน้ำหนักน้อยกว่า dark อย่างชัดเจน
สาเหตุคือ **น้ำหนักหลังคั่วถูกกรอกเป็นเลขกลม ไม่ได้ชั่งจริง**

ผลกระทบ: **ต้นทุนต่อกิโลกาแฟคั่วที่คำนวณอยู่ตอนนี้ผิด** และเทียบ yield ระหว่างโปรไฟล์ไม่ได้

**สิ่งที่ระบบเราต้องทำ**
- ช่องน้ำหนักออกรับทศนิยม 2 ตำแหน่ง และ**ไม่เติมค่าเริ่มต้นให้**
- เตือนเมื่อค่าที่กรอกกลมผิดปกติ หรือ weight loss หลุดช่วงที่ควรเป็นของ roast level นั้น
- ถือว่าข้อมูล yield เก่าที่ย้ายเข้ามาเป็น "ประมาณการ" จนกว่าจะเริ่มชั่งจริง

### 3.4 ⚠️ เวลาในระบบไม่ตรงกัน 7 ชั่วโมง
แบตช์เดียวกัน: **หน้าเว็บแสดงเวลาหนึ่ง แต่ PDF แสดงอีกเวลาหนึ่ง ห่างกัน 7 ชม.พอดี**
= เว็บโชว์ UTC ส่วน PDF โชว์เวลาไทย (UTC+7) — ตั้ง timezone ของบัญชีไว้ไม่ตรง

จึงเห็นรายการคั่ว "ตี 3" ทั้งที่จริงคือสิบโมงเช้า

**สิ่งที่ระบบเราต้องทำ:** เก็บเป็น UTC เสมอ แสดงผลเป็น `Asia/Bangkok` เสมอ
และตอน import ต้องระบุให้ชัดว่าไฟล์ต้นทางเป็น timezone ไหน ไม่งั้นประวัติจะเลื่อนไป 7 ชม.

### 3.5 การจัดการแก๊สถูกบันทึกเป็น event ไม่ใช่เส้นต่อเนื่อง
โปรไฟล์ที่ดูแลใกล้ชิดมีการปรับแก๊ส 6 ครั้งใน 1 แบตช์ (ขึ้น 2 ครั้ง แล้วลดลงเป็นขั้น ๆ
หลัง color change และหลัง first crack) ส่วน **airflow ตั้งครั้งเดียวตอนต้นแล้วไม่แตะอีกเลย**

**สิ่งที่ระบบเราต้องทำ:** แก๊สเป็น event `(เวลา, ค่า, อุณหภูมิ ณ ตอนนั้น)` — ไม่ต้องเก็บทุกวินาที
airflow เป็นค่าเดียวตอน charge พอ

---

## 4. Schema ที่เสนอ

```sql
roast_profile(
  id, name, coffee_id, roast_level, target_batch_kg,
  target_charge_temp, charge_temp_tolerance,   -- 3.1
  mark_color_change_c, mark_first_crack_c,     -- Cropster auto-mark จากอุณหภูมิของโปรไฟล์
  target_drop_temp, target_dtr, reference_batch_id
)

roast_batch(
  id,                          -- PR-xxxx  เก็บรหัสเดิมไว้ตอน import
  profile_id, lot_id, machine_id, operator_id,
  roasted_at_utc,              -- 3.4 เก็บ UTC เสมอ
  green_kg, roasted_kg,        -- 3.3 ต้องชั่งจริง ห้าม default
  charge_temp, drop_temp,
  duration_sec, dev_sec, dtr,
  roast_value_1, roast_value_2, roast_area_index,
  between_prev_sec, drum_low_temp, drum_high_temp,   -- between batch protocol
  notes
)

roast_sample(batch_id, t_sec, bean_c, bean_ror, exhaust_c, exhaust_ror)
roast_event(batch_id, t_sec, bean_c, kind, value)
   -- kind: charge / turning_point / color_change / first_crack / second_crack
   --       / drop / gas / airflow / note      (gas กับ airflow มี value)
```

> ต่างจาก Cropster ตรงที่ `roast_profile` เก็บ **ช่วงเป้าหมายของ charge temp** ไว้ด้วย
> เพราะข้อมูลจริงชี้ว่านี่คือตัวแปรที่คุมความสม่ำเสมอ แต่ระบบเดิมไม่มีที่ให้ตั้งเป้าและไม่เตือน

---

## 5. โมเดลจำลองใน prototype ปรับตามข้อมูลจริงแล้ว

`prototype/roast-logger.html` ใช้โมเดลความร้อนที่ fit กับแบตช์อ้างอิงจริง

| จุดตรวจ | โมเดล | ของจริง |
|---|---|---|
| Color change | 159.1°C @ 5:49 | 158.3–160.9°C @ 5:48–6:01 |
| First crack | 193.5°C @ 8:53 | 192.7–194.4°C @ 9:01–9:26 |
| Drop | 221.5°C @ 13:22 | 220.3–222.3°C @ 12:46–14:23 |
| Turning point | 89.3°C | ~88–92.6°C |
| RoR สูงสุด | 19.7 | ≤19 |
| ผลของ charge temp | 3.19 วิ/°C | 3.18 วิ/°C |
| ดรัมพัก 10 นาที | เหลือ 193.9°C | 191.8–194.3°C |

คลาดเคลื่อนรวม **0.96°C** — พอสำหรับใช้ทดสอบ UI และสาธิตให้ทีมดูก่อนต่อฮาร์ดแวร์จริง
