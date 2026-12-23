from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock, patch

from a2a.types import Message, SendMessageResponse, SendMessageSuccessResponse, TextPart

from hosts.cli.__main__ import complete_task


class PushConfigTests(IsolatedAsyncioTestCase):
    """Check the push notification configuration in the serialized request."""

    async def test_push_configuration_is_opt_in(self) -> None:
        """Only send the receiver when notifications are enabled."""
        for enabled in (False, True):
            with self.subTest(enabled=enabled):
                client = AsyncMock()
                client.send_message.return_value = SendMessageResponse(
                    root=SendMessageSuccessResponse(
                        id='1',
                        result=Message(role='agent', parts=[TextPart(text='ok')], message_id='m'),
                    )
                )
                with patch('asyncclick.prompt', side_effect=['hello', '']):
                    await complete_task(
                        client,
                        False,
                        'http://localhost:5000/notify' if enabled else None,
                        None,
                        'ctx',
                    )
                request = client.send_message.await_args.args[0]
                params = request.model_dump(by_alias=True, exclude_none=True)['params']
                config = params['configuration']
                self.assertEqual(config['acceptedOutputModes'], ['text'])
                self.assertNotIn('pushNotification', params)
                if enabled:
                    self.assertEqual(
                        config['pushNotificationConfig'],
                        {
                            'url': 'http://localhost:5000/notify',
                            'authentication': {'schemes': ['bearer']},
                        },
                    )
                else:
                    self.assertNotIn('pushNotificationConfig', config)

    async def test_streaming_uses_the_same_receiver(self) -> None:
        """The streaming request must also carry the callback in configuration."""
        client = MagicMock()
        receiver = 'http://localhost:5000/notify'
        with patch('asyncclick.prompt', side_effect=['hello', '']):
            await complete_task(client, True, receiver, None, 'ctx')
        request = client.send_message_streaming.call_args.args[0]
        config = request.params.configuration
        self.assertEqual(config.push_notification_config.url, receiver)
