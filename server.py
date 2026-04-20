"""
=============================================================================
  Smart Home Server
  Flask backend that wraps smart_home_iot.py and exposes it as a REST API.
  The HTML simulator talks to this server — every button click in the browser
  calls a real Python method on the real Python objects.

  Usage:
      pip install flask
      python server.py
      → Open http://localhost:5000 in your browser

  Endpoints:
      GET  /                        → serves the HTML simulator
      GET  /api/status              → all device statuses as JSON
      POST /api/command             → send actuator command
      POST /api/inject/smoke        → inject smoke/CO reading
      POST /api/inject/temp         → inject temperature reading
      POST /api/inject/humidity     → inject humidity reading
      POST /api/wifi                → update Wi-Fi credentials
      GET  /api/log/stream          → Server-Sent Events live log stream
=============================================================================
"""

import queue
import threading
import json
import os
from datetime import datetime
from flask import Flask, jsonify, request, Response, send_file

# ── Import the real Python IoT classes ──────────────────────────────────────
from smart_home_iot import (
    IoTDevice, SmartHomeHub,
    SmokeDetector, Thermometer, HumiditySensor,
    SmartLock, SmartBlinds, DimmingLight,
)

app = Flask(__name__)

# ─────────────────────────────────────────────────────────────────────────────
#  HOUSE STATE  — instantiate real Python objects
# ─────────────────────────────────────────────────────────────────────────────

# Shared log queue — SSE stream pushes entries to connected browser clients
_log_listeners: list[queue.Queue] = []
_log_lock = threading.Lock()


def broadcast_log(msg: str, level: str = "ok") -> None:
    """Push a log entry to every connected SSE listener."""
    entry = json.dumps({
        "time": datetime.now().strftime("%H:%M:%S"),
        "msg":  msg,
        "level": level,
    })
    with _log_lock:
        dead = []
        for q in _log_listeners:
            try:
                q.put_nowait(entry)
            except queue.Full:
                dead.append(q)
        for q in dead:
            _log_listeners.remove(q)


# Monkey-patch IoTDevice so every log_error and _connect_wifi also broadcasts
_orig_connect = IoTDevice._connect_wifi
def _patched_connect(self):
    _orig_connect(self)
    broadcast_log(f"[{self.device_id}] Connected to '{IoTDevice._wifi_ssid}'", "ok")
IoTDevice._connect_wifi = _patched_connect

_orig_log_error = IoTDevice.log_error
def _patched_log_error(self, message: str):
    _orig_log_error(self, message)
    broadcast_log(f"[{self.device_id}] ERROR — {message}", "err")
IoTDevice.log_error = _patched_log_error


# ── Instantiate devices ───────────────────────────────────────────────────────
hub    = SmartHomeHub("Irsa's Smart Home Hub")
smoke1 = SmokeDetector ("SMOKE-01", "Kitchen",       battery_pct=80)
thermo = Thermometer   ("THERM-01", "Living Room",   battery_pct=95)
humid  = HumiditySensor("HUMID-01", "Bathroom",      battery_pct=15)
lock1  = SmartLock     ("LOCK-01",  "Front Door",    battery_pct=70)
blind1 = SmartBlinds   ("BLIND-01", "Living Room",   battery_pct=60)
blind2 = SmartBlinds   ("BLIND-02", "Garage",        battery_pct=85)
light1 = DimmingLight  ("LIGHT-01", "Bedroom",       battery_pct=100)
light2 = DimmingLight  ("LIGHT-02", "Kitchen",       battery_pct=100)
light3 = DimmingLight  ("LIGHT-03", "Living Room",   battery_pct=100)

for dev in [smoke1, thermo, humid, lock1, blind1, blind2, light1, light2, light3]:
    hub.register(dev)

broadcast_log("[HUB] SmartHome Hub started — 9 devices online", "ok")

# House freeze/heat state
house_state = {"mode": "normal"}  # "normal" | "frozen" | "heating"

# ─────────────────────────────────────────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def _serialise_status(raw: dict) -> dict:
    """Convert battery dict to plain values for JSON serialisation."""
    s = dict(raw)
    if "battery" in s and isinstance(s["battery"], dict):
        s["battery_pct"] = s["battery"]["pct"]
        s["battery_icon"] = s["battery"]["icon"]
        del s["battery"]
    # Convert any tuple/non-serialisable values
    return s


def _all_statuses() -> list[dict]:
    return [_serialise_status(d.get_status()) for d in
            [smoke1, thermo, humid, lock1, blind1, blind2, light1, light2, light3]]


# ─────────────────────────────────────────────────────────────────────────────
#  ROUTES
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    """Serve the linked HTML simulator."""
    html_path = os.path.join(os.path.dirname(__file__), "smart_home_linked.html")
    return send_file(html_path)


@app.route("/api/status")
def api_status():
    """Return all device statuses + house mode."""
    return jsonify({
        "devices":    _all_statuses(),
        "house_mode": house_state["mode"],
        "wifi_ssid":  IoTDevice._wifi_ssid,
    })


@app.route("/api/command", methods=["POST"])
def api_command():
    """
    Send a command to an actuator.
    Body: { "deviceId": "LIGHT-01", "action": "turn_on", "value": 80 }
    """
    data      = request.json or {}
    device_id = data.get("deviceId")
    action    = data.get("action")
    value     = data.get("value", 100)

    device = hub.get_device(device_id)
    if device is None:
        return jsonify({"ok": False, "error": f"Unknown device '{device_id}'"}), 404

    if isinstance(device, SmartLock):
        device.perform_action(action)
    elif isinstance(device, SmartBlinds):
        device.perform_action(action, level=int(value))
    elif isinstance(device, DimmingLight):
        device.perform_action(action, brightness=int(value))
    else:
        return jsonify({"ok": False, "error": "Device does not accept commands"}), 400

    broadcast_log(f"[CMD] {device_id} → {action}({value})", "ok")
    return jsonify({"ok": True, "status": _serialise_status(device.get_status())})


@app.route("/api/inject/smoke", methods=["POST"])
def api_inject_smoke():
    """
    Inject a smoke/CO reading into the smoke detector.
    Body: { "smokePpm": 10, "coPpm": 5 }
    """
    data = request.json or {}
    s    = float(data.get("smokePpm", 0))
    c    = float(data.get("coPpm",    0))
    smoke1.inject_reading(smoke_ppm=s, co_ppm=c)
    broadcast_log(f"[INJECT] SMOKE-01 ← smoke={s}ppm CO={c}ppm",
                  "err" if smoke1._alarm_active else "ok")
    return jsonify({"ok": True, "status": _serialise_status(smoke1.get_status())})


@app.route("/api/inject/temp", methods=["POST"])
def api_inject_temp():
    """
    Inject a temperature reading.
    Body: { "celsius": 24.5 }
    Automatically triggers freeze protocol above 38°C.
    """
    data    = request.json or {}
    celsius = float(data.get("celsius", 22.0))
    thermo.inject_reading(celsius)
    broadcast_log(f"[INJECT] THERM-01 ← {celsius:.1f}°C", "ok")

    # ── Freeze protocol ────────────────────────────────────────────────────
    if celsius >= 38.0 and house_state["mode"] == "normal":
        house_state["mode"] = "frozen"
        broadcast_log(
            f"[HVAC] CRITICAL — {celsius:.1f}°C exceeds 38°C threshold. "
            "Emergency freeze engaged!", "err"
        )
        broadcast_log("[HVAC] Cooling all rooms… ❄", "ice")

    return jsonify({
        "ok":         True,
        "status":     _serialise_status(thermo.get_status()),
        "house_mode": house_state["mode"],
    })


@app.route("/api/inject/humidity", methods=["POST"])
def api_inject_humidity():
    """
    Inject a humidity reading.
    Body: { "humidity": 65 }
    """
    data = request.json or {}
    h    = float(data.get("humidity", 45.0))
    humid.inject_reading(h)
    broadcast_log(f"[INJECT] HUMID-01 ← {h:.0f}%",
                  "warn" if h > 60 or h < 30 else "ok")
    return jsonify({"ok": True, "status": _serialise_status(humid.get_status())})


@app.route("/api/heat", methods=["POST"])
def api_heat():
    """Trigger the heat-house sequence — restores all rooms to 21°C."""
    house_state["mode"] = "heating"
    thermo.inject_reading(21.0)
    broadcast_log("[HVAC] Heat sequence started — warming all rooms to 21°C 🔥", "heat")
    # After a short delay, return to normal
    def _finish():
        import time; time.sleep(6)
        house_state["mode"] = "normal"
        broadcast_log("[HVAC] Heat sequence complete — all rooms at 21°C ✓", "ok")
    threading.Thread(target=_finish, daemon=True).start()
    return jsonify({"ok": True, "house_mode": "heating"})


@app.route("/api/wifi", methods=["POST"])
def api_wifi():
    """
    Update Wi-Fi credentials for all devices.
    Body: { "ssid": "NewNet", "password": "NewPass" }
    """
    data = request.json or {}
    ssid = data.get("ssid", "").strip()
    pw   = data.get("password", "").strip()
    if not ssid or not pw:
        return jsonify({"ok": False, "error": "SSID and password required"}), 400

    hub.update_wifi(ssid, pw)
    broadcast_log(
        f"[NETWORK] Wi-Fi updated → '{ssid}'. All devices reconnected.", "warn"
    )
    return jsonify({"ok": True, "ssid": IoTDevice._wifi_ssid})


@app.route("/api/log/stream")
def api_log_stream():
    """
    Server-Sent Events stream — push live log entries to the browser.
    The browser opens one persistent connection; entries arrive in real time.
    """
    q: queue.Queue = queue.Queue(maxsize=50)
    with _log_lock:
        _log_listeners.append(q)

    def _generate():
        try:
            while True:
                entry = q.get(timeout=30)   # 30-second heartbeat
                yield f"data: {entry}\n\n"
        except queue.Empty:
            yield "data: {\"heartbeat\": true}\n\n"   # keep-alive
        finally:
            with _log_lock:
                if q in _log_listeners:
                    _log_listeners.remove(q)

    return Response(
        _generate(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control":  "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("\n" + "=" * 58)
    print("  Smart Home Server — Irsa Doci")
    print("  Python IoT classes running as a live backend")
    print("=" * 58)
    print("  Open your browser at:  http://localhost:5000")
    print("  Press Ctrl+C to stop")
    print("=" * 58 + "\n")
    app.run(debug=False, threaded=True, port=5000)
