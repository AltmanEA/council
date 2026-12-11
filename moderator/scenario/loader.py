"""ScenarioLoader — load scenario YAML, resolve display names to slugs."""

import os

import yaml

from .registry import ROLE_DISPLAY, ALL_REGISTRY
from .validation import ScenarioError, ScenarioNotFound, validate_scenario

_DISPLAY_TO_SLUG = {v: k for k, v in ROLE_DISPLAY.items()}
DEFAULT_SCENARIO_ID = "default-council-session"


class ScenarioLoader:
    """Load scenario definitions from YAML files on disk."""

    def __init__(self, scenarios_dir):
        self.scenarios_dir = scenarios_dir

    def _resolve_path(self, sid):
        """Return a filesystem path for a scenario identifier (direct <id>.yaml match only)."""
        p_direct = os.path.join(self.scenarios_dir, sid + ".yaml")
        if os.path.isfile(p_direct):
            return p_direct
        return None

    def load(self, scenario_id):
        # None and empty string both fall back to the default file.
        if scenario_id is None or scenario_id == "":
            sid = DEFAULT_SCENARIO_ID
        else:
            sid = scenario_id

        path = self._resolve_path(sid)

        if path is None:
            raise ScenarioNotFound(f"scenario not found: {sid}")

        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = yaml.safe_load(fh)
        except yaml.YAMLError as exc:
            raise ScenarioError(f"invalid yaml: {exc}")

        validate_scenario(data)

        # Normalise roles: convert any display-name to its slug; keep slugs that are already in ALL_REGISTRY.
        resolved = []
        for r in data["roles"]:
            if r in ALL_REGISTRY:
                resolved.append(r)
            else:
                resolved.append(_DISPLAY_TO_SLUG.get(r, r))
        data["roles"] = resolved

        return data

    def load_default(self):
        """Convenience wrapper that loads the default scenario file."""
        return self.load(None)
