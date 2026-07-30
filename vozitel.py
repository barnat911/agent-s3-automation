import pyautogui, io, os, time
from dotenv import load_dotenv
load_dotenv()

from gui_agents.s3.agents.agent_s import AgentS3
from gui_agents.s3.agents.grounding import OSWorldACI

VOZITEL_USER = os.getenv("VOZITEL_USER")
VOZITEL_PASS = os.getenv("VOZITEL_PASS")

LOGIN_URL = "https://apps11.vozitel.com/tabs/login#login"
TARGET_URL = "https://apps11.vozitel.com/logged/index#seccion/callcenter/infllamadasagente/page/0/init/init"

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

instruction = (
    f"Open Google Chrome and navigate to {LOGIN_URL}. "

    f"If a login form is visible, enter the username '{VOZITEL_USER}' and password '{VOZITEL_PASS}' "
    f"and log in. If the website is already logged in, skip the login step. "

    f"If a 'SYSTEM EXPULSION' page appears saying that the agent was connected and expelled, "
    f"return to the login page and log in again. Repeat this recovery if needed up to 3 times. "

    f"After successful login, complete the following tasks in order. "

    # FIRST EXPORT
    f"First, navigate to: {TARGET_URL}. "

    f"Wait until the page 'List of Calls by Agent or Project' is fully loaded and the call table is visible. "

    f"Find the export toolbar located above the table on the top-right side of the table section. "

    f"Click the CSV export button. "
    f"The correct button is the first document icon in the export toolbar. "
    f"It appears before the other export icons and before the blue buttons labeled "
    f"A, L, E, D, M, AL, AE, AD, AM, CD. "
    f"Do not click the blue letter buttons. "
    f"Do not click the PDF or Excel export icons. "

    f"Wait until the CSV export/download starts successfully. "

    # SECOND PAGE
    f"After the first CSV export is completed, navigate to: "
    f"https://apps11.vozitel.com/logged/index#seccion/callcenter/inflineasexpedientes/init/init. "

    f"Wait until the 'RECORD LINES' page is fully loaded. "

    f"Configure the filters before searching. "

    f"In the 'Search' field, enter exactly: 286. "

    f"In the 'Project' field, select exactly: "
    f"FAI SERVICE _ CUSTOMER (ID 286). "

    f"Make sure the project field shows: FAI SERVICE _ CUSTOMER (ID 286) "
    f"before continuing. "

    f"Click the green 'Update' button located on the left side of the filter area. "

    f"Wait until the table refreshes and the filtered records appear. "

    # SECOND EXPORT
    f"Export the filtered results as CSV using the same export toolbar above the table. "

    f"Click the first document export icon in the toolbar (the same CSV export button used before). "
    f"Do not click unrelated toolbar buttons. "

    f"Wait until the second CSV export/download starts successfully. "

    f"The task is complete only after both CSV exports have been triggered successfully."
)

MAX_STEPS = 40


def run_agent_loop(instruction, max_steps=MAX_STEPS):
    for step in range(max_steps):
        screenshot = pyautogui.screenshot()
        buf = io.BytesIO()
        screenshot.save(buf, format="PNG")

        info, action = agent.predict(
            instruction=instruction,
            observation={"screenshot": buf.getvalue()},
        )

        if not action:
            print(f"Task complete after {step + 1} steps.")
            return True

        print(f"[step {step+1}] executing: {action[0]}")
        try:
            exec(action[0])
        except Exception as e:
            print(f"Action failed at step {step+1}: {e}")
            return False

        time.sleep(0.5)

    print("Max steps reached without completion.")
    return False

if __name__ == "__main__":
    run_agent_loop(instruction)
