# Command Factory

**Natural language in. Isolated work. Human-approved software out.**

[🇬🇧 English](#english) · [🇪🇸 Español](#español)

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Runtime](https://img.shields.io/badge/runtime-dependency--free-2ea44f)
![License](https://img.shields.io/badge/license-MIT-green)

---

## English

A tiny, dependency-free governance layer for coding agents.

Turn any request into a durable ticket → isolated Git worktree → explicit
`context → act → verify` loop → human review gate.

Works with **Codex, OpenCode, Gemini, Claude**, or a manual workflow through one
queue. No shared dirty checkouts. Less lost work. Less chaos.

### The problem

Agent chats are fast. Parallel agent work is messy.

You end up with:

- Half-finished branches
- Untracked changes
- “Which worktree was this again?”
- Hard-to-review diffs
- No history of decisions

Command Factory makes the path visible:

```text
natural language
      ↓
   ticket
      ↓
   context
      ↓
isolated worktree
      ↓
     act
      ↓
   verify
      ↓
human review → accept / revise
```

Simple. Visible. Recoverable.

### Features

- **Durable tickets** — every request is tracked
- **Isolated Git worktrees** — clean parallel work
- **Explicit loop** — context → act → verify
- **Human gate** — nothing is accepted without review
- **Dependency support** — `--after` for sequential work
- **Up to 3 active tickets** at once
- **SQLite persistence** — survives restarts
- **Deterministic recovery** — worktrees can be recovered after interruption
- **Zero runtime dependencies** — Python standard library + Git
- **Agent agnostic** — Codex, OpenCode, Gemini, Claude, or manual

### Quick start

```bash
git clone https://github.com/itzhiarayuro/agentic-command-factory.git
cd agentic-command-factory

mkdir -p "$HOME/.local/bin"
ln -sf "$PWD/dev/tools/command_factory.py" "$HOME/.local/bin/factory"
export PATH="$HOME/.local/bin:$PATH"

factory list
```

Point it at your projects:

```bash
export FACTORY_PROJECTS="$HOME/src"
```

The queue lives at `${XDG_STATE_HOME:-$HOME/.local/state}/command-factory/queue.sqlite`.
Use `FACTORY_DB` to choose another location.

### Daily workflow

```bash
# Create a ticket
factory add storefront "Add CSV export with tests"

# Start it
factory start 1

# Open with your preferred agent
factory open 1 --agent codex     # or opencode, gemini, claude, manual

# Work happens in the printed worktree

# Review
factory review 1 "Unit tests pass, export verified manually"

# Accept (human decision)
factory accept 1
```

Need sequential work?

```bash
factory add storefront "Add PDF export" --after 1
```

### What this is not

- Not a security sandbox
- Not an autonomous deployment system
- Not a policy enforcer for external agents

It coordinates. You stay in control.

Keep credentials out of tickets and worktrees. Review agent changes. Use your
project’s CI and deployment controls.

### Verify

```bash
python3 -m unittest discover -s dev/tools/tests -p 'test_*.py' -q
python3 dev/tools/command_factory.py --help
```

### License

MIT. See [LICENSE](LICENSE).

Contributions welcome. Include tests for behavior changes.

---

## Español

Una capa pequeña y sin dependencias para gobernar el trabajo con agentes de
programación.

Convierte cualquier instrucción en ticket duradero → worktree Git aislado →
ciclo explícito de `contexto → acción → verificación` → revisión humana.

Funciona con **Codex, OpenCode, Gemini, Claude** o un flujo manual mediante una
misma cola. Sin checkouts sucios compartidos. Menos trabajo perdido. Menos caos.

### El problema

Los chats con agentes son rápidos. El trabajo paralelo suele ser desordenado.

Terminas con:

- Ramas a medio terminar
- Cambios sin seguimiento
- “¿En cuál worktree estaba esto?”
- Diffs difíciles de revisar
- Ningún historial de decisiones

Command Factory hace visible el recorrido:

```text
lenguaje natural
       ↓
    ticket
       ↓
   contexto
       ↓
worktree aislado
       ↓
    acción
       ↓
 verificación
       ↓
revisión humana → aceptar / revisar
```

Simple. Visible. Recuperable.

### Funciones

- **Tickets duraderos** — cada instrucción queda registrada
- **Worktrees Git aislados** — trabajo paralelo limpio
- **Ciclo explícito** — contexto → acción → verificación
- **Puerta humana** — nada se acepta sin revisión
- **Dependencias** — `--after` para trabajo secuencial
- **Hasta 3 tickets activos** al mismo tiempo
- **Persistencia SQLite** — sobrevive a reinicios
- **Recuperación determinista** — los worktrees pueden recuperarse tras una interrupción
- **Cero dependencias de ejecución** — biblioteca estándar de Python + Git
- **Agente independiente** — Codex, OpenCode, Gemini, Claude o manual

### Inicio rápido

```bash
git clone https://github.com/itzhiarayuro/agentic-command-factory.git
cd agentic-command-factory

mkdir -p "$HOME/.local/bin"
ln -sf "$PWD/dev/tools/command_factory.py" "$HOME/.local/bin/factory"
export PATH="$HOME/.local/bin:$PATH"

factory list
```

Indícale dónde están tus proyectos:

```bash
export FACTORY_PROJECTS="$HOME/src"
```

La cola queda en `${XDG_STATE_HOME:-$HOME/.local/state}/command-factory/queue.sqlite`.
Usa `FACTORY_DB` para elegir otra ubicación.

### Flujo diario

```bash
# Crear un ticket
factory add storefront "Añadir exportación CSV con pruebas"

# Activarlo
factory start 1

# Abrirlo con tu agente preferido
factory open 1 --agent codex     # o opencode, gemini, claude, manual

# El trabajo ocurre en el worktree mostrado

# Enviar a revisión
factory review 1 "Pruebas unitarias correctas, exportación verificada manualmente"

# Aceptar (decisión humana)
factory accept 1
```

¿Necesitas trabajo secuencial?

```bash
factory add storefront "Añadir exportación PDF" --after 1
```

### Lo que no es

- No es un sandbox de seguridad
- No es un sistema de despliegue autónomo
- No obliga a agentes externos a cumplir una política

Coordina. Tú mantienes el control.

Mantén las credenciales fuera de tickets y worktrees. Revisa los cambios de los
agentes. Usa la CI y los controles de despliegue de tu proyecto.

### Verificación

```bash
python3 -m unittest discover -s dev/tools/tests -p 'test_*.py' -q
python3 dev/tools/command_factory.py --help
```

### Licencia

MIT. Consulta [LICENSE](LICENSE).

Las contribuciones son bienvenidas. Incluye pruebas cuando cambies el comportamiento.

---

**Star if you want cleaner agent workflows.**
**Fork if you want to make it better.**
