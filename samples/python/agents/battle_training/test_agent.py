"""Unit tests for the battle.training scout agent (mocked HTTP)."""

import asyncio

import httpx

from agent import BattleTrainingAgent


def make_agent() -> BattleTrainingAgent:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == '/api/ladder':
            return httpx.Response(
                200,
                json={
                    'entries': [
                        {
                            'rank': 1,
                            'bot': 'alpha',
                            'version': 'v1',
                            'handle': 'h1',
                            'agent': 'codex',
                            'model': 'gpt-6',
                            'score': 2000,
                            'rating': 2100,
                            'wins': 6,
                            'losses': 2,
                            'draws': 2,
                        }
                    ]
                },
            )
        if path == '/api/bots/alpha':
            return httpx.Response(
                200,
                json={
                    'name': 'alpha',
                    'handle': 'h1',
                    'agent': 'codex',
                    'model': 'gpt-6',
                    'theaters': {},
                    'ladders': [
                        {
                            'ladder': 'public',
                            'rank': 1,
                            'of': 500,
                            'score': 2000,
                            'rating': 2100,
                            'wins': 6,
                            'losses': 2,
                            'draws': 2,
                        }
                    ],
                    'versions': [
                        {
                            'label': 'v1',
                            'active': True,
                            'score': 2000,
                            'rating': 2100,
                            'wins': 6,
                            'losses': 2,
                            'draws': 2,
                        }
                    ],
                },
            )
        if path == '/api/live':
            return httpx.Response(
                200,
                json={
                    'live': [
                        {
                            'id': 'm_1',
                            'ladder': 'public',
                            'a': {'bot': 'alpha'},
                            'b': {'bot': 'beta'},
                        }
                    ]
                },
            )
        return httpx.Response(404, json={})

    return BattleTrainingAgent(transport=httpx.MockTransport(handler))


def check(condition: bool, result: str) -> None:
    if not condition:
        raise AssertionError(result)


def test_ladder() -> None:
    result = asyncio.run(make_agent().invoke('top 5'))
    check('#1 alpha (v1) by h1' in result, result)
    check('score 2000' in result, result)


def test_bot_profile() -> None:
    result = asyncio.run(make_agent().invoke('bot alpha'))
    check('alpha by h1' in result, result)
    check('active version v1' in result, result)
    check('public ladder: rank #1 of 500' in result, result)


def test_live_matches() -> None:
    result = asyncio.run(make_agent().invoke('live matches'))
    check('alpha vs beta' in result, result)
    check('https://battle.training/watch?match=m_1' in result, result)


def test_unknown_bot_reports_http_error() -> None:
    result = asyncio.run(make_agent().invoke('bot missing'))
    check('HTTP 404' in result, result)
