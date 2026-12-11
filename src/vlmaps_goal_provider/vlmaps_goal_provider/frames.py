"""
Planar (SE(2) + z offset) frame utilities shared by the VLMaps goal
provider and the benchmark orchestrator.

Conventions
-----------
A transform ``T = {'x', 'y', 'z', 'yaw'}`` named ``A<-B`` maps a point
expressed in frame B into frame A:

    p_A = R(yaw) * p_B[:2] + (x, y),   z_A = z_B + z

``world_from_odom`` reproduces exactly the computation of
``EvaluationRunner.capture_world_odom_transform``: given the pose of
base_link in Isaac World and the pose of base_link in odom, it returns
World<-odom.

This module has no ROS dependency so that it can also be imported by the
host-side orchestrator (plain Python, outside the ROS container).
"""

import math


def normalize_angle(angle):
    return math.atan2(math.sin(angle), math.cos(angle))


def quaternion_to_yaw(qx, qy, qz, qw):
    # Same formula as EvaluationRunner.quaternion_to_yaw.
    siny_cosp = 2.0 * (qw * qz + qx * qy)
    cosy_cosp = 1.0 - 2.0 * (qy * qy + qz * qz)
    return math.atan2(siny_cosp, cosy_cosp)


def make_transform(x, y, z, yaw):
    return {
        'x': float(x),
        'y': float(y),
        'z': float(z),
        'yaw': normalize_angle(float(yaw)),
    }


def identity():
    return make_transform(0.0, 0.0, 0.0, 0.0)


def world_from_odom(world_base, odom_base):
    """
    World<-odom from base_link expressed in both frames.

    world_base, odom_base: dicts with x, y, z, yaw.
    """
    yaw = normalize_angle(world_base['yaw'] - odom_base['yaw'])
    c = math.cos(yaw)
    s = math.sin(yaw)

    x = world_base['x'] - (c * odom_base['x'] - s * odom_base['y'])
    y = world_base['y'] - (s * odom_base['x'] + c * odom_base['y'])
    z = world_base['z'] - odom_base['z']

    return make_transform(x, y, z, yaw)


def compose(a_from_b, b_from_c):
    """A<-C = (A<-B) o (B<-C)."""
    c = math.cos(a_from_b['yaw'])
    s = math.sin(a_from_b['yaw'])

    x = a_from_b['x'] + c * b_from_c['x'] - s * b_from_c['y']
    y = a_from_b['y'] + s * b_from_c['x'] + c * b_from_c['y']
    z = a_from_b['z'] + b_from_c['z']
    yaw = a_from_b['yaw'] + b_from_c['yaw']

    return make_transform(x, y, z, yaw)


def inverse(a_from_b):
    """B<-A."""
    c = math.cos(a_from_b['yaw'])
    s = math.sin(a_from_b['yaw'])

    x = -(c * a_from_b['x'] + s * a_from_b['y'])
    y = -(-s * a_from_b['x'] + c * a_from_b['y'])

    return make_transform(x, y, -a_from_b['z'], -a_from_b['yaw'])


def apply_point(a_from_b, x, y, z):
    c = math.cos(a_from_b['yaw'])
    s = math.sin(a_from_b['yaw'])

    return (
        a_from_b['x'] + c * x - s * y,
        a_from_b['y'] + s * x + c * y,
        a_from_b['z'] + z,
    )


def apply_pose2d(a_from_b, x, y, yaw):
    px, py, _ = apply_point(a_from_b, x, y, 0.0)
    return px, py, normalize_angle(yaw + a_from_b['yaw'])


def transform_difference(t1, t2):
    """Planar translation (m) and absolute yaw (rad) difference."""
    return (
        math.hypot(t1['x'] - t2['x'], t1['y'] - t2['y']),
        abs(normalize_angle(t1['yaw'] - t2['yaw'])),
    )


def median_transform(transforms):
    """Component-wise median (yaw unwrapped around the first sample)."""
    if not transforms:
        raise ValueError('empty transform list')

    def median(values):
        ordered = sorted(values)
        n = len(ordered)
        mid = n // 2
        if n % 2:
            return ordered[mid]
        return 0.5 * (ordered[mid - 1] + ordered[mid])

    ref = transforms[0]['yaw']
    yaws = [ref + normalize_angle(t['yaw'] - ref) for t in transforms]

    return make_transform(
        median([t['x'] for t in transforms]),
        median([t['y'] for t in transforms]),
        median([t['z'] for t in transforms]),
        median(yaws),
    )


def standoff_goal(robot_xy, target_xy, standoff_m, margin_m=0.05):
    """
    Goal before the target, same formula as semantic_localizer:
    goal = target - standoff * (target - robot) / |target - robot|,
    yaw looking from the goal to the target. Returns None when the robot
    is already within standoff + margin of the target (semantic_localizer
    then publishes the point but no goal).
    """
    dx = float(target_xy[0]) - float(robot_xy[0])
    dy = float(target_xy[1]) - float(robot_xy[1])
    distance = math.hypot(dx, dy)
    if distance <= standoff_m + margin_m:
        return None
    gx = float(target_xy[0]) - standoff_m * dx / distance
    gy = float(target_xy[1]) - standoff_m * dy / distance
    return gx, gy, math.atan2(float(target_xy[1]) - gy,
                              float(target_xy[0]) - gx)


def nearest_transformed_point(transform, points_xy, robot_xy):
    """
    Point of `points_xy` (2D, source frame) closest to `robot_xy` (target
    frame) after applying `transform` (target <- source). Returns
    (x, y, distance) in the target frame.
    """
    c = math.cos(transform['yaw'])
    s = math.sin(transform['yaw'])
    best = None
    for px, py in points_xy:
        x = transform['x'] + c * px - s * py
        y = transform['y'] + s * px + c * py
        d = math.hypot(x - robot_xy[0], y - robot_xy[1])
        if best is None or d < best[2]:
            best = (x, y, d)
    if best is None:
        raise ValueError('empty point set')
    return best
