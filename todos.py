"""The plan. Lives here, not in the transcript, and is re-injected every turn."""

MARKS = {"pending" : "[ ]", "in_progress" : "[~]", "done" : "[x]"}

TODOS = [] # [{"content":..., "activeForm":..., "status":...}]
# e.g     TODOS = [
#         {"status": "done", "content": "Read agent.py"},
#         {"status": "in_progress", "content": "Add todo tool"},
#         {"status": "pending", "content": "Test it"},
#     ]

def write_todos(todos): # need to add this to tool schema 
    """Replace the whole list. Exactly one task may be in progress."""
    active = [] # empty list of active todo. active is not a saved list we need to keep clean — TODOS is. active is just a scratchpad counter that gets thrown away as soon as write_todo finishes. SO the actual items in this list dont matter, the actual writing of the tasks is down there at TODOS[:] = todos and all we are doing is using acitive as a gate to ensure that TODOS[:] = todos cannot be reached when the agent tries to make more than one task active
    for t in todos: # for each todo dictionary, which, as it stands is an empty list, but will be populated with dictionaries, we run the 2 following checks:
        if t["status"] == "in_progress": # grab the value of the "status" key and see if that value is "in_progress"
            active.append(t)  # add it to active
        if len(active) > 1: # now that we just added an item to active, we need to make sure that there is not more than one item
            return f"Error: {len(active)} tasks are in_progress. Only one may be." # tell the agent that it cannot add a task to active when there is already an active task.
    
    # this is the else path, so if: there are 0 tasks which are "in_progress" meaning that all tasks are either "pending" or "done" AND len of active is 0:

    TODOS[:] = todos # so the idea is that, if we wrote TODOS = todos → throws away the old notebook and creates a brand-new one. Also Other files stay in sync: If another file (like context.py or agent.py) does from todos import TODOS, it holds a reference to that exact list object in memory Because TODOS[:] = todos edits that same list object in place, every file sees the updated tasks.
    return todos_prompt() or "Todo list cleared." # if todos_prompt is not empty then reurn it, otherwise return "Todo list cleared."

# so this function basically takes the task dictionary and the mark dictionary and creates a list called lines which contains the task and its mark.
def todos_prompt(): # will need to be added to the reminders function
    lines = [] # initialise an empty list
    for t in TODOS: #loop through each todo dictionary 't' one by one
        status = t["status"] # grabs the status key from the current todo dictionary 't' and sets it equal to satus, therefore status is either "done", "in_progress" or "pending"
        mark = MARKS[status] # looks up status inside MARKS to get the icon for it e.g. "[x]", "[~]", or "[ ]"
        text = t["content"] # from within t we get the content key
        lines.append(f"{mark} {text}") # get something like [[x] Read agent.py, [~] Add todo tool]
    return "\n".join(lines) # join all those lines with a new knie between them:
    # [x] Read agent.py
    # [~] Add todo tool
    # [ ] Test it


# so far we have not yet used activeForm, we will now. activeForm comes from Claude Code's todo tool — it's the "-ing" (present continuous) version of content, used to show a live spinner/status message in the UI while a task is in_progress:

def active_form():
    """What the agent is doing right now, for the spinner"""
    for todo in TODOS: # loops through TODOS dictionaries, 
        if todo["status"] == "in_progress": #the moment it reaches a task thats marked "in_progress":
            return todo["activeForm"] #it immediately returns that task's "activeForm" string (e.g. "Reading agent.py").
    return None