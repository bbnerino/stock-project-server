"""
토큰 저장소 관련 도구들
- 토큰 저장
- 토큰 조회
- 토큰 삭제
"""

from google.adk.tools import FunctionTool
from stock.utils.tools.token_storage import get_token, set_token, clear_token


def store_token(token: str) -> dict:
    """
    토큰을 저장소에 저장합니다.

    Args:
        token: 저장할 토큰 문자열

    Returns:
        저장 결과 딕셔너리
    """
    try:
        if not token:
            return {"error": "토큰이 제공되지 않았습니다."}

        set_token(token)
        return {
            "success": True,
            "message": "토큰이 성공적으로 저장되었습니다.",
            "token": token,
        }
    except Exception as e:
        return {"error": f"토큰 저장 실패: {str(e)}"}


def retrieve_token() -> dict:
    """
    저장소에서 토큰을 조회합니다.

    Returns:
        토큰 정보 딕셔너리
    """
    try:
        token = get_token()
        if token:
            return {
                "success": True,
                "token": token,
                "message": "토큰을 성공적으로 조회했습니다.",
            }
        else:
            return {
                "success": False,
                "token": None,
                "message": "저장된 토큰이 없습니다.",
            }
    except Exception as e:
        return {"error": f"토큰 조회 실패: {str(e)}"}


def remove_token() -> dict:
    """
    저장소에서 토큰을 삭제합니다.

    Returns:
        삭제 결과 딕셔너리
    """
    try:
        clear_token()
        return {"success": True, "message": "토큰이 성공적으로 삭제되었습니다."}
    except Exception as e:
        return {"error": f"토큰 삭제 실패: {str(e)}"}


# 도구 생성
store_token_tool = FunctionTool(store_token)
retrieve_token_tool = FunctionTool(retrieve_token)
remove_token_tool = FunctionTool(remove_token)

# 도구들
TOKEN_STORAGE_TOOLS = [store_token_tool, retrieve_token_tool, remove_token_tool]
