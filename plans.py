# what is plan mode?
# 1. the model is able to write an in-depth plan on how to accomplish a long horizon task, this involves:
# a. understanding the repo (using read file tool to read the code)
# b. creating a plan.md file which contains a fully detailed execution plan with todo's
# c. submit the plan to the user
# d. if the user agrees -> exit plan mode and follow the plan
# e. if the user edits the plan -> exit plan mode and follow the (edited) plan
# f. if the user rejects the plan -> make a new plan 

from pathlib import Path

PLAN_FILE = Path.cwd().resolve() / "plan.md" # builds a Path object pointing to plan.md and stores it in PLAN_FILE (does not create the file on disk yet)
PLAN_MODE = False # Sets the default plan mode to false


def is_plan_mode():
    return PLAN_MODE # helper function that our Python code (like permissions.py) calls to check whether plan mode is currently on


def enter_plan_mode():
    global PLAN_MODE # So here we use global because we don't want the function to create a new temporary variable by the name of planned mode. We want to actually modify the real plan mode variable which is how global helps us
    PLAN_MODE = True # So this is obviously the actual edit
    return "Entered plan mode. Inspect the repo, write plan.md, then call submit_plan." # This is what the agent will see when this function is run

# This is the same concept as above just making the edit
def exit_plan_mode():
    global PLAN_MODE
    PLAN_MODE = False


def submit_plan():
    if not PLAN_FILE.exists():
        return "Error: plan.md does not exist. Write plan.md first." #So if somehow there is the case where the agent tries to submit a plan that it didn't write so perhaps it thought it out or it did actually produce its reasoning tokens but it didn't save it to a file and it tries to submit that as a plan it won't work and it'll instruct the agent that it has to actually write that information into a plan file

    # So this is so that we don't actually have to go open up the actual plan MV file. It will automatically be printed in the chat when the agent calls submit plan
    plan_text = PLAN_FILE.read_text()
    print("\n--- PLAN (plan.md) ---")
    print(plan_text)
    print("----------------------\n")

    choice = input("Approve (a), edit (e), or reject (r) plan? ").strip().lower() # So this is obviously for the user to be able to decide whether to approve, edit or reject the plan
    if choice == "a":
        exit_plan_mode() 
        return "Plan approved. Exited plan mode. Follow plan.md."

    if choice == "e":
        input("Edit plan.md, save it, then press Enter to continue: ")
        updated_plan = PLAN_FILE.read_text() # So this allows us to actually directly edit the markdown file itself, and then the moment we're done, we go back to the agent we'll just pres Enter it's then going to go ahead and read the new plan file exit plan mode, and then proceed with the updated plan, which we return to the agent in the following F string
        exit_plan_mode()
        return f"Plan edited and approved. Exited plan mode. Follow the updated plan:\n\n{updated_plan}"

    feedback = input("Why was the plan rejected? ").strip() # Okay, in this case, the agent will ask us why the plan is rejected. We then obviously can tell it why it's got rejected, and then it tells the agent stay and plan wouldn't revise the plan so it will obviously take the feedback in, revise the plan, and then it will call submit plan again. And we can go through the whole loop
    return f"Plan rejected. Stay in plan mode and revise plan.md. Feedback: {feedback}"