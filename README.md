# Command Factory

### Natural language in. Isolated work. Human-approved software out.

Command Factory is a small, dependency-free governance layer for coding agents.
It gives every request a durable ticket, a Git worktree, an explicit
`context → act → verify` loop, and a human review gate. Codex, OpenCode, Gemini,
Claude, or a manual workflow can use the same queue without sharing a dirty
checkout.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Dependencies](https://img.shields.io/badge/runtime-dependency--free-2ea44f)
![License](https://img.shields.io/badge/license-MIT-green)

## Why it exists

Agent chats are fast, but untracked parallel work is hard to review. Command
Factory makes the path visible:

```text
natural language → ticket → context → isolated worktree → act → verify
                                      ↓
                              human review → accept / revise
```

It supports up to three independent active tickets, SQLite persistence,
dependency gates, deterministic worktree recovery, and foreground launch of
the agent you choose.

## Install locally

```bash
git clone https://github.com/OWNER/agentic-command-factory.git
cd agentic-command-factory
mkdir -p "$HOME/.local/bin"
ln -sf "$PWD/dev/tools/command_factory.py" "$HOME/.local/bin/factory"
export PATH="$HOME/.local/bin:$PATH"
factory list
```

The command expects project repositories under `dev/projects` relative to the
checkout by default. Point it at another collection with:

```bash
export FACTORY_PROJECTS="$HOME/src"
```

The queue is stored at `${XDG_STATE_HOME:-$HOME/.local/state}/command-factory/queue.sqlite`.
Use `FACTORY_DB` for a different location. The database is created with a
private umask and is not part of this repository.

## Daily loop

```bash
factory add storefront "Add CSV export with tests"
factory start 1
factory open 1 --agent codex       # or opencode, gemini, claude, manual
# work happens in the printed Git worktree
factory review 1 "Unit tests pass; export checked manually"
factory accept 1                   # human decision
```

For independent work, start separate tickets. For dependent work, register the
relationship with `factory add PROJECT "task" --after 1`; the dependency must
be accepted and integrated before the next ticket starts.

## What this is not

This is a coordination tool, not a security sandbox or autonomous deployment
system. It cannot force an external chat client to obey a policy, isolate
network services, or decide whether production is safe. Keep credentials out of
tickets and worktrees, review agent changes, and use each project's CI and
deployment controls.

## Verify

```bash
python3 -m unittest discover -s dev/tools/tests -p 'test_*.py' -q
python3 dev/tools/command_factory.py --help
```

## License

MIT. See [LICENSE](LICENSE). Contributions are welcome through normal GitHub
pull requests and should include tests for behavior changes.
