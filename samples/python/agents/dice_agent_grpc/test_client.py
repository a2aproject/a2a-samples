import logging  # Import the logging module

from uuid import uuid4

import asyncclick as click
import grpc
import httpx

from a2a.client import A2ACardResolver, A2AGrpcClient
from a2a.grpc import a2a_pb2, a2a_pb2_grpc
from a2a.types import (
    AgentCard,
    Message,
    MessageSendParams,
    Part,
    Role,
    TextPart,
)
from a2a.utils import proto_utils


@click.command()
@click.option('--agent-card-url', 'agent_card_url', default='http://localhost:11000')
@click.option('--grpc-endpoint', 'grpc_endpoint', default=None)
async def main(agent_card_url: str, grpc_endpoint: str | None) -> None:
    # Configure logging to show INFO level messages
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)  # Get a logger instance

    public_card: AgentCard | None = None
    if grpc_endpoint is None:
        logger.info('gRPC endpoint not specified. Fetching public agent card from HTTP server')
        public_card = await get_public_agent_card(agent_card_url)
        base_url = public_card.url
    else:
        logger.info('gRPC endpoint specified. Skip fetching the public agent card from HTTP server')
        base_url = grpc_endpoint

    async with grpc.aio.insecure_channel(base_url) as channel:
        stub = a2a_pb2_grpc.A2AServiceStub(channel)

        if public_card is None or public_card.supports_authenticated_extended_card:
            try:
                logger.info('Fetching agent card from the gRPC endpoint')
                proto_card = await stub.GetAgentCard(a2a_pb2.GetAgentCardRequest())
                logger.info('Successfully fetched agent card: %s', proto_card)
                agent_card = proto_utils.FromProto.agent_card(proto_card)
            except Exception:
                logging.exception('Failed to get agent card from the gRPC endpoint. Exiting.')
                return
        else:
            agent_card = public_card

        client = A2AGrpcClient(stub, agent_card=agent_card)
        logger.info('A2AClient initialized.')

        request = MessageSendParams(
            message=Message(
                role=Role.user,
                parts=[Part(root=TextPart(text='roll a 5 sided dice'))],
                message_id=str(uuid4()),
            )
        )

        response = await client.send_message(request)
        logging.info(response.model_dump(mode='json', exclude_none=True))

        stream_response = client.send_message_streaming(request)

        async for chunk in stream_response:
            logging.info(chunk.model_dump(mode='json', exclude_none=True))


async def get_public_agent_card(agent_card_url: str) -> AgentCard:
    agent_card: AgentCard | None = None
    async with httpx.AsyncClient() as httpx_client:
        resolver = A2ACardResolver(
            httpx_client=httpx_client,
            base_url=agent_card_url,
        )
        # Fetch the base agent card
        agent_card = await resolver.get_agent_card()

    if not agent_card:
        raise ValueError('Public agent card not found')

    return agent_card


if __name__ == '__main__':
    import asyncio

    asyncio.run(main())
