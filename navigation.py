from typing import Literal
from dataclasses import dataclass
from motor_controller import MockMotorController


@dataclass
class NavigationObservation:
    target_found: bool
    target_center_x: float | None
    frame_width: int
    distance_cm: float | None


NavigationAction = Literal[
    "search",
    "left",
    "right",
    "forward",
    "stop",
]


class Navigator:

    def __init__(self, stop_distance_cm=30):
        self.stop_distance_cm = stop_distance_cm

    def decide_movement(
        self,
        observation: NavigationObservation
    ) -> NavigationAction:

        distance = observation.distance_cm

        # Stop if distance information is unavailable.
        if distance is None or not (0 < distance < float("inf")):
            return "stop"

        # Stop if an obstacle is too close.
        if distance <= self.stop_distance_cm:
            return "stop"

        # Search if the target is not visible.
        if not observation.target_found:
            return "search"

        # Validate the target position.
        if observation.frame_width <= 0:
            return "stop"

        if observation.target_center_x is None:
            return "stop"

        if not (
            0 <= observation.target_center_x
            <= observation.frame_width
        ):
            return "stop"

        # Divide the image into three regions.
        left_boundary = observation.frame_width / 3
        right_boundary = observation.frame_width * 2 / 3

        if observation.target_center_x < left_boundary:
            return "left"

        elif observation.target_center_x > right_boundary:
            return "right"

        else:
            return "forward"

    
    def execute_movement(self, motor, action):

        if action == "search":
            motor.right(0.3)

        elif action == "left":
            motor.left(0.3)

        elif action == "right":
            motor.right(0.3)

        elif action == "forward":
            motor.forward(0.4)

        elif action == "stop":
            motor.stop()

        else:
            motor.stop()


    def navigate(self, motor, observations):

        print("Navigation started.")

        try:
            for observation in observations:

                action = self.decide_movement(observation)

                print(f"\nObservation: {observation}")
                print(f"Navigation decision: {action}")

                self.execute_movement(motor, action)

                if action == "stop":
                    print("Navigation stopped.")
                    return

            print("No more observations available.")

        finally:
            motor.stop()



if __name__ == "__main__":

    motor = MockMotorController()
    navigator = Navigator()

    observations = [
        NavigationObservation(False, None, 640, 150),
        NavigationObservation(False, None, 640, 140),
        NavigationObservation(True, 100, 640, 120),
        NavigationObservation(True, 320, 640, 100),
        NavigationObservation(True, 330, 640, 70),
        NavigationObservation(True, 315, 640, 45),
        NavigationObservation(True, 320, 640, 25),
    ]

    navigator.navigate(motor, observations)
