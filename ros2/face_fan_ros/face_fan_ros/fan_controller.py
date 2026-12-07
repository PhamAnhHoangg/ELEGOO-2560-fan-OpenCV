"""fan_controller node: face position -> fan command, plus the 3D model.

Subscribes
  /face_fan/face        geometry_msgs/PointStamped (from face_detector)
Publishes
  /face_fan/command     std_msgs/String   "position,speed" (like "42,80") or "-1",
                                          the exact lines face_fan_mega.ino reads
  /face_fan/fan_speed   std_msgs/Float32  fan speed 0-100 the board is running
  /face_fan/servo_angle std_msgs/Float32  servo angle in degrees (90 = forward)
  /joint_states         sensor_msgs/JointState  pan_joint + fan_joint for RViz
  /face_fan/markers     visualization_msgs/MarkerArray  person head, airflow, label

The servo and fan in RViz come from MegaTwin, a copy of the sketch's loop(),
so the model turns and spins the same way as the real fan.
"""
import math

import rclpy
from geometry_msgs.msg import Point
from geometry_msgs.msg import PointStamped
from rclpy.node import Node
from sensor_msgs.msg import JointState
from std_msgs.msg import Float32, String
from visualization_msgs.msg import Marker, MarkerArray

from face_fan_ros.fan_logic import (MegaTwin, SendGate, Smoother, command_line,
                                    face_distance, fan_speed, servo_yaw)

PIVOT_Z = 0.077      # height of the motor shaft above the floor in the URDF (metres)


class FanController(Node):
    def __init__(self):
        super().__init__("fan_controller")
        p = self.declare_parameter
        self.far = float(p("far", 10.0).value)          # face width % when far away
        self.close = float(p("close", 40.0).value)      # face width % when close
        self.gentle = int(p("gentle", 40).value)        # fan speed when really close
        self.face_timeout = float(p("face_timeout", 0.3).value)  # s without a face = gone
        self.max_spin = float(p("max_spin", 25.0).value)  # rad/s of the model blade at 100 %
        twin_args = dict(left_angle=int(p("left_angle", 150).value),
                         right_angle=int(p("right_angle", 30).value),
                         min_pwm=int(p("min_pwm", 130).value))

        self.smooth = Smoother()
        self.gate = SendGate()
        self.twin = MegaTwin(**twin_args)
        self.face = None            # (position 0-100, size %)
        self.face_time = -1e9
        self.blade = 0.0

        self.cmd_pub = self.create_publisher(String, "/face_fan/command", 10)
        self.speed_pub = self.create_publisher(Float32, "/face_fan/fan_speed", 10)
        self.angle_pub = self.create_publisher(Float32, "/face_fan/servo_angle", 10)
        self.joint_pub = self.create_publisher(JointState, "/joint_states", 10)
        self.marker_pub = self.create_publisher(MarkerArray, "/face_fan/markers", 10)
        self.create_subscription(PointStamped, "/face_fan/face", self.on_face, 10)
        self.dt = 0.02                                   # 50 Hz, like delay(20) on the Mega
        self.create_timer(self.dt, self.tick)
        self.get_logger().info("fan controller ready")

    def now(self):
        return self.get_clock().now().nanoseconds / 1e9

    def on_face(self, msg):
        self.face = (self.smooth.update(msg.point.x), msg.point.z)
        self.face_time = self.now()

    def tick(self):
        now = self.now()
        if self.face and now - self.face_time < self.face_timeout:
            pos, size = self.face
            line = command_line(pos, fan_speed(size, self.far, self.close, self.gentle))
        else:
            self.face = None
            line = command_line(None, 0)
        if self.gate.should_send(line, now):
            self.cmd_pub.publish(String(data=line))
            self.twin.receive(line, now)

        st = self.twin.step(now)
        self.speed_pub.publish(Float32(data=float(st["fan_pct"])))
        self.angle_pub.publish(Float32(data=float(st["servo_deg"])))
        self.blade = (self.blade + st["fan_pct"] / 100.0 * self.max_spin * self.dt) % (2 * math.pi)

        js = JointState()
        js.header.stamp = self.get_clock().now().to_msg()
        js.name = ["pan_joint", "fan_joint"]
        js.position = [servo_yaw(st["servo_deg"]), self.blade]
        self.joint_pub.publish(js)
        self.publish_markers(st, line)

    def publish_markers(self, st, line):
        stamp = self.get_clock().now().to_msg()
        out = MarkerArray()

        head = Marker()
        head.header.frame_id = "base_link"
        head.header.stamp = stamp
        head.ns, head.id, head.type = "person", 0, Marker.SPHERE
        if self.face:
            pos, size = self.face
            yaw = servo_yaw(self.twin.target)   # where the fan is heading
            d = face_distance(size)
            head.action = Marker.ADD
            head.pose.position.x = d * math.cos(yaw)
            head.pose.position.y = d * math.sin(yaw)
            head.pose.position.z = PIVOT_Z + 0.04
            head.pose.orientation.w = 1.0
            head.scale.x = head.scale.y = head.scale.z = 0.08
            head.color.r, head.color.g, head.color.b, head.color.a = 0.95, 0.75, 0.55, 1.0
        else:
            head.action = Marker.DELETE
        out.markers.append(head)

        air = Marker()
        air.header.frame_id = "horn_link"       # turns with the servo
        air.header.stamp = stamp
        air.ns, air.id, air.type = "airflow", 0, Marker.ARROW
        if st["fan_pct"] > 0:
            air.action = Marker.ADD
            length = 0.06 + 0.2 * st["fan_pct"] / 100.0
            air.points = [Point(x=0.045, y=0.0, z=0.0147), Point(x=0.045 + length, y=0.0, z=0.0147)]
            air.pose.orientation.w = 1.0
            air.scale.x, air.scale.y, air.scale.z = 0.008, 0.02, 0.025
            air.color.r, air.color.g, air.color.b, air.color.a = 0.3, 0.7, 1.0, 0.6
        else:
            air.action = Marker.DELETE
        out.markers.append(air)

        text = Marker()
        text.header.frame_id = "base_link"
        text.header.stamp = stamp
        text.ns, text.id, text.type = "label", 0, Marker.TEXT_VIEW_FACING
        text.action = Marker.ADD
        text.pose.position.z = 0.17
        text.pose.orientation.w = 1.0
        text.scale.z = 0.016
        text.color.r = text.color.g = text.color.b = text.color.a = 1.0
        who = "face seen" if st["face_seen"] else "nobody here"
        text.text = f"{who} | sent {line} | servo {st['servo_deg']:.0f} deg | fan {st['fan_pct']}%"
        out.markers.append(text)
        self.marker_pub.publish(out)


def main(args=None):
    rclpy.init(args=args)
    node = FanController()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
