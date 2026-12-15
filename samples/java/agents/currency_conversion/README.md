# Currency conversion with A2A 1.0

This Java sample uses Quarkus and the A2A Java SDK to show how a client can
resume a task after the agent asks for missing information. It uses fixed
illustrative rates (1 USD = 0.90 EUR = 0.75 GBP). No API key, model or external
rate service is required. Do not use these rates for transactions.

## Run locally

Use JDK 17+ and Maven 3.9+. Run these commands from this directory, which
has its own Maven build. The sample binds to localhost without authentication.

```sh
mvn clean verify
java -jar target/quarkus-app/quarkus-run.jar
```

In another terminal, inspect the Agent Card and try a conversion.

```sh
curl -sS http://localhost:10131/.well-known/agent-card.json

curl -sS http://localhost:10131/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{
    "jsonrpc": "2.0", "id": 1, "method": "SendMessage",
    "params": {"message": {
      "role": "ROLE_USER", "messageId": "request-1",
      "parts": [{"text": "100 USD to EUR"}]
    }}
  }'
```

The task completes with `90.00 EUR (demo rates)` in
`result.task.artifacts[0].parts[0].text`.

## Resume a task

1. Repeat the request with a fresh message ID and the text `100 USD`.
   The task enters `TASK_STATE_INPUT_REQUIRED`. Read the question in
   `result.task.status.message.parts[0].text`.
2. Copy `result.task.id` and `result.task.contextId` into the following request.

```sh
curl -sS http://localhost:10131/ \
  -H 'Content-Type: application/json' -H 'A2A-Version: 1.0' \
  -d '{
    "jsonrpc": "2.0", "id": 2, "method": "SendMessage",
    "params": {"message": {
      "role": "ROLE_USER", "messageId": "reply-1",
      "taskId": "<task ID>", "contextId": "<context ID>",
      "parts": [{"text": "EUR"}]
    }}
  }'
```

The same task now completes with the conversion artifact. The agent stores
the pending amount and source currency in the question's metadata and reads
them from task history on the next turn. Restarting the process clears the
in-memory task store.
