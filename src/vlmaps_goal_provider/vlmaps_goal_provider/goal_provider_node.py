#!/usr/bin/env python3
"""
vlmaps_goal_provider
====================

Replaces ``clipseg_node`` + ``semantic_localizer`` for the VLMaps
baseline, *from the point of view of evaluation_runner and
semantic_navigator*. It publishes the same topics with the same frame and
semantics as ``semantic_localizer`` and offers the same reset service:

    /semantic_object/goal_pose           geometry_msgs/PoseStamped  (odom)
    /semantic_object/point_odom_stable   geometry_msgs/PointStamped (odom)
    /semantic_object/reset_target        std_srvs/Trigger

The semantic target of every episode comes from
``evaluation/vlmaps_targets/<scene>.yaml`` (output of the fork's
``tools/localize_vlmaps_target.py``), expressed in the *mapping* odom
frame.

Episode identification
----------------------
``evaluation_runner`` calls ``reset_target`` once per episode, right
after the robot has been teleported to Pk and the 3 s settle has elapsed
(``prepare_episode``). On every reset this node reads the robot pose in
Isaac World through ``/get_entity_state`` and selects the position of
``positions_file`` that is closest to it (within
``position_match_tolerance_m``). No change to the runner is needed.

Frames
------
Isaac's odom does not keep a fixed relation to World across teleports, so
the mapping odom and the evaluation odom are, in general, different
frames. For every episode this node estimates World<-odom_eval with the
same method used by ``EvaluationRunner.capture_world_odom_transform``
(nominal Pk pose in World + median of 5 recent, stable odom->base_link TF
samples) and maps the VLMaps target with

    p_eval = (World<-odom_eval)^-1 o (World<-odom_map) o p_map

World<-odom_map is measured during the capture step
(``mapping_world_odom_file``). Assumption, documented in
docs/AUTOMATION.md: VLMaps is given the robot pose with respect to its
map (known localization), as is standard for VLMaps.

No detection
------------
If the targets file has no entry for the episode (zero semantic voxels or
zero instances), nothing is published and the runner records
NO_DETECTION after its detection timeout, as with CLIPSeg.

Goal
----
goal_mode = nearest_point (default), as the published VLMaps navigates
(lang_robot.move_to_object -> map.get_nearest_pos: the point of the
selected object closest to the robot, not its centre). Among the 2D cells
of the selected instance (targets file, `instances.<id>.points_xy`, mapping
odom) taken to the episode odom, the one closest to the robot position
(median TF odom->base_link) is the approach point q, and
goal = q - standoff * unit(q - robot), yaw facing q, with the
semantic_localizer rule: if the robot is already within standoff + 0.05 m
of q, only the point is published and no goal (the runner then records
NO_DETECTION, as with CLIPSeg). The published target point
(/semantic_object/point_odom_stable, used by the runner for the
localization error and target_correct) stays the median of the instance.
goal_mode = center applies the same rule to the median instead.

Episode log
-----------
If episode_log_file is set, one CSV row per episode: World<-odom of the
episode and of the mapping, the robot pose, target, approach point, goal
and status (PUBLISHED, NO_GOAL_TOO_CLOSE, NO_TARGET).
"""

import csv
import math
import os
import time

import rclpy
import yaml

from geometry_msgs.msg import PointStamped, PoseStamped
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.time import Time
from simulation_interfaces.srv import GetEntityState
from std_srvs.srv import Trigger
from tf2_ros import Buffer, TransformListener

from vlmaps_goal_provider import frames


class VlmapsGoalProvider(Node):

    def __init__(self):
        super().__init__('vlmaps_goal_provider')

        self.declare_parameter('targets_file', '')
        self.declare_parameter('mapping_world_odom_file', '')
        self.declare_parameter('positions_file', '')
        self.declare_parameter('robot_entity', '/World/jackal_basic/base_link')
        self.declare_parameter('target_frame', 'odom')
        self.declare_parameter('base_frame', 'base_link')
        self.declare_parameter('publish_rate_hz', 2.0)
        self.declare_parameter('position_match_tolerance_m', 0.30)
        # Same default and margin as semantic_localizer.
        self.declare_parameter('standoff_distance_m', 0.80)
        self.declare_parameter('goal_mode', 'nearest_point')
        self.declare_parameter('episode_log_file', '')
        # TF sampling, identical to capture_world_odom_transform.
        self.declare_parameter('tf_required_samples', 5)
        self.declare_parameter('tf_max_age_s', 0.50)
        self.declare_parameter('tf_sample_interval_s', 0.10)
        self.declare_parameter('tf_max_xy_spread_m', 0.05)
        self.declare_parameter('tf_max_yaw_spread_deg', 2.0)
        self.declare_parameter('tf_wall_timeout_s', 30.0)

        def param(name):
            return self.get_parameter(name).value

        self.targets_file = os.path.expanduser(str(param('targets_file')))
        self.mapping_file = os.path.expanduser(
            str(param('mapping_world_odom_file')))
        self.positions_file = os.path.expanduser(str(param('positions_file')))
        self.robot_entity = str(param('robot_entity'))
        self.target_frame = str(param('target_frame'))
        self.base_frame = str(param('base_frame'))
        self.publish_period_s = 1.0 / max(float(param('publish_rate_hz')), 0.1)
        self.match_tolerance_m = float(param('position_match_tolerance_m'))
        self.standoff_distance_m = float(param('standoff_distance_m'))
        self.goal_mode = str(param('goal_mode'))
        if self.goal_mode not in ('nearest_point', 'center'):
            raise RuntimeError(f'goal_mode desconocido: {self.goal_mode}')
        self.episode_log_file = os.path.expanduser(
            str(param('episode_log_file')))
        self.tf_required_samples = int(param('tf_required_samples'))
        self.tf_max_age_s = float(param('tf_max_age_s'))
        self.tf_sample_interval_ns = int(
            float(param('tf_sample_interval_s')) * 1e9)
        self.tf_max_xy_spread_m = float(param('tf_max_xy_spread_m'))
        self.tf_max_yaw_spread_rad = math.radians(
            float(param('tf_max_yaw_spread_deg')))
        self.tf_wall_timeout_s = float(param('tf_wall_timeout_s'))

        self.targets = self.load_targets(self.targets_file)
        self.world_from_odom_map = self.load_mapping_transform(
            self.mapping_file)
        self.positions = self.load_positions(self.positions_file)

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        self.get_entity_client = self.create_client(
            GetEntityState, '/get_entity_state')

        self.goal_publisher = self.create_publisher(
            PoseStamped, '/semantic_object/goal_pose', 10)
        self.point_publisher = self.create_publisher(
            PointStamped, '/semantic_object/point_odom_stable', 10)

        self.reset_service = self.create_service(
            Trigger, '/semantic_object/reset_target', self.reset_callback)

        # State machine:
        #   IDLE -> (reset) -> QUERY_ENTITY -> WAIT_ENTITY -> SAMPLE_TF
        #        -> PUBLISHING | NO_TARGET
        self.state = 'IDLE'
        self.request_id = 0
        self.entity_future = None
        self.episode_id = None
        self.tf_samples = []
        self.tf_last_stamp_ns = None
        self.tf_last_sample_sim_ns = None
        self.tf_wall_start = None
        self.current_point = None
        self.current_goal = None
        self.current_approach = None
        self.last_publish_wall = 0.0

        self.timer = self.create_timer(0.05, self.step)

        self.get_logger().info(
            'vlmaps_goal_provider iniciado | '
            f'targets={self.targets_file} | '
            f'mapping={self.mapping_file} | '
            f'positions={self.positions_file} | '
            f'episodios con objetivo={sorted(self.targets["episodes"])}')
        self.get_logger().info(
            'World<-odom (mapeo): '
            f'({self.world_from_odom_map["x"]:.3f}, '
            f'{self.world_from_odom_map["y"]:.3f}, '
            f'{math.degrees(self.world_from_odom_map["yaw"]):.2f} deg)')

    # -------------------------------------------------------------
    # Files
    # -------------------------------------------------------------

    def load_targets(self, path):
        if not os.path.isfile(path):
            raise RuntimeError(f'No existe targets_file: {path}')

        with open(path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f) or {}

        frame = data.get('frame', 'odom')
        if frame != 'odom':
            raise RuntimeError(
                f'targets_file en frame {frame}; se esperaba odom (de mapeo)')

        instances = {}
        for instance_id, instance in (data.get('instances') or {}).items():
            instances[int(instance_id)] = [
                (float(x), float(y)) for x, y in instance['points_xy']]

        episodes = {}
        for episode_id, episode in (data.get('episodes') or {}).items():
            if not episode or 'target' not in episode:
                continue
            target = episode['target']
            goal = episode.get('goal')
            instance_id = episode.get('selected_instance')
            points = instances.get(
                int(instance_id) if instance_id is not None else -1)
            if self.goal_mode == 'nearest_point' and not points:
                raise RuntimeError(
                    f'goal_mode=nearest_point pero {episode_id} no tiene '
                    'puntos de instancia en targets_file '
                    '(generado sin tools/orchestrator/vlmaps_localize.py?)')
            episodes[str(episode_id)] = {
                'instance': instance_id,
                'points_xy': points or [],
                'target': (
                    float(target['x']),
                    float(target['y']),
                    float(target['z']),
                ),
                'goal': (
                    None if goal is None else (
                        float(goal['x']),
                        float(goal['y']),
                        float(goal['yaw']),
                    )
                ),
            }

        return {
            'scenario': data.get('scenario'),
            'query': data.get('query'),
            'positive_voxels': data.get('positive_voxels'),
            'episodes': episodes,
        }

    def load_mapping_transform(self, path):
        if not os.path.isfile(path):
            raise RuntimeError(
                f'No existe mapping_world_odom_file: {path}')

        with open(path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f) or {}

        t = data['world_from_odom']
        return frames.make_transform(t['x'], t['y'], t['z'], t['yaw'])

    def load_positions(self, path):
        if not os.path.isfile(path):
            raise RuntimeError(f'No existe positions_file: {path}')

        with open(path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f) or {}

        positions = {}
        for position_id, pose in (data.get('positions') or {}).items():
            positions[str(position_id)] = {
                'x': float(pose['x']),
                'y': float(pose['y']),
                'z': float(pose['z']),
                'yaw': frames.quaternion_to_yaw(
                    float(pose['qx']), float(pose['qy']),
                    float(pose['qz']), float(pose['qw'])),
            }

        if not positions:
            raise RuntimeError(f'positions_file sin posiciones: {path}')

        return positions

    # -------------------------------------------------------------
    # Reset service
    # -------------------------------------------------------------

    def reset_callback(self, request, response):
        # Stop publishing the previous episode's target immediately.
        self.request_id += 1
        self.current_point = None
        self.current_goal = None
        self.current_approach = None
        self.episode_id = None
        self.entity_future = None
        self.tf_samples = []
        self.tf_last_stamp_ns = None
        self.tf_last_sample_sim_ns = None
        self.tf_wall_start = None
        self.state = 'QUERY_ENTITY'

        response.success = True
        response.message = (
            'Objetivo desbloqueado. Se identificará el episodio por la '
            'pose del robot y se publicará el objetivo VLMaps.')

        self.get_logger().info(response.message)
        return response

    # -------------------------------------------------------------
    # State machine
    # -------------------------------------------------------------

    def step(self):
        try:
            if self.state == 'QUERY_ENTITY':
                self.query_entity()
            elif self.state == 'WAIT_ENTITY':
                self.wait_entity()
            elif self.state == 'SAMPLE_TF':
                self.sample_tf()
            elif self.state == 'PUBLISHING':
                self.publish_current()
        except Exception as error:  # keep the node alive
            self.get_logger().error(f'Error en vlmaps_goal_provider: {error}')
            self.state = 'NO_TARGET'

    def query_entity(self):
        if not self.get_entity_client.service_is_ready():
            return

        request = GetEntityState.Request()
        request.entity = self.robot_entity
        self.entity_future = self.get_entity_client.call_async(request)
        self.state = 'WAIT_ENTITY'

    def wait_entity(self):
        if self.entity_future is None or not self.entity_future.done():
            return

        response = self.entity_future.result()
        self.entity_future = None

        if response is None or response.result.result != 1:
            self.get_logger().warning(
                'get_entity_state falló; reintentando')
            self.state = 'QUERY_ENTITY'
            return

        pose = response.state.pose
        robot_x = float(pose.position.x)
        robot_y = float(pose.position.y)

        best_id = None
        best_distance = float('inf')
        for position_id, nominal in self.positions.items():
            distance = math.hypot(nominal['x'] - robot_x,
                                  nominal['y'] - robot_y)
            if distance < best_distance:
                best_id = position_id
                best_distance = distance

        if best_distance > self.match_tolerance_m:
            self.get_logger().warning(
                f'Robot en World=({robot_x:.3f}, {robot_y:.3f}) no coincide '
                f'con ninguna posición (más cercana {best_id} a '
                f'{best_distance:.3f} m). No se publica objetivo.')
            self.state = 'NO_TARGET'
            return

        self.episode_id = best_id
        self.get_logger().info(
            f'Episodio identificado: {best_id} '
            f'(distancia a pose nominal {best_distance:.3f} m)')

        if best_id not in self.targets['episodes']:
            self.get_logger().warning(
                f'VLMaps no tiene objetivo para {best_id} '
                f'(positive_voxels={self.targets["positive_voxels"]}). '
                'No se publica nada: el runner registrará NO_DETECTION.')
            self.current_point = None
            self.current_approach = None
            self.log_episode('NO_TARGET')
            self.state = 'NO_TARGET'
            return

        self.tf_wall_start = time.monotonic()
        self.state = 'SAMPLE_TF'

    def sample_tf(self):
        if time.monotonic() - self.tf_wall_start >= self.tf_wall_timeout_s:
            self.get_logger().error(
                'No se obtuvo TF estable odom -> base_link; '
                'no se publica objetivo.')
            self.state = 'NO_TARGET'
            return

        now_sim_ns = self.get_clock().now().nanoseconds

        try:
            transform = self.tf_buffer.lookup_transform(
                self.target_frame, self.base_frame, Time(),
                timeout=Duration(seconds=0.0))
        except Exception:
            return

        stamp = transform.header.stamp
        stamp_ns = int(stamp.sec) * 1_000_000_000 + int(stamp.nanosec)
        if stamp_ns <= 0:
            return

        age_s = (now_sim_ns - stamp_ns) / 1e9
        if age_s < -0.05 or age_s > self.tf_max_age_s:
            return
        if self.tf_last_stamp_ns is not None and \
                stamp_ns <= self.tf_last_stamp_ns:
            return
        if self.tf_last_sample_sim_ns is not None and \
                now_sim_ns - self.tf_last_sample_sim_ns < \
                self.tf_sample_interval_ns:
            return

        t = transform.transform.translation
        r = transform.transform.rotation
        self.tf_samples.append({
            'x': float(t.x), 'y': float(t.y), 'z': float(t.z),
            'yaw': frames.quaternion_to_yaw(
                float(r.x), float(r.y), float(r.z), float(r.w)),
        })
        self.tf_last_stamp_ns = stamp_ns
        self.tf_last_sample_sim_ns = now_sim_ns

        if len(self.tf_samples) > self.tf_required_samples:
            self.tf_samples.pop(0)
        if len(self.tf_samples) < self.tf_required_samples:
            return

        odom_base = frames.median_transform(self.tf_samples)
        xy_spread = max(
            math.hypot(s['x'] - odom_base['x'], s['y'] - odom_base['y'])
            for s in self.tf_samples)
        yaw_spread = max(
            abs(frames.normalize_angle(s['yaw'] - odom_base['yaw']))
            for s in self.tf_samples)

        if xy_spread > self.tf_max_xy_spread_m or \
                yaw_spread > self.tf_max_yaw_spread_rad:
            return

        self.compute_episode_target(odom_base)

    def compute_episode_target(self, odom_base):
        nominal = self.positions[self.episode_id]

        world_from_odom_eval = frames.world_from_odom(nominal, odom_base)
        eval_from_map = frames.compose(
            frames.inverse(world_from_odom_eval), self.world_from_odom_map)

        episode = self.targets['episodes'][self.episode_id]
        tx, ty, tz = frames.apply_point(eval_from_map, *episode['target'])
        self.current_point = (tx, ty, tz)

        robot_xy = (odom_base['x'], odom_base['y'])
        if self.goal_mode == 'nearest_point':
            qx, qy, _ = frames.nearest_transformed_point(
                eval_from_map, episode['points_xy'], robot_xy)
        else:
            qx, qy = tx, ty
        self.current_approach = (qx, qy)
        self.current_goal = frames.standoff_goal(
            robot_xy, (qx, qy), self.standoff_distance_m)
        yaml_goal_eval = (
            None if episode['goal'] is None
            else frames.apply_pose2d(eval_from_map, *episode['goal']))
        robot_distance = math.hypot(qx - robot_xy[0], qy - robot_xy[1])

        self.get_logger().info(
            f'Objetivo VLMaps {self.episode_id} | '
            'World<-odom_eval=('
            f'{world_from_odom_eval["x"]:.3f}, '
            f'{world_from_odom_eval["y"]:.3f}, '
            f'{math.degrees(world_from_odom_eval["yaw"]):.2f} deg) | '
            'odom_eval<-odom_map=('
            f'{eval_from_map["x"]:.3f}, {eval_from_map["y"]:.3f}, '
            f'{math.degrees(eval_from_map["yaw"]):.2f} deg) | '
            f'target_map={episode["target"]} -> '
            f'target_eval=({tx:.3f}, {ty:.3f}, {tz:.3f}) | '
            f'robot_odom=({odom_base["x"]:.3f}, {odom_base["y"]:.3f}) | '
            f'goal_mode={self.goal_mode} | '
            f'punto_aproximacion=({qx:.3f}, {qy:.3f}) | '
            f'distancia={robot_distance:.3f} m | '
            f'goal_eval={self.current_goal} | '
            f'goal_yaml_eval={yaml_goal_eval}')

        if self.current_goal is None:
            self.get_logger().warning(
                'El robot ya se encuentra cerca del objeto: '
                f'{robot_distance:.2f} m; solo se publica el punto, '
                'como semantic_localizer.')

        self.log_episode(
            'PUBLISHED' if self.current_goal is not None
            else 'NO_GOAL_TOO_CLOSE',
            world_from_odom_eval=world_from_odom_eval,
            eval_from_map=eval_from_map, odom_base=odom_base,
            episode=episode, robot_distance=robot_distance)

        self.last_publish_wall = 0.0
        self.state = 'PUBLISHING'

    LOG_FIELDS = [
        'wall_time', 'sim_time_s', 'scenario', 'query', 'position_id',
        'status', 'goal_mode', 'instance',
        'world_odom_eval_x', 'world_odom_eval_y', 'world_odom_eval_yaw_deg',
        'world_odom_map_x', 'world_odom_map_y', 'world_odom_map_yaw_deg',
        'robot_odom_x', 'robot_odom_y', 'robot_odom_yaw_deg',
        'target_odom_x', 'target_odom_y', 'target_odom_z',
        'approach_odom_x', 'approach_odom_y', 'robot_to_approach_m',
        'goal_odom_x', 'goal_odom_y', 'goal_odom_yaw_deg',
    ]

    def log_episode(self, status, world_from_odom_eval=None,
                    eval_from_map=None, odom_base=None, episode=None,
                    robot_distance=None):
        if not self.episode_log_file:
            return
        wm = self.world_from_odom_map

        def f(v, n=4):
            return '' if v is None else round(float(v), n)

        row = {k: '' for k in self.LOG_FIELDS}
        row.update({
            'wall_time': time.strftime('%Y-%m-%dT%H:%M:%S'),
            'sim_time_s': f(self.get_clock().now().nanoseconds / 1e9, 3),
            'scenario': self.targets.get('scenario'),
            'query': self.targets.get('query'),
            'position_id': self.episode_id,
            'status': status,
            'goal_mode': self.goal_mode,
            'world_odom_map_x': f(wm['x']), 'world_odom_map_y': f(wm['y']),
            'world_odom_map_yaw_deg': f(math.degrees(wm['yaw'])),
        })
        if episode is not None:
            row['instance'] = episode.get('instance')
        if world_from_odom_eval is not None:
            w = world_from_odom_eval
            row.update({
                'world_odom_eval_x': f(w['x']),
                'world_odom_eval_y': f(w['y']),
                'world_odom_eval_yaw_deg': f(math.degrees(w['yaw'])),
            })
        if odom_base is not None:
            row.update({
                'robot_odom_x': f(odom_base['x']),
                'robot_odom_y': f(odom_base['y']),
                'robot_odom_yaw_deg': f(math.degrees(odom_base['yaw'])),
            })
        if self.current_point is not None:
            row.update(dict(zip(
                ['target_odom_x', 'target_odom_y', 'target_odom_z'],
                [f(v) for v in self.current_point])))
        if status != 'NO_TARGET' and self.current_approach is not None:
            row['approach_odom_x'] = f(self.current_approach[0])
            row['approach_odom_y'] = f(self.current_approach[1])
            row['robot_to_approach_m'] = f(robot_distance)
        if self.current_goal is not None:
            gx, gy, gyaw = self.current_goal
            row.update({'goal_odom_x': f(gx), 'goal_odom_y': f(gy),
                        'goal_odom_yaw_deg': f(math.degrees(gyaw))})
        try:
            new = not os.path.isfile(self.episode_log_file)
            os.makedirs(os.path.dirname(self.episode_log_file) or '.',
                        exist_ok=True)
            with open(self.episode_log_file, 'a', newline='',
                      encoding='utf-8') as fh:
                writer = csv.DictWriter(fh, fieldnames=self.LOG_FIELDS)
                if new:
                    writer.writeheader()
                writer.writerow(row)
        except OSError as error:
            self.get_logger().error(f'No se pudo escribir episode_log: {error}')

    def publish_current(self):
        now_wall = time.monotonic()
        if now_wall - self.last_publish_wall < self.publish_period_s:
            return
        self.last_publish_wall = now_wall

        stamp = self.get_clock().now().to_msg()

        point = PointStamped()
        point.header.frame_id = self.target_frame
        point.header.stamp = stamp
        point.point.x, point.point.y, point.point.z = self.current_point
        self.point_publisher.publish(point)

        if self.current_goal is None:
            return

        gx, gy, gyaw = self.current_goal
        goal = PoseStamped()
        goal.header.frame_id = self.target_frame
        goal.header.stamp = stamp
        goal.pose.position.x = gx
        goal.pose.position.y = gy
        goal.pose.position.z = 0.0
        goal.pose.orientation.x = 0.0
        goal.pose.orientation.y = 0.0
        goal.pose.orientation.z = math.sin(gyaw / 2.0)
        goal.pose.orientation.w = math.cos(gyaw / 2.0)
        self.goal_publisher.publish(goal)


def main(args=None):
    rclpy.init(args=args)
    node = VlmapsGoalProvider()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
