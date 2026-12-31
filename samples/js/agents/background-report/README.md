# Get a stock forecast after the agent exits

What happens if the calculation finishes after the event queue closes?
SendMessage returns a submitted task. A separate worker simulates 10,000
months of demand. GetTask can return the finished report in a new process,
even if you lost the first reply.

## Try it locally

Use Node 24.24.0 or later in the 24.x line, or 26.15.1 or later in 26.x.
From this directory, install the dependencies and create a fresh local worker.

```sh
npm ci --ignore-scripts
npm run setup
```

Review `.a2a-tasks/forecast-worker/forecast.ts`, `sample.json` and
`first-job/job.json` in that folder. Use the commands below for this task.
The generator also prints a separate standalone demo you can skip.

```sh
npm run send
npm run get
```

Both commands should print the same task ID and `TASK_STATE_SUBMITTED`.
If you lose the reply, run only `npm run get` in the original directory.
If it cannot confirm the request, check the original files before proceeding.

When you want to run the calculation, start the worker once and read again.

```sh
npm run work
npm run get
```

Expect `TASK_STATE_COMPLETED` and a JSON artifact with 623 stockouts in
10,000 trials and a total shortfall of 9,774 units. Repeat the last read
to retrieve the same artifact.

## How it works

Each command starts a fresh process. The executor reserves the SDK's task
and context IDs in `.a2a-tasks/task.json` and saves a SQLite job with the
task ID as its key. It publishes one submitted task and exits. Only
`work` runs the forecast. On each `get`, the sample checks that the job
matches the original input and calculation, verifies any completed result
and rebuilds the in-memory task for the SDK's GetTask handler.

This is a single local task on a private disk. It calls the SDK in process
without a listener, model, push notifications or API key. Keep the entire
`.a2a-tasks` folder together. For a shared service, persist the mapping
per owner, authorize every read and use a durable task store.
