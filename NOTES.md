# envdiff — Build Notes

## 2026-05-15 — v0.1.0 (initial build)

**Built:** `envdiff.py`, `test_envdiff.py`, `install.sh`, `README.md`
**Tests:** 61 passing, 0 failing

### Design decisions

**Values always masked, never shown.**
The tool's safety guarantee. Even "changed" values only show byte lengths on each side — you can tell if something got longer or shorter without seeing either value. `mask()` shows `***(N chars)` for anything over 4 chars, `***` for short values, `(empty)` for blank.

**Three-category output: added / removed / changed.**
Printed in that order because additions are usually the most interesting (new required keys) and removals are the most dangerous (keys that may no longer be set). Changed comes last since it's usually less surprising than structural changes.

**Exit code 1 for any difference.**
CI-friendly. Same pattern as `diff(1)`. `--quiet` makes it useful as a pure gate without cluttering logs.

**`--summary` for one-line overview.**
`+2 added  -1 removed  ~1 changed` on a single line. Useful in Makefile output, commit hooks, or deploy scripts where you want to see the shape fast.

**No `export` stripping.**
`export KEY=value` syntax is treated as a key named `export KEY`. It's uncommon in `.env` files, and implementing it correctly adds complexity for a rare case. Documented as a limitation.

**No inline comment stripping.**
`KEY=value # comment` stores `value # comment` as the value. Also a limitation. Stripping would require careful quoting rules; the tradeoff isn't worth it for a tool this small.

### Test coverage areas

- `parse_env`: blank lines, comments, quotes (single/double), equals in value, empty value, duplicate keys (last wins), no trailing newline, lines without equals, export prefix
- `mask`: empty, short (≤4 chars), five chars, long
- `diff_envs`: all three change types, sorted output, same-value not flagged, empty→nonempty, nonempty→empty
- `run` (CLI): exit codes 0/1/2, `--quiet`, `--summary`, `--no-color`, file not found, directory path, large file (200 keys each side), masked output verified, singular/plural counts, file labels in header

### Natural pairing with env-check

`env-check` validates that all keys in `.env.example` exist in the live environment. `envdiff` shows structural differences between two env files. They solve adjacent problems — diff is for comparing environments, check is for enforcing presence.

### Next (if warranted for v0.2.0)

- `--ignore KEY1,KEY2` to skip specific keys (useful for deployment-specific vars)
- `--export` to strip `export` prefix from keys
- `--json` output format
- `envdiff .env.example .env` common use case shortcut docs
