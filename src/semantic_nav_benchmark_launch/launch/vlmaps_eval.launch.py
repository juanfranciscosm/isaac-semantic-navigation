"""
VLMaps benchmark episode stack. Identical to clipseg_eval.launch.py except
for the perception block, which is replaced by vlmaps_goal_provider:

    Nav2 (semantic_nav_bringup)  +  vlmaps_goal_provider
    +  semantic_navigator (enabled=false)  +  evaluation_runner

Default inputs for <object>_<condition> and protocol:=A|B:
    targets_file            ~/indoor/evaluation/vlmaps_targets/<protocol>/
                            <scene>.yaml
    mapping_world_odom_file ~/indoor/evaluation/automation/frames/
                            <scene>_mapping_world_odom.yaml

Example:
    ros2 launch semantic_nav_benchmark_launch vlmaps_eval.launch.py \
        object_name:=boxes condition:=I0 protocol:=B

Other arguments: goal_mode (nearest_point | center, default nearest_point)
and episode_log_file (per-episode CSV of the provider).
"""

import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch_ros.actions import Node

from semantic_nav_benchmark_launch import common


def setup(context):
    cfg = common.resolved_common(context, 'vlmaps')
    scene = f'{cfg["object_name"]}_{cfg["condition"]}'

    protocol = common.resolve(context, 'protocol') or 'A'
    targets_file = common.resolve(context, 'targets_file') or os.path.join(
        common.WS, 'evaluation', 'vlmaps_targets', protocol, f'{scene}.yaml')
    mapping_file = common.resolve(context, 'mapping_world_odom_file') or \
        os.path.join(common.WS, 'evaluation', 'automation', 'frames',
                     f'{scene}_mapping_world_odom.yaml')

    provider = Node(
        package='vlmaps_goal_provider',
        executable='vlmaps_goal_provider',
        name='vlmaps_goal_provider',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'targets_file': targets_file,
            'mapping_world_odom_file': mapping_file,
            'positions_file': cfg['positions_file'],
            'goal_mode': common.resolve(context, 'goal_mode')
            or 'nearest_point',
            'episode_log_file': common.resolve(context, 'episode_log_file'),
        }],
    )

    return [provider] + common.common_actions(cfg)


def generate_launch_description():
    return LaunchDescription(
        common.common_arguments()
        + [
            DeclareLaunchArgument('protocol', default_value='A'),
            DeclareLaunchArgument('targets_file', default_value=''),
            DeclareLaunchArgument('goal_mode',
                                  default_value='nearest_point'),
            DeclareLaunchArgument('episode_log_file', default_value=''),
            DeclareLaunchArgument(
                'mapping_world_odom_file', default_value=''),
            OpaqueFunction(function=setup),
        ]
    )
