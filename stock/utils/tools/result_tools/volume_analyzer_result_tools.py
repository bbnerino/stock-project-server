"""Volume Analyzer 에이전트의 결과를 전달하는 툴"""

from google.adk.tools import FunctionTool
from typing import List, Dict, Any


def volume_analysis_result(
    opinion: str,
    stock_data: List[Dict[str, Any]],
    meta_info: Dict[str, Any]
) -> str:
    """거래량 분석 결과를 클라이언트에 전달하는 툴"""
    return f"거래량 분석 완료. {len(stock_data)}개 주목 종목을 발굴했습니다."


# FunctionTool로 툴 생성
volume_analysis_result_tool = FunctionTool(volume_analysis_result)

# 툴 목록
VOLUME_ANALYZER_RESULT_TOOLS = [volume_analysis_result_tool]