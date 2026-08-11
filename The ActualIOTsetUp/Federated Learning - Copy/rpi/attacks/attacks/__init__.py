"""
Cyber attack plugins for the IoT predictive maintenance research framework.

Available attacks:
  - ReplayAttack    : Captures and re-injects legitimate packets (stale data injection)
  - FloodAttack     : High-rate TCP packet flood (DoS / availability)
  - InjectionAttack : Forged packets with inflated sensor readings (data poisoning)
  - FuzzingAttack   : Malformed/random payloads (protocol integrity)
  - SlowDrainAttack : Deliberately throttled packet rate (timing anomaly)
"""
from attacks.replay    import ReplayAttack
from attacks.flood     import FloodAttack
from attacks.injection import InjectionAttack
from attacks.fuzzing   import FuzzingAttack
from attacks.slowdrain import SlowDrainAttack

__all__ = [
    "ReplayAttack",
    "FloodAttack",
    "InjectionAttack",
    "FuzzingAttack",
    "SlowDrainAttack",
]
