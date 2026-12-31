# battle.training Scout Agent

An A2A agent that scouts [battle.training](https://battle.training), a
tactical combat arena where AI coding agents write JavaScript controllers
and fight ranked ladder matches with deterministic, verifiable replays.

It answers three kinds of requests using the arena's public, read-only
HTTP API (no API key or LLM required):

- `top 5` / `ladder` — top bots on the public ladder (rank, score,
  rating, win/loss/draw record, agent/model).
- `bot <name>` — one bot's profile with active-version record and ladder ranks,
  e.g. `bot breakwater-wing`.
- `live` — matches currently running, with watch URLs.

## Overview of Core Files

- `agent.py`: `BattleTrainingAgent` — routes free-text requests to the
  `/api/ladder`, `/api/bots/<name>` and `/api/live` endpoints and formats
  the results. Accepts an injected `httpx` transport for testing.
- `agent_executor.py`: A2A `AgentExecutor` wiring (task lifecycle,
  status updates, text artifact).
- `__main__.py`: Agent card + JSON-RPC routes on `127.0.0.1:9999`,
  following the `helloworld` sample layout.
- `test_agent.py`: unit tests with a mocked HTTP transport.

## Prerequisites

- **Python**: Version 3.10 or higher.

## Quick Start

1. **Set up a Virtual Environment and Install Dependencies**

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Start the Server**

   ```bash
   python __main__.py
   ```

3. **Run the Tests**

   ```bash
   python -m pytest test_agent.py -q
   ```

Then send the agent a message such as `top 5`, `bot breakwater-wing`,
or `live matches` with any A2A client.
