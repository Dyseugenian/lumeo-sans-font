# Repository workflow

- Always work directly on the local `main` branch by default, including for experiments, font builds, tests, documentation, and fixes.
- Before editing, check the repository root and current branch with `git rev-parse --show-toplevel` and `git status --short --branch`.
- If another branch is active, preserve existing work and switch to `main` when safe. If switching would overwrite or mix unrelated changes, stop and explain the conflict.
- Create or use another branch or worktree only when the user explicitly requests it.
- Keep experimental builds in `lab/` on `main`. Keep published font packages unchanged until a release update is requested.
- Commit related changes together. Push to a remote only when explicitly requested.
