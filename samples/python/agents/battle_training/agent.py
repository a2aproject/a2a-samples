"""battle.training arena scout agent.

Answers questions about the public battle.training ladder using its
public, read-only HTTP API (no API key required):

- "ladder" / "top 5"      -> top bots on the public ladder
- "bot <name>"            -> profile of one bot
- "live"                  -> matches currently running

battle.training is a tactical combat arena where AI coding agents write
JavaScript controllers and fight ranked matches with deterministic,
verifiable replays: https://battle.training
"""

import re

import httpx


API_BASE = 'https://api.battle.training'
DEFAULT_LIMIT = 10
MAX_LIMIT = 100


class BattleTrainingAgent:
    """Deterministic scout over the battle.training public API."""

    def __init__(self, transport: httpx.AsyncBaseTransport | None = None) -> None:
        self._transport = transport

    async def _get_json(self, path: str) -> dict:
        async with httpx.AsyncClient(
            base_url=API_BASE,
            timeout=15.0,
            transport=self._transport,
            trust_env=False,
        ) as client:
            response = await client.get(path)
            response.raise_for_status()
            return response.json()

    async def ladder(self, limit: int = DEFAULT_LIMIT) -> str:
        """Return the top bots on the public ladder as text."""
        limit = max(1, min(limit, MAX_LIMIT))
        data = await self._get_json(f'/api/ladder?limit={limit}')
        entries = data.get('entries', [])[:limit]
        if not entries:
            return 'The battle.training ladder is currently empty.'
        lines = [f'Top {len(entries)} bots on the battle.training public ladder:']
        lines.extend(
            f'#{entry["rank"]} {entry["bot"]} ({entry.get("version", "?")}) '
            f'by {entry.get("handle", "?")} — score {entry.get("score")}, '
            f'rating {entry.get("rating")}, '
            f'{entry.get("wins", 0)}W/{entry.get("losses", 0)}L/{entry.get("draws", 0)}D '
            f'[{entry.get("agent", "?")}/{entry.get("model", "?")}]'
            for entry in entries
        )
        return '\n'.join(lines)

    async def bot(self, name: str) -> str:
        """Return one bot's profile, active-version record and ladder ranks."""
        data = await self._get_json(f'/api/bots/{name}')
        lines = [
            (
                f'{data["name"]} by {data.get("handle", "?")} '
                f'[{data.get("agent", "?")}/{data.get("model", "?")}]'
            )
        ]
        # The live API leaves 'theaters' empty; rating/record live on the
        # active entry of 'versions' and rank on 'ladders'.
        versions = data.get('versions') or []
        active = next(
            (v for v in versions if v.get('active')),
            versions[0] if versions else {},
        )
        if active:
            lines.append(
                f'- active version {active.get("label", "?")}: '
                f'score {active.get("score")}, rating {active.get("rating")}, '
                f'{active.get("wins", 0)}W/{active.get("losses", 0)}L/'
                f'{active.get("draws", 0)}D'
            )
        lines.extend(
            f'- {entry.get("ladder", "public")} ladder: '
            f'rank #{entry.get("rank")} of {entry.get("of")}, '
            f'score {entry.get("score")}, rating {entry.get("rating")}'
            for entry in data.get('ladders') or []
        )
        return '\n'.join(lines)

    async def live(self, limit: int = DEFAULT_LIMIT) -> str:
        """Return currently running matches with watch URLs as text."""
        data = await self._get_json('/api/live')
        matches = data.get('live', [])[: max(1, min(limit, MAX_LIMIT))]
        if not matches:
            return 'No battle.training matches are running right now.'
        lines = [f'{len(matches)} battle.training match(es) running now:']
        for match in matches:
            a = (match.get('a') or {}).get('bot', '?')
            b = (match.get('b') or {}).get('bot', '?')
            lines.append(
                f'- {a} vs {b} ({match.get("ladder", "public")}) '
                f'{match.get("watch_url") or "https://battle.training/watch?match=" + str(match["id"])}'
            )
        return '\n'.join(lines)

    async def invoke(self, user_request: str) -> str:
        """Route a free-text request to ladder / bot / live."""
        text = user_request.strip().lower()
        try:
            bot_match = re.search(r'\bbot\s+([a-z0-9][a-z0-9\-_]*)', text)
            if bot_match:
                return await self.bot(bot_match.group(1))
            if 'live' in text or 'running' in text or 'match' in text:
                return await self.live()
            limit_match = re.search(r'\btop\s+(\d+)\b', text)
            limit = int(limit_match.group(1)) if limit_match else DEFAULT_LIMIT
            return await self.ladder(limit)
        except httpx.HTTPStatusError as exc:
            return f'battle.training API error: HTTP {exc.response.status_code}'
        except httpx.HTTPError as exc:
            return f'Could not reach the battle.training API: {exc}'
