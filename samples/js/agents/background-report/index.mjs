import { execFileSync } from "node:child_process";
import { randomUUID } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";

import { AgentCard, SendMessageRequest, Task, TaskState } from "@a2a-js/sdk";
import {
    AgentEvent,
    DefaultRequestHandler,
    InMemoryTaskStore,
    ServerCallContext,
} from "@a2a-js/sdk/server";

const record = ".a2a-tasks/task.json";
const worker = "./.a2a-tasks/forecast-worker/first-job/";
const { readJobResult, readJobStatusChecked, requestJobChecked } = await import(
    worker + "client.mjs"
);
const input = readFileSync(".a2a-tasks/forecast-worker/sample.json");

const tasks = new InMemoryTaskStore();
const caller = new ServerCallContext({ requestedVersion: "1.0" });
const card = AgentCard.fromJSON({
    name: "Stock forecast",
    description: "Estimate stockouts for the sample order.",
    version: "1.0.0",
    defaultInputModes: ["text/plain"],
    defaultOutputModes: ["application/json"],
});

const handler = new DefaultRequestHandler(card, tasks, {
    async execute({ taskId: id, contextId }, bus) {
        // Reserve both IDs before the save so a lost reply can be recovered.
        const task = { id, contextId };
        writeFileSync(record, JSON.stringify(task), { flag: "wx", mode: 0o600 });
        const saved = await requestJobChecked(id, input);
        if (!saved.ok || saved.receipt.status !== "pending") {
            throw new Error("Could not confirm the save. Use npm run get.");
        }
        const submitted = Task.fromJSON({
            ...task,
            status: { state: "TASK_STATE_SUBMITTED" },
        });
        bus.publish(AgentEvent.task(submitted));
    },
    async cancelTask() {
        throw new Error("This agent does not support cancellation.");
    },
});

// Rebuild the SDK's in-memory view from the original job on each read.
async function getTask({ id, contextId }) {
    const checked = await readJobStatusChecked(id, input);
    if (!checked.ok) {
        throw new Error("Cannot confirm this request. Check the original files.");
    }
    const task = { id, contextId, status: { state: "TASK_STATE_SUBMITTED" } };
    if (checked.receipt.status === "succeeded") {
        const result = await readJobResult(checked.receipt);
        if (!result.ok) throw new Error("Could not verify the saved forecast.");
        task.status.state = "TASK_STATE_COMPLETED";
        task.artifacts = [
            {
                artifactId: "stockout",
                parts: [{ data: result.value, mediaType: "application/json" }],
            },
        ];
    }
    await tasks.save(Task.fromJSON(task), caller);
    return handler.getTask({ id }, caller);
}

const action = process.argv[2];
if (action === "send") {
    if (existsSync(record)) throw new Error("Already reserved. Use npm run get.");
    const message = SendMessageRequest.fromJSON({
        message: {
            messageId: randomUUID(),
            role: "ROLE_USER",
            parts: [{ text: "Run the sample stock forecast." }],
        },
        configuration: { returnImmediately: true },
    });
    const task = await handler.sendMessage(message, caller);
    if (task.status?.state !== TaskState.TASK_STATE_SUBMITTED) {
        throw new Error("Check with npm run get. Do not send again.");
    }
    console.log(JSON.stringify(Task.toJSON(task)));
} else if (action === "get" || action === "work") {
    if (!existsSync(record)) throw new Error("No local task record found.");
    const saved = JSON.parse(readFileSync(record, "utf8"));
    if (action === "get") {
        console.log(JSON.stringify(Task.toJSON(await getTask(saved))));
    } else {
        execFileSync(
            process.execPath,
            [worker + "worker.mjs", "work-checked", saved.id],
            { input, env: {}, stdio: ["pipe", "inherit", "inherit"] }
        );
    }
} else {
    throw new Error("Choose send, get or work.");
}
