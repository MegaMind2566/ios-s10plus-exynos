# Third-party agent skills and MCP servers

Agent tooling only. None of this is firmware, device code or a build
dependency of the research in this repository. Skills were copied verbatim
from the upstream revisions below on 2026-12-07; licence and notice files are
kept next to this file, one folder per upstream.

| Upstream | Revision | Licence | Copied from | Installed to `.claude/skills/` |
| --- | --- | --- | --- | --- |
| [JuliusBrussee/caveman](https://github.com/JuliusBrussee/caveman) | `c1b12c1771c2314a7f2ea0ec7d503f50e323f6c4` | Apache-2.0 | `skills/*` | `caveman*`, `cavecrew`, `megacave`, `ultracave`, `investigate-first`, `lean-build`, `migration`, `safe-refactor`, `surgical-patch`, `verify-and-stop` |
| [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) | `57d90c8b288b6d87787e6451f24af6e095ef4488` | MIT | `skills/*` | 25 skills, e.g. `spec-driven-development`, `test-driven-development`, `debugging-and-error-recovery` |
| [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | `d94baf8aebc4a470f0e81cddcb0795d7bf4b76a8` | Apache-2.0 | `.claude/skills/impeccable` | `impeccable` |
| [21st-dev/magic-mcp](https://github.com/21st-dev/magic-mcp) (21st.dev) | `6b5299e8a83ceffa73d4fc4e148905bb3eeeeb55` | MIT | `skills/21st-ui` | `21st-ui` |
| [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | `ebd8654c2c627f721eb8f9c0d1bd4090a29f9e10` | MIT | `skills/ponytail*` | `ponytail`, `ponytail-review`, `ponytail-audit`, `ponytail-help`, `ponytail-debt`, `ponytail-gain` |

## Not installed

- Caveman hooks, statusline, per-prompt reminder, Cavecrew agent presets and
  the `caveman-shrink` MCP middleware. Only the skill files were copied; the
  `caveman` skill is used on demand (`/caveman`).
- Ponytail hooks, statusline and band (`hooks/`); skills are used on demand
  (`/ponytail`).
- The addyosmani plugin hooks, commands and agents (`hooks/`, `commands/`,
  `agents/`).

## Notes from review

- `impeccable/scripts/impeccable` is a launcher that, when run, may download a
  platform engine binary from `github.com/pbakaus/impeccable/releases` into a
  user cache and checks it against `engine-checksums.txt`. Nothing was run
  during installation. Run it only on design work, not on device tasks.
- `caveman-compress/scripts/compress.py` and the other bundled scripts were
  not executed.

## MCP servers (`.mcp.json`)

- `context7` — Upstash Context7 documentation lookup,
  `https://mcp.context7.com/mcp`. Works without a key at a lower rate limit;
  set `CONTEXT7_API_KEY` for a higher one.
- `21st` — 21st.dev MCP, `https://21st.dev/api/mcp`. Needs `API_KEY_21ST`
  (key from https://21st.dev/mcp). Used by the `21st-ui` skill.

Never commit either key. Supply them as environment secrets.

## Updating

Re-clone the upstream at a new revision, review the diff (scripts included),
replace the skill folders, and update the revision column above.
