"""
=============================================================================
  Building a Smarter Home: Utilizing Python Inheritance for Robust and
  Scalable IoT Device Management
=============================================================================
  Author  : Irsa Doci
  Topic   : Smart Home IoT System using Python OOP & Inheritance
  Sources : Gamma et al. (1994), Liskov (1987), Martin (2008),
            Python Software Foundation (2023), Ramgadkar (2022)
=============================================================================

Architecture Overview
---------------------
                        ┌─────────────────────┐
                        │   IoTDevice (ABC)    │  ← Master Blueprint
                        │  - connect_wifi()    │    (Parent Class)
                        │  - report_battery()  │
                        │  - log_error()       │
                        │  - get_status() *    │  ← Abstract: all must implement
                        └─────────┬───────────┘
                                  │  inherits
               ┌──────────────────┴──────────────────┐
               │                                     │
    ┌──────────┴──────────┐               ┌──────────┴──────────┐
    │  Sensor (Branch 1)  │               │  Actuator (Branch 2)│
    │  "The Listeners"    │               │  "The Doers"        │
    │  - read_environ.()* │               │  - perform_action()*│
    └──────────┬──────────┘               └──────────┬──────────┘
               │                                     │
    ┌──────────┼──────────┐               ┌──────────┼──────────┐
    │          │          │               │          │          │
SmokeDetector  Thermometer HumiditySensor SmartLock SmartBlinds DimmingLight
"""

# ─────────────────────────────────────────────────────────────────────────────
#  IMPORTS
# ─────────────────────────────────────────────────────────────────────────────
from abc import ABC, abstractmethod  # PSF (2023) — Abstract Base Classes
from datetime import datetime
from typing import Optional


# ─────────────────────────────────────────────────────────────────────────────
#  LAYER 1 — PARENT CLASS  (The "Master Blueprint")
# ─────────────────────────────────────────────────────────────────────────────

class IoTDevice(ABC):
    """
    Abstract base class for every IoT device in the smart home.

    Handles all universal hardware concerns — Wi-Fi, battery, error logging —
    so that child classes NEVER need to rewrite this logic.
    Enforces a strict get_status() contract via @abstractmethod (Liskov, 1987).

    Parameters
    ----------
    device_id   : Unique identifier string (e.g. "LOCK-01")
    name        : Human-readable label  (e.g. "Front Door Lock")
    location    : Physical room/area    (e.g. "Entrance Hall")
    battery_pct : Starting battery level 0–100 (default 100)
    """

    # ── Class-level Wi-Fi credential — one change propagates to ALL devices ──
    _wifi_ssid: str = "SmartHome_Network"
    _wifi_password: str = "SecurePass123"

    def __init__(
        self,
        device_id: str,
        name: str,
        location: str,
        battery_pct: int = 100,
    ) -> None:
        self.device_id: str = device_id
        self.name: str = name
        self.location: str = location
        self._battery_pct: int = battery_pct
        self._is_online: bool = False
        self._error_log: list[str] = []
        self._connect_wifi()

    # ── Universal Shared Methods (inherited by every child) ──────────────────

    def _connect_wifi(self) -> None:
        """
        Connects the device to the home Wi-Fi network.
        Written ONCE here — all 50+ devices inherit this instantly.
        """
        try:
            # Simulate connection attempt
            if IoTDevice._wifi_password:
                self._is_online = True
                print(
                    f"  [{self.device_id}] ✓  Connected to "
                    f"'{IoTDevice._wifi_ssid}'"
                )
            else:
                raise ConnectionError("Empty Wi-Fi password")
        except ConnectionError as e:
            self._is_online = False
            self.log_error(f"Wi-Fi connection failed: {e}")

    def report_battery(self) -> str:
        """Returns a formatted battery status string."""
        level = self._battery_pct
        icon = "🟢" if level > 50 else ("🟡" if level > 20 else "🔴")
        warning = " ⚠ LOW BATTERY" if level <= 20 else ""
        return f"{icon} Battery: {level}%{warning}"

    def log_error(self, message: str) -> None:
        """Appends a timestamped error entry to this device's log."""
        entry = f"[{datetime.now():%Y-%m-%d %H:%M:%S}] ERROR — {message}"
        self._error_log.append(entry)
        print(f"  [{self.device_id}] {entry}")

    def get_error_log(self) -> list[str]:
        """Returns the full error log for this device."""
        return self._error_log.copy()

    # ── Class-method: single Wi-Fi update cascades to every device ───────────

    @classmethod
    def update_wifi_credentials(cls, new_ssid: str, new_password: str) -> None:
        """
        Update Wi-Fi credentials for the ENTIRE fleet in one call.
        This solves the 'change password in 50 files' problem entirely.
        """
        cls._wifi_ssid = new_ssid
        cls._wifi_password = new_password
        print(
            f"\n  [NETWORK] Wi-Fi credentials updated → SSID: '{new_ssid}'. "
            f"All devices will use the new credentials on next reconnect.\n"
        )

    # ── Abstract Contract (Liskov Substitution Principle) ────────────────────

    @abstractmethod
    def get_status(self) -> dict:
        """
        Every device MUST implement this.
        Allows the central Hub to query any device with one standard call.
        Raises TypeError at instantiation if not overridden — enforced by ABC.
        """
        raise NotImplementedError

    # ── Dunder helpers ────────────────────────────────────────────────────────

    def __repr__(self) -> str:
        status = "online" if self._is_online else "offline"
        return (
            f"<{self.__class__.__name__} id={self.device_id!r} "
            f"name={self.name!r} loc={self.location!r} {status}>"
        )


# ─────────────────────────────────────────────────────────────────────────────
#  LAYER 2A — SENSOR BRANCH  ("The Listeners")
# ─────────────────────────────────────────────────────────────────────────────

class Sensor(IoTDevice):
    """
    Mid-level class for all passive, environment-reading devices.
    Inherits all IoTDevice traits and adds the read_environment() contract.
    Concrete examples: smoke detectors, thermometers, humidity sensors.
    """

    @abstractmethod
    def read_environment(self) -> dict:
        """
        Reads the physical environment and returns a structured reading dict.
        Must be implemented by every concrete Sensor subclass.
        """
        raise NotImplementedError


class SmokeDetector(Sensor):
    """Detects smoke/CO levels and raises alerts if thresholds are exceeded."""

    SMOKE_THRESHOLD_PPM = 35   # ppm — alert level per NFPA 72
    CO_THRESHOLD_PPM    = 70   # ppm — OSHA permissible exposure limit

    def __init__(self, device_id: str, location: str, battery_pct: int = 100):
        super().__init__(device_id, f"Smoke Detector ({location})", location, battery_pct)
        self._smoke_ppm: float = 0.0
        self._co_ppm: float    = 0.0
        self._alarm_active: bool = False

    def read_environment(self) -> dict:
        """Returns current smoke & CO readings and alarm state."""
        return {
            "smoke_ppm":    self._smoke_ppm,
            "co_ppm":       self._co_ppm,
            "alarm_active": self._alarm_active,
        }

    def inject_reading(self, smoke_ppm: float, co_ppm: float) -> None:
        """Simulate a sensor reading (replaces hardware ADC call in production)."""
        self._smoke_ppm = smoke_ppm
        self._co_ppm    = co_ppm
        if smoke_ppm > self.SMOKE_THRESHOLD_PPM or co_ppm > self.CO_THRESHOLD_PPM:
            self._alarm_active = True
            self.log_error(
                f"ALERT! Smoke={smoke_ppm}ppm, CO={co_ppm}ppm — "
                "levels exceed safe threshold!"
            )
        else:
            self._alarm_active = False

    def get_status(self) -> dict:
        reading = self.read_environment()
        return {
            "device_id":  self.device_id,
            "name":       self.name,
            "location":   self.location,
            "online":     self._is_online,
            "battery":    self.report_battery(),
            **reading,
        }


class Thermometer(Sensor):
    """Monitors ambient temperature and humidity."""

    def __init__(
        self,
        device_id: str,
        location: str,
        unit: str = "C",
        battery_pct: int = 100,
    ):
        super().__init__(device_id, f"Thermometer ({location})", location, battery_pct)
        self._temperature: float = 20.0   # default room temp
        self._unit: str = unit.upper()

    def read_environment(self) -> dict:
        temp = self._temperature
        if self._unit == "F":
            temp = temp * 9 / 5 + 32
        return {"temperature": round(temp, 1), "unit": self._unit}

    def inject_reading(self, celsius: float) -> None:
        """Simulate a temperature reading."""
        self._temperature = celsius

    def get_status(self) -> dict:
        reading = self.read_environment()
        return {
            "device_id": self.device_id,
            "name":      self.name,
            "location":  self.location,
            "online":    self._is_online,
            "battery":   self.report_battery(),
            **reading,
        }


class HumiditySensor(Sensor):
    """Monitors relative humidity; useful for mould prevention and HVAC control."""

    def __init__(self, device_id: str, location: str, battery_pct: int = 100):
        super().__init__(device_id, f"Humidity Sensor ({location})", location, battery_pct)
        self._humidity_pct: float = 45.0

    def read_environment(self) -> dict:
        comfort = "Good"
        if self._humidity_pct < 30:
            comfort = "Too Dry"
        elif self._humidity_pct > 60:
            comfort = "Too Humid (mould risk)"
        return {"humidity_pct": self._humidity_pct, "comfort_level": comfort}

    def inject_reading(self, humidity_pct: float) -> None:
        self._humidity_pct = max(0.0, min(100.0, humidity_pct))

    def get_status(self) -> dict:
        reading = self.read_environment()
        return {
            "device_id": self.device_id,
            "name":      self.name,
            "location":  self.location,
            "online":    self._is_online,
            "battery":   self.report_battery(),
            **reading,
        }


# ─────────────────────────────────────────────────────────────────────────────
#  LAYER 2B — ACTUATOR BRANCH  ("The Doers")
# ─────────────────────────────────────────────────────────────────────────────

class Actuator(IoTDevice):
    """
    Mid-level class for all active, action-performing devices.
    Inherits all IoTDevice traits and adds the perform_action() contract.
    Concrete examples: smart locks, motorised blinds, dimmable lights.
    """

    @abstractmethod
    def perform_action(self, command: str, **kwargs) -> str:
        """
        Executes a physical action and returns a human-readable result string.
        Must be implemented by every concrete Actuator subclass.
        """
        raise NotImplementedError


class SmartLock(Actuator):
    """Electronically controlled door lock; supports lock/unlock commands."""

    def __init__(self, device_id: str, location: str, battery_pct: int = 100):
        super().__init__(device_id, f"Smart Lock ({location})", location, battery_pct)
        self._locked: bool = True

    def perform_action(self, command: str, **kwargs) -> str:
        cmd = command.strip().lower()
        if cmd == "lock":
            self._locked = True
            return f"[{self.device_id}] 🔒 Door locked."
        elif cmd == "unlock":
            self._locked = False
            return f"[{self.device_id}] 🔓 Door unlocked."
        else:
            self.log_error(f"Unknown command '{command}' for SmartLock")
            return f"[{self.device_id}] ❌ Unknown command: '{command}'"

    def get_status(self) -> dict:
        return {
            "device_id": self.device_id,
            "name":      self.name,
            "location":  self.location,
            "online":    self._is_online,
            "battery":   self.report_battery(),
            "state":     "LOCKED" if self._locked else "UNLOCKED",
        }


class SmartBlinds(Actuator):
    """Motorised window blinds; accepts open/close/set_level commands."""

    def __init__(self, device_id: str, location: str, battery_pct: int = 100):
        super().__init__(device_id, f"Smart Blinds ({location})", location, battery_pct)
        self._open_pct: int = 0   # 0 = fully closed, 100 = fully open

    def perform_action(self, command: str, level: int = 50, **kwargs) -> str:
        cmd = command.strip().lower()
        if cmd == "open":
            self._open_pct = 100
            return f"[{self.device_id}] ↑ Blinds fully opened."
        elif cmd == "close":
            self._open_pct = 0
            return f"[{self.device_id}] ↓ Blinds fully closed."
        elif cmd == "set_level":
            self._open_pct = max(0, min(100, level))
            return f"[{self.device_id}] ↕ Blinds set to {self._open_pct}%."
        else:
            self.log_error(f"Unknown command '{command}' for SmartBlinds")
            return f"[{self.device_id}] ❌ Unknown command: '{command}'"

    def get_status(self) -> dict:
        return {
            "device_id": self.device_id,
            "name":      self.name,
            "location":  self.location,
            "online":    self._is_online,
            "battery":   self.report_battery(),
            "open_pct":  self._open_pct,
        }


class DimmingLight(Actuator):
    """
    Smart light bulb with on/off and brightness control.
    Demonstrates consistent interface: turn_on() is the ONLY way — no power_up().
    """

    def __init__(
        self,
        device_id: str,
        location: str,
        battery_pct: int = 100,
    ):
        super().__init__(device_id, f"Dimmable Light ({location})", location, battery_pct)
        self._on: bool = False
        self._brightness: int = 100  # percentage

    def perform_action(self, command: str, brightness: int = 100, **kwargs) -> str:
        cmd = command.strip().lower()
        if cmd == "turn_on":
            self._on = True
            self._brightness = max(1, min(100, brightness))
            return (
                f"[{self.device_id}] 💡 Light ON at {self._brightness}% brightness."
            )
        elif cmd == "turn_off":
            self._on = False
            return f"[{self.device_id}] 🌑 Light OFF."
        elif cmd == "dim":
            if not self._on:
                return f"[{self.device_id}] ⚠ Cannot dim — light is off."
            self._brightness = max(1, min(100, brightness))
            return f"[{self.device_id}] 🌗 Brightness set to {self._brightness}%."
        else:
            self.log_error(f"Unknown command '{command}' for DimmingLight")
            return f"[{self.device_id}] ❌ Unknown command: '{command}'"

    def get_status(self) -> dict:
        return {
            "device_id":  self.device_id,
            "name":       self.name,
            "location":   self.location,
            "online":     self._is_online,
            "battery":    self.report_battery(),
            "state":      "ON" if self._on else "OFF",
            "brightness": f"{self._brightness}%",
        }


# ─────────────────────────────────────────────────────────────────────────────
#  LAYER 3 — CENTRAL HUB  (Factory + Registry Pattern — Gamma et al., 1994)
# ─────────────────────────────────────────────────────────────────────────────

class SmartHomeHub:
    """
    Central controller for the smart home ecosystem.

    Implements the Factory Pattern (Gamma et al., 1994) to register and
    manage devices, and the Liskov Substitution Principle (Liskov, 1987)
    to treat every IoTDevice uniformly via get_status().

    The Hub demonstrates the core claim of the proposal:
      - One call cascades to all devices
      - No device-specific knowledge required at the Hub level
    """

    def __init__(self, hub_name: str = "SmartHome Hub") -> None:
        self.hub_name: str = hub_name
        self._registry: dict[str, IoTDevice] = {}

    # ── Registry (Factory-style device management) ────────────────────────────

    def register(self, device: IoTDevice) -> None:
        """Add a device to the hub registry."""
        self._registry[device.device_id] = device
        print(f"  [HUB] Registered → {device!r}")

    def unregister(self, device_id: str) -> Optional[IoTDevice]:
        """Remove and return a device from the registry."""
        return self._registry.pop(device_id, None)

    def get_device(self, device_id: str) -> Optional[IoTDevice]:
        """Retrieve a specific device by ID."""
        return self._registry.get(device_id)

    # ── Status Queries ────────────────────────────────────────────────────────

    def query_all(self) -> list[dict]:
        """
        Ask every registered device 'what is your status?'
        Polymorphism in action: same call, device-specific response.
        """
        return [device.get_status() for device in self._registry.values()]

    def query_device(self, device_id: str) -> Optional[dict]:
        """Query a single device by ID."""
        device = self.get_device(device_id)
        return device.get_status() if device else None

    def print_status_report(self) -> None:
        """Print a formatted status report for every registered device."""
        separator = "─" * 60
        print(f"\n{'═' * 60}")
        print(f"  {self.hub_name.upper()} — STATUS REPORT")
        print(f"  {datetime.now():%Y-%m-%d %H:%M:%S}  |  "
              f"Devices registered: {len(self._registry)}")
        print(f"{'═' * 60}")
        for status in self.query_all():
            print(separator)
            for key, value in status.items():
                print(f"  {key:<15}: {value}")
        print(f"{'═' * 60}\n")

    # ── Bulk Commands ─────────────────────────────────────────────────────────

    def command_all_actuators(self, command: str, **kwargs) -> None:
        """Send a command to every Actuator device registered in the hub."""
        for device in self._registry.values():
            if isinstance(device, Actuator):
                result = device.perform_action(command, **kwargs)
                print(f"  {result}")

    def update_wifi(self, new_ssid: str, new_password: str) -> None:
        """
        Update Wi-Fi credentials for ALL devices in one call.
        This is the core demonstration of the 'one change, all devices' principle.
        """
        IoTDevice.update_wifi_credentials(new_ssid, new_password)
        # Reconnect every online device
        for device in self._registry.values():
            device._connect_wifi()

    def __len__(self) -> int:
        return len(self._registry)

    def __repr__(self) -> str:
        return f"<SmartHomeHub '{self.hub_name}' devices={len(self)}>"


# ─────────────────────────────────────────────────────────────────────────────
#  DEMO / MAIN  — Runs a full end-to-end simulation
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    print("\n" + "=" * 60)
    print("  SMART HOME IoT SYSTEM — PYTHON INHERITANCE DEMO")
    print("  Irsa Doci | Building a Smarter Home")
    print("=" * 60 + "\n")

    # ── 1. Instantiate all devices ────────────────────────────────────────────
    print("── Initialising devices (Wi-Fi connects automatically) ──")
    smoke1   = SmokeDetector ("SMOKE-01", "Kitchen",        battery_pct=80)
    thermo1  = Thermometer   ("THERM-01", "Living Room",    battery_pct=95)
    humid1   = HumiditySensor("HUMID-01", "Bathroom",       battery_pct=15)
    lock1    = SmartLock     ("LOCK-01",  "Front Door",     battery_pct=70)
    blinds1  = SmartBlinds   ("BLIND-01", "Living Room",    battery_pct=60)
    light1   = DimmingLight  ("LIGHT-01", "Bedroom",        battery_pct=100)
    light2   = DimmingLight  ("LIGHT-02", "Kitchen",        battery_pct=100)

    # ── 2. Register with the Hub ──────────────────────────────────────────────
    print("\n── Registering with the Smart Home Hub ──")
    hub = SmartHomeHub("Irsa's Smart Home Hub")
    for device in [smoke1, thermo1, humid1, lock1, blinds1, light1, light2]:
        hub.register(device)

    # ── 3. Inject some sensor readings ────────────────────────────────────────
    print("\n── Injecting sensor readings ──")
    thermo1.inject_reading(celsius=22.5)
    humid1.inject_reading(humidity_pct=75.0)     # Too humid — mould risk
    smoke1.inject_reading(smoke_ppm=8, co_ppm=5) # Safe levels

    # ── 4. Issue actuator commands ────────────────────────────────────────────
    print("\n── Issuing actuator commands ──")
    print(lock1.perform_action("lock"))
    print(blinds1.perform_action("set_level", level=40))
    print(light1.perform_action("turn_on", brightness=70))
    print(light2.perform_action("turn_on", brightness=100))

    # ── 5. Hub status report ──────────────────────────────────────────────────
    hub.print_status_report()

    # ── 6. Demonstrate Wi-Fi cascade update ───────────────────────────────────
    print("── Demonstrating Wi-Fi credential update (one call → all devices) ──")
    hub.update_wifi("SmartHome_Network_v2", "NewSecurePass456")

    # ── 7. Demonstrate LOW-BATTERY warning propagation ────────────────────────
    print("\n── Battery report for all devices ──")
    for device in hub.query_all():
        print(f"  [{device['device_id']}] {device['name']:<35} {device['battery']}")

    # ── 8. Smoke ALERT simulation ─────────────────────────────────────────────
    print("\n── Simulating kitchen smoke alert ──")
    smoke1.inject_reading(smoke_ppm=45, co_ppm=80)
    smoke_status = smoke1.get_status()
    if smoke_status.get("alarm_active"):
        print(f"  🚨 ALARM TRIGGERED at {smoke_status['location']} — "
              f"Smoke: {smoke_status['smoke_ppm']} ppm | "
              f"CO: {smoke_status['co_ppm']} ppm")
        print("  Executing emergency sequence: lock all doors + turn on all lights...")
        print(lock1.perform_action("lock"))
        print(light1.perform_action("turn_on", brightness=100))
        print(light2.perform_action("turn_on", brightness=100))

    print("\n── Demo complete. ──\n")


if __name__ == "__main__":
    main()
