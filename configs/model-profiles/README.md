# Model profiles

A model profile answers three separate questions:

- Which model is the default `efficient` completion tier?
- Which model is the stronger `capable` completion tier?
- Which model acts as the routing `classifier`?

Each role references a client, and each client defines a wire format plus the
**names** of environment variables containing its endpoint and key. The values
live in the ignored `.env` file or another environment/secret manager.

Choose an included profile:

```bash
set -a
source .env
set +a

# NVIDIA-only example
PROFILE=configs/model-profiles/nemotron-lightning-ultra.toml

# Or use the mixed-vendor example through one OpenAI-compatible endpoint:
# PROFILE=configs/model-profiles/nemotron-nano-claude-opus.toml

uv run python scripts/render_switchyard_config.py \
  --profile "$PROFILE" \
  --preset tiered \
  --output configs/switchyard/tiered.local.toml
```

To add another pair, copy the nearest profile and change the client and role
tables. Roles may reference one shared client or different clients. Supported
Switchyard wire formats are `openai_chat`, `openai_responses`, and
`anthropic_messages`.

The profile-only `base_url_env` field is resolved by
`render_switchyard_config.py`. Switchyard's generated native TOML still receives
a literal `base_url`; `api_key_env` remains unresolved so Switchyard reads the
key itself at startup.

The generated `configs/switchyard/*.local.toml` files are ignored because they
are derived runtime artifacts. Commit the reusable profile and renderer changes,
not the generated file.
