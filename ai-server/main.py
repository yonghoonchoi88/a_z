"""
[AI 서버] 김치 이물 검출 FastAPI — 추론 전용

- 역할: 모델 로딩 · 추론 결과 반환만 합니다.
  OK / NG 판정 · DB 저장 · 회원 인증은 DRF 가 합니다. (04 · 2_업무API 6장, 07 공통개발규약 8장)
- 실행 (ai-server 폴더): uv run uvicorn main:app --host 127.0.0.1 --port 8001
- API: GET /health (6-1) · POST /predict (6-2)
- 추론 방식 (환경변수 INFER_MODE · 기본 full · 07 8-2 · 11장):
    full : 사진 전체를 1280 으로 줄여 한 번 추론 (exp001 · final_best.pt)
    roi  : 김치 창(원본 1280)마다 추론 → 원래 좌표로 합치기 (bundle02 B · bundle02_B_best.pt)
           창 나누기 · 합치기는 AI/detection-model/scripts/roi_mask.py · configs/roi.yaml 을 그대로 씀 (학습 · 평가와 같은 파일)
    바꿀 때는 DRF AI_MODEL_KEY · DB insp_ai_model 도 같은 모델 키로 (07 8-1 모델 키)
"""
import logging
import os
import sys
import threading
import time
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
import numpy as np
from PIL import Image
from ultralytics import YOLO

# ------------------------------
# 설정 — 학습 때 검증한 값 그대로 (01 기능정의서 4-1 · 07 8-2 2번, 임의로 바꾸지 않음)
# ------------------------------
BASE_DIR = Path(__file__).resolve().parent
INFER_MODES = {   # 추론 방식 → (기본 모델 파일, 모델 키)
    "full": ("final_best.pt", "kimchi-yolo11-exp001"),
    "roi": ("bundle02_B_best.pt", "kimchi-yolo11-bundle02b"),
}
INFER_MODE = os.getenv("INFER_MODE", "full")
if INFER_MODE not in INFER_MODES:
    raise SystemExit(f"INFER_MODE 는 {list(INFER_MODES)} 중 하나여야 합니다: {INFER_MODE}")
MODEL_PATH = Path(os.getenv("MODEL_PATH", BASE_DIR / "models" / INFER_MODES[INFER_MODE][0]))   # 환경변수로 바꿀 수 있음
MODEL_NAME = INFER_MODES[INFER_MODE][1]   # DRF insp_ai_model.model_key 와 같아야 함
ROI_SCRIPTS = BASE_DIR.parent / "AI" / "detection-model" / "scripts"   # roi_mask.py 위치 (roi 일 때만 읽음)
IMGSZ = 1280
CONF = 0.25
IOU = 0.7                             # Ultralytics 기본값 (학습 평가와 같음)
MAX_UPLOAD_BYTES = 10 * 1024 * 1024   # 10MB (DRF 와 같은 기준)

logger = logging.getLogger("uvicorn.error")   # uvicorn 실행 로그와 같은 곳에 출력

# 모델 1개를 여러 요청이 같이 쓰므로, 추론은 한 번에 하나씩
predict_lock = threading.Lock()

roi = None   # roi 방식일 때 roi_mask 모듈 · 설정 (서버 시작 때 읽음)


def load_roi():
    """roi_mask.py · roi.yaml 을 학습 쪽 폴더에서 그대로 읽음 (복사본을 두지 않아 설정이 갈라지지 않음)."""
    sys.path.insert(0, str(ROI_SCRIPTS))
    import roi_mask
    return roi_mask, roi_mask.load_cfg()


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
            global roi
            if INFER_MODE == "roi":
                roi = load_roi()
                logger.info("창 추론 설정: 창 %s · 겹침 %s · 김치 %s", roi[1]["tile"], roi[1]["overlap"], roi[1]["min_kimchi_ratio"])
            model = YOLO(str(MODEL_PATH))
            # 미리 한 번 추론 (첫 요청이 GPU 준비 때문에 느려지지 않게)
            model.predict(Image.new("RGB", (IMGSZ, IMGSZ)), imgsz=IMGSZ, conf=CONF, iou=IOU, verbose=False)
            app.state.model = model
            logger.info("모델 로딩 완료: %s (%s) · 추론 방식 %s", MODEL_NAME, MODEL_PATH.name, INFER_MODE)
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


# ------------------------------
# 6-2. 이물 검출 POST /predict  (multipart/form-data · 필드 image)
# - 검출 결과만 돌려줌 (판정값 is_defect · 최고 확신도는 DRF 가 계산)
# - 검출 없음은 오류가 아님 → 200 + "detections": []
# - 받은 파일은 메모리에서만 열고 저장하지 않음
# ------------------------------
@app.post("/predict")
def predict(image: UploadFile = File(...)):
    model = app.state.model
    if model is None:
        raise HTTPException(status_code=503, detail="모델이 준비되지 않았습니다.")

    # 1️⃣ 크기 검사 (10MB + 1바이트까지만 읽어서 넘는지 판단)
    data = image.file.read(MAX_UPLOAD_BYTES + 1)
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="이미지는 10MB 이하만 올릴 수 있습니다.")

    # 2️⃣ 이미지 열기 (이미지가 아니거나 깨진 파일 → 400)
    try:
        pil_image = Image.open(BytesIO(data)).convert("RGB")
    except Exception:
        raise HTTPException(status_code=400, detail="이미지 파일이 아닙니다.")

    # 3️⃣ 추론 (학습 때와 같은 imgsz · conf · iou)
    try:
        with predict_lock:
            start = time.perf_counter()
            if INFER_MODE == "roi":
                img_bgr = np.ascontiguousarray(np.asarray(pil_image)[:, :, ::-1])   # PIL RGB → OpenCV BGR (학습 · 평가와 같은 형식)
                tiles = roi[0].kimchi_tiles(img_bgr, roi[1])
                boxes = roi[0].predict_tiles(model, img_bgr, tiles, imgsz=IMGSZ, conf=CONF, iou=IOU)
            else:
                result = model.predict(pil_image, imgsz=IMGSZ, conf=CONF, iou=IOU, verbose=False)[0]
                boxes = [(int(c), float(s), b) for c, s, b in
                         zip(result.boxes.cls.tolist(), result.boxes.conf.tolist(), result.boxes.xyxy.tolist())]
            inference_ms = round((time.perf_counter() - start) * 1000, 1)
    except Exception:
        logger.exception("추론 실패: %s", image.filename)
        raise HTTPException(status_code=500, detail="추론 중 오류가 발생했습니다.")

    # 4️⃣ 검출 결과 → JSON (bbox 는 원본 이미지 픽셀 [x1, y1, x2, y2])
    detections = []
    for class_id, conf, xyxy in boxes:
        detections.append({
            "class_id": class_id,
            "label": model.names[class_id],
            "confidence": round(float(conf), 4),
            "bbox": [round(float(v), 1) for v in xyxy],
        })

    logger.info("추론 완료: %s · 박스 %d개 · %.1f ms%s", image.filename, len(detections), inference_ms,
                f" · 창 {len(tiles)}개" if INFER_MODE == "roi" else "")
    return {
        "detections": detections,
        "model_name": MODEL_NAME,
        "inference_ms": inference_ms,
    }