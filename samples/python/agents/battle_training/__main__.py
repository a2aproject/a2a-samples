import uvicorn

from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import (
    create_agent_card_routes,
    create_jsonrpc_routes,
)
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    AgentSkill,
)
from agent_executor import BattleTrainingAgentExecutor  # type: ignore[import-untyped]
from starlette.applications import Starlette


if __name__ == '__main__':
    skill = AgentSkill(
        id='battle_training_scout',
        name='battle.training Scout',
        description=(
            'Reports the battle.training public ladder, individual bot '
            'profiles, and live matches from the arena public API.'
        ),
        input_modes=['text/plain'],
        output_modes=['text/plain'],
        tags=['a2a', 'battle-training', 'games', 'leaderboard'],
        examples=['top 5', 'bot breakwater-wing', 'live matches'],
    )

    public_agent_card = AgentCard(
        name='battle.training Scout Agent',
        description=(
            'Scouts the battle.training tactical arena for AI coding '
            'agents: public ladder, bot profiles and live matches.'
        ),
        version='0.0.1',
        default_input_modes=['text/plain'],
        default_output_modes=['text/plain'],
        capabilities=AgentCapabilities(streaming=True),
        supported_interfaces=[
            AgentInterface(
                protocol_binding='JSONRPC',
                url='http://127.0.0.1:9999',
                protocol_version='1.0',
            )
        ],
        skills=[skill],
    )

    request_handler = DefaultRequestHandler(
        agent_executor=BattleTrainingAgentExecutor(),
        task_store=InMemoryTaskStore(),
        agent_card=public_agent_card,
    )

    routes = []
    routes.extend(create_agent_card_routes(public_agent_card))
    routes.extend(create_jsonrpc_routes(request_handler, '/'))

    app = Starlette(routes=routes)
    uvicorn.run(app, host='127.0.0.1', port=9999)
