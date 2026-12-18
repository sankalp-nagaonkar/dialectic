# Dialectic

Give two AI agents a product idea. Watch one develop it and the other test its assumptions. Step in when they miss something. Get a recommendation, an alternative, and a way to test the decision.

## Run on your computer

**Mac:** Download the repository ZIP, unzip it and open **Dialectic.command**. Alternatively, run `sh Dialectic.command` from the extracted folder.

**One command from a terminal** (requires Git and repository access):

```sh
git clone https://github.com/sankalp-nagaonkar/dialectic.git && cd dialectic && ./Dialectic.command
```

The launcher downloads checksum-verified Node and uv builds and installs locked dependencies including Pi, Python 3.12, Chainlit and the Parallel CLI. No administrator access or global Pi installation is needed. First launch needs internet, curl, tar, and sha256sum or shasum. Targets macOS and glibc Linux (ARM64 and x86-64); tested on Apple silicon.

1. If needed, complete **Pi's sign-in** in your browser. Existing Pi credentials are reused. You need access to the selected model. There is no Dialectic account.
2. The app opens at [localhost:8765](http://127.0.0.1:8765). Try the example or enter your own question. Start with one round.
3. Keep the terminal and tab open. Press Ctrl+C in the terminal to quit. Next time, run `./Dialectic.command` in the same folder.

**Local app, external AI.** Starting or resuming sends prompts to the selected provider and may incur charges or consume plan limits. Each round has two turns; a fresh writer then reviews the completed exchange. A turn may use multiple AI or search requests. Loading the page does not start a debate.

### Optional web research

If Parallel is already configured, the Researcher can search the web. Otherwise it critiques the supplied evidence without live sources. Use `./Dialectic.command --research` to connect Parallel via browser or `--no-research` to keep it off. Searches and URLs go to Parallel and may cost money. Check the status in the setup form.

### Settings and troubleshooting

- `./Dialectic.command --check` checks local credential configuration without signing in, refreshing tokens, or running a debate. This does not verify model entitlement or quota.
- `./Dialectic.command --login` repeats Pi's sign-in. Pi normally stores credentials in `~/.pi/agent/auth.json`. Parallel handles its own sign-in. Never paste tokens in the brief.
- The default is `openai-codex/gpt-6.2-astra` with `xhigh` thinking. To choose another accessible Pi model, set `DIALECTIC_MODEL` to its full `provider/model` ID. Model features and plan availability differ.
- `./Dialectic.command --headless` skips automatically opening the browser. If port 8765 is occupied, stop the other server first.
- Do **not** run `npx dialectic`: that name belongs to an unrelated package.

## How debates work

Each role runs in its own [Pi RPC](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/rpc.md) process. Explorer and Researcher maintain separate histories. Only completed replies cross between them. Only Researcher gets the restricted [Parallel CLI](https://docs.parallel.ai/integrations/cli) tool when enabled. Neither has general shell or file tools. The Decision Writer starts fresh with no tools.

Pause after a turn, interrupt to discard a draft, or stop without a memo. Send a note to one agent or both. Targeted notes aren't handed directly to other agents, but public replies may reflect them. Type `/controls` to reopen the controls.

Finished debates can be continued up to 1,000 total rounds. Preparing a continuation creates a separate paused copy; only **Resume debate** starts new sessions with the prior conversation. Long histories use excerpts. Disconnecting ends a live run; unfinished runs cannot be resumed.

## Privacy

- Single-user, loopback only. Do not expose this server via a tunnel or shared network. Other processes on the same machine may be able to reach it.
- Debate history lives outside the checkout in `~/.dialectic/runs/history.sqlite`. Each agent's optional private notebook is a separate SQLite file. Data is local, not encrypted by Dialectic. Quit before backing up or deleting the folder.
- Exported JSONL includes targeted notes and interrupted drafts. Review it before sharing. Chainlit can also cache downloads under `.files/`.
- Don't commit credentials, local data, or logs. Pi and Parallel account permissions and service terms apply.

## Development

After installation, run the offline tests from the project folder:

```sh
.venv/bin/python -m unittest -v test_context test_checkpoint test_launch
.runtime/node-*/bin/node --test test_cli.mjs test_notebook.cjs
```

The two `test_live_*.py` scripts are optional and use real accounts. The browser test requires Playwright and Chrome. The launcher pins [Node](https://nodejs.org/dist/v24.24.0/SHASUMS256.txt) and [uv](https://github.com/astral-sh/uv/releases/tag/0.14.0); update their checksums with any version change. Pi uses [CLI authentication](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/cli.md#credential-commands), not a custom token exchange.
