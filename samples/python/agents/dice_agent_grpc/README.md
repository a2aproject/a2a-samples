# gRPC agent example

This example sets up an A2AServer that supports gRPC transport for interacting with the Agent.

The example also sets up an HTTP server that serves the public agent card at the well-known URL, which acts as a mechanism for clients to discover agents.

Serving the agent card at the well-known URL is optional and only one of the discovery methods for agents.

## Quickstart

### Prerequisites

- Python 3.11 or newer
- [uv](https://docs.astral.sh/uv/)
- A Gemini API key

### 1. Install dependencies

```bash
cd samples/python/agents/dice_agent_grpc
uv sync
```

### 2. Start the servers

```bash
export GOOGLE_API_KEY="your-api-key"
export LITELLM_MODEL="gemini/gemini-3.5-flash-lite"
uv run python __main__.py
```

The process serves the public agent card on `http://localhost:11000` and the gRPC endpoint on `localhost:11001`.

### 3. Send a gRPC request

In a second terminal, run the sample client:

```bash
cd samples/python/agents/dice_agent_grpc
uv run python test_client.py
```

The client fetches the agent card from the HTTP server, sends `roll a 5 sided dice` over gRPC, and prints both the unary response and the streamed chunks. The response contains the number returned by the `roll_dice` tool; when the model also calls `check_prime`, it reports whether that number is prime. The exact wording depends on the model.

## Configuration

| Variable | Default | Description |
| --- | --- | --- |
| `GOOGLE_API_KEY` | required | Gemini API key used by the agent |
| `LITELLM_MODEL` | `gemini/gemini-3.5-flash-lite` | LiteLLM model used by the agent |
| `--host` | `localhost` | Host for both servers |
| `--agent-card-port` | `11000` | Port for the HTTP agent card server |
| `--port` | `11001` | Port for the gRPC server |

If you change the HTTP host or port, pass the new base URL to `test_client.py`
with `--agent-card-url`. The client reads the gRPC endpoint from the agent card.
