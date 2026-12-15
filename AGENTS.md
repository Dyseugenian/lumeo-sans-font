# Repository workflow

- Always work directly on the local `main` branch by default, including for experiments, font builds, tests, documentation, and fixes.
- Before editing, check the repository root and current branch with `git rev-parse --show-toplevel` and `git status --short --branch`.
- If another branch is active, preserve existing work and switch to `main` when safe. If switching would overwrite or mix unrelated changes, stop and explain the conflict.
- Create or use another branch or worktree only when the user explicitly requests it.
- Keep only the current family in `fonts/static/` and `web/static/`. Use stable file and family names. Put experiments, previews and generated reports in ignored `build/` on main.
- Keep build logic in `tools/` and regression checks in `tests/`. A clean checkout must build without earlier releases, Git history or installed fonts.
- Edit the masters and OpenType data in `sources/`. Preserve quadratic point order and review instructions whenever topology changes. Keep generated binaries out of the input path.
- Run `python tools/build.py`, `python tests/audit.py` and `python tests/check.py` before committing font changes. Update the example, README and changelog when coverage changes.
- Run the Windows DirectWrite suite before committing font changes. Inspect any differences in build/grid-report.txt. Never automatically refresh tests/grid.txt to make a failing test pass.
- Record releases with local Git tags such as `v1.014`. Never move an existing tag or keep versioned package directories.
- Commit related changes together. Push to a remote only when explicitly requested.
