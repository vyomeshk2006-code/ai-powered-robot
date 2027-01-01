import pytest
from threading import Event
from motor_controller import MockMotorController
from safety import MockDistanceSensor, Reading, Safety, Status


@pytest.fixture
def guard():
    s = Safety(MockMotorController(), clock=lambda: 10)
    yield s
    s.stop()


@pytest.mark.parametrize(
    "reading",
    [
        None,
        *[Reading(x, 10) for x in (None, False, 0, -1, float("nan"), float("inf"))],
        Reading(50, 9),
        Reading(50, 11),
        Reading(50, float("nan")),
    ],
)
def test_failure(guard, reading):
    guard.motor.forward()
    assert (
        guard.execute("forward", {"front": MockDistanceSensor(reading).read()})
        == Status.FAILURE
    )
    assert guard.motor.left_speed == guard.motor.right_speed == 0


@pytest.mark.parametrize(
    "action,key",
    [("forward", "front"), ("left", "left"), ("right", "right"), ("search", "right")],
)
def test_clear_and_block(guard, action, key):
    assert guard.execute(action, {key: Reading(31, 10)}) == Status.NORMAL
    assert guard.motor.left_speed
    for d in (30, 10):
        assert guard.execute(action, {key: Reading(d, 10)}) == Status.BLOCKED
        assert guard.motor.left_speed == guard.motor.right_speed == 0


def test_latch(guard):
    data = {"front": Reading(50, 10)}
    for action in ("backward", "left", "right", "unknown"):
        assert guard.execute(action, data) == Status.FAILURE
    guard.execute("forward", data)
    guard.emergency_stop()
    assert guard.execute("forward", data) == Status.EMERGENCY
    assert guard.motor.left_speed == 0
    guard.reset()
    assert guard.motor.left_speed == 0
    assert guard.execute("forward", {}) == Status.FAILURE
    assert guard.execute("forward", data) == Status.NORMAL


def test_expiry():
    stopped = Event()
    motor = MockMotorController()
    motor.stop = stopped.set
    s = Safety(motor, max_age=0.03, clock=lambda: 10)
    assert s.execute("forward", {"front": Reading(60, 10)}) == Status.NORMAL
    assert stopped.wait(1)
