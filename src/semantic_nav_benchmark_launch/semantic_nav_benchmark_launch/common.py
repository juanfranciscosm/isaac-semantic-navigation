"""
Shared pieces of the benchmark launch files.

Both clipseg_eval.launch.py and vlmaps_eval.launch.py start exactly the
same Nav2 bringup (semantic_nav_bringup/navigation.launch.py, i.e.
nav2_params.yaml unchanged), the same semantic_navigator (enabled=false;
the runner enables it) and the same evaluation_runner. Only the
perception block differs:

    CLIPSeg : clipseg_node + semantic_localizer_node
    VLMaps  : vlmaps_goal_provider
"""

import glob
import os

from launch.actions import (
    DeclareLaunchArgument,
    EmitEvent,
    IncludeLaunchDescription,
    RegisterEventHandler,
    TimerAction,
)
from launch.event_handlers import OnProcessExit
from launch.events import Shutdown
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution

WS = os.path.expanduser('~/indoor')


def common_arguments():
    return [
        DeclareLaunchArgument('object_name', default_value='boxes'),
        DeclareLaunchArgument('condition', default_value='I0'),
        DeclareLaunchArgument(
            'scenario', default_value='',
            description='Runner scenario label (CSV file name and '
                        '"scenario" column). Default: '
                        '<object>_<condition>_<method>.'),
        DeclareLaunchArgument(
            'positions_file', default_value='',
            description='Default: ~/indoor/evaluation/config/'
                        '<object>_positions.yaml'),
        DeclareLaunchArgument(
            'ground_truth_file', default_value='',
            description='Default: ~/indoor/evaluation/config/'
                        '<object>_ground_truth.yaml'),
        DeclareLaunchArgument('position_filter', default_value='ALL'),
        DeclareLaunchArgument(
            'launch_nav2', default_value='true',
            description='Start Nav2 (semantic_nav_bringup).'),
        DeclareLaunchArgument(
            'start_runner', default_value='true',
            description='Start evaluation_runner after runner_delay_s. '
                        'The orchestrator sets it to false and starts '
                        'the runner itself once Nav2 is active.'),
        DeclareLaunchArgument(
            'runner_delay_s', default_value='30.0',
            description='The runner waits only 20 s per service, so it '
                        'must start after Nav2 is active.'),
        DeclareLaunchArgument(
            'shutdown_on_runner_exit', default_value='true'),
    ]


def truthy(value):
    return str(value).strip().lower() in ('1', 'true', 'yes', 'on')


def resolve(context, name):
    return LaunchConfiguration(name).perform(context)


def resolved_common(context, method):
    object_name = resolve(context, 'object_name')
    condition = resolve(context, 'condition')
    cfg = os.path.join(WS, 'evaluation', 'config')

    return {
        'object_name': object_name,
        'condition': condition,
        'scenario': resolve(context, 'scenario')
        or f'{object_name}_{condition}_{method}',
        'positions_file': resolve(context, 'positions_file')
        or os.path.join(cfg, f'{object_name}_positions.yaml'),
        'ground_truth_file': resolve(context, 'ground_truth_file')
        or os.path.join(cfg, f'{object_name}_ground_truth.yaml'),
        'position_filter': resolve(context, 'position_filter'),
        'launch_nav2': truthy(resolve(context, 'launch_nav2')),
        'start_runner': truthy(resolve(context, 'start_runner')),
        'runner_delay_s': float(resolve(context, 'runner_delay_s')),
        'shutdown_on_runner_exit': truthy(
            resolve(context, 'shutdown_on_runner_exit')),
    }


def nav2_include():
    # README "Terminal 2".
    return IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare('semantic_nav_bringup'),
                'launch',
                'navigation.launch.py',
            ])),
        launch_arguments={
            'use_sim_time': 'True',
            'autostart': 'True',
            'use_composition': 'False',
        }.items(),
    )


def navigator_node():
    # README "Terminal 6": use_sim_time true, enabled false.
    return Node(
        package='semantic_navigator',
        executable='semantic_navigator_node',
        name='semantic_navigator',
        output='screen',
        parameters=[{'use_sim_time': True, 'enabled': False}],
    )


def runner_actions(cfg):
    if not cfg['start_runner']:
        return []

    runner = Node(
        package='semantic_nav_evaluation',
        executable='evaluation_runner',
        name='evaluation_runner',
        output='screen',
        parameters=[{
            'use_sim_time': True,
            'scenario': cfg['scenario'],
            'object_name': cfg['object_name'],
            'condition': cfg['condition'],
            'position_filter': cfg['position_filter'],
            'positions_file': cfg['positions_file'],
            'ground_truth_file': cfg['ground_truth_file'],
        }],
    )

    actions = [TimerAction(period=cfg['runner_delay_s'], actions=[runner])]

    if cfg['shutdown_on_runner_exit']:
        actions.append(RegisterEventHandler(OnProcessExit(
            target_action=runner,
            on_exit=[EmitEvent(event=Shutdown(reason='runner finished'))],
        )))

    return actions


def common_actions(cfg):
    actions = []
    if cfg['launch_nav2']:
        actions.append(nav2_include())
    actions.append(navigator_node())
    actions.extend(runner_actions(cfg))
    return actions


def venv_pythonpath():
    """
    Same logic as clipseg_ros/launch/clipseg.launch.py. The container
    exports CLIPSEG_VENV instead of VIRTUAL_ENV (see entrypoint.sh).
    """
    current = os.environ.get('PYTHONPATH', '')
    venv = os.environ.get('VIRTUAL_ENV') or os.environ.get('CLIPSEG_VENV')
    if not venv:
        return current
    candidates = glob.glob(
        os.path.join(venv, 'lib', 'python*', 'site-packages'))
    if not candidates:
        return current
    return f'{candidates[0]}:{current}' if current else candidates[0]
