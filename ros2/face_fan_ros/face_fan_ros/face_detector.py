"""face_detector node: webcam + OpenCV face finder -> ROS 2 topics.

Publishes
  /face_fan/face        geometry_msgs/PointStamped  x = left/right 0-100,
                                                    y = up/down 0-100,
                                                    z = face width in % of the picture
                                                    (only while a face is seen)
  /face_fan/face_seen   std_msgs/Bool               every frame
  /face_fan/image       sensor_msgs/Image (bgr8)    picture with the green box

Parameters
  source        "camera" (default) or "sim" (a fake face that walks left and
                right, for the demo without a webcam)
  camera        "0" = first webcam, or a stream URL such as
                http://172.20.0.1:8080/video (see webcam_stream.py for WSL2)
  cascade_path  Haar cascade file; empty = find OpenCV's built-in one
  fps           frames per second to process (default 20)
  image_every   publish every Nth picture on /face_fan/image (default 2)
  show_window   also open an OpenCV window like face_fan.py (default false)
"""
import math
import os

import cv2
import numpy as np
import rclpy
from geometry_msgs.msg import PointStamped
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Bool

CASCADE = "haarcascade_frontalface_default.xml"


def find_cascade(path=""):
    """OpenCV from pip has cv2.data; Ubuntu's python3-opencv keeps the file in
    /usr/share/opencv4 instead."""
    places = [path] if path else []
    if hasattr(cv2, "data"):
        places.append(os.path.join(cv2.data.haarcascades, CASCADE))
    places += [f"/usr/share/opencv4/haarcascades/{CASCADE}",
               f"/usr/share/opencv/haarcascades/{CASCADE}",
               f"/usr/local/share/opencv4/haarcascades/{CASCADE}"]
    for p in places:
        if p and os.path.isfile(p):
            return p
    return None


def to_image_msg(frame, stamp, frame_id="camera"):
    """numpy BGR picture -> sensor_msgs/Image (no cv_bridge needed)."""
    msg = Image()
    msg.header.stamp = stamp
    msg.header.frame_id = frame_id
    msg.height, msg.width = frame.shape[:2]
    msg.encoding = "bgr8"
    msg.is_bigendian = 0
    msg.step = msg.width * 3
    msg.data = frame.tobytes()
    return msg


class FaceDetector(Node):
    def __init__(self):
        super().__init__("face_detector")
        self.source = self.declare_parameter("source", "camera").value
        camera = str(self.declare_parameter("camera", "0").value)
        cascade = self.declare_parameter("cascade_path", "").value
        fps = float(self.declare_parameter("fps", 20.0).value)
        self.image_every = int(self.declare_parameter("image_every", 2).value)
        self.show_window = bool(self.declare_parameter("show_window", False).value)

        self.face_pub = self.create_publisher(PointStamped, "/face_fan/face", 10)
        self.seen_pub = self.create_publisher(Bool, "/face_fan/face_seen", 10)
        self.image_pub = self.create_publisher(Image, "/face_fan/image", 2)
        self.count = 0
        self.t0 = self.get_clock().now().nanoseconds / 1e9

        self.cap = None
        self.model = None
        if self.source == "sim":
            self.get_logger().info("sim face: a fake person walks left and right")
        else:
            path = find_cascade(cascade)
            if not path:
                raise SystemExit("OpenCV face finder file not found: set cascade_path "
                                 "or install opencv-data (sudo apt install opencv-data)")
            self.model = cv2.CascadeClassifier(path)
            self.cap = cv2.VideoCapture(int(camera) if camera.isdigit() else camera)
            if not self.cap.isOpened():
                raise SystemExit(f"Can't open camera {camera!r}. In WSL2 run webcam_stream.py "
                                 "on Windows and pass camera:=http://<windows-ip>:8080/video, "
                                 "or use source:=sim")
            self.get_logger().info(f"camera {camera} open, looking for faces")
        self.create_timer(1.0 / fps, self.tick)

    # ---- one picture ------------------------------------------------------
    def grab(self):
        if self.source == "sim":
            return self.sim_frame()
        ok, frame = self.cap.read()
        if not ok:
            self.get_logger().warn("camera gave no picture", throttle_duration_sec=2.0)
            return None, None
        frame = cv2.flip(frame, 1)    # mirror view, feels natural
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.model.detectMultiScale(gray, scaleFactor=1.2,
                                            minNeighbors=5, minSize=(60, 60))
        face = max(faces, key=lambda f: f[2] * f[3]) if len(faces) else None
        return frame, face

    def sim_frame(self):
        """A drawn face that walks left/right, comes closer, and leaves for a
        few seconds every 20 s so the 'nobody here' behaviour shows too."""
        t = self.get_clock().now().nanoseconds / 1e9 - self.t0
        w_frame, h_frame = 640, 480
        frame = np.full((h_frame, w_frame, 3), 40, np.uint8)
        cv2.putText(frame, "SIM CAMERA", (10, h_frame - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (160, 160, 160), 1)
        if t % 20 > 16:               # 4 s away from the desk
            return frame, None
        cx = w_frame / 2 + 0.38 * w_frame * math.sin(t * 0.6)
        size = 0.25 + 0.12 * math.sin(t * 0.23)       # 13 % .. 37 % of the width
        w = int(size * w_frame)
        x, y = int(cx - w / 2), int(h_frame / 2 - w / 2)
        c = (x + w // 2, y + w // 2)
        cv2.circle(frame, c, w // 2, (120, 170, 220), -1)                   # head
        cv2.circle(frame, (c[0] - w // 6, c[1] - w // 8), w // 14, (30, 30, 30), -1)
        cv2.circle(frame, (c[0] + w // 6, c[1] - w // 8), w // 14, (30, 30, 30), -1)
        cv2.ellipse(frame, (c[0], c[1] + w // 8), (w // 5, w // 10), 0, 0, 180, (30, 30, 30), 3)
        return frame, (x, y, w, w)

    def tick(self):
        frame, face = self.grab()
        if frame is None:
            return
        stamp = self.get_clock().now().to_msg()
        h_frame, w_frame = frame.shape[:2]
        self.seen_pub.publish(Bool(data=face is not None))
        label = "no face"
        if face is not None:
            x, y, w, h = [int(v) for v in face]
            msg = PointStamped()
            msg.header.stamp = stamp
            msg.header.frame_id = "camera"
            msg.point.x = (x + w / 2) / w_frame * 100.0
            msg.point.y = (y + h / 2) / h_frame * 100.0
            msg.point.z = w / w_frame * 100.0
            self.face_pub.publish(msg)
            cv2.rectangle(frame, (x, y), (x + w, y + h), (0, 255, 0), 2)
            label = f"face x={msg.point.x:.0f} size={msg.point.z:.0f}%"
        cv2.putText(frame, label, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)

        self.count += 1
        if self.count % max(1, self.image_every) == 0:
            self.image_pub.publish(to_image_msg(frame, stamp))
        if self.show_window:
            cv2.imshow("Face Fan ROS 2 (Ctrl+C in the terminal to stop)", frame)
            cv2.waitKey(1)

    def destroy_node(self):
        if self.cap is not None:
            self.cap.release()
        if self.show_window:
            cv2.destroyAllWindows()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = FaceDetector()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
