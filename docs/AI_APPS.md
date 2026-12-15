# AEGIS in AI desktop apps

AEGIS is one local MCP server, `aegis-mcp`. Each app below only needs to know how to start it.

## Install AEGIS first

```bash
pip install "aegis-integrity[mcp,ml] @ git+https://github.com/sunilgentyala/aegis-integrity"
```

Desktop apps often do not see your shell's `PATH`, especially with a virtual environment. If the
server does not start, replace `aegis-mcp` in the settings below with its full path
(`where aegis-mcp` on Windows, `which aegis-mcp` elsewhere).

## What has been tested

AEGIS 3.7.0 was tested with Codex CLI 0.176.0 on macOS 27.2 (Apple Silicon).
A fresh CLI session ran both `aegis_status` and `aegis_integrity_report`.
Desktop chat and the desktop Plugins Directory remain unverified, as do the
other clients listed below. Please
[open an issue](https://github.com/sunilgentyala/aegis-integrity/issues) if one does not work.

## ChatGPT desktop and Codex

To reproduce the macOS CLI test, install the tested release in a virtual
environment instead of using the Git install above. Register the server by
its full path so Codex can start it even when the environment is inactive.

```bash
python3 -m venv "$HOME/.venvs/aegis-370"
"$HOME/.venvs/aegis-370/bin/pip" install "aegis-integrity[mcp,ml]==3.7.0"
codex mcp add aegis-integrity -- "$HOME/.venvs/aegis-370/bin/aegis-mcp"
```

If Codex already has `aegis-mcp` on its `PATH`, you can register it by name instead:

```bash
codex mcp add aegis-integrity -- aegis-mcp
```

or in `~/.codex/config.toml`:

```toml
[mcp_servers.aegis-integrity]
command = "aegis-mcp"
```

In the desktop app you can also use Settings, then MCP servers, then add a STDIO server with the
command `aegis-mcp`.

### Optional AEGIS skills

To install the plugin from the CLI, run both commands:

```bash
codex plugin marketplace add sunilgentyala/aegis-integrity
codex plugin add aegis-integrity@aegis-integrity
```

For the desktop route, run only the marketplace command, then pick
**AEGIS Integrity Checker** in the Plugins Directory. It is not listed
in OpenAI's public directory. ChatGPT on the web cannot run a local server.

### Check the connection

Start a new Codex CLI session and ask "Is AEGIS set up correctly?"
Check that Codex calls `aegis_status`. If desktop chat cannot call the tool,
try the same prompt in the CLI and report which client worked.

For a local comparison, create a 40-word synthetic `source.txt`. Copy it to
`sample.txt` and append 18 new words. Open Codex in that directory and ask:

> Run an integrity report on sample.txt against source.txt using only these
> two files. Set use_index to false.

In the macOS test, `aegis_integrity_report` found one 40-word match in the
58-word sample (69.0% similarity). The comparison worked without a local corpus.

## Gemini CLI

```bash
gemini extensions install https://github.com/sunilgentyala/aegis-integrity
```

## Cursor

Paste into your browser:

```
cursor://anysphere.cursor-deeplink/mcp/install?name=aegis-integrity&config=eyJjb21tYW5kIjogImFlZ2lzLW1jcCJ9
```

or add the JSON from "Any other MCP app" to `~/.cursor/mcp.json`.

## VS Code (GitHub Copilot)

Paste into your browser:

```
vscode:mcp/install?%7B%22name%22%3A%20%22aegis-integrity%22%2C%20%22type%22%3A%20%22stdio%22%2C%20%22command%22%3A%20%22aegis-mcp%22%7D
```

## LM Studio

Paste into your browser:

```
lmstudio://add_mcp?name=aegis-integrity&config=eyJjb21tYW5kIjogImFlZ2lzLW1jcCJ9
```

## Claude Desktop and Claude Code

Use the `.mcpb` file on the [latest release](https://github.com/sunilgentyala/aegis-integrity/releases/latest),
or the plugin marketplace in this repository.

## Any other MCP app

```json
{
  "mcpServers": {
    "aegis-integrity": {
      "command": "aegis-mcp"
    }
  }
}
```

## Privacy

AEGIS analyzes documents on your computer. The AI app you connect it to sees the file paths you give
and the tool results, which include excerpts from your document. Check that app's data policy before
using it with unpublished or confidential work, including manuscripts you are peer reviewing.
