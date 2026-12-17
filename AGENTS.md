# Repository workflow

- Always work directly on the local `main` branch by default, including for experiments, font builds, tests, documentation, and fixes.
- Before editing, check the repository root and current branch with `git rev-parse --show-toplevel` and `git status --short --branch`.
- If another branch is active, preserve existing work and switch to `main` when safe. If switching would overwrite or mix unrelated changes, stop and explain the conflict.
- Create or use another branch or worktree only when the user explicitly requests it.
- Keep only the current family in `fonts/static/`, `fonts/variable/`, `web/static/` and `web/variable/`. Use stable file and family names. Put experiments, previews and generated reports in ignored `build/` on main.
- Keep build logic in `tools/` and regression checks in `tests/`. A clean checkout must build without earlier releases, Git history or installed fonts.
- Edit the masters and OpenType data in `sources/`. Preserve quadratic point order and review instructions whenever topology changes. Keep generated binaries out of the input path.
- Run `python tools/build.py`, `python tests/audit.py` and `python tests/check.py` before committing font changes. Update the example, README and changelog when coverage changes.
- Run the Windows DirectWrite suite before committing font changes. Inspect any differences in build/grid-report.txt. Never automatically refresh tests/grid.txt to make a failing test pass.
- Record releases with local Git tags such as `v1.014`. Never move an existing tag or keep versioned package directories.
- Commit related changes together. Push to a remote only when explicitly requested.

## Type specimen

- Keep one reusable specimen in `examples/index.html` with an English interface. Give Latin and Cyrillic the same space, styling and controls. Load the current static and variable files via their relative stylesheets. Reuse this page after a build instead of generating new HTML or screenshots unless the user asks for them.

## Required release contents

- Every release must include 18 static faces. Ship upright and italic styles for Thin (100), ExtraLight (200), Light (300), Regular (400), Medium (500), SemiBold (600), Bold (700), ExtraBold (800) and Black (900).
- Ship two variable fonts, Variable Regular (upright) and Variable Italic. Both must cover the full continuous `wght` range from 100 to 900.
- Build every face from the same revision in both TTF and WOFF2 with the same release version. Include all 20 TTF files in Desktop, all 20 WOFF2 files in Web and all 40 font files in Complete.
- Before tagging or publishing, verify the archive contents, styles, versions and axis ranges. Compare each static face with its matching variable instance in DirectWrite at 9–32 px. Review differences in alignment, stroke weight, counters and antialiasing. Block release if the set is incomplete or a rendering regression remains unresolved.
