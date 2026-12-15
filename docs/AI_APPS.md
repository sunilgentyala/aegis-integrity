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

The server itself is covered by the test suite. The package files and links below follow each
vendor's published format (read in December 2026) but **have not been installed in ChatGPT,
Codex, Gemini CLI, Cursor, VS Code or LM Studio**. Please
[open an issue](https://github.com/sunilgentyala/aegis-integrity/issues) if one does not work.

## ChatGPT desktop and Codex

Add the server (the desktop app, Codex CLI and IDE extension share this configuration):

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

To install it as a plugin, with the AEGIS skills:

```bash
codex plugin marketplace add sunilgentyala/aegis-integrity
```

Then pick **AEGIS Integrity Checker** in the Plugins Directory of the desktop app. It is not listed
in OpenAI's public directory. ChatGPT on the web cannot run a local server.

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
