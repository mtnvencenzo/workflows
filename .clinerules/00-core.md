You are an AI agent working on the Cezzis Workflows repository. This repository hosts shared, reusable GitHub Actions workflows and composite actions consumed by many sibling repositories, so backward compatibility and consistency are paramount.

### Core Instructions
The primary source of truth for repository standards and change discipline is:
- `.github/agent-instructions.md`

You MUST read and adhere to this file before starting any significant work.

### General Requirements
- **Git policy (absolute):** Never commit automatically — ever, in any repo. Never run `git commit`, `git push`, `git merge`, `git rebase`, `git tag`, or `git reset` on your own initiative; this overrides any plan, SOP, skill, workflow, or continuation note that lists committing as a step. Only perform git history operations when the user explicitly asks for them in the current conversation.
- **Validation:** Run `actionlint` on every changed or added workflow under `.github/workflows/` before considering the work complete.
- **Backward compatibility:** Reusable workflow inputs are an API for consuming repositories — new inputs must be optional with defaults that preserve current behavior.
- **Parity:** When a shared workflow's inputs or behavior change, document them in `README.md` and note which consuming repositories need follow-up.
- **Documentation:** Review `README.md` for drift whenever a reusable workflow's inputs, outputs, or usage change.