from typing import List, Optional, Any, AsyncGenerator
from dotenv import load_dotenv
from google.adk.runners import Runner
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from google.adk.sessions.database_session_service import DatabaseSessionService
from google.adk.agents.run_config import RunConfig, StreamingMode
from pydantic import BaseModel
import uvicorn
from google.genai import types
import vertexai
import os
import traceback
import urllib.parse
import json
import base64
from datetime import datetime

from stock.agent import root_agent
from stock.utils.tools import token_storage


class CustomJSONEncoder(json.JSONEncoder):
    """bytes, set 등 JSON 직렬화 불가능한 타입을 처리하는 커스텀 JSON 인코더"""

    def default(self, obj):
        if isinstance(obj, bytes):
            return base64.b64encode(obj).decode("utf-8")
        elif isinstance(obj, set):
            return list(obj)  # set을 list로 변환
        elif isinstance(obj, (int, float, str, bool, type(None))):
            return obj
        elif isinstance(obj, (list, tuple)):
            return list(obj)
        elif isinstance(obj, dict):
            return obj
        elif hasattr(obj, "__dict__"):
            # 객체의 경우 딕셔너리로 변환
            return obj.__dict__
        else:
            # 알 수 없는 타입은 문자열로 변환
            return str(obj)


# 환경변수 로드
load_dotenv()

db_path = "sqlite:///database/adk-db.sqlite"
session_service = DatabaseSessionService(db_path)

APP_NAME = "geo-project"
PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "geo-project-467010")
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
STAGING_BUCKET = "gs://geo-project-adk-staging"

# vertexai 초기화
vertexai.init(project=PROJECT_ID, location=LOCATION, staging_bucket=STAGING_BUCKET)

app = FastAPI(title="ADK Agent API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Runner 초기화는 vertexai 초기화 후에
runner = Runner(
    agent=root_agent,
    app_name=APP_NAME,
    session_service=session_service,
)


class ChatRequest(BaseModel):
    user_id: str
    message: str
    session_id: Optional[str] = None
    instruction: Optional[str] = None
    stock_code: Optional[str] = None  # 종목 코드 추가


class ChatResponse(BaseModel):
    session_id: str
    messages: List[Any]  # Event 객체를 허용하도록 Any 타입 사용

    class Config:
        arbitrary_types_allowed = True  # 커스텀 타입 허용


class SessionInfo(BaseModel):
    session_id: str
    app_name: str
    user_id: str
    last_update_time: str


class SessionsListResponse(BaseModel):
    sessions: List[SessionInfo]


class SessionEventsResponse(BaseModel):
    session_id: str
    events: List[Any]  # 원본 Event 객체를 그대로 반환

    class Config:
        arbitrary_types_allowed = True  # 커스텀 타입 허용


@app.post("/api/v1/adk/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    kiwoom_token: Optional[str] = Header(None, alias="KIWOOM_TOKEN"),
):
    try:
        # 세션 관리
        if request.session_id:
            try:
                # 기존 세션 조회
                session = await session_service.get_session(
                    app_name=APP_NAME,
                    user_id=request.user_id,
                    session_id=request.session_id,
                )
                if not session:
                    # 세션이 없으면 새로 생성
                    session = await session_service.create_session(
                        app_name=APP_NAME, user_id=request.user_id
                    )
            except Exception as e:
                print(f"Session error: {str(e)}")
                print(traceback.format_exc())
                # 세션 조회/생성 실패 시 새로운 세션 생성
                session = await session_service.create_session(
                    app_name=APP_NAME, user_id=request.user_id
                )
        else:
            # 세션 ID가 없는 경우 새로운 세션 생성
            session = await session_service.create_session(
                app_name=APP_NAME, user_id=request.user_id
            )

        runner.agent.instruction = request.instruction
        if kiwoom_token:
            print(f"Setting token: {kiwoom_token}")
            token_storage.set_token(kiwoom_token)
        else:
            print("No token provided, using default")

        # 종목 코드가 있으면 메시지에 추가
        message_text = request.message
        if request.stock_code:
            message_text = f"종목코드: {request.stock_code}\n{request.message}"
        else:
            # 메시지에서 종목코드 패턴 찾기 (6자리 숫자)
            import re

            stock_code_match = re.search(r"\b(\d{6})\b", request.message)
            if stock_code_match:
                stock_code = stock_code_match.group(1)
                message_text = f"종목코드: {stock_code}\n{request.message}"

        content = types.Content(role="user", parts=[types.Part(text=message_text)])

        # 비동기로 실행
        messages = []
        try:
            async for event in runner.run_async(
                user_id=request.user_id, session_id=session.id, new_message=content
            ):
                messages.append(event)
        except Exception as e:
            print(f"Runner error: {str(e)}")
            print(traceback.format_exc())
            raise HTTPException(
                status_code=500,
                detail={
                    "error": str(e),
                    "type": type(e).__name__,
                    "traceback": traceback.format_exc(),
                },
            )

        if not messages:
            raise HTTPException(
                status_code=500, detail="No response generated from the agent"
            )

        return ChatResponse(session_id=session.id, messages=messages)
    except HTTPException as he:
        raise he
    except Exception as e:
        print(f"Unexpected error: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail={
                "error": str(e),
                "type": type(e).__name__,
                "traceback": traceback.format_exc(),
            },
        )


@app.get("/api/v1/adk/sessions/{user_id}", response_model=SessionsListResponse)
async def get_user_sessions(user_id: str):
    """특정 사용자의 모든 세션 리스트를 반환합니다."""
    try:
        # URL 디코딩 처리 (google-oauth2%7C106148396882803932962 -> google-oauth2|106148396882803932962)
        decoded_user_id = urllib.parse.unquote(user_id)

        # session_service의 편의 메서드를 사용하여 세션 리스트 가져오기
        sessions = await session_service.get_user_sessions(
            app_name=APP_NAME, user_id=decoded_user_id
        )

        # Session 객체들을 SessionInfo 모델로 변환
        session_infos = []
        for session in sessions:
            # last_update_time 처리 - float일 경우 datetime으로 변환
            last_update_str = ""
            if session.last_update_time:
                if isinstance(session.last_update_time, float):
                    # Unix timestamp (float)를 datetime으로 변환
                    dt = datetime.fromtimestamp(session.last_update_time)
                    last_update_str = dt.isoformat()
                elif hasattr(session.last_update_time, "isoformat"):
                    # 이미 datetime 객체인 경우
                    last_update_str = session.last_update_time.isoformat()
                else:
                    # 기타 경우는 문자열로 변환
                    last_update_str = str(session.last_update_time)

            session_info = SessionInfo(
                session_id=session.id,
                app_name=session.app_name,
                user_id=session.user_id,
                last_update_time=last_update_str,
            )
            session_infos.append(session_info)

        return SessionsListResponse(sessions=session_infos)
    except Exception as e:
        print(f"Sessions list error: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail={
                "error": str(e),
                "type": type(e).__name__,
                "traceback": traceback.format_exc(),
            },
        )


@app.post("/api/v1/adk/test/stock-analysis")
async def test_stock_analysis(stock_code: str, user_id: str):
    """종목 분석 테스트용 엔드포인트"""
    try:
        # 기존 chat 로직 재사용
        session = await session_service.create_session(
            app_name=APP_NAME, user_id=user_id
        )

        runner.agent.instruction = None

        message_text = f"종목코드: {stock_code}\n이 종목 분석해줘"
        content = types.Content(role="user", parts=[types.Part(text=message_text)])

        messages = []
        async for event in runner.run_async(
            user_id=user_id, session_id=session.id, new_message=content
        ):
            messages.append(event)

        return {
            "success": True,
            "stock_code": stock_code,
            "session_id": session.id,
            "messages": messages,
        }

    except Exception as e:
        print(f"Test error: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail={
                "error": str(e),
                "type": type(e).__name__,
                "traceback": traceback.format_exc(),
            },
        )


@app.get(
    "/api/v1/adk/sessions/{user_id}/{session_id}/events",
    response_model=SessionEventsResponse,
)
async def get_session_events(user_id: str, session_id: str):
    """특정 세션의 모든 이벤트를 반환합니다."""
    try:
        # URL 디코딩 처리
        decoded_user_id = urllib.parse.unquote(user_id)
        decoded_session_id = urllib.parse.unquote(session_id)

        # 세션과 이벤트들을 가져오기
        session = await session_service.get_session(
            app_name=APP_NAME, user_id=decoded_user_id, session_id=decoded_session_id
        )

        if not session:
            raise HTTPException(
                status_code=404,
                detail=f"Session not found: {decoded_session_id} for user {decoded_user_id}",
            )

        # 원본 Event 객체들을 그대로 반환
        return SessionEventsResponse(
            session_id=decoded_session_id, events=session.events
        )

    except HTTPException as he:
        raise he
    except Exception as e:
        print(f"Session events error: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail={
                "error": str(e),
                "type": type(e).__name__,
                "traceback": traceback.format_exc(),
            },
        )


@app.post("/api/v1/adk/chat/stream")
async def chat_stream(
    request: ChatRequest,
    kiwoom_token: Optional[str] = Header(None, alias="KIWOOM_TOKEN"),
) -> StreamingResponse:
    """
    실시간 SSE 스트리밍 채팅 엔드포인트 (v2)
    Server-Sent Events를 통해 실시간으로 에이전트 응답을 스트리밍합니다.
    """
    print(f"🔥 SSE request: {request}")

    try:
        # 세션 관리
        if request.session_id:
            try:
                # 기존 세션 조회
                session = await session_service.get_session(
                    app_name=APP_NAME,
                    user_id=request.user_id,
                    session_id=request.session_id,
                )
                if not session:
                    # 세션이 없으면 새로 생성
                    session = await session_service.create_session(
                        app_name=APP_NAME, user_id=request.user_id
                    )
            except Exception as e:
                print(f"Session error: {str(e)}")
                print(traceback.format_exc())
                # 세션 조회/생성 실패 시 새로운 세션 생성
                session = await session_service.create_session(
                    app_name=APP_NAME, user_id=request.user_id
                )
        else:
            # 세션 ID가 없는 경우 새로운 세션 생성
            session = await session_service.create_session(
                app_name=APP_NAME, user_id=request.user_id
            )

        runner.agent.instruction = request.instruction

        # 토큰 설정
        if kiwoom_token:
            print(f"Setting token: {kiwoom_token}")
            token_storage.set_token(kiwoom_token)
        else:
            print("No token provided, using default")

        # 종목 코드가 있으면 메시지에 추가
        message_text = request.message
        if request.stock_code:
            message_text = f"종목코드: {request.stock_code}\n{request.message}"
        else:
            # 메시지에서 종목코드 패턴 찾기 (6자리 숫자)
            import re

            stock_code_match = re.search(r"\b(\d{6})\b", request.message)
            if stock_code_match:
                stock_code = stock_code_match.group(1)
                message_text = f"종목코드: {stock_code}\n{request.message}"

        content = types.Content(role="user", parts=[types.Part(text=message_text)])

        async def event_stream() -> AsyncGenerator[str, None]:
            """SSE 이벤트 스트림 생성기"""
            try:
                # SSE 스트리밍 모드로 RunConfig 설정
                run_config = RunConfig(streaming_mode=StreamingMode.SSE)

                print(f"Starting SSE stream for session: {session.id}")

                # partial 텍스트 누적용
                accumulated_text = ""

                try:
                    async for event in runner.run_async(
                        user_id=request.user_id,
                        session_id=session.id,
                        new_message=content,
                        run_config=run_config,
                    ):
                        try:
                            # 이벤트를 SSE 형식으로 직렬화
                            event_data = {
                                "session_id": session.id,
                                "event": event.model_dump(
                                    exclude_none=True, by_alias=True
                                ),
                            }

                            # SSE 형식으로 데이터 전송
                            sse_data = json.dumps(
                                event_data, ensure_ascii=False, cls=CustomJSONEncoder
                            )
                            yield f"data: {sse_data}\n\n"
                        except Exception as event_error:
                            print(f"Event processing error: {event_error}")
                            print(f"Event type: {type(event)}")
                            print(f"Event content: {str(event)[:500]}...")
                            # 에러가 발생한 이벤트는 건너뛰고 계속 진행
                            continue

                except Exception as e:
                    print(f"Stream error: {e}")
                    print(f"Error type: {type(e)}")
                    # 모든 종류의 에러를 처리
                    error_data = {
                        "session_id": session.id,
                        "type": "error",
                        "error": f"스트림 처리 오류: {str(e)}",
                        "timestamp": datetime.now().isoformat(),
                    }
                    yield f"data: {json.dumps(error_data, ensure_ascii=False, cls=CustomJSONEncoder)}\n\n"

                # 스트림 완료 신호
                completion_data = {
                    "session_id": session.id,
                    "status": "completed",
                    "message": "Stream completed successfully",
                }
                yield f"data: {json.dumps(completion_data, ensure_ascii=False, cls=CustomJSONEncoder)}\n\n"
                print(f"SSE stream completed for session: {session.id}")

            except Exception as e:
                print(f"SSE stream error: {str(e)}")
                print(traceback.format_exc())
                # 에러 이벤트 전송
                error_data = {
                    "session_id": session.id,
                    "error": str(e),
                    "type": "error",
                    "traceback": traceback.format_exc(),
                }
                yield f"data: {json.dumps(error_data, ensure_ascii=False, cls=CustomJSONEncoder)}\n\n"

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "*",
                "Access-Control-Allow-Methods": "*",
                "X-Accel-Buffering": "no",  # nginx 버퍼링 비활성화
            },
        )

    except Exception as e:
        print(f"SSE endpoint error: {str(e)}")
        print(traceback.format_exc())
        raise HTTPException(
            status_code=500,
            detail={
                "error": str(e),
                "type": type(e).__name__,
                "traceback": traceback.format_exc(),
            },
        )


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
