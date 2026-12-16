import os
from pathlib import Path
import subprocess
import sqlite3
import tempfile
import unittest


FACTORY = Path(__file__).resolve().parents[1] / 'command_factory.py'


class FactoryTests(unittest.TestCase):
    def test_legacy_queue_and_dependency_code_must_be_integrated(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / 'projects/demo'
            project.mkdir(parents=True)
            self.init_repo(project)
            database = root / 'queue.sqlite'
            with sqlite3.connect(database) as connection:
                connection.execute("CREATE TABLE tickets (id INTEGER PRIMARY KEY, project TEXT, task TEXT, state TEXT DEFAULT 'queued', note TEXT DEFAULT '')")
                connection.execute("INSERT INTO tickets VALUES (1, 'demo', 'Legacy', 'active', '')")
            env = dict(os.environ, FACTORY_PROJECTS=str(project.parent), FACTORY_DB=str(database))
            def run(*args, expected=0):
                result = subprocess.run(['python3', str(FACTORY), *args],
                                        env=env, text=True, capture_output=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                return result.stdout
            path = Path(run('open', '1', '--agent', 'manual').splitlines()[0].removeprefix('Directorio: '))
            (path / 'feature.txt').write_text('Dependency')
            subprocess.run(['git', '-C', str(path), 'add', '.'], check=True)
            subprocess.run(['git', '-C', str(path), 'commit', '-qm', 'Dependency'], check=True)
            run('review', '1', 'Validado')
            run('accept', '1')
            run('add', 'demo', 'Consumer', '--after', '1')
            run('start', '2', expected=1)
            branch = subprocess.check_output(['git', '-C', str(path), 'branch', '--show-current'], text=True).strip()
            subprocess.run(['git', '-C', str(project), 'merge', '--ff-only', branch], check=True, capture_output=True)
            run('start', '2')
            next_path = Path(run('open', '2', '--agent', 'manual').splitlines()[0].removeprefix('Directorio: '))
            self.assertEqual((next_path / 'feature.txt').read_text(), 'Dependency')

    def init_repo(self, project):
        subprocess.run(['git', 'init', '-q', str(project)], check=True)
        subprocess.run(['git', '-C', str(project), 'config', 'user.name', 'Factory Test'], check=True)
        subprocess.run(['git', '-C', str(project), 'config', 'user.email', 'factory@example.invalid'], check=True)
        (project / 'README.md').write_text('Fixture')
        subprocess.run(['git', '-C', str(project), 'add', '.'], check=True)
        subprocess.run(['git', '-C', str(project), 'commit', '-qm', 'Fixture'], check=True)

    def test_three_worktrees_survive_restart_and_fourth_waits(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / 'projects/demo'
            project.mkdir(parents=True)
            self.init_repo(project)
            env = dict(os.environ, FACTORY_PROJECTS=str(project.parent),
                       FACTORY_DB=str(root / 'queue.sqlite'))

            def run(*args, expected=0):
                result = subprocess.run(['python3', str(FACTORY), *args],
                                        env=env, text=True, capture_output=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                return result.stdout

            for number in range(1, 5):
                run('add', 'demo', f'Tarea {number}')
            processes = [
                subprocess.Popen(['python3', str(FACTORY), 'start', str(number)],
                                 env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                for number in range(1, 5)
            ]
            for process in processes:
                process.communicate(timeout=30)
            self.assertEqual(sorted(p.returncode for p in processes), [0, 0, 0, 1])
            listing = run('list')
            active = [line.split()[0][1:] for line in listing.splitlines() if '[active]' in line]
            queued = [line.split()[0][1:] for line in listing.splitlines() if '[queued]' in line]
            paths = []
            for number in active:
                first = run('open', number, '--agent', 'manual').splitlines()[0]
                path = Path(first.removeprefix('Directorio: '))
                paths.append(path)
                self.assertEqual(first, run('open', number, '--agent', 'manual').splitlines()[0])
            self.assertEqual(len(set(paths)), 3)
            (paths[0] / 'private.txt').write_text('ticket edit')
            self.assertFalse((project / 'private.txt').exists())
            run('block', active[0], 'Pendiente')
            run('start', queued[0])
            self.assertIn('Pendiente', run('list'))

    def test_failed_git_and_dirty_checkout_leave_ticket_queued(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / 'projects/demo'
            project.mkdir(parents=True)
            env = dict(os.environ, FACTORY_PROJECTS=str(project.parent),
                       FACTORY_DB=str(root / 'queue.sqlite'))
            def run(*args):
                return subprocess.run(['python3', str(FACTORY), *args], env=env,
                                      text=True, capture_output=True)
            self.assertEqual(run('add', 'demo', 'Implementar').returncode, 0)
            self.assertEqual(run('start', '1').returncode, 1)
            self.init_repo(project)
            (project / 'README.md').write_text('Trabajo previo')
            self.assertEqual(run('start', '1').returncode, 1)
            self.assertIn('[queued]', run('list').stdout)
            self.assertEqual((project / 'README.md').read_text(), 'Trabajo previo')
            (project / 'README.md').write_text('Fixture')
            self.assertEqual(run('start', '1').returncode, 0)

    def test_queue_enforces_dependencies_and_human_review(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / 'projects' / 'demo'
            project.mkdir(parents=True)
            self.init_repo(project)
            env = dict(os.environ, FACTORY_PROJECTS=str(root / 'projects'),
                       FACTORY_DB=str(root / 'queue.sqlite'))

            def run(*args, expected=0):
                result = subprocess.run(['python3', str(FACTORY), *args],
                                        env=env, text=True, capture_output=True)
                self.assertEqual(result.returncode, expected, result.stderr)
                return result.stdout

            self.assertIn('1', run('add', 'demo', 'Escribir prueba'))
            self.assertIn('2', run('add', 'demo', 'Implementar', '--after', '1'))
            run('start', '2', expected=1)
            run('start', '1')
            run('add', 'demo', 'Revisar documentación')
            run('start', '3')
            self.assertIn('Escribir prueba', run('open', '1', '--agent', 'opencode', '--dry-run'))
            run('review', '1', 'Prueba ejecutada y aprobada')
            run('start', '2', expected=1)
            run('accept', '1')
            run('start', '2')
            run('block', '2', 'Falta una muestra del usuario')
            self.assertIn('Falta una muestra', run('list'))

    def test_open_opencode_passes_project_and_existing_ticket(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / 'projects' / 'demo'
            project.mkdir(parents=True)
            self.init_repo(project)
            opencode = root / 'opencode'
            opencode.write_text('#!/bin/sh\nprintf "%s\\n" "$PWD" "$@"\n')
            opencode.chmod(0o700)
            env = dict(os.environ, FACTORY_PROJECTS=str(project.parent),
                       FACTORY_DB=str(root / 'queue.sqlite'),
                       PATH=f"{root}:{os.environ['PATH']}")

            def run(*args):
                return subprocess.check_output(['python3', str(FACTORY), *args], env=env, text=True)

            ticket = run('add', 'demo', 'Revisar el formulario').strip()
            run('start', ticket)
            result = run('open', ticket, '--agent', 'opencode')
            lines = result.splitlines()
            self.assertNotEqual(lines[0], str(project))
            self.assertEqual(lines[:3], [lines[0], lines[0], '--prompt'])
            self.assertTrue((Path(lines[0]) / '.git').is_file())
            self.assertIn(f'Ticket activo #{ticket}', result)
            self.assertIn('Revisar el formulario', result)


if __name__ == '__main__':
    unittest.main()
