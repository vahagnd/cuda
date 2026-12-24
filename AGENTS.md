# Git rules

- Work only on the `develop` branch. Before editing or committing, check the current branch with `git branch --show-current`. If it is not `develop`, stop and tell the user.
- Never touch `main`: do not switch to it, commit, merge into it, rebase, reset, pull or push it. It is reserved for updates from the original repo, and the user updates it themselves.
- Reading `main` is fine (`git log main`, `git diff main`). Merge `main` into `develop` only when the user asks.
- `origin` is the user's fork (`vahagnd/cuda`). Push only there, and only `develop`.
- `upstream` is the original repo (`gagikh/cuda`). Never push to it, never open pull requests, issues or comments on it, and do not re-enable its disabled push URL.

# Working rules

- If anything about a request is unclear or ambiguous, always ask the user before acting. Do not guess.
