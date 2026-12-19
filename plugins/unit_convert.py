"""Example plugin: convert units. Say "convert 10 kilometers to miles"."""
import re

NAME = "unit_convert"
DESCRIPTION = "Convert common units (length, weight, temperature)."
FACTORS = {  # unit -> (group, size in the group's base unit)
    "km": ("len", 1000.0), "kilometers": ("len", 1000.0), "kilometres": ("len", 1000.0),
    "m": ("len", 1.0), "meters": ("len", 1.0), "metres": ("len", 1.0),
    "cm": ("len", 0.01), "centimeters": ("len", 0.01),
    "miles": ("len", 1609.344), "mile": ("len", 1609.344),
    "feet": ("len", 0.3048), "foot": ("len", 0.3048), "inches": ("len", 0.0254),
    "kg": ("mass", 1.0), "kilograms": ("mass", 1.0), "grams": ("mass", 0.001),
    "pounds": ("mass", 0.45359237), "lb": ("mass", 0.45359237), "lbs": ("mass", 0.45359237),
}
TEMPS = {"celsius", "fahrenheit", "kelvin"}


def convert(value, a, b):
    a, b = a.lower(), b.lower()
    if a in TEMPS and b in TEMPS:
        c = value if a == "celsius" else (value - 32) * 5 / 9 if a == "fahrenheit" else value - 273.15
        return c if b == "celsius" else c * 9 / 5 + 32 if b == "fahrenheit" else c + 273.15
    if a in FACTORS and b in FACTORS and FACTORS[a][0] == FACTORS[b][0]:
        return value * FACTORS[a][1] / FACTORS[b][1]
    return None


def handle(text, words):
    m = re.search(r"convert\s+(-?\d+(?:\.\d+)?)\s+(?:degrees\s+)?([a-z]+)\s+(?:to|into)\s+(?:degrees\s+)?([a-z]+)", text)
    if not m:
        return None
    out = convert(float(m.group(1)), m.group(2), m.group(3))
    if out is None:
        return "I can't convert %s to %s." % (m.group(2), m.group(3))
    return "%s %s is %s %s." % (m.group(1), m.group(2), ("%.2f" % out).rstrip("0").rstrip("."), m.group(3))


TOOLS = [{
    "name": "convert_units",
    "description": "Convert a number between units of length, mass or temperature.",
    "input_schema": {"type": "object", "properties": {
        "value": {"type": "number"}, "from": {"type": "string"}, "to": {"type": "string"}},
        "required": ["value", "from", "to"]},
    "run": lambda a: str(convert(float(a["value"]), a["from"], a["to"])),
}]
