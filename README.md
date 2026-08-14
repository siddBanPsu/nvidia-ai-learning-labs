# NVIDIA AI Learning Labs

A small, reproducible notebook collection for learning and evaluating the NVIDIA AI software stack. The repository currently contains only the Switchyard collection; additional product folders will be added when their first examples are ready.

> [!IMPORTANT]
> This is a personal learning and example repository. It is not an official NVIDIA repository, product, or source of NVIDIA support.

## Layout

```text
notebooks/
  switchyard/           # proxy, model-pair, and routing examples
configs/                # safe, versioned example configurations
  model-profiles/       # swappable provider/model role assignments
  switchyard/           # generated local Switchyard deployments (ignored)
scripts/                # repeatable setup and validation helpers
docs/                   # source notes and short setup guides
```

Only populated product folders belong under `notebooks/`. Keep each notebook self-contained and put local inputs and outputs under `data/` and `artifacts/`; neither is tracked.

## Quick start

This repository uses Python 3.12 and [uv](https://docs.astral.sh/uv/) for the notebook environment:

```bash
uv sync
uv run jupyter lab
```

Then open the Switchyard sequence:

1. [Configurable two-tier routing walkthrough](notebooks/switchyard/01_switchyard_local_proxy.ipynb)
2. [Routing algorithms explained](notebooks/switchyard/02_switchyard_routing_algorithms.ipynb)

## First notebook: Switchyard

The first notebook demonstrates a two-tier routing design. Routes use semantic roles—`efficient`, `capable`, and `classifier`—while a separate model profile assigns actual providers and model IDs. Provider endpoints and keys are selected through environment-variable names in that profile. The default profile maps the roles to Nemotron 3.5 Lightning, Nemotron 3 Ultra, and Lightning as the classifier. A second profile keeps Nano as the efficient/classifier model and uses Claude Opus 5 as the capable model through OpenRouter.

Switchyard's native server file is TOML and does not currently import another TOML file, so the repository renders a selected model profile into a local, ignored deployment file. The routing definitions stay in one renderer instead of being copied into every model-pair configuration.

Before running the request cells, in another terminal:

```bash
# One-time: install the standalone Rust proxy.
cargo install --locked switchyard-server

# Copy the safe variable-name template, add real values locally, and export it.
cp .env.example .env
set -a
source .env
set +a

# Choose a model profile and render the native Switchyard deployment.
uv run python scripts/render_switchyard_config.py \
  --profile configs/model-profiles/nemotron-lightning-ultra.toml \
  --preset tiered \
  --output configs/switchyard/tiered.local.toml

# Validate first; then start the local proxy.
switchyard-server --config configs/switchyard/tiered.local.toml --dry-run
switchyard-server --config configs/switchyard/tiered.local.toml --host 127.0.0.1 --port 4000
```

To switch the capable tier to Claude Opus, change only the render command:

```bash
uv run python scripts/render_switchyard_config.py \
  --profile configs/model-profiles/nemotron-nano-claude-opus.toml \
  --preset tiered \
  --output configs/switchyard/tiered.local.toml
```

That mixed-vendor example reads the OpenAI-compatible endpoint from `OPENROUTER_BASE_URL` and its key from `OPENROUTER_API_KEY`. The committed profiles contain only environment-variable names and model IDs; local endpoint values and secrets remain in the ignored `.env`. The client-facing route IDs (`demo-tiered`, `demo-efficient-direct`, and `demo-capable-direct`) do not change when the profile changes.

The second notebook compares passthrough, weighted random, capability classification, trajectory escalation, and stage routing. It begins with zero-cost toy simulations and keeps live hosted calls opt-in. Render the same selected profile with `--preset algorithms` to expose all five routes.

## Sources and version policy

Each notebook includes source links and records the package/server assumptions it relies on. Prefer pinned notebook dependencies and a locked `uv.lock`; refresh dependencies deliberately, validate the affected notebooks, and note the date and change in the pull request.

The Switchyard repository describes it as a Rust proxy/library for routing and translating OpenAI, Anthropic, and OpenAI Responses traffic. It is pre-alpha and explicitly not for production use. Its [getting-started guide](https://github.com/NVIDIA-NeMo/Switchyard/blob/main/docs/getting_started.md) documents the standalone server, TOML config validation, health endpoint, and OpenAI Chat Completions example. NVIDIA documents [Nemotron 3 Ultra](https://build.nvidia.com/nvidia/nemotron-3-ultra-550b-a55b) as a frontier model.
