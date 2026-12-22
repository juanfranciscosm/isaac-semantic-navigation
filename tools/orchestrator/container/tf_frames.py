#!/usr/bin/env python3
"""Diagnostic: prints the TF tree (frames, parents, static/dynamic)."""

import time

import rclpy
from rclpy.node import Node
from tf2_ros import Buffer, TransformListener


def main():
    rclpy.init()
    node = Node('benchmark_tf_frames')
    buffer = Buffer()
    TransformListener(buffer, node)
    end = time.monotonic() + 5.0
    while time.monotonic() < end:
        rclpy.spin_once(node, timeout_sec=0.1)
    print(buffer.all_frames_as_yaml(), flush=True)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
