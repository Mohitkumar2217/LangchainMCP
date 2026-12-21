# LangchainMCP

A hands-on project demonstrating how to connect a **LangChain agent** (powered by **Groq**) to multiple **Model Context Protocol (MCP)** servers simultaneously using `langchain-mcp-adapters`.

It showcases two different MCP transport modes working together inside a single `MultiServerMCPClient`:

- **Math server (`stdio`)** — launched automatically as a subprocess by the client over standard input/output.
- **Weather server (`streamable-http`)** — runs as a standalone HTTP server on `http://localhost:8000/mcp`.

---

## Architecture

```mermaid
flowchart LR
    User["User Query"] --> Agent["LangChain Agent\n(create_agent + ChatGroq)"]
    Agent <--> Client["MultiServerMCPClient\n(client.py)"]
    Client <-- "stdio (subprocess)" --> Math["Math MCP Server\n(mathserver.py)"]
    Client <-- "streamable-http\nlocalhost:8000/mcp" --> Weather["Weather MCP Server\n(weather.py)"]
    Agent <--> Groq["Groq API\n(openai/gpt-oss-120b)"]
```

1. `client.py` initializes a `MultiServerMCPClient` configured with both MCP servers.
2. `await client.get_tools()` spawns `mathserver.py` over `stdio`, connects to `weather.py` over `streamable_http`, and loads their exposed tools as LangChain-compatible tools.
3. `create_agent(model, tools)` builds an agent using Groq's `openai/gpt-oss-120b` model and the loaded MCP tools.
4. The agent invokes the appropriate MCP tool(s) to answer user queries and prints the final message with `.pretty_print()`.

---

## Project Structure

```text
LangchainMCP/
├── src/
│   └── langchainmcp/
│       ├── __init__.py
│       ├── client.py        # MultiServerMCPClient + LangChain agent runner
│       ├── mathserver.py    # FastMCP server with add & multiple tools (stdio)
│       ├── weather.py       # FastMCP server with get_weather tool (streamable-http)
│       └── main.py          # Package entry point
├── .env                     # Local environment variables (not committed)
├── .gitignore
├── .python-version          # Python 3.14
├── pyproject.toml           # Project metadata & dependencies (uv)
├── requirements.txt         # Flat dependency list (pip)
├── uv.lock                  # Locked dependency versions
└── README.md
```

---

## Tech Stack & Dependencies

| Package | Version (`pyproject.toml`) | Purpose |
| --- | --- | --- |
| Python | `>=3.14` | Runtime |
| `langchain` | `>=1.7.0` | Agent orchestration (`langchain.agents.create_agent`) |
| `langchain-groq` | `>=1.2.1` | Groq LLM integration (`ChatGroq`) |
| `langchain-mcp-adapters` | `>=0.3.2` | Bridges MCP servers/tools to LangChain (`MultiServerMCPClient`) |
| `mcp` | `>=1.30.0` | Model Context Protocol SDK & `FastMCP` server framework |
| `python-dotenv` | `>=1.2.4` | Loads `GROQ_API_KEY` from `.env` |
| `ipykernel` | `>=7.4.0` | Jupyter notebook support (optional) |

---

## Prerequisites

- **Python 3.14+** (see `.python-version`)
- **[uv](https://docs.astral.sh/uv/)** (recommended) or `pip`
- A **Groq API key** — create one at [console.groq.com](https://console.groq.com/)

---

## Setup & Installation

### 1. Clone the repository

```powershell
git clone <your-repo-url>
cd LangchainMCP
```

### 2. Install dependencies

**Option A — Using `uv` (recommended):**

```powershell
uv sync
```

**Option B — Using `pip` and a virtual environment:**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the project root with your Groq API key:

```env
GROQ_API_KEY=your_groq_api_key_here
```

> `.env` is already listed in `.gitignore` so your key will not be committed.

---

## Running the Project

Because the weather server uses `streamable-http`, you need **two terminals**.

### Terminal 1 — Start the Weather MCP server

```powershell
cd src\langchainmcp
python weather.py
```

Keep this running. It listens on `http://localhost:8000/mcp`.

*(If you are using `uv` without activating `.venv`, run `uv run python src\langchainmcp\weather.py` from the project root.)*

### Terminal 2 — Run the MCP client & agent

```powershell
cd src\langchainmcp
python client.py
```

*(Or with `uv` from the project root: `uv run python src\langchainmcp\client.py`.)*

`client.py` automatically launches `mathserver.py` over `stdio`, connects to `weather.py` over `streamable-http`, and runs two sample queries:

1. `"what's (3 + 5) * 12?"` — uses the Math server's `add` and `multiple` tools.
2. `"what's weather of nyc?"` — uses the Weather server's `get_weather` tool.

---

## Component Overview

### `src/langchainmcp/mathserver.py`

A `FastMCP("Math")` server using the **`stdio`** transport. Exposes two tools:

| Tool | Signature | Description |
| --- | --- | --- |
| `add` | `add(a: int, b: int) -> int` | Adds two numbers |
| `multiple` | `multiple(a: int, b: int) -> int` | Multiplies two numbers |

Because it uses `stdio`, you do **not** start this server manually — `client.py` launches it using `Path(__file__).resolve().parent / "mathserver.py"` so the path resolves regardless of your working directory.

### `src/langchainmcp/weather.py`

A `FastMCP("Weather")` server using the **`streamable-http`** transport. Exposes one tool:

| Tool | Signature | Description |
| --- | --- | --- |
| `get_weather` | `async get_weather(location: str) -> str` | Returns a mock weather string (`"It's always raining in California"`) |

> **Note:** `get_weather` is a stub/mock implementation intended for testing MCP tool calls over HTTP. Replace its body with a real weather API call if you want live forecasts.

### `src/langchainmcp/client.py`

Configures `MultiServerMCPClient` with both transports:

```python
client = MultiServerMCPClient(
    {
        "math": {
            "command": "python",
            "args": [str(Path(__file__).resolve().parent / "mathserver.py")],
            "transport": "stdio",
        },
        "weather": {
            "url": "http://localhost:8000/mcp",
            "transport": "streamable_http",
        },
    }
)
```

> Notice the naming difference between SDKs:
> - `FastMCP.run(...)` uses a hyphen: `transport="streamable-http"`
> - `MultiServerMCPClient` uses an underscore: `"transport": "streamable_http"`

---

## Extending with New Tools or Servers

### Add a tool to an existing server

Add a function decorated with `@mcp.tool()` and a clear docstring (the LLM uses the docstring and type hints to decide when and how to call the tool):

```python
@mcp.tool()
def subtract(a: int, b: int) -> int:
    """Subtract b from a."""
    return a - b
```

### Add another MCP server

Add an entry to the dictionary passed to `MultiServerMCPClient`:

- For a local subprocess server, use `"transport": "stdio"` with `"command"` and `"args"`.
- For a remote/HTTP server, use `"transport": "streamable_http"` with `"url"`.

---

## Troubleshooting

| Error | Cause | Fix |
| --- | --- | --- |
| `httpx.ConnectError: [Errno 11001] getaddrinfo failed` | Typo in the server URL hostname (e.g., `lacalhost` instead of `localhost`). | Verify `"url": "http://localhost:8000/mcp"` in `src/langchainmcp/client.py`. |
| Connection refused on `localhost:8000` | The HTTP weather server isn't running yet. | Start `python weather.py` in a separate terminal before running `client.py`. |
| `ImportError: cannot import name 'create_agent' from 'langgraph.prebuilt'` | In LangChain `1.x`, `create_agent` is in `langchain.agents` (while `langgraph.prebuilt` exports `create_react_agent`). | Use `from langchain.agents import create_agent`. |
| Groq model-not-found error with `"groq:..."` | `ChatGroq` expects the raw Groq model ID without the provider prefix (`groq:` is only for `init_chat_model`). | Use `ChatGroq(model="openai/gpt-oss-120b")`. |
| `AttributeError: 'str' object has no attribute 'pretty_print'` | `.pretty_print()` was called on `.content` (a `str`) instead of the message object. | Call `response["messages"][-1].pretty_print()`. |
| `GROQ_API_KEY` missing / authentication error | `.env` file is missing or not loaded from the current working directory. | Ensure `.env` exists in the repo root with a valid `GROQ_API_KEY` and `load_dotenv()` is called. |
| `mathserver.py` not found | Relative path used when running from a different directory. | `client.py` uses `str(Path(__file__).resolve().parent / "mathserver.py")` to resolve it reliably. |

---

## Author

- **Mohit Kumawat**
