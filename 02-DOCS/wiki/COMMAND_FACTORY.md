# Command Factory policy

Command Factory is a local governance layer for agent-assisted software work.
It turns a natural-language request into a ticket, gives it an isolated Git
worktree, and keeps a human review gate before acceptance.

## Operating contract

1. Identify the target project and read its local instructions and docs.
2. Add the request with `factory add PROJECT "task"` and start it before editing.
3. Clarify material ambiguity and write a task contract with acceptance criteria.
4. Work only in the worktree returned by `factory show ID`.
5. Use tests and the project's own verification commands.
6. Send evidence with `factory review ID "evidence"`.
7. A human accepts with `factory accept ID` or requests changes with `factory revise ID "..."`.

Up to three independent tickets may be active. Dependencies must be accepted
and integrated into the primary branch before a dependent ticket starts.

## Honest boundaries

The queue coordinates commands, state, and worktrees. It does not sandbox the
operating system, force compliance in a direct chat, run a daemon, or deploy to
production. Each agent must be explicitly launched and remains in the foreground.
Deployment requires a separate decision by the project owner.

## Commands

```bash
factory add my-project "Implement the export flow"
factory list
factory start 1
factory open 1 --agent codex
factory review 1 "Tests: ...; manual checks: ..."
factory accept 1
```

The default project directory is `dev/projects` relative to this checkout. Set
`FACTORY_PROJECTS` to use another directory and `FACTORY_DB` to choose the queue
database. The default database is under `${XDG_STATE_HOME:-~/.local/state}`.
