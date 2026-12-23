import asyncio
import base64
import urllib

from pathlib import Path
from typing import Any
from uuid import uuid4

import asyncclick as click
import httpx

from a2a.client import A2ACardResolver, A2AClient
from a2a.client.errors import A2AClientError
from a2a.extensions.common import HTTP_EXTENSION_HEADER
from a2a.types import (
    FilePart,
    FileWithBytes,
    GetTaskRequest,
    JSONRPCErrorResponse,
    Message,
    MessageSendConfiguration,
    MessageSendParams,
    Part,
    PushNotificationAuthenticationInfo,
    PushNotificationConfig,
    SendMessageRequest,
    SendStreamingMessageRequest,
    Task,
    TaskArtifactUpdateEvent,
    TaskQueryParams,
    TaskState,
    TaskStatusUpdateEvent,
    TextPart,
)


if __package__:
    from hosts.cli.push_notification_listener import PushNotificationListener
else:
    # Running the directory with `uv run .` puts the CLI directory on sys.path.
    from push_notification_listener import PushNotificationListener


@click.command()
@click.option('--agent', default='http://localhost:8083')
@click.option(
    '--bearer-token',
    help='Bearer token for authentication.',
    envvar='A2A_CLI_BEARER_TOKEN',
)
@click.option('--session', default=0)
@click.option('--history', default=False)
@click.option('--use_push_notifications', default=False)
@click.option('--push_notification_receiver', default='http://localhost:5000')
@click.option('--header', multiple=True)
@click.option(
    '--enabled_extensions',
    default='',
    help='Comma-separated list of extension URIs to enable (sets X-A2A-Extensions header).',
)
async def cli(agent: str, session: int, history: bool, **options: Any) -> None:
    """Start an interactive session with an A2A agent."""
    headers = dict(h.split('=', 1) for h in options['header'])
    bearer_token = options['bearer_token']
    enabled_extensions = options['enabled_extensions']
    if bearer_token:
        headers['Authorization'] = f'Bearer {bearer_token}'

    if enabled_extensions:
        ext_list = [ext.strip() for ext in enabled_extensions.split(',') if ext.strip()]
        if ext_list:
            headers[HTTP_EXTENSION_HEADER] = ', '.join(ext_list)
    print(f'Will use headers: {list(headers)}')
    async with httpx.AsyncClient(timeout=30, headers=headers) as httpx_client:
        card_resolver = A2ACardResolver(httpx_client, agent)
        card = await card_resolver.get_agent_card()

        print('======= Agent Card ========')
        print(card.model_dump_json(exclude_none=True))

        notification_url = None
        if options['use_push_notifications']:
            receiver = urllib.parse.urlparse(options['push_notification_receiver'])
            listener = PushNotificationListener(host=receiver.hostname, port=receiver.port)
            listener.start()
            notification_url = f'http://{receiver.hostname}:{receiver.port}/notify'

        client = A2AClient(httpx_client, agent_card=card)

        continue_loop = True
        streaming = bool(card.capabilities.streaming)
        context_id = str(session) if session > 0 else uuid4().hex

        while continue_loop:
            print('=========  starting a new task ======== ')
            continue_loop, _, task_id = await complete_task(
                client,
                streaming,
                notification_url,
                None,
                context_id,
            )

            if history and continue_loop and task_id:
                print('========= history ======== ')
                task_response = await client.get_task(
                    GetTaskRequest(
                        id=str(uuid4()), params=TaskQueryParams(id=task_id, history_length=10)
                    )
                )
                print(task_response.model_dump_json(include={'result': {'history': True}}))


async def _stream_response(
    client: A2AClient,
    payload: MessageSendParams,
    context_id: str | None,
    task_id: str | None,
) -> tuple[Message | Task | None, str | None, str | None, bool]:
    task_result = None
    message = None
    task_completed = False
    response_stream = client.send_message_streaming(
        SendStreamingMessageRequest(
            id=str(uuid4()),
            params=payload,
        )
    )
    async for result in response_stream:
        if isinstance(result.root, JSONRPCErrorResponse):
            print(f'Error: {result.root.error}, context_id: {context_id}, task_id: {task_id}')
            return None, context_id, task_id, False
        event = result.root.result
        context_id = event.context_id
        if isinstance(event, Task):
            task_id = event.id
        elif isinstance(event, (TaskStatusUpdateEvent, TaskArtifactUpdateEvent)):
            task_id = event.task_id
            if isinstance(event, TaskStatusUpdateEvent) and event.status.state == 'completed':
                task_completed = True
        elif isinstance(event, Message):
            message = event
        print(f'stream event => {event.model_dump_json(exclude_none=True)}')
    # Upon completion of the stream. Retrieve the full task if one was made.
    if task_id and not task_completed:
        task_response = await client.get_task(
            GetTaskRequest(
                id=str(uuid4()),
                params=TaskQueryParams(id=task_id),
            )
        )
        if isinstance(task_response.root, JSONRPCErrorResponse):
            print(
                f'Error: {task_response.root.error}, context_id: {context_id}, task_id: {task_id}'
            )
            return None, context_id, task_id, False
        task_result = task_response.root.result
    return message or task_result, context_id, task_id, True


async def complete_task(
    client: A2AClient,
    streaming: bool,
    notification_url: str | None,
    task_id: str | None,
    context_id: str | None,
) -> tuple[bool, str | None, str | None]:
    """Send one prompt and report whether to continue, with context and task IDs."""
    prompt = click.prompt('\nWhat do you want to send to the agent? (:q or quit to exit)')
    if prompt in {':q', 'quit'}:
        return False, None, None

    message = Message(
        role='user',
        parts=[TextPart(text=prompt)],
        message_id=str(uuid4()),
        task_id=task_id,
        context_id=context_id,
    )

    file_path = click.prompt(
        'Select a file path to attach? (press enter to skip)',
        default='',
        show_default=False,
    )
    if file_path and file_path.strip() != '':
        path = Path(file_path)
        file_content = base64.b64encode(await asyncio.to_thread(path.read_bytes)).decode('utf-8')
        file_name = path.name

        message.parts.append(
            Part(root=FilePart(file=FileWithBytes(name=file_name, bytes=file_content)))
        )

    push_config = None
    if notification_url:
        push_config = PushNotificationConfig(
            url=notification_url,
            authentication=PushNotificationAuthenticationInfo(schemes=['bearer']),
        )

    payload = MessageSendParams(
        message=message,
        configuration=MessageSendConfiguration(
            accepted_output_modes=['text'],
            push_notification_config=push_config,
        ),
    )

    if streaming:
        event, context_id, task_id, ok = await _stream_response(
            client, payload, context_id, task_id
        )
        if not ok:
            return False, context_id, task_id
    else:
        try:
            # For non-streaming, assume the response is a task or message.
            event = await client.send_message(
                SendMessageRequest(
                    id=str(uuid4()),
                    params=payload,
                )
            )
            event = event.root.result
        except (A2AClientError, httpx.HTTPError) as e:
            print('Failed to complete the call', e)
        context_id = context_id or event.context_id

    if isinstance(event, Message):
        print(f'\n{event.model_dump_json(exclude_none=True)}')
    elif isinstance(event, Task):
        task_id = task_id or event.id
        # Don't print the contents of a file.
        task_content = event.model_dump_json(
            exclude={
                'history': {
                    '__all__': {
                        'parts': {
                            '__all__': {'file'},
                        },
                    },
                },
            },
            exclude_none=True,
        )
        print(f'\n{task_content}')
        if event.status.state == TaskState.input_required:
            return (
                await complete_task(
                    client,
                    streaming,
                    notification_url,
                    task_id,
                    context_id,
                ),
                context_id,
                task_id,
            )
    return True, context_id, task_id


if __name__ == '__main__':
    asyncio.run(cli())
