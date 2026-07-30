import pyautogui, io, os, sys, time, random, traceback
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

                def _is_sentinel(act_list, word):
                    for item in act_list:
                        if isinstance(item, str) and item.strip().upper() == word:
                            return True
                    return False

                if _is_sentinel(action, "DONE"):
                    print("Agent signaled DONE — stopping immediately.")
                    log.write("Agent signaled DONE — stopping immediately.\n")
                    return True

                if _is_sentinel(action, "FAIL"):
                    print("Agent signaled FAIL — stopping immediately.")
                    log.write("Agent signaled FAIL — stopping immediately.\n")
                    return False

                try:
                    exec(action[0])
                except Exception as e:
                    err = f"[Step {step}] Action FAILED: {e}\n{traceback.format_exc()}\n"
                    print(err)
                    log.write(err)
                    print("Stopping immediately due to action failure (no further retries).")
                    log.write("Stopping immediately due to action failure.\n")
                    return False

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
                print("Stopping immediately due to loop error (no further retries).")
                log.write("Stopping immediately due to loop error.\n")
                return False

        print("Reached max_steps without the agent signaling completion.")
        log.write("Reached max_steps without completion.\n")
        return False


def get_desktop_path():
    desktop = Path.home() / "Desktop"
    if not desktop.exists():
        # Handles OneDrive-redirected Desktop on some Windows setups
        onedrive_desktop = Path.home() / "OneDrive" / "Desktop"
        desktop = onedrive_desktop if onedrive_desktop.exists() else desktop
    return desktop


def create_blank_word_file():
    """
    Just creates an empty .docx on the Desktop with plain Python.
    Not an automation step — this only exists so the GUI agent has a
    file to open immediately instead of having to click through
    File > New > Save As dialogs itself.
    """
    desktop = get_desktop_path()
    file_path = desktop / "hello.docx"

    doc = Document()
    doc.save(file_path)  # intentionally blank — the agent will type into it

    print(f"Created blank file at: {file_path}")
    return file_path


def pick_random_words(n=3):
    word_pool = [
        "mountain", "guitar", "ocean", "rocket", "garden",
        "thunder", "compass", "lantern", "harbor", "falcon",
        "crystal", "meadow", "voyage", "ember", "glacier",
        "whisper", "horizon", "canyon", "marble", "velvet",
    ]
    return random.sample(word_pool, n)


if __name__ == "__main__":
    # ---------- Phase 1: create a blank file (no agent, no GUI, no risk) ----------
    file_path = create_blank_word_file()

    if not file_path.exists():
        print("File creation failed — check permissions/path above before continuing.")
        sys.exit(1)

    words = pick_random_words(3)
    print(f"Words chosen for this run: {words}")

    # ---------- Manual confirmation gate before any GUI automation / irreversible step ----------
    confirm = input(
        f"\n'{file_path.name}' was created on the Desktop (blank).\n"
        f"The agent will now: open it, type these 3 words on separate lines "
        f"({', '.join(words)}), look each one up on YouTube, paste the first "
        f"result's URL in front of each word, save the file, then open Microsoft "
        f"Teams and SEND it to 'marwen barnat' — this cannot be undone once sent.\n"
        "Type 'yes' to continue, anything else to stop: "
    )
    if confirm.strip().lower() != "yes":
        print("Stopped before running the agent. Nothing was typed or sent.")
        sys.exit(0)

    print("Continuing in 5 seconds — click on your desktop now so the terminal isn't focused.")
    for i in range(5, 0, -1):
        print(i)
        time.sleep(1)

    # ---------- Phase 2: single combined GUI-agent task ----------
    # One instruction covering the whole flow, since the agent works off a
    # single instruction + step budget rather than being re-invoked per word.
    words_line = ", ".join(f"'{w}'" for w in words)
    phase2 = (
        f"Go to the Desktop first. The file 'hello.docx' is located on the Desktop. "
        f"Open that file, 'hello.docx', from the Desktop in Microsoft Word. "
        f"Type these 3 words, one per line, in this exact order: {words_line}. "
        f"Then, for each of the 3 words, one at a time: select and copy that word, "
        f"switch to a web browser, search YouTube for it, open the first video "
        f"result and copy its URL, switch back to the Word document, and paste "
        f"that URL immediately in front of the word on its line (so the line reads "
        f"'<url> <word>'). Do this for all 3 words. Save the document when done. "
        f"Then open Microsoft Teams, find the chat with 'marwen barnat', attach "
        f"the file 'hello.docx' from the Desktop (it is on the Desktop), and send it."
    )

    # Generous step budget: this task has many more sub-steps (type, copy,
    # switch windows, search, copy URL, switch back, paste) x3 words, plus
    # the Teams send at the end, so it needs more room than a single action.
    run_task(phase2, max_steps=90, log_prefix="phase2_words_youtube_teams")
