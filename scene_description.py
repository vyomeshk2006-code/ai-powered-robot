import base64

import cv2
from openai import OpenAI
from dotenv import load_dotenv

from vision import Camera


def describe_scene(client):

    camera = Camera()

    try:
        frame = camera.capture_frame()

    finally:
        camera.release()

    success, buffer = cv2.imencode(".jpg", frame)

    if not success:
        raise RuntimeError("Unable to encode camera frame.")

    encoded_image = base64.b64encode(
        buffer.tobytes()
    ).decode("utf-8")

    response = client.responses.create(
        model="gpt-6-luna",
        reasoning={"effort": "none"},
        max_output_tokens=250,
        store=False,
        input=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "input_text",
                        "text": (
                            "You are an interactive AI robot. "
                            "Describe what you can see in this image. "
                            "Identify visible objects, their quantities, "
                            "colors and approximate positions when clear. "
                            "Do not invent objects or guess uncertain details. "
                            "Do not read out sensitive personal information. "
                            "Respond naturally and concisely."
                        ),
                    },
                    {
                        "type": "input_image",
                        "image_url": (
                            f"data:image/jpeg;base64,{encoded_image}"
                        ),
                        "detail": "high",
                    },
                ],
            }
        ],
    )

    return response.output_text.strip()


if __name__ == "__main__":

    load_dotenv()

    client = OpenAI(timeout=30.0)

    print(describe_scene(client))