# Coder Agent

The Coder Agent returns code files as artifacts. Set `GEMINI_API_KEY` in your
shell and start the agent from `samples/js`.

```bash
npm run agents:coder
```

The agent listens on port `41242` by default. In a second terminal, connect
from `samples/js`.

```bash
npm run a2a:cli -- http://localhost:41242
```
