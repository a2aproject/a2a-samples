# JavaScript Samples

The provided samples are built using [Genkit](https://genkit.dev/) using the Gemini API.

## Agents

- [Movie Agent](src/agents/movie-agent/README.md): Uses TMDB API to search for movie information and answer questions.
- [Coder Agent](src/agents/coder/README.md): Generates full code files as artifacts.
- [Content Editor Agent](src/agents/content-editor/README.md)  
    Sample agent to proof-read and polish content. To make use of this agent in a content creation multi-agent system, check out the [content_creation](../python/hosts/content_creation/README.md) sample.

## Testing the Agents

Install the sample dependencies from the repository root.

```bash
cd samples/js
npm install
```

Follow the setup instructions in the agent's README above and start the agent.
In a second terminal, run the matching command from `samples/js`.

| Agent | CLI command for the default port |
| --- | --- |
| Movie | `npm run a2a:cli` |
| Coder | `npm run a2a:cli -- http://localhost:41242` |
| Content Editor | `npm run a2a:cli -- http://localhost:10003` |

Without a URL, the CLI connects to the Movie Agent on port `41241`.
Check the agent name in the returned Agent Card before sending a message.

## Note

This is sample code and not production-quality libraries.

## Disclaimer

Important: The sample code provided is for demonstration purposes and illustrates the
mechanics of the Agent-to-Agent (A2A) protocol. When building production applications,
it is critical to treat any agent operating outside of your direct control as a
potentially untrusted entity.

All data received from an external agent—including but not limited to its AgentCard,
messages, artifacts, and task statuses—should be handled as untrusted input. For
example, a malicious agent could provide an AgentCard containing crafted data in its
fields (e.g., description, name, skills.description). If this data is used without
sanitization to construct prompts for a Large Language Model (LLM), it could expose
your application to prompt injection attacks.  Failure to properly validate and
sanitize this data before use can introduce security vulnerabilities into your
application.

Developers are responsible for implementing appropriate security measures, such as
input validation and secure handling of credentials to protect their systems and users.
