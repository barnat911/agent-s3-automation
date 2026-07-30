import pyautogui, io, os, sys, time, traceback
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()

from docx import Document
from gui_agents.s3.agents.agent_s import AgentS3
from gui_agents.s3.agents.grounding import OSWorldACI

# ---------- Safety settings ----------
pyautogui.FAILSAFE = True
pyautogui.PAUSE = 0.5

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


def run_task(instruction, max_steps, log_prefix):
    agent = AgentS3(engine_params, grounding_agent, platform=platform)
    log_path = f"{log_prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

    with open(log_path, "w", encoding="utf-8") as log:
        log.write(f"Instruction: {instruction}\n\n")

        for step in range(max_steps):
            try:
                screenshot = pyautogui.screenshot()
                buf = io.BytesIO()
                screenshot.save(buf, format="PNG")

                info, action = agent.predict(
                    instruction=instruction,
                    observation={"screenshot": buf.getvalue()},
                )

                log.write(f"[Step {step}] action: {action}\n")
                log.flush()
                print(f"[Step {step}] {action}")

                if not action:
                    print("Task appears complete.")
                    log.write("Task appears complete.\n")
                    return True

                try:
                    exec(action[0])
                except Exception as e:
                    err = f"[Step {step}] Action FAILED: {e}\n{traceback.format_exc()}\n"
                    print(err)
                    log.write(err)
                    continue

            except pyautogui.FailSafeException:
                print("Fail-safe triggered (mouse hit a corner) — stopping.")
                log.write("Fail-safe triggered — stopping.\n")
                return False
            except KeyboardInterrupt:
                print("Interrupted by user.")
                log.write("Interrupted by user.\n")
                return False
            except Exception as e:
                err = f"[Step {step}] Loop error: {e}\n{traceback.format_exc()}\n"
                print(err)
                log.write(err)
                continue

        print("Reached max_steps without the agent signaling completion.")
        log.write("Reached max_steps without completion.\n")
        return False


def create_word_file_directly():
    """
    Creates the .docx file with plain Python instead of GUI clicking.
    Fully deterministic — no vision/grounding involved, so it cannot misclick.
    """
    desktop = Path.home() / "Desktop"
    if not desktop.exists():
        # Handles OneDrive-redirected Desktop on some Windows setups
        onedrive_desktop = Path.home() / "OneDrive" / "Desktop"
        desktop = onedrive_desktop if onedrive_desktop.exists() else desktop

    file_path = desktop / "hello.docx"

    doc = Document()
    doc.add_paragraph("Hello, World!")
    doc.save(file_path)

    print(f"Created file directly at: {file_path}")
    return file_path


if __name__ == "__main__":
    # ---------- Phase 1: create the file (no agent, no GUI, no risk) ----------
    file_path = create_word_file_directly()

    if not file_path.exists():
        print("File creation failed — check permissions/path above before continuing.")
        sys.exit(1)

    # ---------- Manual confirmation gate before the irreversible step ----------
    confirm = input(
        f"\n'{file_path.name}' was created on the Desktop.\n"
        "Phase 2 will open Microsoft Teams and SEND this file to 'marwen barnat' "
        "— this cannot be undone once sent.\n"
        "Type 'yes' to continue, anything else to stop: "
    )
    if confirm.strip().lower() != "yes":
        print("Stopped before sending. Nothing was sent via Teams.")
        sys.exit(0)

    print("Continuing in 5 seconds — click on your desktop now so the terminal isn't focused.")
    for i in range(5, 0, -1):
        print(i)
        time.sleep(1)

    # ---------- Phase 2: send the file via Teams (the only part that needs GUI automation) ----------
    phase2 = (
        "Open Microsoft Teams. Find the chat with 'marwen barnat'. "
        "Attach the file named 'hello.docx' from the Desktop, and send it."
    )
    run_task(phase2, max_steps=25, log_prefix="phase2_send_teams")
