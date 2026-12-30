import os
import time
import tempfile
import wave

from getpass import getpass
from typing import Literal

import sounddevice as sd

from openai import OpenAI
from pydantic import BaseModel
from dotenv import load_dotenv

from motor_controller import MockMotorController
from navigation import Navigator


motor = MockMotorController()
navigator = Navigator()

RECORD_SECONDS = 10
SAMPLE_RATE = 16000
MOVEMENT_SECONDS = 1.0


class RobotDecision(BaseModel):

    action: Literal[
        "forward",
        "backward",
        "left",
        "right",
        "stop",
        "navigate_to_object",
        "describe_scene",
        "explore",
        "conversation",
        "none",
    ]

    target: str | None
    reply: str


# Motor control functions.

def move_forward():
    motor.forward()


def move_backward():
    motor.backward()


def turn_left():
    motor.left()


def turn_right():
    motor.right()


def stop_robot():
    motor.stop()


# Record the user's voice.

def record_audio(file_path):

    print(f"\nListening for {RECORD_SECONDS} seconds. Speak now!")

    recording = sd.rec(
        int(RECORD_SECONDS * SAMPLE_RATE),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="int16",
    )

    sd.wait()

    with wave.open(file_path, "wb") as audio_file:

        audio_file.setnchannels(1)
        audio_file.setsampwidth(2)
        audio_file.setframerate(SAMPLE_RATE)
        audio_file.writeframes(recording.tobytes())

    print("Recording complete.")


# Convert audio into text.

def transcribe_audio(client, file_path):

    with open(file_path, "rb") as audio_file:

        transcript = client.audio.transcriptions.create(
            model="gpt-transcribe",
            file=audio_file,
        )

    return transcript.text.strip()


# Understand the user's objective.

def interpret_command(client, spoken_text):

    response = client.responses.parse(
        model="gpt-6-luna",
        input=[
            {
                "role": "system",
                "content": (
                    "You are the intelligence of an autonomous robot. "
                    "The robot is addressed as Hey Robot. "

                    "Interpret the user's request and select an action. "

                    "Use forward, backward, left, or right "
                    "for direct movement commands. "

                    "Use navigate_to_object when the user asks "
                    "you to find or move toward an object. "
                    "Set target to the name of that object. "
                    "Preserve relevant descriptions such as color "
                    "and appearance in the target. "

                    "Use describe_scene when the user asks "
                    "what you can see. "

                    "Use explore when asked to explore "
                    "the surroundings. "

                    "Use stop when asked to stop moving. "
                    "Prioritize explicit requests to stop. "

                    "Use conversation for general questions "
                    "and conversations. "

                    "Use none for unclear or ambiguous instructions. "
                    "If the request is unclear, ask a short "
                    "clarification question. "
                    "Never guess a navigation target. "

                    "Set target to null unless navigating to an object. "

                    "Give a short natural reply. "

                    "Do not claim that a physical task has already "
                    "been completed. "

                    "Do not invent observations about the surroundings."
                ),
            },
            {
                "role": "user",
                "content": spoken_text,
            },
        ],
        text_format=RobotDecision,
    )

    decision = response.output_parsed

    if decision is None:
        return None

    if decision.action == "navigate_to_object":

        if not decision.target or not decision.target.strip():

            return RobotDecision(
                action="none",
                target=None,
                reply="Which object should I move towards?",
            )

        decision.target = decision.target.strip()

    else:

        decision.target = None

    return decision


# Execute the selected action.

def run_action(client, decision):

    action = decision.action

    movement_actions = {
        "forward": move_forward,
        "backward": move_backward,
        "left": turn_left,
        "right": turn_right,
    }

    if action in movement_actions:

        if not isinstance(motor, MockMotorController):
            raise RuntimeError(
                "Direct movement currently requires simulated motors."
            )

        try:

            movement_actions[action]()

            time.sleep(MOVEMENT_SECONDS)

        finally:

            stop_robot()

    elif action == "stop":

        stop_robot()

    elif action == "navigate_to_object":

        from visual_navigation import navigate_to_target

        print(f"Navigation target: {decision.target}")

        navigate_to_target(
            decision.target,
            motor,
            navigator,
        )

    elif action == "describe_scene":

        from scene_description import describe_scene

        description = describe_scene(client)

        print(f"Robot: {description}")

    elif action == "explore":

        print("Autonomous exploration is not implemented yet.")

    elif action == "conversation":

        print("Conversation response generated.")

    else:

        print("Waiting for a clear instruction.")


# Main application.

def main():

    load_dotenv()

    api_key = os.environ.get("OPENAI_API_KEY")

    if not api_key:

        api_key = getpass(
            "Enter your OpenAI API key: "
        ).strip()

    if not api_key:

        print("No API key provided. Program ended.")
        return

    client = OpenAI(
        api_key=api_key,
        timeout=30.0,
    )

    print("Hey Robot - Autonomous AI Robot")
    print("Development mode: wheel movements are simulated.")

    try:

        while True:

            choice = input(
                "\nPress Enter to record, or type quit to end: "
            ).strip().lower()

            if choice == "quit":
                break

            try:

                with tempfile.TemporaryDirectory() as temp_dir:

                    audio_path = os.path.join(
                        temp_dir,
                        "command.wav",
                    )

                    record_audio(audio_path)

                    spoken_text = transcribe_audio(
                        client,
                        audio_path,
                    )

                print(f"\nYou said: {spoken_text}")

                if not spoken_text:

                    print("I didn't catch that. Please try again.")
                    continue

                decision = interpret_command(
                    client,
                    spoken_text,
                )

                if decision is None:

                    print("I couldn't determine an action.")
                    continue

                print(f"Selected action: {decision.action}")

                if decision.target:

                    print(f"Target object: {decision.target}")

                print(f"Robot: {decision.reply}")

                run_action(client, decision)

            except Exception as error:

                print(f"Something went wrong: {error}")

            finally:

                stop_robot()

    except KeyboardInterrupt:

        print("\nStopping the program.")

    finally:

        stop_robot()

        print("Program ended.")


if __name__ == "__main__":

    main()
