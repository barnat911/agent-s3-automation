import pyautogui, io, os
from dotenv import load_dotenv
load_dotenv()

from gui_agents.s3.agents.agent_s import AgentS3
from gui_agents.s3.agents.grounding import OSWorldACI

platform = "windows"
width, height = pyautogui.size()

engine_params = {
    "engine_type": "openai",
    "model": "gpt-5.6-sol",
    "temperature": 1.0,
}
engine_params_for_grounding = {
    "engine_type": "openai",
    "model": "gpt-5.6-sol",
    "temperature": 1.0,
    "grounding_width": width,
    "grounding_height": height,
}

grounding_agent = OSWorldACI(
    env=None,
    platform=platform,
    engine_params_for_generation=engine_params,
    engine_params_for_grounding=engine_params_for_grounding,
    width=width,
    height=height,
)

agent = AgentS3(engine_params, grounding_agent, platform=platform)
instruction = "open chrome and search for cat go to image and save the first image in folder called cat you will create in desktop"

for step in range(40):
    screenshot = pyautogui.screenshot()
    buf = io.BytesIO()
    screenshot.save(buf, format="PNG")

    info, action = agent.predict(
        instruction=instruction,
        observation={"screenshot": buf.getvalue()},
    )

    if not action:
        print("Task appears complete.")
        break

    exec(action[0])
