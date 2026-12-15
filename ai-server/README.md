# ai-server — AI 추론 서버 (FastAPI)

김치 이물 검출 모델(YOLO11)을 서빙하는 내부 서버입니다. (`http://127.0.0.1:8001`) DRF 만 호출하고, 검출 결과(클래스 · 확신도 · 위치)만 돌려줍니다. OK / NG 판정 · DB 저장 · 회원 인증은 DRF 가 합니다.

| 파일 | 역할 |
| --- | --- |
| `main.py` | FastAPI 앱 · 설정값(imgsz 1280 · conf 0.25 · iou 0.7) · 서버 시작 때 모델 로딩 · `/health` · `/predict` |
| `models/final_best.pt` | 학습 완료 모델 exp001 (NDA, Git 에 없음 → 따로 받아서 넣기) · `INFER_MODE=full` (기본) |
| `models/bundle02_B_best.pt` | 김치 창 학습 모델 bundle02 B (NDA · 보안 채널로 받기) · `INFER_MODE=roi` · 창 나누기는 `../AI/detection-model/scripts/roi_mask.py` · `configs/roi.yaml` 을 그대로 읽음 |
| `pyproject.toml` · `uv.lock` | uv 패키지 관리 (Python 3.10 고정) |
| `requirements.txt` | 검증한 버전 기록 (`uv export` 로 생성, 3번째 줄은 CUDA 용 PyTorch 주소) |

```bash
uv sync
uv run uvicorn main:app --host 127.0.0.1 --port 8001
curl http://127.0.0.1:8001/health        # 200 · model_loaded: true

# 김치 창 추론 (bundle02 B) 으로 켜기 — DRF AI_MODEL_KEY · DB 모델 키도 kimchi-yolo11-bundle02b 로 맞춰야 함 (07 8-1)
INFER_MODE=roi uv run uvicorn main:app --host 127.0.0.1 --port 8001
```

- API 명세는 [04 · 2_업무API 6장](../docs/04_API명세서/2_업무API.md), 규칙은 [07 공통개발규약 8장](../docs/07_공통개발규약.md), 검증 결과는 [06 · 1-2_인증화면AI검증 17장](../docs/06_실행검증및연결도/1-2_인증화면AI검증.md) 에 있습니다.