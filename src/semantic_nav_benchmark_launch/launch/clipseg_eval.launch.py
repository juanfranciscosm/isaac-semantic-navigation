"""
CLIPSeg benchmark episode stack (README terminals 2, 4, 5, 6 + runner):

    Nav2 (semantic_nav_bringup)  +  clipseg_node  +  semantic_localizer
    +  semantic_navigator (enabled=false)  +  evaluation_runner

prompt / threshold / max_rate_hz default to the values of
evaluation/config/benchmark_prompts.yaml for object_name.

Example:
    ros2 launch semantic_nav_benchmark_launch clipseg_eval.launch.py \
        object_name:=boxes condition:=I0 scenario:=boxes_I0_benchmark
"""

import os

import yaml
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch_ros.actions import Node

from semantic_nav_benchmark_launch import common


def load_prompt(object_name):
    path = os.path.join(
        common.WS, 'evaluation', 'config', 'benchmark_prompts.yaml')
    with open(path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)
    return data['objects'][object_name], data.get('input_topic', '/rgb')


def setup(context):
    cfg = common.resolved_common(context, 'clipseg')
    entry, input_topic = load_prompt(cfg['object_name'])

    prompt = common.resolve(context, 'prompt') or entry['prompt']
    threshold = float(
        common.resolve(context, 'threshold') or entry['threshold'])
    max_rate_hz = float(
        common.resolve(context, 'max_rate_hz') or entry['max_rate_hz'])

    clipseg = Node(
        package='clipseg_ros',
        executable='clipseg_node',
        name='clipseg_node',
        output='screen',
        additional_env={'PYTHONPATH': common.venv_pythonpath()},
        parameters=[{
            'use_sim_time': True,
            'input_topic': input_topic,
            'prompt': prompt,
            'threshold': threshold,
            'max_rate_hz': max_rate_hz,
        }],
    )

    # README "Terminal 5".
    localizer = Node(
        package='semantic_localizer',
        executable='semantic_localizer_node',
        output='screen',
        parameters=[{'use_sim_time': True, 'sync_slop': 1.0}],
    )

    return [clipseg, localizer] + common.common_actions(cfg)


def generate_launch_description():
    return LaunchDescription(
        common.common_arguments()
        + [
            DeclareLaunchArgument('prompt', default_value=''),
            DeclareLaunchArgument('threshold', default_value=''),
            DeclareLaunchArgument('max_rate_hz', default_value=''),
            OpaqueFunction(function=setup),
        ]
    )
