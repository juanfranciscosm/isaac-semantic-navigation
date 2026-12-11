import math
import os
import random
import sys

sys.path.insert(
    0, os.path.join(os.path.dirname(__file__), '..'))

from vlmaps_goal_provider import frames  # noqa: E402


def runner_target_odom_to_world(world_odom, x, y, z):
    # Verbatim copy of EvaluationRunner.target_odom_to_world.
    c = math.cos(world_odom['yaw'])
    s = math.sin(world_odom['yaw'])
    return (
        world_odom['x'] + c * x - s * y,
        world_odom['y'] + s * x + c * y,
        world_odom['z'] + z,
    )


def runner_world_odom(world_base, odom_base):
    # Verbatim copy of the final part of capture_world_odom_transform.
    yaw = math.atan2(
        math.sin(world_base['yaw'] - odom_base['yaw']),
        math.cos(world_base['yaw'] - odom_base['yaw']))
    c = math.cos(yaw)
    s = math.sin(yaw)
    return {
        'x': world_base['x'] - (c * odom_base['x'] - s * odom_base['y']),
        'y': world_base['y'] - (s * odom_base['x'] + c * odom_base['y']),
        'z': world_base['z'] - odom_base['z'],
        'yaw': yaw,
    }


def close(a, b, tol=1e-9):
    return all(abs(u - v) <= tol for u, v in zip(a, b))


def random_pose(rng):
    return {
        'x': rng.uniform(-20, 20),
        'y': rng.uniform(-20, 20),
        'z': rng.uniform(-1, 1),
        'yaw': rng.uniform(-math.pi, math.pi),
    }


def test_world_from_odom_matches_runner():
    rng = random.Random(0)
    for _ in range(200):
        wb = random_pose(rng)
        ob = random_pose(rng)
        mine = frames.world_from_odom(wb, ob)
        ref = runner_world_odom(wb, ob)
        assert close(
            (mine['x'], mine['y'], mine['z'], mine['yaw']),
            (ref['x'], ref['y'], ref['z'], ref['yaw']))


def test_apply_point_matches_runner():
    rng = random.Random(1)
    for _ in range(200):
        t = random_pose(rng)
        p = (rng.uniform(-10, 10), rng.uniform(-10, 10), rng.uniform(0, 2))
        assert close(frames.apply_point(t, *p),
                     runner_target_odom_to_world(t, *p))


def test_inverse_and_compose():
    rng = random.Random(2)
    for _ in range(200):
        a = random_pose(rng)
        b = random_pose(rng)
        ident = frames.compose(a, frames.inverse(a))
        assert close((ident['x'], ident['y'], ident['z'],
                      math.sin(ident['yaw'])), (0, 0, 0, 0))
        p = (rng.uniform(-5, 5), rng.uniform(-5, 5), rng.uniform(-1, 1))
        direct = frames.apply_point(frames.compose(a, b), *p)
        chained = frames.apply_point(a, *frames.apply_point(b, *p))
        assert close(direct, chained)


def test_eval_from_map_roundtrip_world_point():
    """
    The world point the runner reconstructs from the provider output equals
    the world point of the VLMaps target, whatever the two odom frames are.
    """
    rng = random.Random(3)
    for _ in range(200):
        world_from_map = random_pose(rng)
        world_from_eval = random_pose(rng)
        p_map = (rng.uniform(-10, 10), rng.uniform(-10, 10), 0.5)

        eval_from_map = frames.compose(
            frames.inverse(world_from_eval), world_from_map)
        p_eval = frames.apply_point(eval_from_map, *p_map)

        runner_world = runner_target_odom_to_world(world_from_eval, *p_eval)
        true_world = frames.apply_point(world_from_map, *p_map)
        assert close(runner_world, true_world, 1e-8)


def test_boxes_i0_p1_clipseg_row():
    """
    boxes_I0 P1 (benchmark_clipseg_results.csv): target odom
    (10.6589, -1.6996, 0.4128) -> world (-9.115, 10.205, 0.476).
    With World<-odom equal to the P1 start pose (z offset unknown) the
    planar reconstruction matches within 1 cm (odom->base_link is not
    exactly zero after the settle).
    """
    p1 = {
        'x': 0.5495584607124329,
        'y': 5.392505645751953,
        'z': 0.0,
        'yaw': frames.quaternion_to_yaw(
            2.9802322387695312e-08, -3.632158041000366e-08,
            0.9884781837463379, 0.15136371552944183),
    }
    wx, wy, _ = frames.apply_point(
        p1, 10.658949569043747, -1.6996217514950873, 0.0)
    assert abs(wx - (-9.115)) < 1e-2
    assert abs(wy - 10.205) < 1e-2


def test_median_transform_wraps_yaw():
    ts = [frames.make_transform(0, 0, 0, math.pi - 0.01),
          frames.make_transform(0, 0, 0, -math.pi + 0.01),
          frames.make_transform(0, 0, 0, math.pi)]
    m = frames.median_transform(ts)
    assert abs(abs(m['yaw']) - math.pi) < 0.02


def test_standoff_goal_matches_localizer_rule():
    # Far: goal 0.8 m before the target, facing it.
    goal = frames.standoff_goal((0.0, 0.0), (3.0, 4.0), 0.8)
    assert abs(goal[0] - (3.0 - 0.8 * 0.6)) < 1e-9
    assert abs(goal[1] - (4.0 - 0.8 * 0.8)) < 1e-9
    assert abs(goal[2] - math.atan2(4.0, 3.0)) < 1e-9
    # Boundary: distance == standoff + 0.05 -> no goal (<= in localizer).
    assert frames.standoff_goal((0.0, 0.0), (0.85, 0.0), 0.8) is None
    assert frames.standoff_goal((0.0, 0.0), (0.86, 0.0), 0.8) is not None


def test_nearest_transformed_point():
    # Square object of cells around (5, 0); robot at origin, identity.
    pts = [(x / 10.0, y / 10.0) for x in range(45, 56) for y in range(-5, 6)]
    x, y, d = frames.nearest_transformed_point(
        frames.identity(), pts, (0.0, 0.0))
    assert abs(x - 4.5) < 1e-9 and abs(y) < 1e-9 and abs(d - 4.5) < 1e-9
    # Rotated 90 deg and shifted: object around (1, 5) seen from (1, 0).
    t = frames.make_transform(1.0, 0.0, 0.0, math.pi / 2)
    x, y, d = frames.nearest_transformed_point(t, pts, (1.0, 0.0))
    assert abs(x - 1.0) < 1e-9 and abs(y - 4.5) < 1e-9
    goal = frames.standoff_goal((1.0, 0.0), (x, y), 0.8)
    assert abs(goal[0] - 1.0) < 1e-9 and abs(goal[1] - 3.7) < 1e-9
    assert abs(goal[2] - math.pi / 2) < 1e-9
