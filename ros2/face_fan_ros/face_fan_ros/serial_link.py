"""USB serial link to the Mega, without ROS (so it can be tested with a fake port)."""
import threading
import time


class SerialLink:
    """Opens the port, waits for the Mega to restart, writes lines and reads
    what the board prints. Reconnects if the cable is pulled. No ROS inside,
    so it can be tested with a fake port."""

    def __init__(self, port, baud=115200, opener=None, boot_wait=2.0, log=print):
        self.port = port
        self.baud = baud
        self.boot_wait = boot_wait
        self.log = log
        self.opener = opener
        self.ser = None
        self.ready_at = 0.0
        self.next_try = 0.0
        self.lock = threading.Lock()
        self.buf = b""

    def _open(self):
        if self.opener is None:
            import serial
            return serial.Serial(self.port, self.baud, timeout=0)
        return self.opener(self.port, self.baud)

    def ensure_open(self, now=None):
        now = time.monotonic() if now is None else now
        if self.ser is not None or now < self.next_try:
            return self.ser is not None
        try:
            self.ser = self._open()
            self.ready_at = now + self.boot_wait    # the Mega restarts when the port opens
            self.log(f"opened {self.port} at {self.baud}")
        except Exception as e:     # serial.SerialException, PermissionError, ...
            self.ser = None
            self.next_try = now + 2.0
            self.log(f"can't open {self.port}: {e}. Close the Arduino Serial Monitor, "
                     "check the port (ls /dev/ttyACM* /dev/ttyUSB*) and in WSL2 run "
                     "usbipd attach. Trying again in 2 s.")
        return self.ser is not None

    def write_line(self, line, now=None):
        now = time.monotonic() if now is None else now
        if not self.ensure_open(now) or now < self.ready_at:
            return False
        with self.lock:
            try:
                self.ser.write((line + "\n").encode())
                return True
            except Exception as e:
                self._lost(e)
                return False

    def read_lines(self):
        if self.ser is None:
            return []
        with self.lock:
            try:
                self.buf += self.ser.read(256) or b""
            except Exception as e:
                self._lost(e)
                return []
        lines = []
        while b"\n" in self.buf:
            raw, self.buf = self.buf.split(b"\n", 1)
            text = raw.decode("utf-8", "replace").strip()
            if text:
                lines.append(text)
        return lines

    def _lost(self, err):
        self.log(f"lost {self.port}: {err}")
        try:
            self.ser.close()
        except Exception:
            pass
        self.ser = None
        self.next_try = time.monotonic() + 2.0

    def close(self):
        if self.ser is not None:
            try:
                with self.lock:
                    self.ser.write(b"-1\n")     # fan stops 2 s later, like losing your face
                    self.ser.close()
            except Exception:
                pass
            self.ser = None
