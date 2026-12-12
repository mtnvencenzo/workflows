# Workflows Repository — Agent Instructions

## Instruction Precedence

- Treat this file as the source of truth for repository standards and change discipline.
- If a requirement appears in both this file and a consuming repository's instructions, follow the stricter interpretation for changes made here.

## Git Policy (absolute)

- **Never commit automatically — ever, in any repo.** Do not run `git commit`, `git push`, `git merge`, `git rebase`, `git tag`, `git reset`, or any other history-changing git command on your own initiative.
- This rule overrides any plan, SOP, skill, workflow, or continuation note that lists committing as a step: prepare the changes and leave the commit to the user.
- Only perform a git history operation when the user explicitly asks for that exact operation in the current conversation.

## Repository Shape

- `.github/workflows/` holds the shared reusable workflows consumed by sibling repositories via `uses:` (e.g., `nextjs-build.yaml`, `react-build.yaml`, `dotnet-build.yaml`, `py-build.yaml`, `terraform-plan-and-apply.yaml`, `cypress-runner.yaml`).
- `.github/actions/` holds shared composite actions, each defined by an `action.yaml` (`api-call`, `check-release-version`, `create-release`, `purge-acr-manifests`).
- `README.md` is the catalog of reusable workflows, composite actions, and maintenance scripts; keep it in sync with the files it documents.
- The root shell scripts (`delete-old-workflow-runs.sh`, `purge-old-acr-images.sh`) are operational maintenance utilities, not part of the reusable CI surface.

## Change Discipline

- Reusable workflow inputs are an API: new inputs must be optional, with defaults that preserve current behavior for existing callers (e.g., `package_manager` in `nextjs-build.yaml` defaults to `yarn`).
- Never change an existing input's default, remove an input, or alter shared step behavior without an explicit, user-approved migration note for consuming repositories.
- Validate every changed or added workflow under `.github/workflows/` with `actionlint` before considering the work complete.
- When a shared workflow gains or changes inputs, document them in `README.md` so consuming repositories can adopt them deliberately.
- Keep changes minimal and local; do not reformat or restructure unrelated workflows.