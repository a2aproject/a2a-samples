from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, patch

import httpx

from a2a.types import (
    JSONRPCErrorResponse,
    SendMessageResponse,
    SendMessageSuccessResponse,
    Task,
    TaskState,
    TaskStatus,
)

from hosts.cli.__main__ import completeTask


class ResponseTests(IsolatedAsyncioTestCase):
    """Exercise the interactive loop without contacting a live agent."""

    async def test_send_failure_stops_the_loop(self) -> None:
        """A transport failure must not fall through to response handling."""
        client = AsyncMock()
        client.send_message.side_effect = httpx.ReadTimeout('timed out')
        with patch('asyncclick.prompt', side_effect=['hello', '']):
            result = await completeTask(client, False, False, 'localhost', 5000, 'task', 'ctx')
        self.assertEqual(result, (False, 'ctx', 'task'))

    async def test_json_rpc_error_stops_the_loop(self) -> None:
        """Keep IDs and the protocol error when no result exists."""
        client = AsyncMock()
        client.send_message.return_value = SendMessageResponse(
            root=JSONRPCErrorResponse(id='1', error={'code': -32603, 'message': 'unavailable'})
        )
        with (
            patch('asyncclick.prompt', side_effect=['hello', '']),
            patch('builtins.print') as output,
        ):
            result = await completeTask(client, False, False, 'localhost', 5000, None, 'ctx')
        self.assertEqual(result, (False, 'ctx', None))
        self.assertIn('unavailable', str(output.call_args))

    async def test_quit_during_followup_stops_the_outer_loop(self) -> None:
        """Return the follow-up decision directly so quit is not a truthy tuple."""
        client = AsyncMock()
        task = Task(id='task', context_id='ctx', status=TaskStatus(state=TaskState.input_required))
        client.send_message.return_value = SendMessageResponse(
            root=SendMessageSuccessResponse(id='1', result=task)
        )
        with patch('asyncclick.prompt', side_effect=['hello', '', ':q']):
            result = await completeTask(client, False, False, 'localhost', 5000, None, 'ctx')
        self.assertEqual(result, (False, None, None))
        client.send_message.assert_awaited_once()
