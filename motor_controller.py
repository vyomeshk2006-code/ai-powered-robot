class MockMotorController:

    def __init__(self):
        self.left_speed = 0.0
        self.right_speed = 0.0

    def set_speed(self, left, right):
        if not (-1.0 <= left <= 1.0 and -1.0 <= right <= 1.0):
            raise ValueError("Motor speed must be between -1 and 1")

        self.left_speed = left
        self.right_speed = right

        print(f"Left motor speed: {self.left_speed}")
        print(f"Right motor speed: {self.right_speed}")

    def forward(self, speed=0.5):
        self.set_speed(speed, speed)

    def backward(self, speed=0.5):
        self.set_speed(-speed, -speed)

    def left(self, speed=0.5):
        self.set_speed(-speed, speed)

    def right(self, speed=0.5):
        self.set_speed(speed, -speed)

    def stop(self):
        self.set_speed(0.0, 0.0)

if __name__ == "__main__":
    motor = MockMotorController()

    print("\nMoving forward:")
    motor.forward()

    print("\nMoving backward:")
    motor.backward()

    print("\nTurning left:")
    motor.left()

    print("\nTurning right:")
    motor.right()

    print("\nStopping:")
    motor.stop()