"""Supply Demand Analyzer 에이전트의 결과를 전달하는 툴들"""

from google.adk.tools import FunctionTool
from typing import List, Dict, Any


def simple_supply_demand_result(
    question_type: str,
    top_stocks: List[Dict[str, Any]],
    summary: str
) -> str:
    """단순 수급 질문에 대한 결과를 클라이언트에 전달하는 툴"""
    return f"수급 분석 완료. {len(top_stocks)}개 상위 종목을 찾았습니다."


def comprehensive_supply_demand_result(
    question_type: str,
    recommendation: str,  # "매수" | "매도" | "홀딩"
    reason: str,
    top_stocks: List[Dict[str, Any]],
    analysis_period: str,
    key_insights: List[str]
) -> str:
    """종합적인 수급 분석 결과를 클라이언트에 전달하는 툴"""
    return f"종합 수급 분석 완료. 추천 의견: {recommendation}, 분석 기간: {analysis_period}"


# FunctionTool로 툴들 생성
simple_supply_demand_result_tool = FunctionTool(simple_supply_demand_result)
comprehensive_supply_demand_result_tool = FunctionTool(comprehensive_supply_demand_result)

# 툴 목록
SUPPLY_DEMAND_ANALYZER_RESULT_TOOLS = [
    simple_supply_demand_result_tool,
    comprehensive_supply_demand_result_tool
]