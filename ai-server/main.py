"""
[AI 서버] 김치 이물 검출 FastAPI — 추론 전용

- 역할: 모델 로딩 · 추론 결과 반환만 합니다.
  OK / NG 판정 · DB 저장 · 회원 인증은 DRF 가 합니다. (04 · 2_업무API 6장, 07 공통개발규약 8장)
- 실행 (ai-server 폴더): uv run uvicorn main:app --host 127.0.0.1 --port 8001
- STEP 02 범위: 서버 시작 때 모델 1번 로딩 + GET /health   (POST /predict 는 STEP 03)
"""
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from ultralytics import YOLO

# ------------------------------
# 설정 — 학습 때 검증한 값 그대로 (01 기능정의서 4-1 · 07 8-2 2번, 임의로 바꾸지 않음)
# ------------------------------
BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = Path(os.getenv("MODEL_PATH", BASE_DIR / "models" / "final_best.pt"))   # 환경변수로 바꿀 수 있음
MODEL_NAME = "kimchi-yolo11-exp001"   # DRF aimodel.model_key 와 같아야 함
IMGSZ = 1280                          # STEP 03 추론에서 사용
CONF = 0.25
IOU = 0.7                             # Ultralytics 기본값 (학습 평가와 같음)

logger = logging.getLogger("uvicorn.error")   # uvicorn 실행 로그와 같은 곳에 출력


# ------------------------------
# 서버 시작 · 종료 — 모델은 시작할 때 1번만 읽고 요청마다 다시 씀
# ------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model = None

    if not MODEL_PATH.is_file():
        # 모델이 없어도 서버는 켜 둠 → /health 가 503 으로 알려 줌 (04 6-1)
        logger.error("모델 파일이 없습니다: %s", MODEL_PATH)
    else:
        try:
            app.state.model = YOLO(str(MODEL_PATH))
            logger.info("모델 로딩 완료: %s (%s)", MODEL_NAME, MODEL_PATH.name)
        except Exception:
            logger.exception("모델 로딩 실패: %s", MODEL_PATH)

    yield


app = FastAPI(title="Kimchi AI Server", lifespan=lifespan)


# ------------------------------
# 6-1. 상태 확인 GET /health
# - 200 : 서버 켜짐 · 모델 준비됨
# - 503 : 서버는 켜졌지만 모델을 읽지 못함
# ------------------------------
@app.get("/health")
def health():
    loaded = app.state.model is not None
    body = {
        "status": "ok" if loaded else "error",
        "model_loaded": loaded,
        "model_name": MODEL_NAME,
        "model_file": MODEL_PATH.name,
    }
    return JSONResponse(body, status_code=200 if loaded else 503)