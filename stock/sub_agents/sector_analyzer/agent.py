from google.adk.agents import Agent
from .prompt import SECTOR_ANALYZER_INSTR
from stock.utils.tools.kiwoom_sector_tools import KIWOOM_SECTOR_TOOLS
from stock.utils.tools.kiwoom_theme_tools import KIWOOM_THEME_TOOLS
from stock.utils.tools.token_storage_tools import TOKEN_STORAGE_TOOLS
from stock.utils.tools.result_tools.sector_analyzer_result_tools import SECTOR_ANALYZER_RESULT_TOOLS


def create_agent():
    return Agent(
        model="gemini-2.5-flash",
        name="sector_analyzer_agent",
        description="A Sector Analyzer Agent for analyzing industry and theme performance",
        instruction=SECTOR_ANALYZER_INSTR,
        tools=[
            *TOKEN_STORAGE_TOOLS,  # 토큰 저장소 도구들
            *KIWOOM_SECTOR_TOOLS,  # 섹터 관련 모든 도구들
            *KIWOOM_THEME_TOOLS,  # 테마 관련 모든 도구들
            *SECTOR_ANALYZER_RESULT_TOOLS,  # 결과 전달 도구들
        ],
    )


sector_analyzer_agent = create_agent()
