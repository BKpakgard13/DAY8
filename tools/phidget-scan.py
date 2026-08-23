#!/usr/bin/env python3
"""
phidget-scan.py — สแกนหา Phidget ที่ต่ออยู่กับ Mac แล้วอ่านอุณหภูมิสด

ใช้ทำอะไร
---------
ตัวนี้บอกเราว่า "ฮาร์ดแวร์ที่ Cropster อ่านอยู่ตอนนี้ คืออะไรและอยู่ช่องไหน"
เอา output ที่ได้ส่งกลับมา แล้วเราจะเขียนตัวอ่านค่าของเราเองต่อได้ทันที
โดยไม่ต้องเดาอะไรเลย

วิธีใช้ (บน Mac เครื่องเดียวกับที่ต่อเครื่องคั่ว)
----------------------------------------------
1) ติดตั้ง Phidget driver ของ macOS จาก phidgets.com/docs/OS_-_macOS
   (ถ้าเคยลง Cropster ไว้ ส่วนใหญ่มีอยู่แล้ว)
2) python3 -m pip install Phidget22
3) เสียบ Phidget แล้ว **ปิด Cropster RI ก่อน** — Phidget เปิดได้ทีละโปรแกรม
4) python3 phidget-scan.py
5) ระหว่างที่มันนับถอยหลัง ลอง "เอามือกำ / เป่าลมร้อนใส่ probe ตัวใดตัวหนึ่ง"
   ช่องไหนอุณหภูมิขยับ = ช่องนั้นคือ probe ตัวนั้น -> เราจะรู้ว่าช่องไหน BT ช่องไหน ET
6) copy output ทั้งหมดส่งกลับมา
"""

import sys
import time

SCAN_SECONDS = 3      # เวลารอให้ระบบเจออุปกรณ์
READ_SECONDS = 30     # เวลาอ่านค่าสด


def die(msg, hint=""):
    print("\n[!] " + msg)
    if hint:
        print("    " + hint)
    sys.exit(1)


try:
    from Phidget22.Phidget import Phidget
    from Phidget22.Devices.Log import Log
    from Phidget22.LogLevel import LogLevel
    from Phidget22.Net import Net
    from Phidget22.Devices.TemperatureSensor import TemperatureSensor
    from Phidget22.PhidgetException import PhidgetException
except ImportError:
    die("ยังไม่ได้ติดตั้งไลบรารี Phidget22",
        "รัน:  python3 -m pip install Phidget22")


found = []          # [(serial, hubPort, channel, channelName, deviceName)]


def on_attach_any(ch):
    try:
        found.append((
            ch.getDeviceSerialNumber(),
            ch.getHubPort(),
            ch.getChannel(),
            ch.getChannelClassName(),
            ch.getDeviceName(),
        ))
    except PhidgetException:
        pass


def scan():
    """เปิด manager ผ่านการลองเปิดทีละ channel — ใช้ได้กับทั้ง 1048 (USB ตรง)
    และ VINT (HUB0000 + TMP1101/TMP1100)"""
    from Phidget22.Devices.Manager import Manager
    m = Manager()
    m.setOnAttachHandler(lambda mgr, ch: on_attach_any(ch))
    m.open()
    time.sleep(SCAN_SECONDS)
    m.close()


print("=" * 68)
print("PHIDGET SCAN — In-House Roast Logger")
print("=" * 68)
print("Phidget22 library:", Phidget.getLibraryVersion())

try:
    Log.enable(LogLevel.PHIDGET_LOG_WARNING, "/dev/null")
except Exception:
    pass

print("\nกำลังสแกนอุปกรณ์ที่ต่ออยู่ ...")
try:
    scan()
except PhidgetException as e:
    die("สแกนไม่สำเร็จ: %s" % e.details,
        "เช็คว่าติดตั้ง Phidget driver ของ macOS แล้ว และปิด Cropster RI อยู่")

if not found:
    die("ไม่พบ Phidget เลย",
        "เช็คสาย USB / ปิดโปรแกรมอื่นที่จองอุปกรณ์อยู่ (Cropster RI, Phidget Control Panel)")

print("\nพบ %d channel:" % len(found))
print("-" * 68)
print(f"{'serial':>10} {'hubPort':>8} {'ch':>3}  {'class':<22} device")
print("-" * 68)
for serial, hub, chn, cls, dev in sorted(set(found)):
    print(f"{serial:>10} {hub:>8} {chn:>3}  {cls:<22} {dev}")
print("-" * 68)

temp_channels = sorted({f for f in set(found) if f[3] == "TemperatureSensor"})
if not temp_channels:
    print("\nไม่พบช่อง TemperatureSensor — ถ้าเครื่องใช้ VoltageRatioInput/VoltageInput")
    print("ส่ง output ด้านบนกลับมา เดี๋ยวผมปรับสคริปต์ให้ตรงรุ่น")
    sys.exit(0)

print("\nเปิดช่องวัดอุณหภูมิ %d ช่อง ..." % len(temp_channels))
sensors = []
for serial, hub, chn, _cls, _dev in temp_channels:
    s = TemperatureSensor()
    s.setDeviceSerialNumber(serial)
    s.setHubPort(hub)
    s.setChannel(chn)
    try:
        s.openWaitForAttachment(5000)
    except PhidgetException as e:
        print("  ! ch%d เปิดไม่ได้: %s" % (chn, e.details))
        continue
    info = {"ch": chn, "serial": serial, "s": s, "tc": "-"}
    try:
        info["tc"] = str(s.getThermocoupleType())      # 1=J 2=K 3=E 4=T
    except PhidgetException:
        pass
    try:
        s.setDataInterval(max(125, s.getMinDataInterval()))   # ~8 Hz
    except PhidgetException:
        pass
    sensors.append(info)

if not sensors:
    die("เปิดช่องวัดอุณหภูมิไม่ได้เลย", "ปิด Cropster RI / Phidget Control Panel แล้วลองใหม่")

print("\nชนิด thermocouple ที่ตั้งไว้ (1=J  2=K  3=E  4=T):")
for i in sensors:
    print("  serial %d  ch%d  ->  type %s" % (i["serial"], i["ch"], i["tc"]))

print("\n" + "=" * 68)
print("อ่านค่าสด %d วินาที — ลองเป่าลมร้อน/กำ probe ทีละตัว" % READ_SECONDS)
print("ช่องที่ตัวเลขขยับ = probe ตัวนั้น  (จดไว้ว่าช่องไหน BT ช่องไหน ET)")
print("=" * 68)
header = "  t  " + "".join(f"  ch{i['ch']}(°C)" for i in sensors) + "   ambient"
print(header)

t0 = time.time()
try:
    while time.time() - t0 < READ_SECONDS:
        row = "%5.1f" % (time.time() - t0)
        for i in sensors:
            try:
                row += "  %9.2f" % i["s"].getTemperature()
            except PhidgetException:
                row += "  %9s" % "—"
        try:
            row += "  %7.2f" % sensors[0]["s"].getColdJunctionTemperature()
        except PhidgetException:
            row += "  %7s" % "—"
        print(row)
        time.sleep(1)
except KeyboardInterrupt:
    pass
finally:
    for i in sensors:
        try:
            i["s"].close()
        except PhidgetException:
            pass

print("\nเสร็จแล้ว — copy ผลทั้งหมดตั้งแต่บรรทัด PHIDGET SCAN ส่งกลับมาได้เลย")
