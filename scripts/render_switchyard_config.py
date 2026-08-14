#!/usr/bin/env python3
"""Render a model profile into Switchyard's native TOML deployment format."""

from __future__ import annotations

import argparse
import json
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


SUPPORTED_PROFILE_VERSION = 1
SUPPORTED_FORMATS = {"openai_chat", "openai_responses", "anthropic_messages"}
ROLE_ORDER = ("efficient", "capable", "classifier")


@dataclass(frozen=True)
class Role:
    display_name: str
    client: str
    model_id: str


@dataclass(frozen=True)
class Profile:
    name: str
    clients: dict[str, dict[str, Any]]
    roles: dict[str, Role]


def _required_string(table: dict[str, Any], key: str, where: str) -> str:
    value = table.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{where}.{key} must be a non-empty string")
    return value.strip()


def load_profile(path: Path) -> Profile:
    with path.open("rb") as stream:
        raw = tomllib.load(stream)

    if raw.get("profile_version") != SUPPORTED_PROFILE_VERSION:
        raise ValueError(
            f"profile_version must be {SUPPORTED_PROFILE_VERSION}; "
            f"got {raw.get('profile_version')!r}"
        )

    name = _required_string(raw, "name", "profile")
    clients = raw.get("clients")
    if not isinstance(clients, dict) or not clients:
        raise ValueError("profile.clients must contain at least one client")

    for client_name, client in clients.items():
        if not isinstance(client, dict):
            raise ValueError(f"clients.{client_name} must be a table")
        client_format = _required_string(client, "format", f"clients.{client_name}")
        if client_format not in SUPPORTED_FORMATS:
            choices = ", ".join(sorted(SUPPORTED_FORMATS))
            raise ValueError(f"clients.{client_name}.format must be one of: {choices}")
        has_base_url = "base_url" in client
        has_base_url_env = "base_url_env" in client
        if has_base_url == has_base_url_env:
            raise ValueError(
                f"clients.{client_name} must define exactly one of base_url or base_url_env"
            )
        if has_base_url:
            _required_string(client, "base_url", f"clients.{client_name}")
        else:
            _required_string(client, "base_url_env", f"clients.{client_name}")
        if "api_key_env" in client:
            _required_string(client, "api_key_env", f"clients.{client_name}")
        if "max_retries" in client:
            retries = client["max_retries"]
            if not isinstance(retries, int) or isinstance(retries, bool) or not 0 <= retries <= 10:
                raise ValueError(f"clients.{client_name}.max_retries must be an integer from 0 to 10")

    raw_roles = raw.get("roles")
    if not isinstance(raw_roles, dict):
        raise ValueError("profile.roles must be a table")

    roles: dict[str, Role] = {}
    for role_name in ROLE_ORDER:
        role = raw_roles.get(role_name)
        if not isinstance(role, dict):
            raise ValueError(f"roles.{role_name} must be a table")
        client = _required_string(role, "client", f"roles.{role_name}")
        if client not in clients:
            raise ValueError(f"roles.{role_name}.client references unknown client {client!r}")
        roles[role_name] = Role(
            display_name=_required_string(role, "display_name", f"roles.{role_name}"),
            client=client,
            model_id=_required_string(role, "model_id", f"roles.{role_name}"),
        )

    return Profile(name=name, clients=clients, roles=roles)


def _toml_string(value: str) -> str:
    # JSON strings use the same double-quoted escaping needed by TOML basic strings.
    return json.dumps(value, ensure_ascii=False)


def _resolve_base_url(client: dict[str, Any], client_name: str) -> str:
    if "base_url" in client:
        return client["base_url"]

    variable = client["base_url_env"]
    value = os.environ.get(variable, "").strip()
    if not value:
        raise ValueError(
            f"clients.{client_name}.base_url_env could not read a non-empty {variable}; "
            "export the .env file before rendering"
        )
    return value


def _render_clients(profile: Profile) -> list[str]:
    lines: list[str] = []
    referenced_clients = {role.client for role in profile.roles.values()}
    for client_name, client in profile.clients.items():
        if client_name not in referenced_clients:
            continue
        base_url = _resolve_base_url(client, client_name)
        lines.extend(
            [
                f"[llm_clients.{client_name}]",
                f"format = {_toml_string(client['format'])}",
                f"base_url = {_toml_string(base_url)}",
            ]
        )
        if "api_key_env" in client:
            lines.append(f"api_key_env = {_toml_string(client['api_key_env'])}")
        if "max_retries" in client:
            lines.append(f"max_retries = {client['max_retries']}")
        lines.append("")
    return lines


def _render_targets(profile: Profile) -> tuple[list[str], dict[str, str]]:
    lines: list[str] = []
    role_targets: dict[str, str] = {}
    seen: dict[tuple[str, str], str] = {}

    for role_name in ROLE_ORDER:
        role = profile.roles[role_name]
        signature = (role.client, role.model_id)
        if signature in seen:
            role_targets[role_name] = seen[signature]
            continue

        target_name = role_name
        seen[signature] = target_name
        role_targets[role_name] = target_name
        lines.extend(
            [
                f"# {role_name}: {role.display_name}",
                f"[targets.{target_name}]",
                f"id = {_toml_string(role.model_id)}",
                f"llm_client = {_toml_string(role.client)}",
                "",
            ]
        )
    return lines, role_targets


def _tiered_routes(targets: dict[str, str]) -> list[str]:
    efficient = targets["efficient"]
    capable = targets["capable"]
    classifier = targets["classifier"]
    return [
        "[routes.efficient_direct]",
        'id = "demo-efficient-direct"',
        'type = "passthrough"',
        f'target = "{efficient}"',
        "",
        "[routes.capable_direct]",
        'id = "demo-capable-direct"',
        'type = "passthrough"',
        f'target = "{capable}"',
        "",
        "# The classifier judges first; exactly one completion target answers.",
        "[routes.tiered]",
        'id = "demo-tiered"',
        'type = "llm_classifier"',
        'mode = "capability"',
        f'classifier_target = "{classifier}"',
        f'weak_target = "{efficient}"',
        f'strong_target = "{capable}"',
        "base_threshold = 0.5",
        "threshold_step = 0.1",
        "",
    ]


def _algorithm_routes(targets: dict[str, str]) -> list[str]:
    lines = _tiered_routes(targets)
    efficient = targets["efficient"]
    capable = targets["capable"]
    classifier = targets["classifier"]
    lines.extend(
        [
            "# Fixed 80/20 traffic split for controlled experiments.",
            "[routes.random_split]",
            'id = "demo-random"',
            'type = "random"',
            f'targets = ["{efficient}", "{capable}"]',
            "weights = [8, 2]",
            "seed = 42",
            "",
            "# Start on efficient, then judge observed progress and latch if needed.",
            "[routes.escalation]",
            'id = "demo-escalation"',
            'type = "llm_classifier"',
            'mode = "escalation"',
            f'classifier_target = "{classifier}"',
            f'weak_target = "{efficient}"',
            f'strong_target = "{capable}"',
            "escalation = { confirmations = 2, recent_turn_window = 28, window_message_chars = 500 }",
            "",
            "# Use agent progress signals; ambiguous turns prefer the efficient tier.",
            "[routes.stage]",
            'id = "demo-stage"',
            'type = "stage_router"',
            f'capable_target = "{capable}"',
            f'efficient_target = "{efficient}"',
            'picker = "efficient_first"',
            "confidence_threshold = 0.5",
            "recent_turn_window = 3",
            "",
        ]
    )
    return lines


def render(profile: Profile, preset: str) -> str:
    lines = [
        "# Generated by scripts/render_switchyard_config.py; edit the profile instead.",
        f"# Profile: {profile.name}",
        "schema_version = 1",
        "",
    ]
    lines.extend(_render_clients(profile))
    target_lines, role_targets = _render_targets(profile)
    lines.extend(target_lines)
    if preset == "tiered":
        lines.extend(_tiered_routes(role_targets))
    elif preset == "algorithms":
        lines.extend(_algorithm_routes(role_targets))
    else:  # Guarded by argparse, retained for programmatic callers.
        raise ValueError(f"unknown preset {preset!r}")
    return "\n".join(lines).rstrip() + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, type=Path, help="model profile TOML")
    parser.add_argument(
        "--preset",
        choices=("tiered", "algorithms"),
        default="tiered",
        help="routing definitions to emit",
    )
    parser.add_argument("--output", required=True, type=Path, help="generated Switchyard TOML")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rendered = render(load_profile(args.profile), args.preset)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(rendered, encoding="utf-8")
    print(f"Rendered {args.profile} -> {args.output}")


if __name__ == "__main__":
    main()
