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

## Font quality priorities

Resolve trade-offs in this order, highest priority first.

1. Visual quality and readability.
2. Rendering consistency across sizes, weights and platforms.
3. Rendering performance.
4. File size.

For file-size optimizations, preserve the small-size weight cap and require pixel-identical rendering. Compare the candidate against the current fonts under matching conditions across affected static and variable faces in TTF and WOFF2. Reject the optimization if even one pixel changes. Report what was tested and any gaps in coverage.

## Letterform review

- Use the current verified Lumeo build as the baseline. Reproduce a suspected defect in text. Identify what becomes hard to distinguish and check whether the problem persists in the enlarged outline or appears only on a particular pixel grid.
- Use Lumeo at 40 px and weight 500 in the relevant slope to identify characteristic features. Check those features at 40 px at the target weight and in the master outlines. For example, keep the inner counter and exit of @ open, and preserve the gap between T and M and the central notch of M in ™.
- Judge the result at its actual raster size and target weight. A reduced large sample can help diagnose a lost feature. Do not use it as a pixel target or match the darkness of every weight to Medium. When evaluating a proposed rule, check previously clear cases as well as flagged cases and report both gains and regressions.
- Develop each correction from Lumeo's own forms. Compare related glyphs, proportions, stroke darkness, joins, openings and spacing within the family. A lower flag count alone is insufficient reason to change a glyph.
- Accept changes only when a matched Lumeo before-and-after comparison shows a readability or consistency benefit under the conditions below. Preserve a clearer existing fit and document unresolved trade-offs.

## Small-text visual review

- Review small text in context at actual size as well as enlarged glyphs. Include Latin and Cyrillic words, numbers and crowded symbols in light and dark text samples. Check upright and italic styles, light through heavy weights, and variable weights near transitions.
- Compare matched before and after samples at several display scales, including fractional scaling. Check five viewing distances from very close through close, medium, mid-range and far. When physical checks are unavailable, simulate the change in apparent size from the same rendered pixels. Label the distance assumptions and distinguish simulation from physical observation.
- Check for uneven darkness, abrupt changes in weight, closed openings, merged marks, stray pixels and loss of readability in the line. Report the sizes, weights, scales, viewing conditions and any remaining limitations. Passing a glyph test alone does not establish readability.

## Efficient local checks

- Use the project virtual environment and patched FreeType as described in docs/build.md. Run `python tools/dev.py` from the root. On this workstation, `./tools/dev.ps1` is the equivalent launcher when present. Prefer one long wait for a running command. Do not poll temporary folders.
- For shape triage use `./tools/dev.ps1 analyze` and start with **Inspect first** in `build/shape-analysis.md`. Read individual JSON cases only when needed. This local analysis uses no AI service. Standard `check` and `verify` already run it.
- For diagnosis, try `probe "01:23:45" --px 22 --weight 400 --base HEAD` on built files. Omit `--base` for current metrics. Use the existing focused tests for stroke shape.
- For font changes run `verify` once after edits. It builds, then runs audit, check (including DirectWrite), weight steps, both browsers and the specimen. Use `check` only when the current fonts are already built. For specimen-only edits use `ui`. Append `--package` to refresh README images and local archives. Run `artwork` alone to regenerate the three README images from built fonts using `tools/artwork.json`. Review the output and commit any changes with the release.
- Read the short result first. Inspect only failed stage logs in `build/dev/` and relevant reports. Do not rerun nested tests after a pass. Keep CI and release checks intact.

## Type specimen

- Keep one reusable specimen in `examples/index.html` with an English interface. Give Latin and Cyrillic the same space, styling and controls. Load the current static and variable files via their relative stylesheets. Reuse this page after a build instead of generating new HTML or screenshots unless the user asks for them.

## Required release contents

- Every release must include 18 static faces. Ship upright and italic styles for Thin (100), ExtraLight (200), Light (300), Regular (400), Medium (500), SemiBold (600), Bold (700), ExtraBold (800) and Black (900).
- Ship two variable fonts, Variable Regular (upright) and Variable Italic. Both must cover the full continuous `wght` range from 100 to 900.
- Build every face from the same revision in both TTF and WOFF2 with the same release version. Include all 20 TTF files in Desktop, all 20 WOFF2 files in Web and all 40 font files in Complete.
- Before tagging or publishing, verify the archive contents, styles, versions and axis ranges. Compare each static face with its matching variable instance in DirectWrite at 9–32 px. Review differences in alignment, stroke weight, counters and antialiasing. Block release if the set is incomplete or a rendering regression remains unresolved.
