# Sources

- [NVIDIA-NeMo/Switchyard README](https://github.com/NVIDIA-NeMo/Switchyard): product scope, supported protocol translation, routing approaches, maturity statement, and standalone-server commands.
- [Switchyard: Getting Started](https://github.com/NVIDIA-NeMo/Switchyard/blob/main/docs/getting_started.md): TOML configuration schema, `--dry-run`, local health check, and OpenAI Chat Completions request shape.
- [Switchyard: Routing Overview](https://github.com/NVIDIA-NeMo/Switchyard/blob/main/docs/routing_algorithms/overview.md): strategy-selection guide and the common client/target/route configuration shape.
- [Switchyard routing strategies](https://github.com/NVIDIA-NeMo/Switchyard/tree/main/docs/routing_algorithms): current behavior and tuning guidance for random, capability-classifier, escalation, and stage routing.
- [NVIDIA NeMo Speech documentation](https://docs.nvidia.com/nemo/speech/nightly/index.html): current NeMo Speech installation and learning paths for future speech notebooks.
- [Nemotron 3 Nano](https://build.nvidia.com/nvidia/nemotron-3-nano-30b-a3b): current hosted API identifier, OpenAI client configuration, and efficient-MoE positioning.
- [Nemotron 3 Ultra](https://build.nvidia.com/nvidia/nemotron-3-ultra-550b-a55b): current hosted API identifier, OpenAI client configuration, and frontier-model positioning.
- [Claude models overview](https://platform.claude.com/docs/en/about-claude/models/overview): current Claude model names and API IDs; the mixed-vendor example pins Claude Opus 5 as `claude-opus-5` through OpenRouter's namespaced slug.
- [Claude Opus 5 on OpenRouter](https://openrouter.ai/anthropic/claude-opus-5): OpenAI-compatible endpoint and `anthropic/claude-opus-5` model slug used by the optional profile.
- [Nemotron 3 Nano on OpenRouter](https://openrouter.ai/nvidia/nemotron-3-nano-30b-a3b): `nvidia/nemotron-3-nano-30b-a3b` model slug used alongside Claude in the optional profile.
- [NVIDIA NIM LLM API reference](https://docs.nvidia.com/nim/large-language-models/latest/api-reference.html): OpenAI-compatible NIM endpoint contract, useful if this configuration is later changed to self-hosted NIM.

Checked: 2026-08-13. Switchyard is explicitly pre-alpha; recheck its schema and release notes before upgrading the proxy or extending the configuration.
