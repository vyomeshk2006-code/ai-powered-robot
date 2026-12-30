import cv2
import sys
import time


class Camera:

    def __init__(self, camera_index=0, width=640, height=480):

        backend = (
            cv2.CAP_DSHOW
            if sys.platform == "win32"
            else cv2.CAP_ANY
        )

        self.camera = cv2.VideoCapture(camera_index, backend)

        if not self.camera.isOpened():
            self.camera.release()
            raise RuntimeError("Unable to open camera.")

        self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, height)

        time.sleep(2)

        for _ in range(10):
            self.camera.read()

    def capture_frame(self):

        success, frame = self.camera.read()

        if not success or frame is None:
            raise RuntimeError("Unable to capture camera frame.")

        return frame

    def release(self):
        self.camera.release()