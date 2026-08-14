from __future__ import annotations

import importlib.util
import os
import sys
import tomllib
import unittest
from unittest.mock import patch
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "render_switchyard_config.py"
SPEC = importlib.util.spec_from_file_location("render_switchyard_config", SCRIPT)
assert SPEC and SPEC.loader
RENDERER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = RENDERER
SPEC.loader.exec_module(RENDERER)


class RenderSwitchyardConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.environment = patch.dict(
            os.environ,
            {
                "NVIDIA_BASE_URL": "https://nvidia.test/v1",
                "OPENROUTER_BASE_URL": "https://openrouter.test/api/v1",
            },
        )
        self.environment.start()

    def tearDown(self) -> None:
        self.environment.stop()

    def render_profile(self, name: str, preset: str = "algorithms") -> dict:
        path = REPO_ROOT / "configs" / "model-profiles" / name
        profile = RENDERER.load_profile(path)
        return tomllib.loads(RENDERER.render(profile, preset))

    def test_profile_deduplicates_classifier_target(self) -> None:
        config = self.render_profile("nemotron-nano-claude-opus.toml")
        self.assertEqual(set(config["targets"]), {"efficient", "capable"})
        self.assertEqual(config["routes"]["tiered"]["classifier_target"], "efficient")

    def test_claude_profile_routes_capable_role_to_opus(self) -> None:
        config = self.render_profile("nemotron-nano-claude-opus.toml")
        self.assertEqual(config["targets"]["capable"]["id"], "anthropic/claude-opus-5")
        self.assertEqual(config["routes"]["tiered"]["strong_target"], "capable")
        self.assertEqual(config["llm_clients"]["openrouter"]["api_key_env"], "OPENROUTER_API_KEY")

    def test_default_profile_routes_lightning_and_ultra(self) -> None:
        config = self.render_profile("nemotron-lightning-ultra.toml")
        self.assertEqual(
            config["targets"]["efficient"]["id"],
            "nvidia/nemotron-3.5-lightning-30b-a3b",
        )
        self.assertEqual(
            config["targets"]["capable"]["id"],
            "nvidia/nemotron-3-ultra-550b-a55b",
        )
        self.assertEqual(config["routes"]["tiered"]["strong_target"], "capable")

    def test_base_url_is_resolved_from_environment(self) -> None:
        config = self.render_profile("nemotron-nano-claude-opus.toml")
        self.assertEqual(
            config["llm_clients"]["openrouter"]["base_url"],
            "https://openrouter.test/api/v1",
        )

    def test_tiered_preset_omits_other_algorithms(self) -> None:
        config = self.render_profile("nemotron-nano-claude-opus.toml", preset="tiered")
        self.assertEqual(
            set(config["routes"]),
            {"efficient_direct", "capable_direct", "tiered"},
        )


if __name__ == "__main__":
    unittest.main()
