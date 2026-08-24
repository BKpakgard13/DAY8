# Roasting Intelligence Preferences — โครงสร้างทั้งหมด และเราจะทำอะไรบ้าง

สรุปจากเอกสาร Preferences ฉบับเต็มและภาพหน้าจอทุกหน้า
ใช้เป็น **แผนที่ฟีเจอร์** ว่าอะไรจำเป็น อะไรตัดได้

---

## โครงสร้าง 3 กลุ่ม 11 หน้า

```
System
├── General            ภาษา · reset productivity hints
└── Units              น้ำหนัก (kg/lbs/g) · อุณหภูมิ (°C/°F)
                       ความดัน (kPa/pa/mbar/wc) · Roast value 1 & 2

Roasting
├── Interface          between batch protocol · timer เพิ่มเติม (Modulation /
│                      Development / None) · ยืนยันก่อนจบการคั่ว ·
│                      ตำแหน่งปุ่ม slider · ย่อพื้นที่ readout
├── Rate of Rise       Recommended / Sensitive / Noise smoothing · time expression
├── Smart features     prediction (bean curve / first crack / flick) ·
│                      replay · alerts · smart roast completed · smart detection
├── Chart and comments แกน X/Y · mark by อุณหภูมิหรือเวลา · auto-mark ·
│                      การแสดงคอมเมนต์
└── Roast labels       QR code · template (A5 / นามบัตร) · ขนาดฟอนต์ ·
                       ตัวจัดวางแบบลากวาง

Machine
├── Configuration      เลือกเครื่อง · connector setup (+ / ตั้งค่า / ลบ)
├── Measurements       Bean temp · Exhaust · Gas · Airflow · Drum speed · Drum pressure
│                      แต่ละตัว: สี · เส้น · ค่า (เล็ก/ใหญ่) · RoR · channel · offset
├── Slider controls    Gas · Airflow · Drum speed  (เส้น · ค่า · channel · offset)
└── Switch controls    Burner · Cooler · Stirrer · Charge · Discharge
                       (ชื่อเอง · เส้นคั่น · ตั้งเวลาปิดตัวเอง)
```

---

## จุดที่สำคัญกับเรามากที่สุด

### 1. `Measurements → Offset` — คำตอบเรื่อง calibration
> "ถ้าอุณหภูมิใน RI กับที่เครื่องคั่วต่างกันเล็กน้อย ให้ใส่ส่วนต่างเป็น offset
> การเบี่ยงไม่กี่องศาเป็นเรื่องปกติ โดยเฉพาะเวลาสัญญาณถูกแยกสาย"

นี่คือเหตุผลที่ตัวเลขจะย้ายมาตรง ๆ ไม่ได้ **ระบบเราต้องมีช่อง offset ต่อ probe เหมือนกัน**
และตอนรันคู่ ต้องจดว่า offset ที่ตั้งใน RI ปัจจุบันเป็นเท่าไหร่ ไม่งั้นเทียบกันไม่ได้เลย

### 2. `Chart → Auto-mark development events`
> "mark color change / first crack / second crack จาก **อุณหภูมิเมล็ดของโปรไฟล์**"

เกณฑ์ auto-mark ผูกกับ **โปรไฟล์** ไม่ใช่ค่าคงที่ตัวเดียวทั้งระบบ
→ ทำตามแล้วใน prototype (`mark_color_change_c`, `mark_first_crack_c` ต่อโปรไฟล์)

### 3. `Interface → Between batch protocol`
> "แสดงเส้นและ timer ระหว่างจบแบตช์กับเริ่มแบตช์ใหม่"

ตรงกับข้อค้นพบว่า charge temp คือตัวแปรหลัก — ของเราต้องมีตั้งแต่แรก **และควรไปไกลกว่าเดิม**
คือไม่ใช่แค่โชว์ timer แต่บอกไปเลยว่า "ถ้า charge ตอนนี้จะได้ start temp เท่าไหร่ อยู่ในเป้าไหม"

### 4. `Interface → Confirm end of roast`
> "การกด stop ต้องกดยืนยันอีกครั้ง"

กันกด drop พลาด — ของถูกและคุ้ม ทำแล้วใน prototype

### 5. `Units → Roast value 1 / 2`
Roast value คือ **ค่าสี** จากเครื่องวัด เลือกสเกลได้ (Agtron Gourmet, Tonino, Lighttells,
Probat Colorette, Konica Minolta ฯลฯ) แยกค่าเมล็ดเต็ม (1) กับบดแล้ว (2)
→ ในระบบเราเก็บเป็น `roast_value_1/2` + `roast_value_scale`

### 6. `Machine → Configuration → Connector`
รายชื่อ connector เป็นรายยี่ห้อ (Loring PLC, Probat PLC, Kapok PIDs,
Mill City ที่ระบุว่า "ทุกเวอร์ชัน — Phidgets และ PIDs/PLC" ฯลฯ)
ยืนยันว่า **Phidget เป็นชนิด connector หนึ่ง** ไม่ใช่โปรโตคอลเฉพาะของยี่ห้อ
→ ตรงกับแผนที่จะอ่านผ่าน `Phidget22` เอง

---

## เราทำอะไร ไม่ทำอะไร

| ฟีเจอร์ | ทำ | เหตุผล |
|---|---|---|
| หน่วย °C / kg | ✅ ตายตัว | ใช้อยู่แค่นี้ ไม่ต้องให้เลือก |
| ความดัน 4 หน่วย | ❌ | ไม่มี drum pressure |
| Between batch protocol | ✅ **สำคัญที่สุด** | คือ lever ของความสม่ำเสมอ |
| Modulation timer | ✅ | ใช้จริงทุกแบตช์ |
| Confirm end of roast | ✅ | กันพลาด ต้นทุนต่ำ |
| ตำแหน่งปุ่ม slider / ย่อ readout | ❌ | ปรับ layout ให้ดีทีเดียวจบ |
| RoR 3 โหมด | ✅ | ทำแล้ว ต้นทุนแค่พารามิเตอร์เดียว |
| Time expression | ⚠️ ตรึงที่ 60s | เป็นแค่หน่วยแสดงผล ไม่กระทบการคำนวณ |
| Bean curve / first crack prediction | ⏳ ทีหลัง | ต้องมีข้อมูลสะสมก่อนถึงจะทำนายได้ |
| Flick prediction | ⏳ ทีหลัง | ต้องมี prediction ก่อน |
| Smart replay | ❌ | ต้องมี slider ที่สั่งเครื่องได้ — แก๊สปรับมือ |
| Smart alerts | ✅ แบบง่าย | เตือนใกล้ drop / RoR ตก ก็พอ |
| Smart detection (จับ charge/drop เอง) | ✅ | ลดการกดพลาดตอนมือไม่ว่าง |
| แกน X/Y ปรับเอง | ⚠️ ตั้ง default ให้ดี | ตั้งจากข้อมูลจริงแล้ว ไม่ต้องให้ปรับ |
| Auto-mark จากอุณหภูมิโปรไฟล์ | ✅ | ทำแล้ว |
| Roast labels + QR | ⏳ เฟส 2 | มีค่ากับงานขายส่ง — QR ชี้กลับไปที่ล็อตได้ |
| Measurements: Bean / Exhaust / Gas | ✅ | 3 ตัวนี้พอ |
| Drum speed / Drum pressure | ❌ | ไม่มีเซ็นเซอร์ |
| Offset ต่อ probe | ✅ **จำเป็น** | ไม่มีอันนี้ เทียบกับข้อมูลเก่าไม่ได้ |
| Switch controls (Burner/Cooler/…) | ❌ | ต้องต่อสายสั่งเครื่อง อยู่นอกขอบเขต |
