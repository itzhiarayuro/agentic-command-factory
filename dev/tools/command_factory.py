#!/usr/bin/env python3
"""Cola local de Command Factory y entrada común de agentes."""
import argparse
import hashlib
import subprocess
from contextlib import closing
import os
from pathlib import Path
import shutil
import sqlite3
import sys


ROOT = Path(__file__).resolve().parents[2]
POLICY = ROOT / '02-DOCS/wiki/COMMAND_FACTORY.md'
ENGINES = ('codex', 'opencode', 'gemini', 'claude', 'manual')


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    add = commands.add_parser('add', help='Registrar una instrucción o ticket')
    add.add_argument('project')
    add.add_argument('task')
    add.add_argument('--after', type=int, action='append', default=[])
    commands.add_parser('list', help='Ver la cola y sus estados')
    for action in ('start', 'block', 'unblock', 'review', 'revise', 'accept', 'show', 'open'):
        command = commands.add_parser(action)
        command.add_argument('id', type=int)
        if action in ('block', 'review', 'revise'):
            command.add_argument('note')
        if action == 'open':
            command.add_argument('--agent', choices=ENGINES, default='codex')
            command.add_argument('--dry-run', action='store_true')
    return parser


def project_path(name):
    root = Path(os.environ.get('FACTORY_PROJECTS', ROOT / 'dev/projects')).resolve()
    path = (root / name).resolve()
    if path.parent != root or name != path.name or not path.is_dir():
        raise ValueError(f'Proyecto inválido en {root}: {name}')
    return path


def required_text(value):
    value = value.strip()
    if not value:
        raise ValueError('Indica el texto de la tarea o la evidencia.')
    return value


def ticket(connection, number):
    result = connection.execute('SELECT * FROM tickets WHERE id = ?', (number,)).fetchone()
    if result is None:
        raise ValueError(f'No existe el ticket {number}.')
    return result


def dependencies(connection, number):
    return connection.execute(
        'SELECT t.id, t.state FROM dependencies d JOIN tickets t ON t.id = d.dependency '
        'WHERE d.ticket = ? ORDER BY t.id', (number,)
    ).fetchall()


def describe(connection, row):
    deps = ', '.join(f"{item['id']} ({item['state']})" for item in dependencies(connection, row['id']))
    return (f"#{row['id']} [{row['state']}] {row['project']} · {row['task']}"
            + (f"\n  Depende de {deps}" if deps else '')
            + (f"\n  {row['note']}" if row['note'] else '')
            + (f"\n  Worktree: {row['workspace']}" if row['workspace'] else ''))



def git(directory, *args):
    result = subprocess.run(['git', '-C', str(directory), *args], text=True,
                            capture_output=True, timeout=30)
    if result.returncode:
        raise ValueError(f"Git: {result.stderr.strip() or result.stdout.strip()}")
    return result.stdout.strip()


def workspace(connection, row):
    project = project_path(row['project'])
    if Path(git(project, 'rev-parse', '--show-toplevel')).resolve() != project:
        raise ValueError('El proyecto debe tener su propio repositorio Git.')
    database = Path(connection.execute('PRAGMA database_list').fetchone()['file'])
    path = (database.parent / 'worktrees' / f"ticket-{row['id']}").resolve()
    branch = f"feature/factory-{hashlib.sha256(str(database).encode()).hexdigest()[:8]}-{row['id']}"
    if row['workspace']:
        path = Path(row['workspace'])
    if path.exists():
        if (Path(git(path, 'rev-parse', '--show-toplevel')).resolve() != path
                or git(path, 'rev-parse', '--path-format=absolute', '--git-common-dir')
                != git(project, 'rev-parse', '--path-format=absolute', '--git-common-dir')
                or git(path, 'branch', '--show-current') != branch):
            raise ValueError('El worktree del ticket no coincide con su repositorio o rama.')
    else:
        if row['workspace']:
            raise ValueError(f'Falta el worktree del ticket. Recupera su carpeta antes de continuar: {path}')
        if git(project, 'status', '--porcelain'):
            raise ValueError('El checkout contiene cambios previos. Acuerda su base antes de activar el ticket.')
        git(project, 'rev-parse', '--verify', 'HEAD')
        for dep in connection.execute(
                'SELECT t.* FROM dependencies d JOIN tickets t ON t.id=d.dependency WHERE d.ticket=?',
                (row['id'],)):
            if dep['workspace'] and dep['project'] == row['project']:
                head = git(Path(dep['workspace']), 'rev-parse', 'HEAD')
                git(project, 'merge-base', '--is-ancestor', head, 'HEAD')
                if git(Path(dep['workspace']), 'status', '--porcelain'):
                    raise ValueError(f"La dependencia {dep['id']} tiene cambios sin integrar.")
        path.parent.mkdir(parents=True, exist_ok=True)
        # Reutiliza una rama que haya quedado después de una interrupción.
        branch_exists = subprocess.run(
            ['git', '-C', str(project), 'show-ref', '--verify', '--quiet', f'refs/heads/{branch}']
        ).returncode == 0
        if branch_exists:
            git(project, 'worktree', 'add', str(path), branch)
        else:
            git(project, 'worktree', 'add', '-b', branch, str(path), 'HEAD')
    connection.execute('UPDATE tickets SET workspace=? WHERE id=?', (str(path), row['id']))
    return path


def launch_ticket(connection, row, args):
    if row['state'] != 'active':
        raise ValueError('Activa el ticket antes de abrirlo.')
    directory = workspace(connection, row)
    prompt = (
        POLICY.read_text(encoding='utf-8')
        + f"\n\nTicket activo #{row['id']} · {row['project']}\n{row['task']}\n"
        + "Usa este ticket existente. Lee el contrato y las reglas del repositorio "
          "antes de editar. Registra la verificación con factory review al terminar."
    )
    if args.dry_run or args.agent == 'manual':
        print(f'Directorio: {directory}\nAgente: {args.agent}\n{prompt}')
        return None
    binary = shutil.which(args.agent)
    if binary is None:
        raise ValueError(f'{args.agent} no está disponible en PATH. Usa --agent manual para copiar el ticket.')
    if args.agent == 'opencode':
        return directory, [binary, str(directory), '--prompt', prompt]
    if args.agent == 'gemini':
        return directory, [binary, '--prompt-interactive', prompt]
    return directory, [binary, '--', prompt]


def run(connection, args):
    action = args.action
    if action == 'list':
        for row in connection.execute('SELECT * FROM tickets ORDER BY id'):
            print(describe(connection, row))
        return None
    if action == 'add':
        project_path(args.project)
        for number in args.after:
            ticket(connection, number)
        number = connection.execute(
            'INSERT INTO tickets (project, task) VALUES (?, ?)',
            (args.project, required_text(args.task))
        ).lastrowid
        connection.executemany(
            'INSERT INTO dependencies VALUES (?, ?)', [(number, dep) for dep in sorted(set(args.after))]
        )
        print(number)
        return None

    row = ticket(connection, args.id)
    if action == 'show':
        print(describe(connection, row))
        return None
    if action == 'open':
        return launch_ticket(connection, row, args)

    transitions = {
        'start': ('queued', 'active'),
        'block': ('active', 'blocked'),
        'unblock': ('blocked', 'queued'),
        'review': ('active', 'review'),
        'revise': ('review', 'queued'),
        'accept': ('review', 'accepted'),
    }
    previous, new = transitions[action]
    if row['state'] != previous:
        raise ValueError(f'El ticket {args.id} debe estar en {previous} para usar {action}.')
    if action == 'start':
        active = connection.execute("SELECT COUNT(*) FROM tickets WHERE state = 'active'").fetchone()[0]
        if active >= 3:
            raise ValueError('Ya hay tres tickets activos. Deja el siguiente en cola.')
        pending = [str(d['id']) for d in dependencies(connection, args.id) if d['state'] != 'accepted']
        if pending:
            raise ValueError(f'Dependencias pendientes: {", ".join(pending)}.')
        workspace(connection, row)
    note = required_text(args.note) if action in ('block', 'review', 'revise') else row['note']
    connection.execute('UPDATE tickets SET state = ?, note = ? WHERE id = ?', (new, note, args.id))
    print(describe(connection, ticket(connection, args.id)))
    return None


def main():
    args = arguments().parse_args()
    state = Path(os.environ.get('XDG_STATE_HOME', Path.home() / '.local/state'))
    database = Path(os.environ.get('FACTORY_DB', state / 'command-factory/queue.sqlite'))
    os.umask(0o077)
    try:
        database.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(database, timeout=30)) as connection, connection:
            connection.row_factory = sqlite3.Row
            connection.execute('PRAGMA foreign_keys = ON')
            connection.execute('BEGIN IMMEDIATE')
            connection.execute("""CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY,
                project TEXT NOT NULL,
                task TEXT NOT NULL,
                state TEXT NOT NULL DEFAULT 'queued',
                note TEXT NOT NULL DEFAULT ''
            )""")
            columns = {column['name'] for column in connection.execute('PRAGMA table_info(tickets)')}
            if 'workspace' not in columns:
                connection.execute("ALTER TABLE tickets ADD COLUMN workspace TEXT NOT NULL DEFAULT ''")
            connection.execute("""CREATE TABLE IF NOT EXISTS dependencies (
                ticket INTEGER NOT NULL REFERENCES tickets(id),
                dependency INTEGER NOT NULL REFERENCES tickets(id),
                PRIMARY KEY (ticket, dependency)
            )""")
            launch = run(connection, args)
        if launch is not None:
            directory, command = launch
            os.chdir(directory)
            os.execv(command[0], command)
    except (ValueError, OSError, sqlite3.Error, subprocess.TimeoutExpired) as error:
        print(f'factory: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
