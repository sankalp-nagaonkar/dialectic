<p align="center"><img src="docs/dialectic.png" alt="dialectic, noun: the pursuit of truth through the exchange of opposing ideas." width="800"></p>

You have an idea you're not sure about. Dialectic gives it to two AI agents: the **Explorer** makes the strongest case for it, and the **Researcher** goes looking for where it breaks. You can jump in whenever you like. At the end you get a decision you can save or share: what to build, the strongest alternative, the evidence, and one test that could change the answer.

It runs on your computer and has no account.

<p align="center"><img src="docs/home.png" alt="Dialectic home screen" width="720"></p>

## Run it

**Mac:** [download the ZIP](https://github.com/sankalp-nagaonkar/dialectic/archive/refs/heads/main.zip), unzip it, and double‑click **Dialectic.command**.

**Terminal** (macOS or Linux):

```sh
git clone https://github.com/sankalp-nagaonkar/dialectic.git && cd dialectic && ./Dialectic.command
```

On the first run, a short setup in the terminal asks how to connect a model:

| | How you connect |
|---|---|
| **ChatGPT plan** | Sign in with your browser. Uses your plan's Codex limits. |
| **Claude** | Paste an Anthropic API key. Setup opens the key page for you. |
| **Anything else** | Any `provider/model` that [Pi](https://github.com/earendil-works/pi) supports. |

Then it asks whether to turn on web research, which uses [Parallel](https://platform.parallel.ai) and a browser sign‑in. Dialectic opens at [localhost:8765](http://127.0.0.1:8765). Keep the terminal open, and press Ctrl+C to quit.

### Or let your coding agent do it

Paste this into Claude Code, Codex or any agent with a terminal:

```text
Clone https://github.com/sankalp-nagaonkar/dialectic and run ./Dialectic.command in it.
It downloads its own Node and Python into the folder (no sudo). When the setup asks how
to connect a model, stop and ask me which option I want, then let me finish the sign-in
myself. Never type API keys or passwords for me. When it says Dialectic is running,
open http://127.0.0.1:8765.
```

## Good to know

- **It costs model usage.** Each round is two turns, and the decision is one more. The default is 10 rounds; start with fewer if you're testing. Searches can also cost money.
- **Credentials stay with the CLIs.** Pi stores your sign‑in or key (in `~/.pi/agent/auth.json`) and Parallel stores its own. Dialectic saves only your choices, in `~/.dialectic/settings.json`.
- **It's local and loopback‑only.** History lives in `~/.dialectic/runs/`. Don't expose port 8765 to a network.
- **Options:** `./Dialectic.command --setup` connects a different model, `--research` / `--no-research` toggles web search, `--check` checks sign‑in, `--headless` skips opening the browser. Type `/logs` in a debate to see the raw tool calls.

## Development

```sh
.venv/bin/python -m unittest -v test_context test_checkpoint test_launch
.runtime/node-*/bin/node --test test_cli.mjs test_notebook.cjs
```

Each role runs in its own [Pi RPC](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/rpc.md) process. Only finished replies cross between them, and only the Researcher can search. The Decision Writer starts fresh with no tools.

## Credits

The chat interface is built on [Chainlit](https://github.com/Chainlit/chainlit) (Apache‑2.0), restyled with a custom theme and elements. Agents run on [Pi](https://github.com/earendil-works/pi), and web research uses the [Parallel CLI](https://docs.parallel.ai/integrations/cli). The fonts are [Figtree](https://github.com/erikdkennedy/figtree), [Noto Sans](https://github.com/notofonts/latin-greek-cyrillic) (IPA glyphs) and [IBM Plex Mono](https://github.com/IBM/plex), all under the SIL Open Font License (see `public/fonts/`).

[MIT License](LICENSE)
