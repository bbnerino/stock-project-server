"""Sector Analyzer 에이전트의 결과를 전달하는 툴들"""

from google.adk.tools import FunctionTool
from typing import List, Dict, Any, Optional


def market_overview_result(
    market_status: str,  # "강세" | "약세" | "횡보"
    market_indices: Dict[str, str],  # 코스피, 코스닥 등 지수 정보
    market_sentiment: str,
    key_issues: List[str]
) -> str:
    """시장 전체 흐름 분석 결과를 클라이언트에 전달하는 툴"""
    return f"시장 분석 완료. 현재 시장 상황: {market_status}"


def sector_recommendation_result(
    recommended_sectors: List[Dict[str, Any]],
    sector_rankings: List[Dict[str, Any]]
) -> str:
    """유망 업종 추천 결과를 클라이언트에 전달하는 툴"""
    return f"업종 분석 완료. {len(recommended_sectors)}개 유망 업종을 발굴했습니다."


def theme_analysis_result(
    theme_overview: Dict[str, Any],
    recommended_stocks: List[Dict[str, Any]]
) -> str:
    """특정 테마 분석 결과를 클라이언트에 전달하는 툴"""
    theme_name = theme_overview.get('theme_name', 'Unknown')
    return f"테마 '{theme_name}' 분석 완료. {len(recommended_stocks)}개 종목을 추천합니다."


def stock_recommendation_result(
    market_flow: str,  # "강세" | "약세" | "횡보"
    popular_themes: List[str],
    recommended_stocks: List[Dict[str, Any]],
    investment_strategy: str
) -> str:
    """종목 추천 결과를 클라이언트에 전달하는 툴"""
    return f"종목 추천 완료. {len(recommended_stocks)}개 종목을 추천합니다. 시장 흐름: {market_flow}"


# FunctionTool로 툴들 생성
market_overview_result_tool = FunctionTool(market_overview_result)
sector_recommendation_result_tool = FunctionTool(sector_recommendation_result)
theme_analysis_result_tool = FunctionTool(theme_analysis_result)
stock_recommendation_result_tool = FunctionTool(stock_recommendation_result)

# 툴 목록
SECTOR_ANALYZER_RESULT_TOOLS = [
    market_overview_result_tool,
    sector_recommendation_result_tool,
    theme_analysis_result_tool,
    stock_recommendation_result_tool
]