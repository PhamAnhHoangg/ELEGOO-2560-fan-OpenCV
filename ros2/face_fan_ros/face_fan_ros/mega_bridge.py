"""mega_bridge node: /face_fan/command -> USB serial -> ELEGOO Mega 2560.

The Mega keeps running the normal face_fan_mega.ino, unchanged: this node
writes the same "position,speed" lines that face_fan.py writes.

Subscribes
  /face_fan/command   std_msgs/String  "42,80" or "-1"
Publishes
  /face_fan/board     std_msgs/String  lines the Mega prints (like its "ready" line)
  /face_fan/connected std_msgs/Bool    true while the serial port is open (1 Hz)

Parameters
  port   "/dev/ttyACM0" (Linux/WSL2) or "/dev/ttyUSB0" (CH340 boards).
         Empty = dry run: no board, the lines are only logged.
  baud   115200
"""
import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool, String

from face_fan_ros.serial_link import SerialLink


class MegaBridge(Node):
    def __init__(self):
        super().__init__("mega_bridge")
        port = str(self.declare_parameter("port", "").value).strip()
        baud = int(self.declare_parameter("baud", 115200).value)
        self.board_pub = self.create_publisher(String, "/face_fan/board", 10)
        self.conn_pub = self.create_publisher(Bool, "/face_fan/connected", 10)
        self.link = SerialLink(port, baud, log=self.get_logger().info) if port else None
        if self.link:
            self.link.ensure_open()
        else:
            self.get_logger().info("no port given: dry run, commands are only logged "
                                   "(add port:=/dev/ttyACM0 to drive the real fan)")
        self.create_subscription(String, "/face_fan/command", self.on_command, 10)
        self.create_timer(0.05, self.poll)
        self.create_timer(1.0, self.status)
        self.last_dry = -1e9

    def on_command(self, msg):
        if self.link:
            self.link.write_line(msg.data)
        else:
            # dry run: show what would go to the Mega, at most every 5 s
            now = self.get_clock().now().nanoseconds / 1e9
            if now - self.last_dry >= 5.0:
                self.get_logger().info(f"dry run (no board), would send: {msg.data}")
                self.last_dry = now

    def poll(self):
        if not self.link:
            return
        self.link.ensure_open()
        for line in self.link.read_lines():
            self.get_logger().info(f"board: {line}")
            self.board_pub.publish(String(data=line))

    def status(self):
        self.conn_pub.publish(Bool(data=bool(self.link and self.link.ser is not None)))

    def destroy_node(self):
        if self.link:
            self.link.close()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = MegaBridge()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
