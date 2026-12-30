from dataclasses import dataclass

from ultralytics import YOLOE


@dataclass
class TargetDetection:

    label: str
    confidence: float
    x1: float
    y1: float
    x2: float
    y2: float

    @property
    def center_x(self):

        return (self.x1 + self.x2) / 2

    @property
    def center_y(self):

        return (self.y1 + self.y2) / 2


class YOLOETargetDetector:

    def __init__(self, target, confidence=0.25):

        self.target = target.strip().lower()
        self.confidence = confidence

        if not self.target:
            raise ValueError("A navigation target is required.")

        self.model = YOLOE("yoloe-11s-seg.pt")

        classes = [self.target]

        self.model.set_classes(
            classes,
            self.model.get_text_pe(classes),
        )

    def detect_objects(self, frame):

        results = self.model.predict(
            source=frame,
            conf=self.confidence,
            imgsz=640,
            verbose=False,
        )

        detections = []

        for result in results:

            for box in result.boxes:

                x1, y1, x2, y2 = box.xyxy[0].tolist()

                class_id = int(box.cls.item())

                detections.append(
                    TargetDetection(
                        label=result.names[class_id],
                        confidence=float(box.conf.item()),
                        x1=x1,
                        y1=y1,
                        x2=x2,
                        y2=y2,
                    )
                )

        return detections

    def find_target(self, detections, target):

        target = target.strip().lower()

        matches = [
            detection
            for detection in detections
            if detection.label.lower() == target
        ]

        if not matches:
            return None

        return max(
            matches,
            key=lambda detection: detection.confidence,
        )