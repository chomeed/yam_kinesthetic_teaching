"""Tests against a simulated motor; no hardware is touched."""
import pytest

import gripper as g


class FakeMotor:
    def __init__(self, pos=0):
        self.reg = {g.MODE: 3, g.TORQUE: 0, g.CURRENT: -90, g.POSITION: pos}
        self.goals, self.lost, self.closed = [], False, False

    def read(self, item):
        if self.lost:
            raise g.MotorError("lost")
        return self.reg[item]

    def write(self, item, value):
        assert item != g.MODE or not self.reg[g.TORQUE], "mode is locked while torque is on"
        if item == g.TORQUE and value:
            assert self.reg[g.GOAL_CURRENT] and self.reg[g.PROFILE_VEL], "limits come first"
        if item == g.GOAL_POS:
            self.goals.append(value)
        self.reg[item] = value

    def read_current_and_position(self):
        return self.read(g.CURRENT), self.read(g.POSITION)

    def torque_off(self):
        self.reg[g.TORQUE] = 0
        return True

    def close(self):
        self.closed = True


def test_hold_and_cleanup():
    m = FakeMotor(1000)
    with g.Gripper(motor=m, poses={"home": 1000, "closed": 2000}) as grip:
        assert m.reg[g.TORQUE] == 1 and m.reg[g.GOAL_CURRENT] == g.STRENGTH and m.goals == [1000]
        for pos, want in ((1500, 0.5), (2000, 1), (2300, 1), (900, 0)):
            m.reg[g.POSITION] = pos
            assert grip.value() == want and grip.current == 90
    assert m.reg[g.TORQUE] == 0 and m.reg[g.MODE] == 3 and m.reg[g.WATCHDOG] == 0 and m.closed


@pytest.mark.parametrize("home,closed", [(1000, 2000), (2000, 1000), (3900, 4500), (-200, 3000)])
@pytest.mark.parametrize("turns", [-2, 0, 1])
@pytest.mark.parametrize("frac", [0, 0.5, 1])
def test_any_direction_and_turn(home, closed, turns, frac):
    m = FakeMotor(round(home + frac * (closed - home)) + turns * g.TURN)
    with g.Gripper(motor=m, poses={"home": home, "closed": closed}) as grip:
        assert m.goals == [home + turns * g.TURN]
        assert grip.value() == pytest.approx(frac, abs=0.001)


def test_refuses_far_outside_range():
    m = FakeMotor(3500)
    with pytest.raises(g.MotorError, match="outside"):
        g.Gripper(motor=m, poses={"home": 1000, "closed": 1500}).__enter__()
    assert not m.goals and not m.reg[g.TORQUE] and m.closed


def test_rides_out_glitch_then_goes_limp():
    m = FakeMotor(1000)
    with pytest.raises(g.MotorError, match="lost"):
        with g.Gripper(motor=m, poses={"home": 1000, "closed": 2000}) as grip:
            m.lost = True
            assert [grip.value() for _ in range(4)] == [0] * 4
            grip.value()
    assert m.reg[g.TORQUE] == 0


def test_setup_and_single_poses(tmp_path):
    f, m, spots = tmp_path / "c.json", FakeMotor(), iter([1000, 3500])
    g.setup(m, f, lambda _: m.reg.update({g.POSITION: next(spots)}))
    assert g.load_poses(f) == {"home": 1000, "closed": 3500}
    m.reg[g.POSITION] = 2500 + g.TURN  # turn count changed since setup
    g.set_pose(m, "closed", f)
    assert g.load_poses(f) == {"home": 1000, "closed": 2500}
    m.reg[g.POSITION] = 2499
    with pytest.raises(g.MotorError, match="apart"):  # a bad pose keeps the old ones
        g.set_pose(m, "home", f)
    assert g.load_poses(f) == {"home": 1000, "closed": 2500}


def test_unpacks_current_and_position():
    m = g.Motor.__new__(g.Motor)
    for want in ((-120, -5), (250, 494), (-1, 70000)):
        raw = want[0].to_bytes(2, "little", signed=True) + b"\xff" * 4 \
            + want[1].to_bytes(4, "little", signed=True)
        m.read = lambda item: int.from_bytes(raw, "little", signed=True)
        assert m.read_current_and_position() == want


def test_releases_only_after_asking():
    m, asked = FakeMotor(), []
    m.reg[g.TORQUE] = 1
    g.let_go(m, lambda _: asked.append(m.reg[g.TORQUE]))
    assert asked == [1] and m.reg[g.TORQUE] == 0


def test_closing_the_window_goes_limp():
    m, seen = FakeMotor(1000), []
    g.hold(g.Gripper(motor=m, poses={"home": 1000, "closed": 2000}),
           lambda v: seen.append(v) or len(seen) < 3)
    assert seen == [0, 0, 0] and m.reg[g.TORQUE] == 0 and m.closed


def test_sim_gripper_opens_at_0_and_closes_at_1():
    from sim import YAM, Sim

    if not (YAM / "yam.urdf").exists():
        pytest.skip("run ./get_yam.sh first")
    s = Sim()

    def fingertip_y(name):
        geom = s.model.body(name).geomadr[0]
        mesh = s.model.geom_dataid[geom]
        start = s.model.mesh_vertadr[mesh]
        verts = s.model.mesh_vert[start:start + s.model.mesh_vertnum[mesh]]
        world = verts @ s.data.geom_xmat[geom].reshape(3, 3).T + s.data.geom_xpos[geom]
        return world[world[:, 0] > world[:, 0].max() - 0.005, 1].mean()

    def gap(value):
        s.pose(value)
        return fingertip_y("tip_left") - fingertip_y("tip_right")

    gaps = [abs(gap(v)) for v in (0, 0.5, 1)]
    assert gaps[0] > gaps[1] > gaps[2] and gaps[2] < 0.01 and gaps[0] > 0.08, gaps
