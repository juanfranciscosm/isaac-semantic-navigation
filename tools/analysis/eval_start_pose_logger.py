#!/usr/bin/env python3
"""
Passive logger (runs in the ROS container next to eval_step.py): polls
/get_entity_state for the robot at 10 Hz and listens to /rosout for the
runner's "Robot colocado en Pk" and "Transformación GT congelada"
messages. Writes one CSV row per sample with the event tags, so the
actual World pose right after the runner's teleport can be compared with
the nominal pose of positions.yaml. Read only: it never calls set_*.

    python3 eval_start_pose_logger.py --out <csv> [--entity ...]
"""

import argparse
import csv
import math
import time

import rclpy
from rcl_interfaces.msg import Log
from rclpy.clock import Clock, ClockType
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from simulation_interfaces.srv import GetEntityState


def yaw_tilt(q):
    yaw = math.atan2(2 * (q.w * q.z + q.x * q.y),
                     1 - 2 * (q.y * q.y + q.z * q.z))
    # angle between body z and world z
    zz = 1 - 2 * (q.x * q.x + q.y * q.y)
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, zz))))
    return math.degrees(yaw), tilt


class Logger(Node):
    def __init__(self, entity, out):
        super().__init__('eval_start_pose_logger', parameter_overrides=[
            Parameter('use_sim_time', value=True)])
        self.entity = entity
        self.client = self.create_client(GetEntityState, '/get_entity_state')
        self.pending = None
        self.event = ''
        self.t0 = time.monotonic()
        self.f = open(out, 'w', newline='', encoding='utf-8')
        self.w = csv.writer(self.f)
        self.w.writerow(['wall_s', 'sim_s', 'event', 'x', 'y', 'z',
                         'yaw_deg', 'tilt_deg'])
        qos = QoSProfile(depth=100, reliability=ReliabilityPolicy.RELIABLE,
                         durability=DurabilityPolicy.VOLATILE)
        self.create_subscription(Log, '/rosout', self.on_log, qos)
        # wall clock: the runner pauses the simulation around the teleport
        self.create_timer(0.1, self.poll,
                          clock=Clock(clock_type=ClockType.STEADY_TIME))

    def on_log(self, msg):
        text = msg.msg
        if msg.name == self.get_name():
            return        # our own "evento:" lines
        if 'Robot colocado en' in text or 'congelada' in text:
            tag = text.replace(',', ';').replace('\n', ' ')[:120]
            self.event = (self.event + ' | ' if self.event else '') + tag
            self.get_logger().info(f'evento: {tag}')

    def poll(self):
        if self.pending is not None or not self.client.service_is_ready():
            return
        req = GetEntityState.Request()
        req.entity = self.entity
        self.pending = self.client.call_async(req)
        self.pending.add_done_callback(self.on_state)

    def on_state(self, fut):
        self.pending = None
        try:
            res = fut.result()
        except Exception as e:  # noqa
            self.get_logger().warn(str(e))
            return
        p = res.state.pose.position
        yaw, tilt = yaw_tilt(res.state.pose.orientation)
        sim = self.get_clock().now().nanoseconds * 1e-9
        self.w.writerow([round(time.monotonic() - self.t0, 3),
                         round(sim, 3), self.event, round(p.x, 4),
                         round(p.y, 4), round(p.z, 4), round(yaw, 3),
                         round(tilt, 3)])
        self.event = ''
        self.f.flush()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--entity', default='/World/jackal_basic/base_link')
    args = ap.parse_args()
    rclpy.init()
    node = Logger(args.entity, args.out)
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, Exception):
        pass
    finally:
        node.f.close()


if __name__ == '__main__':
    main()
