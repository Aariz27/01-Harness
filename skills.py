from pathlib import Path
import yaml

# Objective: the agent can auto detect skill files and only call them when necessary.

SKILLS_DIRS = [
    Path.cwd() / ".agents" / "skills", 
    # Path.home() / ".agents" / "skills"
] # this defines a list of 2 possible directories where skills may be available

def find_skills():
    """Map each skill name to its description and SKILL.md path."""
    skills = {} # intilase an empty dict
    for directory_path in SKILLS_DIRS:
        # skill dirs returns a lsit of paths' 
        for path in sorted(directory_path.glob("*/SKILL.md")): # grabs the path, e.g. path[1] would be /Users/aarizsajan/.agents/skills and pulls all the skill file paths e.g. /Users/aarizsajan/.agents/skills/add-neon-docs/SKILL.md

            # so now we have this long list of paths 
            _, frontmatter, _ = path.read_text().split("---", 2) #whatever comes before the first --- is discarded and whatevre comes after teh second one is also discarded, whats in the middle is assigned to the frontmatter var
            meta = yaml.safe_load(frontmatter) # turns yaml into a disvtionary {'name': ..., 'description': ...}
            description = " ".join(meta["description"].split()) # This splits the description string on any  whitespace (spaces, tabs, newlines) and creates a list of words and joins them back with single spaces
            skills[meta["name"]] = {"description": description, "path": path} # access a dict called skills, grab the 'name' from the meta variable that we created and sets it as the key such that {name : {description, path}}
    return skills



SKILLS = find_skills() # assign the SKILLS varuable to the reulst of calling the find_skills() function

# The find_skills() function scans through two predefined directories (SKILLS_DIRS) looking for skill files named SKILL.md. For each SKILL.md file found, it:
# 1 Reads the YAML frontmatter from the file
# 2 Extracts the skill name and description
# 3 Creates a dictionary mapping each skill name to its description and file path
# So SKILLS becomes a dictionary where:
# keys are skill names (from the YAML "name" field)
# Values are dictionaries containing "description" and "path" for each skill
# This allows the agent to automatically detect available skills and only call them when necessary, based on the descriptions found in the SKILL.md files.

# TAKING APART THE FIND SKILLS LOOP
###skills = {}
# checking what the list looks like 
###print(f"SKILLS DIRS:---------- {SKILLS_DIRS}")
# seeing if its subscriptable
###sample_path = SKILLS_DIRS[0]
###print(f"SAMPLE PATH 0:---------- {SKILLS_DIRS[0]}")
###print(f"SAMPLE PATH 1 :---------- {SKILLS_DIRS[1]}")
# what does it mean to sort the path: it measn top open the drectiry and extract the files paths that fit our filter (anything then SKILL.md)
###sorted_path = sorted(sample_path.glob("*/SKILL.md"))
###print(f"SORTED PATH:---------- {sorted_path}")
# reading the infromation from the loop
###a_skill = sorted_path[0]
###text = a_skill.read_text()
###print(text)
# what does frontmater look like
###_, frontmatter, _ = a_skill.read_text().split("---", 2)
###print(f"unserscore: {_}, frontmatter: {frontmatter}, {_}") # does not print for some reason, i think because the _ means discard this thing
###print(f"frontmatter: {frontmatter}") # gives the yaml description of the skill
#what is meta dn what does it look like
###meta = yaml.safe_load(frontmatter)
###print(f"META: {meta}")
###description = " ".join(meta["description"].split())
###print(f"DESCRIPTION: {description}")
# the final line
###skills[meta["name"]] = {"description": description, "path": sample_path}
###print(f"SKILLS DICT: {skills[meta["name"]]}")

def skills_prompt():
    return "\n".join(f"- {name}: {s['description']}" for name, s in SKILLS.items())
# takes the dictionary that is called SKILLS, made by the find_skills() function. creates a formatted string that lisst each skill name followed by its description. Returns this formatted string wuth each skill entry on its own line. Looks like this:
# - skill_name: skill_description
# - another_skill: another_description


def read_skill(name: str) -> str:
    """Open a skill and return its full instructions."""
    if name not in SKILLS:
        return f"no skill named '{name}'."
    return SKILLS[name]["path"].read_text()
# SKILLS is a dictionary mapping skill names to dictionaries containig "description" and "path" keys
# SKILLS[name] accesses the dictionary for a specific skill by name 
# ["path"] extracts the file path for that skill