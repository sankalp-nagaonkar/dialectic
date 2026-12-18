"""First run and local browser startup. The CLIs, not the UI, own credentials."""
import argparse
import json
import os
import socket
import subprocess
import sys
import webbrowser

from debate import HERE, MODEL, PI, SETTINGS, saved_settings

HOST, PORT = '127.0.0.1', 8765


# Ways to connect a model. Pi owns every credential; Dialectic only remembers the choice.
CHOICES = [
    ('ChatGPT plan', 'Sign in with your browser. Uses your plan’s Codex limits.',
     'openai-codex/gpt-6.2-astra', None),
    ('Claude', 'Paste an Anthropic API key. Billed per use by Anthropic.',
     'anthropic/claude-opus-5-5', 'https://console.anthropic.com/settings/keys'),
    ('Something else', 'Any provider/model Pi supports, e.g. openai/gpt-6.2-sol.', None, None),
]
PARALLEL_KEYS = 'https://platform.parallel.ai'


def style(code, text):
    if os.environ.get('NO_COLOR') or not sys.stdout.isatty():
        return text
    return f'\033[{code}m{text}\033[0m'


def blue(text): return style('38;2;31;75;255', text)
def dim(text): return style('2', text)
def bold(text): return style('1', text)


def ask(prompt, default=''):
    answer = input(prompt).strip()
    return answer or default


def save_settings(**changes):
    data = {**saved_settings(SETTINGS), **changes}
    SETTINGS.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(data, indent=2) + '\n')
    os.chmod(SETTINGS, 0o600)


def use_model(model):
    global MODEL
    MODEL = model
    os.environ['DIALECTIC_MODEL'] = model


def setup():
    """First-run welcome: pick how to connect a model, then optionally web research."""
    if not sys.stdin.isatty():
        raise SystemExit('Setup needs an interactive terminal. Run ./Dialectic.command there.')
    print()
    print('  ' + bold('di·a·lec·tic') + '  ' + dim('/ˌdaɪ.əˈlek.tɪk/'))
    print('  ' + dim('noun') + ' · The pursuit of truth through the exchange of opposing ideas.')
    print()
    print('  Two AI agents will argue about your idea. First, connect a model.')
    print('  ' + dim('Credentials stay with Pi on this computer. There is no Dialectic account.'))
    print()
    for i, (name, note, *_rest) in enumerate(CHOICES, 1):
        print(f'  {blue(str(i))}  {name:<15}{dim(note)}')
    print()
    while (pick := ask(f'  Choose 1–{len(CHOICES)} {dim("[1]")} ', '1')) not in {str(i) for i in range(1, len(CHOICES) + 1)}:
        print('  ' + dim('Type a number from the list.'))
    name, _note, model, keys = CHOICES[int(pick) - 1]
    if not model:
        while '/' not in (model := ask('  Model as provider/model: ')):
            print('  ' + dim('For example openai/gpt-6.2-sol. Run `pi --list-models` to see more.'))
    if keys:
        print(f'\n  Opening {blue(keys)}')
        print('  ' + dim('Create a key there, then paste it when Pi asks. Pi stores it; Dialectic never sees it.'))
        webbrowser.open(keys)
    use_model(model)
    model_login()
    save_settings(model=model)
    print('\n  ' + blue('✓') + f' Connected {name} ({model}).\n')
    print('  ' + bold('Web research') + dim(' (optional)'))
    print('  ' + dim('The Researcher can search the web through Parallel. You sign in with your browser;'))
    print('  ' + dim(f'searches may cost money. Account and keys: {PARALLEL_KEYS}'))
    research = ask(f'  Turn it on? {dim("[y/N]")} ', 'n').lower().startswith('y')
    if research and not research_ready():
        connect_research()
    save_settings(research=research)
    print('  ' + blue('✓') + (' Web research on.' if research else ' Web research off. Run ./Dialectic.command --setup to change this.'))
    print()
    return research


def connect_research():
    print('Connect Parallel in your browser to enable web research.', flush=True)
    if subprocess.run(['parallel-cli', 'login']).returncode or not research_ready():
        raise SystemExit('Parallel login did not finish. Retry, or run without --research.')


def signed_in(check_only):
    args = [PI, 'auth', 'check', '--model', MODEL]
    if check_only:
        args.append('--no-refresh')
    status = subprocess.run(args, stdout=subprocess.DEVNULL, timeout=45).returncode
    if status not in (0, 1):
        raise SystemExit(f'Pi could not check {MODEL}. Check the model and Pi configuration.')
    return status == 0


def model_login():
    if not sys.stdin.isatty():
        raise SystemExit('Sign-in needs an interactive terminal. Run ./Dialectic.command there.')
    provider = MODEL.split('/', 1)[0]
    print(f'Connect {provider} through Pi. Follow the sign-in instructions to continue.', flush=True)
    if subprocess.run([PI, 'auth', 'login', provider]).returncode or not signed_in(False):
        raise SystemExit('Sign-in did not finish. Run ./Dialectic.command --login to try again.')


def research_ready():
    # Do not forward auth output (which can contain account details) to the app.
    result = subprocess.run(['parallel-cli', 'auth', '--json'], capture_output=True, timeout=15)
    try:
        return result.returncode == 0 and json.loads(result.stdout).get('authenticated') is True
    except (ValueError, AttributeError):
        return False


def main():
    parser = argparse.ArgumentParser(prog='./Dialectic.command')
    parser.add_argument('--research', action=argparse.BooleanOptionalAction, default=None)
    parser.add_argument('--login', action='store_true')
    parser.add_argument('--setup', action='store_true', help='choose the model and web research again')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--headless', action='store_true')
    args = parser.parse_args()
    if args.research is None and saved_settings(SETTINGS).get('research') is False:
        args.research = False
    os.chdir(HERE)
    os.environ.update(PI_OFFLINE='1', PYTHON_DOTENV_DISABLED='1', CHAINLIT_APP_ROOT=str(HERE))
    if not args.check:
        with socket.socket() as sock:
            try:
                sock.bind((HOST, PORT))
            except OSError as exc:
                raise SystemExit(f'Cannot open {HOST}:{PORT}. Close the other server and retry. {exc}')
    if args.setup:
        chose = setup()
        if args.research is None:
            args.research = chose
        ready = True
    else:
        ready = signed_in(args.check)
    web = args.research is not False and research_ready()
    if args.check:
        print(f'Pi: {MODEL} ({"configured" if ready else "sign-in needed"})')
        print(f'Web research: {"configured" if web else "off"}')
        return 0 if ready and (not args.research or web) else 1

    first_run = not SETTINGS.exists() and not os.environ.get('DIALECTIC_MODEL')
    if not ready and first_run:
        chose = setup()
        if args.research is None:
            args.research = chose
        web = args.research is not False and research_ready()
    elif args.login or not ready:
        model_login()
    if args.research and not web:
        connect_research()
        web = True
    os.environ['DIALECTIC_RESEARCH'] = '1' if web else '0'
    os.environ['DIALECTIC_MODEL'] = MODEL
    print(f'Model: {MODEL}. ' + ('Web research on.' if web else 'Web research off. To connect, restart with --research.'))
    print(f'Open http://{HOST}:{PORT} in your browser. Keep this terminal open. Ctrl+C stops Dialectic.', flush=True)
    cmd = [sys.executable, '-m', 'chainlit', 'run', 'app.py', '--host', HOST, '--port', str(PORT)]
    if args.headless:
        cmd.append('--headless')
    os.execv(sys.executable, cmd)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except subprocess.TimeoutExpired:
        sys.exit('A sign-in check timed out. Check your connection and retry.')
    except KeyboardInterrupt:
        sys.exit(130)
