#!/usr/bin/env python3
"""Policy hook for AI agents working on this repository (Cline-native).

This script is the single source of the repository tool-call policy. It is
invoked by the executable hooks in `.clinerules/hooks/` (PreToolUse /
PostToolUse), which Cline runs for workspace projects. The event name is
passed as the first CLI argument (`preToolUse` or `postToolUse`) because the
Cline payload does not carry a top-level event field.

Accepted stdin payload shapes:
  - Cline VS Code extension: {"preToolUse": {"toolName": ..., "parameters": {...}}, ...}
  - Cline CLI / SDK:         {"tool_call": {"name": ..., "input": {...}}, ...}
  - Legacy home-grown:       {"toolName": ..., "toolArgs": {...}}

Response contract printed to stdout:
  - allow: {} (or {"cancel": false})
  - block: {"cancel": true, "errorMessage": "<reason>"} (PreToolUse only)
  - PostToolUse reminders use {"additionalContext": ...}; surfaces that do
    not understand the key ignore it.
"""

import json
import re
import sys
from typing import Any


def deep_find(value: Any, target_keys: set, found: list) -> None:
    if isinstance(value, dict):
        for key, item in value.items():
            if key in target_keys:
                found.append(item)
            deep_find(item, target_keys, found)
    elif isinstance(value, list):
        for item in value:
            deep_find(item, target_keys, found)


def json_out(payload: dict) -> None:
    sys.stdout.write(json.dumps(payload))


# The payload does not carry a top-level event name, so the hook wrappers pass it as the first argument.
event_name = sys.argv[1] if len(sys.argv) > 1 else ""

raw = sys.stdin.read()

try:
    data = json.loads(raw) if raw.strip() else {}
except json.JSONDecodeError:
    data = {}

if not isinstance(data, dict):
    data = {}


def normalize(value: Any) -> Any:
    # The extension payload JSON-stringifies nested values (e.g. parameters);
    # parse those back so deep_find can see through them.
    if isinstance(value, str):
        stripped = value.strip()
        if stripped.startswith("{") or stripped.startswith("["):
            try:
                return normalize(json.loads(stripped))
            except json.JSONDecodeError:
                return value
        return value
    if isinstance(value, dict):
        return {key: normalize(item) for key, item in value.items()}
    if isinstance(value, list):
        return [normalize(item) for item in value]
    return value


data = normalize(data)

# Normalize the tool name across payload shapes: preToolUse/postToolUse.toolName
# (extension), tool_call.name / tool_result.name (CLI), or legacy toolName.
tool_name = ""
for section_key, name_key in (
    ("preToolUse", "toolName"),
    ("postToolUse", "toolName"),
    ("tool_call", "name"),
    ("tool_result", "name"),
):
    section = data.get(section_key)
    if isinstance(section, dict) and section.get(name_key):
        tool_name = str(section[name_key])
        break
if not tool_name and data.get("toolName"):
    tool_name = str(data["toolName"])

# Collect every candidate command from anywhere in the payload.
command_candidates: list = []
deep_find(data, {"command", "commands"}, command_candidates)
commands: list = []
for item in command_candidates:
    if isinstance(item, str):
        commands.append(item)
    elif isinstance(item, list):
        for entry in item:
            if isinstance(entry, str):
                commands.append(entry)
            elif isinstance(entry, dict) and entry.get("command"):
                commands.append(str(entry["command"]))
combined_commands = "\n".join(commands)

# Collect every candidate path from anywhere in the payload.
path_candidates: list = []
deep_find(data, {"filePath", "file_path", "path", "filePaths", "files"}, path_candidates)
paths_text = json.dumps(data, default=str) + "\n" + "\n".join(str(item) for item in path_candidates)

# Tools that write or modify files. Cline's file-writing tool is `editor`;
# `apply_patch` and the legacy Roo/Cline names are kept for portability.
EDIT_TOOLS = {"editor", "apply_patch", "edit", "create", "str_replace_editor", "write_to_file", "replace_in_file"}


def block(reason: str) -> None:
    json_out({"cancel": True, "errorMessage": reason})


if event_name == "preToolUse":
    # Never-commit policy: history-mutating git subcommands are blocked; read-only
    # inspection (git log, git status, git diff, git show, git branch, git tag -l,
    # git fetch, git reflog, bare git reset) passes through. This repository holds
    # reusable workflows and composite actions, not deployable infrastructure.
    git_history_mutation = re.search(
        r"(^|[\s;&|])git\s+(?:"
        r"commit|push|pull|merge|rebase|revert|cherry-pick|am|filter-branch|filter-repo"
        r"|reset\s+\S"
        r"|tag\s+(?!-l\b|--list\b|-n\b|--contains\b)\S"
        r")",
        combined_commands,
        re.IGNORECASE,
    )
    if git_history_mutation:
        block(
            "Git history mutations are blocked by the repository never-commit policy. Agents must not run git commit, push, pull, merge, rebase, revert, cherry-pick, am, filter-branch/filter-repo, reset (with arguments), or tag creation/deletion. Read-only inspection (git log, git status, git diff, git show, git branch, git tag -l, git fetch, git reflog, bare git reset) is allowed. The user performs all history operations manually from their own terminal."
        )
        sys.exit(0)

    json_out({"cancel": False})
    sys.exit(0)

if event_name == "postToolUse":
    workflow_touched = tool_name in EDIT_TOOLS and re.search(
        r"\.github/workflows/.*\.(yml|yaml)",
        paths_text,
        re.IGNORECASE,
    )
    action_touched = tool_name in EDIT_TOOLS and re.search(
        r"\.github/actions/.*\.(yml|yaml)",
        paths_text,
        re.IGNORECASE,
    )

    messages: list = []
    if workflow_touched:
        messages.append(
            "Workflow files changed. Before finishing, run actionlint over the changed workflow files, and update the README.md workflow catalog if inputs or behavior changed."
        )
    if action_touched:
        messages.append(
            "Composite action files changed. Action inputs are an API: keep any new input optional with a behavior-preserving default, and document it in README.md."
        )

    if messages:
        json_out({"additionalContext": "\n".join(messages)})
        sys.exit(0)

    json_out({})
    sys.exit(0)

# Unknown event: allow and stay silent.
json_out({})