# ruff: noqa: N802 -- The service methods must match the gRPC descriptors.
import asyncio
import subprocess
import sys
import unittest

from pathlib import Path

import grpc

from a2a.grpc import a2a_pb2, a2a_pb2_grpc


CLIENT = Path(__file__).resolve().parents[1] / 'test_client.py'


class DiceService(a2a_pb2_grpc.A2AServiceServicer):
    def __init__(self, address):
        self.address = address
        self.calls = []

    async def GetAgentCard(self, request, context):
        self.calls.append('card')
        return a2a_pb2.AgentCard(
            name='Dice',
            description='Roll a die.',
            url=self.address,
            version='1',
            protocol_version='0.3.0',
            preferred_transport='GRPC',
            capabilities=a2a_pb2.AgentCapabilities(streaming=True),
            default_input_modes=['text/plain'],
            default_output_modes=['text/plain'],
            skills=[
                a2a_pb2.AgentSkill(id='roll', name='Roll', description='Roll a die.', tags=['dice'])
            ],
        )

    async def SendMessage(self, request, context):
        self.calls.append('unary')
        return a2a_pb2.SendMessageResponse(task=self.completed_task())

    async def SendStreamingMessage(self, request, context):
        self.calls.append('stream')
        yield a2a_pb2.StreamResponse(task=self.completed_task())

    @staticmethod
    def completed_task():
        return a2a_pb2.Task(
            id='roll',
            context_id='dice',
            status=a2a_pb2.TaskStatus(state=a2a_pb2.TASK_STATE_COMPLETED),
        )


class DirectEndpointTest(unittest.IsolatedAsyncioTestCase):
    async def test_fetches_the_card_and_sends_both_requests_over_grpc(self):
        server = grpc.aio.server()
        port = server.add_insecure_port('127.0.0.1:0')
        address = f'127.0.0.1:{port}'
        service = DiceService(address)
        a2a_pb2_grpc.add_A2AServiceServicer_to_server(service, server)
        await server.start()
        self.addAsyncCleanup(server.stop, 0)

        # Only a gRPC service is listening. Direct mode must not need an HTTP card.
        result = await asyncio.to_thread(
            subprocess.run,
            [
                sys.executable,
                str(CLIENT),
                '--grpc-endpoint',
                address,
                '--agent-card-url',
                f'http://{address}',
            ],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(service.calls, ['card', 'unary', 'stream'], result.stderr)
