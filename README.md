# envdiff

Compare two `.env` files and show what changed. Values are always masked — you see the shape of the difference, not the secrets.

```
envdiff .env.staging .env.prod
```

## Usage

```sh
# Full diff: added, removed, changed keys
envdiff .env.staging .env.prod

# One-line summary (counts only)
envdiff .env.staging .env.prod --summary

# Exit code only — no output (useful in CI checks)
envdiff .env.staging .env.prod --quiet

# Disable color (for logs and scripts)
envdiff .env.staging .env.prod --no-color
```

## Output

```
Comparing .env.staging → .env.prod

+ Added (2 keys)
  + NEW_SERVICE_URL  =  ***(31 chars)
  + FEATURE_FLAG_X   =  ***(4 chars)

- Removed (1 key)
  - OLD_API_KEY  =  ***

~ Changed (1 key)
  ~ DATABASE_URL  ***(45 chars) → ***(52 chars)

4 differences.
```

Values are never shown. For changed keys, you see the length of each side so you can tell if the value is roughly similar or completely different.

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | No differences |
| 1 | Differences found |
| 2 | Error (file not found, not readable, etc.) |

CI-friendly: add `envdiff .env.example .env` to your Makefile and it will fail fast if keys are missing or unexpected.

## Install

```sh
bash tools/envdiff/install.sh
```

Installs to `~/.local/bin/envdiff`. Requires `~/.local/bin` in your PATH.

## Requirements

- Python 3.7+
- No external dependencies. Stdlib only.

## Pairs well with

- **`env-check`** — validates all required keys exist in the live environment
- `envdiff` shows the diff; `env-check` enforces presence

## Limitations

- Does not handle `export KEY=val` syntax — `export` is treated as part of the key name
- Inline comments are not stripped (treated as part of the value)
- Binary or multiline values may display unexpected lengths

## License

Free to use and share.
