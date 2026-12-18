"""First run and local browser startup. The CLIs, not the UI, own credentials."""
import argparse
import json
import os
import socket
import subprocess
import sys

from debate import HERE, MODEL, PI

HOST, PORT = '127.0.0.1', 8765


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
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--headless', action='store_true')
    args = parser.parse_args()
    os.chdir(HERE)
    os.environ.update(PI_OFFLINE='1', PYTHON_DOTENV_DISABLED='1', CHAINLIT_APP_ROOT=str(HERE))
    if not args.check:
        with socket.socket() as sock:
            try:
                sock.bind((HOST, PORT))
            except OSError as exc:
                raise SystemExit(f'Cannot open {HOST}:{PORT}. Close the other server and retry. {exc}')
    ready = signed_in(args.check)
    web = args.research is not False and research_ready()
    if args.check:
        print(f'Pi: {MODEL} ({"configured" if ready else "sign-in needed"})')
        print(f'Web research: {"configured" if web else "off"}')
        return 0 if ready and (not args.research or web) else 1

    if args.login or not ready:
        model_login()
    if args.research and not web:
        print('Connect Parallel in your browser to enable web research.', flush=True)
        if subprocess.run(['parallel-cli', 'login']).returncode or not research_ready():
            raise SystemExit('Parallel login did not finish. Retry, or run without --research.')
        web = True
    os.environ['DIALECTIC_RESEARCH'] = '1' if web else '0'
    print('Web research enabled.' if web else 'Web research off. To connect, restart with --research.')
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
