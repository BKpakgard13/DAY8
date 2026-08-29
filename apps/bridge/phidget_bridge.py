#!/usr/bin/env python3
"""
phidget_bridge.py — อ่านอุณหภูมิจาก Phidget แล้วส่งเข้าหน้าจอผ่าน WebSocket

ทำไมต้องแยกเป็นคนละโปรแกรมกับหน้าจอ
-----------------------------------
ถ้าหน้าจอค้างหรือเบราว์เซอร์พัง การอ่านค่าต้องไม่หยุด ตัวนี้จึงรันแยก
และ **เขียนไฟล์ log ทุกวินาที** ต่อให้หน้าจอดับกลางแบตช์ ข้อมูลก็ยังอยู่ครบ

ค่าที่ใช้ อ้างอิงจากการตั้งค่าจริงใน RI5 (docs/ri5-machine-config.md)
    channel 0 = Bean temp (BT) · channel 1 = Exhaust (ET) · thermocouple type K
    offset 0 ทั้งคู่ -> ตัวเลขเทียบกับข้อมูลเก่าใน Cropster ได้ตรง ๆ
    จับ charge เมื่ออุณหภูมิตก 7C ภายใน 30 วิ · จับ drop เมื่อตก 3C ภายใน 5 วิ
    (ใช้เกณฑ์เดียวกับ Smart detection ของ RI5 ไม่งั้นเวลาเริ่มแบตช์จะไม่ตรงกับข้อมูลเก่า)

วิธีใช้
------
    # ทดสอบโดยไม่ต้องมีฮาร์ดแวร์ — จำลองการคั่วจริงตั้งแต่ charge จน drop
    python3 apps/bridge/phidget_bridge.py --simulate

    # ใช้งานจริงที่โรงคั่ว (ปิด Cropster RI ก่อน Phidget เปิดได้ทีละโปรแกรม)
    python3 -m pip install Phidget22
    python3 apps/bridge/phidget_bridge.py

แล้วเปิดหน้าจอคั่วเลือกแหล่งข้อมูลเป็น bridge — ต่อที่ ws://127.0.0.1:8765

ไม่ต้องติดตั้งไลบรารีอะไรเพิ่มสำหรับ WebSocket (เขียนด้วย stdlib ล้วน)
เครื่องที่โรงคั่วจึงลงแค่ Phidget22 ตัวเดียว
"""

import argparse
import asyncio
import base64
import csv
import hashlib
import json
import math
import os
import random
import struct
import sys
from collections import deque
from datetime import datetime, timezone

# ---------------------------------------------------------------- ค่าคงที่
BT_CHANNEL, ET_CHANNEL = 0, 1
THERMOCOUPLE_K = 1                      # Phidget22 ThermocoupleType.THERMOCOUPLE_TYPE_K
READ_HZ = 8                             # อ่านเร็ว ๆ แล้วเฉลี่ย ลด noise
EMIT_EVERY = 1.0                        # ส่งออก/บันทึก 1 ครั้งต่อวินาที

CHARGE_DROP_C, CHARGE_WINDOW_S = 7.0, 30    # เกณฑ์ Smart detection ของ RI5
DROP_DROP_C, DROP_WINDOW_S = 3.0, 5
PLATEAU_BAND_C = 1.0                        # ถือว่ายังอยู่ระดับเดิม ถ้าห่างจากยอดไม่เกินนี้

WS_HOST, WS_PORT = "127.0.0.1", 8765
GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"    # ค่าคงที่ของ WebSocket handshake


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- แหล่งข้อมูล
class PhidgetSource:
    """อ่านจาก Phidget จริง — poll เอาเอง ไม่ใช้ callback จะได้ไม่ต้องข้ามเธรด"""

    name = "phidget"

    def __init__(self, serial=None):
        try:
            from Phidget22.Devices.TemperatureSensor import TemperatureSensor
            from Phidget22.PhidgetException import PhidgetException
        except ImportError:
            sys.exit("ยังไม่ได้ติดตั้ง Phidget22 — รัน  python3 -m pip install Phidget22\n"
                     "หรือถ้าอยากลองโดยไม่มีฮาร์ดแวร์ ใช้  --simulate")
        self._error = PhidgetException
        self.channels = {}
        for label, channel in (("bt", BT_CHANNEL), ("et", ET_CHANNEL)):
            sensor = TemperatureSensor()
            if serial:
                sensor.setDeviceSerialNumber(serial)
            sensor.setChannel(channel)
            try:
                sensor.openWaitForAttachment(5000)
                sensor.setThermocoupleType(THERMOCOUPLE_K)
                sensor.setDataInterval(max(125, sensor.getMinDataInterval()))
            except PhidgetException as exc:
                sys.exit(f"เปิด channel {channel} ({label.upper()}) ไม่ได้: {exc.details}\n"
                         "เช็คว่าเสียบสายแล้ว และปิด Cropster RI อยู่")
            self.channels[label] = sensor
            print(f"  เปิด {label.upper()} = channel {channel} "
                  f"(serial {sensor.getDeviceSerialNumber()}) เรียบร้อย")

    def read(self):
        out = {}
        for label, sensor in self.channels.items():
            try:
                out[label] = sensor.getTemperature()
            except self._error:
                out[label] = None
        return out

    def close(self):
        for sensor in self.channels.values():
            try:
                sensor.close()
            except Exception:                                     # noqa: BLE001
                pass


class SimulatedSource:
    """จำลองการคั่วหนึ่งรอบเต็ม ตั้งแต่ดรัมร้อนรอ -> charge -> drop

    ใช้ค่าคงที่ชุดเดียวกับที่ fit ไว้กับแบตช์จริง (docs/data-model-roast-batches.md)
    เพื่อให้ทดสอบ auto-detect ได้จริงโดยไม่ต้องมีเครื่องคั่ว
    """

    name = "simulate"
    K_BEAN, PROBE_TAU, ET_DIP, BEAN0 = 0.00268, 39, 200, 28
    CHARGE_REF, DRUM_GAIN, TARGET_GAIN = 216.9, 1.15, 0.22

    def __init__(self, start_temp=216.9, gas=1.0, idle_s=15, drop_at=221.0):
        self.start_temp, self.gas, self.idle_s, self.drop_at = start_temp, gas, idle_s, drop_at
        self.clock = 0.0
        self.bean, self.et = self.BEAN0, self.ET_DIP + (start_temp - self.CHARGE_REF) * self.DRUM_GAIN
        self.dropped_at = None

    def _et_target(self):
        return 200 + 48 * self.gas + (self.start_temp - self.CHARGE_REF) * self.TARGET_GAIN

    def read(self):
        dt = 1.0 / READ_HZ
        self.clock += dt
        jitter = (random.random() - 0.5) * 0.4

        if self.clock < self.idle_s:                       # ดรัมร้อนรออยู่ ยังไม่เทเมล็ด
            return {"bt": self.start_temp + jitter, "et": self.start_temp - 45 + jitter}

        t = self.clock - self.idle_s
        bt = self.bean + (self.start_temp - self.BEAN0) * math.exp(-t / self.PROBE_TAU)

        if self.dropped_at is None and bt >= self.drop_at:
            self.dropped_at = t
        if self.dropped_at is not None:                    # เทออกแล้ว อุณหภูมิดิ่งเร็ว
            fall = t - self.dropped_at
            return {"bt": self.drop_at - 26 * (1 - math.exp(-fall / 6)) + jitter,
                    "et": self.et - 30 * (1 - math.exp(-fall / 8)) + jitter}

        self.et += (self._et_target() - self.et) * 0.02 * dt
        self.bean += (self.et - self.bean) * self.K_BEAN * dt
        return {"bt": bt + jitter, "et": self.et + jitter}

    def close(self):
        pass


# ---------------------------------------------------------------- ตรวจจับ charge/drop
class Detector:
    """ลอกเกณฑ์ Smart detection ของ RI5 มาตรง ๆ

    ใช้เกณฑ์เดียวกันเพราะถ้าเวลาเริ่มแบตช์ต่างจากของเดิม
    duration และ DTR จะเทียบกับ 272 แบตช์เก่าไม่ได้

    เกณฑ์ตกอุณหภูมิอย่างเดียวไม่พอ เพราะหลัง charge อุณหภูมิที่อ่านได้จะดิ่ง
    ยาวจาก ~215 ลงไปหา turning point ~90 ซึ่งตกเกิน 3C ตลอดทาง
    ถ้าไม่กันไว้ drop จะดังทันทีหลัง charge (เจอตอนทดสอบจริง)
    จึงเริ่มเฝ้า drop ต่อเมื่อ **ผ่าน turning point แล้วและไต่ขึ้นมาแล้ว**
    """

    ARM_RISE_C = 20.0        # ไต่ขึ้นจาก turning point เท่านี้ ถึงเริ่มเฝ้า drop
    REARM_RISE_C = 15.0      # หลัง drop ดรัมร้อนกลับขึ้นมาเท่านี้ = พร้อมรับแบตช์ถัดไป

    def __init__(self):
        self.history = deque()          # (เวลาเดินเครื่อง, bt)
        self.state = "idle"
        self.charge_at = None
        self.charge_temp = None
        self.drop_at = None
        self.min_since_charge = None
        self.min_since_drop = None

    def _recent(self, clock, window):
        return [(t, v) for t, v in self.history if clock - t <= window]

    def feed(self, clock, bt):
        if bt is None:
            return None
        self.history.append((clock, bt))
        horizon = max(CHARGE_WINDOW_S, DROP_WINDOW_S)
        while self.history and clock - self.history[0][0] > horizon:
            self.history.popleft()

        if self.state == "idle":
            recent = self._recent(clock, CHARGE_WINDOW_S)
            if len(recent) >= 3:
                peak_v = max(v for _, v in recent)
                if peak_v - bt >= CHARGE_DROP_C:
                    # เวลาเริ่มแบตช์คือ "ตัวอย่างสุดท้ายที่ยังอยู่ระดับก่อนเท"
                    # ไม่ใช่จุดสูงสุดในหน้าต่าง เพราะตอนรอ อุณหภูมิแกว่งด้วย noise
                    # จุดสูงสุดจึงอาจเป็นเมื่อ 30 วินาทีก่อน ทำให้ duration เพี้ยนยาว
                    plateau = [(t, v) for t, v in recent if v >= peak_v - PLATEAU_BAND_C]
                    self.charge_at, self.charge_temp = plateau[-1]
                    self.state = "roasting"
                    self.drop_at, self.min_since_charge = None, bt
                    return "charge"

        elif self.state == "roasting":
            self.min_since_charge = min(self.min_since_charge, bt)
            if bt - self.min_since_charge >= self.ARM_RISE_C:          # ผ่าน turning point แล้ว
                recent = [v for _, v in self._recent(clock, DROP_WINDOW_S)]
                if len(recent) >= 3 and max(recent) - bt >= DROP_DROP_C:
                    self.state, self.drop_at, self.min_since_drop = "done", clock, bt
                    return "drop"

        elif self.state == "done":
            self.min_since_drop = min(self.min_since_drop, bt)
            if bt - self.min_since_drop >= self.REARM_RISE_C:          # ดรัมร้อนกลับมาแล้ว
                self.state = "idle"
                self.charge_at = self.drop_at = None
                self.min_since_charge = self.min_since_drop = None
        return None

    def roast_time(self, clock):
        if self.charge_at is None:
            return None
        end = self.drop_at if self.drop_at is not None else clock    # จบแล้วให้หยุดนับ
        return round(end - self.charge_at, 1)


# ---------------------------------------------------------------- บันทึกลงไฟล์
class Recorder:
    """เขียนทุกวินาทีแล้ว flush ทันที — หน้าจอดับก็ยังได้ข้อมูลครบ"""

    COLUMNS = ["wall_clock", "clock_s", "roast_t", "bt", "et", "state", "event"]

    def __init__(self, outdir):
        os.makedirs(outdir, exist_ok=True)
        self.path = os.path.join(outdir, f"{datetime.now():%Y%m%d-%H%M%S}.csv")
        self.fh = open(self.path, "w", newline="", encoding="utf-8")
        self.writer = csv.DictWriter(self.fh, fieldnames=self.COLUMNS)
        self.writer.writeheader()
        self.fh.flush()

    def write(self, row):
        self.writer.writerow({k: row.get(k) for k in self.COLUMNS})
        self.fh.flush()
        os.fsync(self.fh.fileno())

    def close(self):
        self.fh.close()


# ---------------------------------------------------------------- WebSocket (stdlib ล้วน)
class WsHub:
    """เก็บตัวอย่างของแบตช์ที่กำลังคั่วไว้ด้วย

    จอที่เพิ่งต่อเข้ามากลางแบตช์ต้องได้เส้นโค้งย้อนหลังทั้งหมด ไม่งั้นจะเห็นแค่
    ช่วงที่เหลือ — เกิดขึ้นจริงเมื่อเบราว์เซอร์ดับแล้วเปิดใหม่ หรือเปิดจอทีหลัง
    """

    def __init__(self):
        self.clients = set()
        self.batch = []            # ข้อความทุกวินาทีตั้งแต่ charge
        self.charge_temp = None

    async def handle(self, reader, writer):
        try:
            request = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=5)
        except (asyncio.TimeoutError, asyncio.IncompleteReadError):
            writer.close()
            return

        key = None
        for line in request.decode("latin-1").split("\r\n"):
            if line.lower().startswith("sec-websocket-key:"):
                key = line.split(":", 1)[1].strip()
        if not key:
            writer.write(b"HTTP/1.1 400 Bad Request\r\n\r\n")
            await writer.drain()
            writer.close()
            return

        accept = base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()
        writer.write(("HTTP/1.1 101 Switching Protocols\r\n"
                      "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                      f"Sec-WebSocket-Accept: {accept}\r\n\r\n").encode())
        await writer.drain()

        self.clients.add(writer)
        try:                       # ส่งสถานะปัจจุบัน + ย้อนหลังให้จอที่เพิ่งต่อ
            writer.write(self._frame(json.dumps({
                "type": "snapshot",
                "state": self.batch[-1]["state"] if self.batch else "idle",
                "charge_temp": self.charge_temp,
                "samples": self.batch,
            }, ensure_ascii=False)))
            await writer.drain()
        except (ConnectionResetError, OSError):
            self.clients.discard(writer)
            return
        peer = writer.get_extra_info("peername")
        print(f"  [ws] หน้าจอต่อเข้ามาแล้ว {peer}  (ตอนนี้ {len(self.clients)} จอ)")
        try:
            while True:                       # อ่านทิ้ง รอจนกว่าอีกฝั่งจะปิด
                header = await reader.readexactly(2)
                opcode, masked, length = header[0] & 0x0F, header[1] & 0x80, header[1] & 0x7F
                if length == 126:
                    length = struct.unpack(">H", await reader.readexactly(2))[0]
                elif length == 127:
                    length = struct.unpack(">Q", await reader.readexactly(8))[0]
                if masked:
                    await reader.readexactly(4)
                if length:
                    await reader.readexactly(length)
                if opcode == 0x8:
                    break
        except (asyncio.IncompleteReadError, ConnectionResetError, OSError):
            pass
        finally:
            self.clients.discard(writer)
            print(f"  [ws] หน้าจอหลุดไป  (เหลือ {len(self.clients)} จอ)")
            try:
                writer.close()
            except Exception:                                     # noqa: BLE001
                pass

    @staticmethod
    def _frame(payload):
        data = payload.encode()
        n = len(data)
        if n < 126:
            head = struct.pack("!BB", 0x81, n)
        elif n < 65536:
            head = struct.pack("!BBH", 0x81, 126, n)
        else:
            head = struct.pack("!BBQ", 0x81, 127, n)
        return head + data

    async def broadcast(self, message):
        if not self.clients:
            return
        frame = self._frame(json.dumps(message, ensure_ascii=False))
        for writer in list(self.clients):
            try:
                writer.write(frame)
                await writer.drain()
            except (ConnectionResetError, OSError):
                self.clients.discard(writer)


# ---------------------------------------------------------------- ลูปหลัก
async def run(source, hub, recorder, duration=None, quiet=False, speed=1.0):
    detector = Detector()
    clock, seq = 0.0, 0
    bucket, next_emit = [], EMIT_EVERY

    while True:
        bucket.append(source.read())
        clock += 1.0 / READ_HZ

        if clock >= next_emit:
            next_emit += EMIT_EVERY
            values = {}
            for key in ("bt", "et"):
                readings = [b[key] for b in bucket if b.get(key) is not None]
                values[key] = round(sum(readings) / len(readings), 2) if readings else None
            bucket.clear()

            event = detector.feed(clock, values["bt"])
            if event == "charge":
                hub.batch.clear()
                hub.charge_temp = detector.charge_temp
            seq += 1
            message = {
                "seq": seq, "ts": now_iso(), "clock_s": round(clock, 1),
                "bt": values["bt"], "et": values["et"],
                "state": detector.state, "roast_t": detector.roast_time(clock),
                "event": event, "source": source.name,
                "charge_temp": detector.charge_temp,
            }
            if detector.state in ("roasting", "done"):
                hub.batch.append(message)
            recorder.write({**message, "wall_clock": message["ts"]})
            await hub.broadcast(message)

            if not quiet:
                mark = f"  <-- {event.upper()}" if event else ""
                rt = message["roast_t"]
                print(f"  {clock:6.0f}s  BT {values['bt'] or 0:6.1f}  ET {values['et'] or 0:6.1f}"
                      f"  {detector.state:<8} {'' if rt is None else f'roast {rt:6.1f}s'}{mark}")

            if duration and clock >= duration:
                return detector

        await asyncio.sleep(1.0 / READ_HZ / speed)


async def main_async(args):
    source = SimulatedSource() if args.simulate else PhidgetSource(args.serial)
    recorder = Recorder(args.outdir)
    hub = WsHub()
    server = await asyncio.start_server(hub.handle, WS_HOST, args.port)

    print(f"bridge พร้อมแล้ว — แหล่งข้อมูล: {source.name}")
    print(f"  หน้าจอต่อได้ที่  ws://{WS_HOST}:{args.port}")
    print(f"  บันทึกลงไฟล์     {recorder.path}")
    print("  กด Ctrl+C เพื่อหยุด\n")

    try:
        async with server:
            await run(source, hub, recorder, args.duration, args.quiet, args.speed)
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass
    finally:
        source.close()
        recorder.close()
        print(f"\nหยุดแล้ว — ข้อมูลอยู่ที่ {recorder.path}")


def main():
    ap = argparse.ArgumentParser(description="อ่าน Phidget แล้วส่งเข้าหน้าจอผ่าน WebSocket")
    ap.add_argument("--simulate", action="store_true", help="จำลองข้อมูล ไม่ต้องมีฮาร์ดแวร์")
    ap.add_argument("--serial", type=int, help="ระบุ serial ของ Phidget (ถ้ามีหลายตัว)")
    ap.add_argument("--port", type=int, default=WS_PORT)
    ap.add_argument("--outdir", default=os.path.join("data", "roast-logs"))
    ap.add_argument("--duration", type=float, help="หยุดเองหลังกี่วินาที (ใช้ตอนทดสอบ)")
    ap.add_argument("--quiet", action="store_true", help="ไม่ต้องพิมพ์ทุกวินาที")
    ap.add_argument("--speed", type=float, default=1.0,
                    help="เร่งเวลาจริงตอนทดสอบ (ตรรกะทุกอย่างเหมือนเดิม แค่รอสั้นลง)")
    args = ap.parse_args()
    try:
        asyncio.run(main_async(args))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
