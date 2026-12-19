"""Example plugin: roll dice. Say "roll a die" or "roll two dice" or "flip a coin"."""
import random
import re

NAME = "dice"
DESCRIPTION = "Roll dice and flip coins."
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6}


def handle(text, words):
    if "flip a coin" in text or "toss a coin" in text:
        return "It's %s." % random.choice(("heads", "tails"))
    m = re.search(r"\broll (?:a |an |(\d+|one|two|three|four|five|six) )?(?:d(\d+)|di[ce]+)\b", text)
    if not m:
        return None
    n = m.group(1)
    count = int(n) if n and n.isdigit() else WORDS.get(n, 1)
    sides = int(m.group(2)) if m.group(2) else 6
    count = max(1, min(count, 20))
    rolls = [random.randint(1, max(2, sides)) for _ in range(count)]
    if count == 1:
        return "You rolled a %d." % rolls[0]
    return "You rolled %s, a total of %d." % (", ".join(map(str, rolls)), sum(rolls))


TOOLS = [{
    "name": "roll_dice",
    "description": "Roll one or more dice and return the results.",
    "input_schema": {"type": "object", "properties": {
        "count": {"type": "integer", "minimum": 1, "maximum": 20},
        "sides": {"type": "integer", "minimum": 2, "maximum": 1000}}},
    "run": lambda args: str([random.randint(1, int(args.get("sides", 6)))
                             for _ in range(int(args.get("count", 1)))]),
}]
