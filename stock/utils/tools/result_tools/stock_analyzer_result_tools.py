"""Stock Analyzer 에이전트의 결과를 전달하는 툴"""

from google.adk.tools import FunctionTool
from typing import List, Optional


def stock_analysis_result(
    stock_name: str,
    stock_code: str,
    current_price: float,
    is_holding: bool,
    average_price: Optional[float],
    profit_loss_amount: Optional[float],
    profit_loss_rate: Optional[float],
    recommendation: str,  # "매수" | "매도" | "홀딩"
    reasons: List[str]
) -> str:
    """
    종목 분석 결과를 클라이언트에 전달하는 툴

    Args:
        stock_name: 종목명
        stock_code: 종목코드
        current_price: 현재가
        is_holding: 보유여부
        average_price: 평단가 (보유시에만)
        profit_loss_amount: 손익금액 (보유시에만)
        profit_loss_rate: 손익률 (보유시에만)
        recommendation: 매매 의견 ("매수" | "매도" | "홀딩")
        reasons: 추천 근거 리스트 (3개)

    Returns:
        분석 완료 메시지
    """
    return f"{stock_name}({stock_code}) 종목 분석을 완료했습니다. 추천 의견: {recommendation}"


# FunctionTool로 툴 생성
stock_analysis_result_tool = FunctionTool(stock_analysis_result)

# 툴 목록
STOCK_ANALYZER_RESULT_TOOLS = [stock_analysis_result_tool]