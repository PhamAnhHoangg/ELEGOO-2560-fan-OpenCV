"""Tests for the face fan maths and the serial link. No ROS 2 needed:
    python -m pytest ros2/face_fan_ros/test
"""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from face_fan_ros.fan_logic import (MegaTwin, SendGate, Smoother, arduino_map,  # noqa: E402
                                    command_line, face_distance, fan_speed, servo_yaw)
from face_fan_ros.serial_link import SerialLink  # noqa: E402


def original_speed(size, far=10, close=40, gentle=40):
    """The formula exactly as written in face_fan.py."""
    speed = int(100 - (size - far) / (close - far) * (100 - gentle))
    return max(gentle, min(100, speed)) // 10 * 10


def test_fan_speed_matches_face_fan_py():
    for size in [0, 5, 10, 12.5, 20, 25, 33.3, 40, 55]:
        assert fan_speed(size) == original_speed(size)
    assert fan_speed(10) == 100       # far away: full speed
    assert fan_speed(40) == 40        # close: gentle breeze


def test_command_line():
    assert command_line(None, 0) == "-1"
    assert command_line(43.9, 80) == "42,80"   # even steps so it doesn't spam
    assert command_line(0, 100) == "0,100"


def test_smoother_and_gate():
    s = Smoother()
    assert s.update(100) == 65.0
    g = SendGate()
    assert g.should_send("50,80", 0.0)
    assert not g.should_send("50,80", 0.1)     # same message, too soon
    g2 = SendGate()
    g2.should_send("50,80", 0.0)
    assert not g2.should_send("52,80", 0.03)   # changed but < 50 ms
    assert g2.should_send("52,80", 0.06)
    assert g2.should_send("52,80", 0.57)       # repeat after half a second


def test_arduino_map_and_yaw():
    assert arduino_map(0, 0, 100, 150, 30) == 150
    assert arduino_map(100, 0, 100, 150, 30) == 30
    assert arduino_map(50, 0, 100, 150, 30) == 90
    assert servo_yaw(90) == 0
    assert math.isclose(servo_yaw(30), math.radians(60))   # right of picture = fan's left


def test_face_distance_bounds():
    assert face_distance(40) == 0.25
    assert face_distance(5) == 0.9
    assert 0.25 < face_distance(25) < 0.9


def test_twin_follows_and_stops_like_the_sketch():
    t = MegaTwin()
    now = 0.0
    t.receive("100,80", now)
    for _ in range(100):                 # 2 s of 20 ms steps
        now += 0.02
        st = t.step(now)
        if now < 1.9:
            t.receive("100,80", now)     # face still there
    assert st["target_deg"] == 30
    assert abs(st["servo_deg"] - 30) < 1
    # PWM while the face is seen: map(80, 1, 100, 130, 255)
    t.receive("100,80", now)
    assert t.pwm(now) == arduino_map(80, 1, 100, 130, 255)
    # 2 s without a face: fan off, 5 s: looks forward again
    st = t.step(now + 2.1)
    assert st["pwm"] == 0 and st["fan_pct"] == 0 and not st["face_seen"]
    assert st["target_deg"] == 30
    st = t.step(now + 5.1)
    assert st["target_deg"] == 90


def test_twin_ignores_minus_one_and_junk():
    t = MegaTwin()
    t.receive("-1", 0.0)
    t.receive("hello", 0.0)
    assert t.target == 90 and t.speed == 0
    t.receive("50", 1.0)                 # no speed given -> 100, like the sketch
    assert t.speed == 100 and t.target == 90


class FakePort:
    def __init__(self):
        self.out = b""
        self.incoming = b"Face Fan (Mega) v1.0.0 ready. Send position,speed\r\n"
        self.closed = False

    def write(self, data):
        self.out += data

    def read(self, n):
        data, self.incoming = self.incoming[:n], self.incoming[n:]
        return data

    def close(self):
        self.closed = True


def test_serial_link_waits_for_boot_then_writes():
    port = FakePort()
    logs = []
    link = SerialLink("/dev/ttyACM0", opener=lambda p, b: port, log=logs.append)
    assert link.ensure_open(now=0.0)
    assert not link.write_line("50,80", now=1.0)     # Mega still restarting
    assert link.write_line("50,80", now=2.5)
    assert port.out == b"50,80\n"
    assert link.read_lines() == ["Face Fan (Mega) v1.0.0 ready. Send position,speed"]
    link.close()
    assert port.out.endswith(b"-1\n") and port.closed


def test_serial_link_retries_when_port_missing():
    calls = []

    def opener(p, b):
        calls.append(p)
        raise OSError("no such port")

    link = SerialLink("/dev/ttyACM0", opener=opener, log=lambda m: None)
    assert not link.ensure_open(now=0.0)
    assert not link.ensure_open(now=1.0)     # waits 2 s before trying again
    assert not link.ensure_open(now=2.5)
    assert len(calls) == 2
