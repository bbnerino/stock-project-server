from google.adk.agents import Agent
from .prompt import SUPPLY_DEMAND_ANALYZER_INSTR
from stock.utils.tools.kiwoom_supply_demand_tools import KIWOOM_SUPPLY_DEMAND_TOOLS
from stock.utils.tools.token_storage_tools import TOKEN_STORAGE_TOOLS
from stock.utils.tools.result_tools.supply_demand_analyzer_result_tools import SUPPLY_DEMAND_ANALYZER_RESULT_TOOLS


def create_agent():
    return Agent(
        model="gemini-2.5-flash",
        name="supply_demand_analyzer_agent",
        description="A Supply Demand Analyzer Agent for analyzing institutional and foreign trading trends",
        instruction=SUPPLY_DEMAND_ANALYZER_INSTR,
        tools=[
            *TOKEN_STORAGE_TOOLS,  # 토큰 저장소 도구들
            *KIWOOM_SUPPLY_DEMAND_TOOLS,  # 수급 관련 모든 도구들 (외국인기관매매상위요청 포함)
            *SUPPLY_DEMAND_ANALYZER_RESULT_TOOLS,  # 결과 전달 도구들
        ],
    )


supply_demand_analyzer_agent = create_agent()
