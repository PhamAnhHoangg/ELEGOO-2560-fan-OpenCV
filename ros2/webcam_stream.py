# Webcam stream for WSL2: run this on WINDOWS, the ROS 2 face detector in WSL2 reads it.
#
# WSL2 can't see the laptop webcam directly, so this little script shares it
# over the local network as an MJPEG stream (only OpenCV needed, same as face_fan.py):
#
#   pip install "opencv-python<5"
#   python webcam_stream.py              -> http://<this PC>:8080/video
#
# Then in WSL2:
#   ros2 launch face_fan_ros demo.launch.py camera:=http://$(ip route show default | awk '{print $3}'):8080/video
#
# Press Ctrl+C to stop. Windows may ask to allow Python on private networks: allow it.
import argparse
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import cv2

latest = None
lock = threading.Lock()


def grab(cam, width, height):
    global latest
    cap = cv2.VideoCapture(cam)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    if not cap.isOpened():
        raise SystemExit(f"Can't open webcam {cam}. Close other apps that use it.")
    while True:
        ok, frame = cap.read()
        if not ok:
            time.sleep(0.05)
            continue
        ok, jpg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 80])
        if ok:
            with lock:
                latest = jpg.tobytes()


class Stream(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path not in ("/", "/video"):
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
        self.end_headers()
        try:
            while True:
                with lock:
                    jpg = latest
                if jpg:
                    self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\n"
                                     + f"Content-Length: {len(jpg)}\r\n\r\n".encode() + jpg + b"\r\n")
                time.sleep(1 / 25)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Share the webcam with WSL2 as an MJPEG stream")
    ap.add_argument("--camera", type=int, default=0)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--width", type=int, default=640)
    ap.add_argument("--height", type=int, default=480)
    a = ap.parse_args()
    threading.Thread(target=grab, args=(a.camera, a.width, a.height), daemon=True).start()
    print(f"Webcam stream on http://0.0.0.0:{a.port}/video  (Ctrl+C to stop)")
    ThreadingHTTPServer(("0.0.0.0", a.port), Stream).serve_forever()
