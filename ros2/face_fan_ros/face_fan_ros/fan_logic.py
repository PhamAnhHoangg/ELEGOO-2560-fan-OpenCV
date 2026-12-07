"""Face fan maths, shared by the ROS 2 nodes. Plain Python, no ROS needed.

The numbers and rules are the same as in face_fan.py and face_fan_mega.ino,
so the ROS 2 version drives the real Mega exactly like the original script,
and MegaTwin shows in RViz what the board is doing.
"""
import math


def arduino_map(x, in_min, in_max, out_min, out_max):
    """Arduino's map(): whole numbers, same rounding as on the board."""
    return int((x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min)


def fan_speed(size_pct, far=10.0, close=40.0, gentle=40):
    """Face width (% of the picture) -> fan speed 0-100 in steps of 10.

    Small face = far away = full speed, big face = close = gentle breeze.
    """
    speed = int(100 - (size_pct - far) / (close - far) * (100 - gentle))
    return max(gentle, min(100, speed)) // 10 * 10


def command_line(position, speed):
    """The text the Mega understands: "42,80", or "-1" when there is no face."""
    if position is None:
        return "-1"
    return f"{int(position) // 2 * 2},{int(speed)}"


class Smoother:
    """Removes jitter from the face position (same 0.7 / 0.3 mix as face_fan.py)."""

    def __init__(self, start=50.0, keep=0.7):
        self.value = start
        self.keep = keep

    def update(self, x):
        self.value = self.keep * self.value + (1 - self.keep) * x
        return self.value


class SendGate:
    """Send when the message changes (at most 20 times a second), and repeat
    every half second anyway so the board knows you're still there."""

    def __init__(self, min_gap=0.05, repeat=0.5):
        self.min_gap = min_gap
        self.repeat = repeat
        self.last_msg = None
        self.last_time = -1e9

    def should_send(self, msg, now):
        gap = now - self.last_time
        if (msg != self.last_msg and gap > self.min_gap) or gap > self.repeat:
            self.last_msg = msg
            self.last_time = now
            return True
        return False


def servo_yaw(servo_deg):
    """Servo angle (90 = forward) -> yaw in radians for the URDF pan joint.

    Positive yaw turns the fan to its left. With the mirrored webcam picture,
    position 100 (right of the picture) maps to servo 30 deg = fan's left.
    """
    return math.radians(90.0 - servo_deg)


def face_distance(size_pct, near=0.25, far=0.9):
    """Rough distance of the person in model metres, from the face width.
    Only for drawing the head marker in RViz."""
    t = (40.0 - size_pct) / 30.0
    return max(near, min(far, near + t * (far - near)))


class MegaTwin:
    """Copy of the loop() in face_fan_mega.ino, run on the PC.

    Feed it the same lines the Mega gets and call step() every 20 ms: it gives
    the servo angle and fan state the real board has, for RViz and for the
    demo without hardware.
    """

    def __init__(self, left_angle=150, right_angle=30, min_pwm=130,
                 fan_off_after=2.0, center_after=5.0):
        self.left_angle = left_angle
        self.right_angle = right_angle
        self.min_pwm = min_pwm
        self.fan_off_after = fan_off_after
        self.center_after = center_after
        self.angle = 90.0
        self.target = 90
        self.speed = 0
        self.last_face = -1e9

    def receive(self, line, now):
        """One line from the laptop, e.g. "42,80" or "-1"."""
        parts = line.strip().split(",")
        try:
            pos = int(parts[0])
            spd = int(parts[1]) if len(parts) > 1 else 100
        except ValueError:
            return
        if pos >= 0:
            self.target = arduino_map(max(0, min(100, pos)), 0, 100,
                                      self.left_angle, self.right_angle)
            self.speed = max(0, min(100, spd))
            self.last_face = now

    def step(self, now):
        since = now - self.last_face
        if since > self.center_after:
            self.target = 90
        self.angle += (self.target - self.angle) * 0.15
        return self.state(now)

    def face_seen(self, now):
        return now - self.last_face < self.fan_off_after

    def pwm(self, now):
        if self.face_seen(now) and self.speed > 0:
            return arduino_map(self.speed, 1, 100, self.min_pwm, 255)
        return 0

    def state(self, now):
        pwm = self.pwm(now)
        return {
            "servo_deg": self.angle,
            "target_deg": self.target,
            "face_seen": self.face_seen(now),
            "pwm": pwm,
            "fan_pct": self.speed if pwm else 0,
        }
