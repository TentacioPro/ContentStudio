"""Load the cleared starter copy used in the SPEC-002 demo walkthrough."""

from importlib.resources import files
import json


def load_demo_fixture() -> dict:
    """Return fresh ideation and editable starter inputs for a new task."""
    resource = files("contentstudio").joinpath("data", "spec002-demo.json")
    return json.loads(resource.read_text(encoding="utf-8"))
