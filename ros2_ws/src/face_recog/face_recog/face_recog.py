import os
import sys
import threading
import time
import rclpy

from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image
from std_msgs.msg import Bool
from std_msgs.msg import String
from . import DEFAULT_CONFIG_DIR
from .agent import FaceMatcher, frame_to_bgr
from .recipient import mentioned_names
from pathlib import Path


tts_script = Path(os.path.expanduser("~/ros2_ws/src/qwen_voice_manager/qwen_voice_manager/")).resolve().parent.parent
sys.path.append(str(tts_script))

from qwen_voice_manager.speaker import ReplyPlayer

class GoalImageNode(Node):
    def __init__(self):
        super().__init__('goal_image_node')
        self.player = ReplyPlayer()
        self.max_attempts = 5
        self.retry_delay = 5.0           # seconds between photos
        #self.delivery_person_seen_pub = self.create_publisher(Bool, 'delivery_person_seen', 10)




        self.declare_parameter('goal_topic', '/robot/delivery_goal_reached')
        self.declare_parameter('image_topic', '/camera/camera/color/image_raw')
        self.declare_parameter('Transcript_topic', 'manager/transcripts')
        self.declare_parameter('match_threshold', 0.363)  # cosine; calibrate on the robot camera

        goal_topic = self.get_parameter('goal_topic').value
        image_topic = self.get_parameter('image_topic').value
        transcript_topic = self.get_parameter('Transcript_topic').value
        self.match_threshold = self.get_parameter('match_threshold').value


        self.matcher = FaceMatcher(
            DEFAULT_CONFIG_DIR / 'People', DEFAULT_CONFIG_DIR / 'models',
            log=self.get_logger().warn)
        self.get_logger().info(f'Known people: {self.matcher.names}')
        self.latest_image = None
        self.agent_lock = threading.Lock()
        # shortcut: one pending recipient, a newer delivery command replaces it;
        # add a recipient to the command JSON and GoalArray for queued deliveries.
        self.recipient = None

        self.create_subscription(
            Image, image_topic, self.image_callback, qos_profile_sensor_data)
        self.create_subscription(Bool, goal_topic, self.goal_callback, 10)
        self.create_subscription(String, transcript_topic, self.transcript_callback,10)
        self.get_logger().info(f'Listening on {goal_topic}, {transcript_topic}, and {image_topic}')

    def image_callback(self, msg):
        self.latest_image = msg

    def goal_callback(self, msg):
        if not msg.data:
            return                      # ignore False
        name, self.recipient = self.recipient, None   # never carry over to a later delivery
        if name is None:
            self.get_logger().warn('Goal reached but no recipient is known')
            self.player.submit("I don't know who this delivery is for.")
            return
        threading.Thread(target=self.agent_worker, args=(name,), daemon=True).start()



    def transcript_callback(self, msg):
        self.get_logger().info(f'Received text: {msg.data}')
        names = mentioned_names(msg.data, self.matcher.names)
        if len(names) == 1:
            self.recipient = names.pop()
            self.get_logger().info(f'Recipient: {self.recipient}')
        elif names:
            self.recipient = None
            self.get_logger().warn(f'Several names mentioned, no recipient: {sorted(names)}')



    def agent_worker(self, name):
        # Hold the lock for the whole interaction so a second goal can't start another one
        if not self.agent_lock.acquire(blocking=False):
            self.get_logger().warn('Face check already in progress, skipping')
            return
        try:
            for attempt in range(1, self.max_attempts + 1):
                # Take the frame so the same one is never scored twice
                msg, self.latest_image = self.latest_image, None
                frame = None if msg is None else frame_to_bgr(msg)

                if frame is None:
                    reason = 'no new frame' if msg is None else f'unsupported encoding {msg.encoding}'
                    self.get_logger().warn(f'Attempt {attempt}: {reason}')
                else:
                    score = self.matcher.score(name, frame)
                    self.get_logger().info(
                        f'Attempt {attempt}: {name} score {score}, threshold {self.match_threshold}')

                    if score is not None and score >= self.match_threshold:
                        self.player.submit(
                            f'Hi {name}, please take your package and confirm that you have it.')
                        # self.delivery_person_seen_pub.publish(Bool(data=True))
                        return                      # end process

                    self.player.submit(f'{name}, please stand in front of the robot.')

                time.sleep(self.retry_delay)    # let the person step into frame

            self.get_logger().warn(f'No match after {self.max_attempts} attempts, giving up')
        except Exception as e:
            self.get_logger().error(f'Face check failed: {e}')
        finally:
            self.agent_lock.release()



def main(args=None):
    rclpy.init(args=args)
    node = GoalImageNode()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.player.close()
        node.destroy_node()
        rclpy.shutdown()




if __name__ == '__main__':
    main()
