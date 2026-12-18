"""Exercise login routing without resolving or printing any real credentials."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import launch


class Launcher(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)

    @patch('launch.subprocess.run')
    def test_missing_login_uses_pi_browser_flow(self, run):
        run.return_value.returncode = 0
        with patch('launch.sys.stdin.isatty', return_value=True):
            launch.model_login()
        self.assertEqual(run.call_args_list[0].args[0],
                         [launch.PI, 'auth', 'login', launch.MODEL.split('/', 1)[0]])
        self.assertEqual(run.call_args_list[1].args[0],
                         [launch.PI, 'auth', 'check', '--model', launch.MODEL])

    @patch('launch.subprocess.run')
    def test_check_never_logs_in(self, run):
        run.return_value.returncode = 1
        with patch('sys.argv', ['launcher', '--check', '--no-research']):
            self.assertEqual(launch.main(), 1)
        run.assert_called_once()
        self.assertIn('--no-refresh', run.call_args.args[0])
        self.assertNotIn('--credentials', run.call_args.args[0])

    @patch('launch.subprocess.run')
    def test_parallel_needs_a_positive_status(self, run):
        run.return_value.returncode = 0
        for body in (b'{}', b'{"authenticated":false}', b'invalid'):
            run.return_value.stdout = body
            self.assertFalse(launch.research_ready())
        run.return_value.stdout = b'{"authenticated":true}'
        self.assertTrue(launch.research_ready())

    @patch('launch.socket.socket')
    @patch('launch.os.execv')
    @patch('launch.subprocess.run')
    def test_existing_login_opens_only_loopback_without_prompt(self, run, execute, sock):
        run.return_value.returncode = 0
        with patch('sys.argv', ['launcher', '--no-research']):
            launch.main()
        run.assert_called_once()
        self.assertEqual(os.environ['DIALECTIC_RESEARCH'], '0')
        self.assertEqual(execute.call_args.args[1][-4:], ['--host', '127.0.0.1', '--port', '8765'])


class Setup(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.settings = Path(folder.name)/'settings.json'
        paths = patch('launch.SETTINGS', self.settings)
        paths.start()
        self.addCleanup(paths.stop)
        model = patch('launch.MODEL', launch.MODEL)
        model.start()
        self.addCleanup(model.stop)

    @patch('launch.webbrowser.open')
    @patch('launch.subprocess.run')
    def test_claude_choice_opens_key_page_and_saves_only_the_choice(self, run, browser):
        run.return_value.returncode = 0
        with patch('launch.sys.stdin.isatty', return_value=True), patch('builtins.input', side_effect=['2', 'n']), patch('builtins.print'):
            self.assertFalse(launch.setup())
        browser.assert_called_once()
        self.assertEqual(run.call_args_list[0].args[0], [launch.PI, 'auth', 'login', 'anthropic'])
        saved = launch.json.loads(self.settings.read_text())
        self.assertEqual(saved, {'model': 'anthropic/claude-opus-5-5', 'research': False})
        self.assertEqual(os.environ['DIALECTIC_MODEL'], 'anthropic/claude-opus-5-5')

    def test_setup_needs_a_terminal(self):
        with patch('launch.sys.stdin.isatty', return_value=False):
            with self.assertRaises(SystemExit):
                launch.setup()
