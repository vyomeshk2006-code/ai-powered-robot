import time

from vision import Camera
from target_detector import YOLOETargetDetector
from navigation import Navigator, NavigationObservation
from motor_controller import MockMotorController


def observe_target(camera, detector, target, distance_cm):

    frame = camera.capture_frame()

    detections = detector.detect_objects(frame)

    target_detection = detector.find_target(
        detections,
        target,
    )

    frame_width = frame.shape[1]

    return NavigationObservation(
        target_found=target_detection is not None,
        target_center_x=(
            target_detection.center_x
            if target_detection is not None
            else None
        ),
        frame_width=frame_width,
        distance_cm=distance_cm,
    )


def generate_observations(
    camera,
    detector,
    target,
    timeout=30,
):

    start_time = time.monotonic()

    while time.monotonic() - start_time < timeout:

        observation = observe_target(
            camera,
            detector,
            target,
            distance_cm=100,  # Simulated distance
        )

        if time.monotonic() - start_time >= timeout:
            break

        yield observation

    print("Navigation test timed out.")


def navigate_to_target(target, motor, navigator):

    if not isinstance(motor, MockMotorController):
        raise RuntimeError(
            "Visual navigation currently requires simulated motors."
        )

    if not target or not target.strip():
        raise ValueError(
            "A navigation target is required."
        )

    target = target.strip().lower()

    camera = None

    try:

        motor.stop()

        detector = YOLOETargetDetector(target)

        camera = Camera()

        observations = generate_observations(
            camera,
            detector,
            target,
        )

        navigator.navigate(
            motor,
            observations,
        )

    finally:

        try:
            motor.stop()

        finally:

            if camera is not None:
                camera.release()


if __name__ == "__main__":

    motor = MockMotorController()

    navigator = Navigator()

    target = input(
        "Enter target object: "
    ).strip().lower()

    try:

        navigate_to_target(
            target,
            motor,
            navigator,
        )

    except KeyboardInterrupt:

        print("\nNavigation cancelled.")
