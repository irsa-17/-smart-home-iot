# 🏠 Smart Home IoT Simulator
### Building a Smarter Home: Python Inheritance for Scalable IoT Device Management

**Author:** Irsa Doci · AATT / Rochester Institute of Technology  
**Stack:** Python 3 · Flask · Server-Sent Events · Vanilla JS · HTML/CSS  
**Status:** ✅ Fully functional

---

## Overview

A full-stack IoT simulation system that models a real smart home environment. Every device in the house — lights, locks, blinds, smoke detectors, thermometers, humidity sensors — is a live Python object. A Flask REST API exposes them to the browser, and the HTML simulator lets you control them in real time, with live log streaming via Server-Sent Events (SSE).

This project demonstrates advanced Python OOP architecture, REST API design, and real-time frontend-backend integration.

---

## Architecture

```
                    ┌─────────────────────┐
                    │   IoTDevice (ABC)    │  ← Master Blueprint (Abstract)
                    │  - connect_wifi()    │    Applied to ALL 9 devices
                    │  - report_battery()  │
                    │  - log_error()       │
                    │  - get_status() *    │  ← Abstract: every subclass must implement
                    └─────────┬───────────┘
                              │ inherits
           ┌──────────────────┴──────────────────┐
           │                                     │
┌──────────┴──────────┐               ┌──────────┴──────────┐
│  Sensor (Abstract)  │               │ Actuator (Abstract)  │
│  "The Listeners"    │               │  "The Doers"         │
│  read_environment()*│               │  perform_action()*   │
└──────────┬──────────┘               └──────────┬──────────┘
           │                                     │
  SmokeDetector                            SmartLock
  Thermometer                              SmartBlinds
  HumiditySensor                           DimmingLight

                    ┌─────────────────────┐
                    │    SmartHomeHub     │  ← Factory + Registry Pattern
                    │  register(device)   │    Central controller
                    │  query_all()        │    Polymorphic status queries
                    │  command_all_act()  │
                    └─────────────────────┘
```

### Design Patterns Used
| Pattern | Where | Why |
|---|---|---|
| **Abstract Base Class** | `IoTDevice`, `Sensor`, `Actuator` | Enforces contract on every concrete class — no device can be instantiated without implementing `get_status()` |
| **Liskov Substitution** | `SmartHomeHub.query_all()` | Hub calls `get_status()` on every device uniformly — no device-specific branching needed |
| **Factory / Registry** | `SmartHomeHub.register()` | Devices are registered dynamically; the hub manages them without knowing their concrete types |
| **Observer (SSE)** | `server.py` → `/api/log/stream` | Browser subscribes to a live log stream; every Python-side event is pushed in real time without polling |

---

## Features

- **9 live IoT devices** — 3 sensors + 3 actuators (6 types), all Python objects running on the server
- **REST API** — Flask backend with 8 endpoints for control, injection, and status
- **Real-time log stream** — Server-Sent Events push Python logs to the browser live
- **Interactive floor plan** — clickable devices in a room-grid; state updates reflect immediately
- **Emergency scenarios** — smoke alert triggers alarm sequence; temperature > 38°C triggers freeze protocol; heat recovery sequence
- **Wi-Fi cascade** — update credentials once → all 9 devices reconnect in one call (demonstrates class-level attributes)
- **Battery monitoring** — low-battery warnings (< 20%) with colour-coded icons

---

## Project Structure

```
smarthome/
├── smart_home_iot.py       # Core OOP library — all device classes + SmartHomeHub
├── server.py               # Flask REST API — wraps Python objects as HTTP endpoints
└── smart_home_linked.html  # Browser simulator — talks to Flask via fetch + SSE
```

---

## Setup & Run

**Requirements:** Python 3.10+, pip

```bash
# 1. Install dependencies
pip install flask

# 2. Run the server
python server.py

# 3. Open your browser
# → http://localhost:5000
```

The HTML simulator loads automatically. No frontend build step needed.

---

## API Endpoints

| Method | Route | Description |
|---|---|---|
| `GET` | `/` | Serve the HTML simulator |
| `GET` | `/api/status` | All device statuses as JSON |
| `POST` | `/api/command` | Send actuator command `{ deviceId, action, value }` |
| `POST` | `/api/inject/smoke` | Inject smoke/CO reading `{ smokePpm, coPpm }` |
| `POST` | `/api/inject/temp` | Inject temperature reading `{ celsius }` |
| `POST` | `/api/inject/humidity` | Inject humidity reading `{ humidity }` |
| `POST` | `/api/wifi` | Update Wi-Fi credentials for all devices `{ ssid, password }` |
| `GET` | `/api/log/stream` | Server-Sent Events live log stream |

---

## Key OOP Concepts Demonstrated

**Single source of truth — Wi-Fi credentials:**  
`IoTDevice._wifi_ssid` and `_wifi_password` are class-level attributes. One `update_wifi_credentials()` call propagates instantly to all 9 devices — no loops, no config files, no duplication.

**Polymorphism in action:**  
```python
# SmartHomeHub queries every device with ONE call — no type-checking needed
statuses = [device.get_status() for device in registry.values()]
```

**Abstract enforcement:**  
```python
# This raises TypeError immediately — ABC prevents partial implementations
device = IoTDevice("X", "Test", "Room")  # ❌ Cannot instantiate abstract class
```

---

## References

- Gamma, E., Helm, R., Johnson, R., & Vlissides, J. (1994). *Design Patterns: Elements of Reusable Object-Oriented Software.* Addison-Wesley.
- Liskov, B. (1987). *Data Abstraction and Hierarchy.* OOPSLA.
- Martin, R. C. (2008). *Clean Code.* Prentice Hall.
- Python Software Foundation. (2023). *abc — Abstract Base Classes.* docs.python.org

---

*Project by Irsa Doci — AATT / Rochester Institute of Technology, Tirana, Albania*
