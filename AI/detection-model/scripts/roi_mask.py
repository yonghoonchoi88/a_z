"""ROI 배경 가리기 공통 함수 — 21번 확인 · 학습 폴더 변환 · 평가 · 추론이 모두 이 파일 하나를 쓴다.

    from roi_mask import load_cfg, make_mask, apply_roi
    cfg = load_cfg()                      # configs/roi.yaml
    keep = make_mask(img_bgr, cfg)        # True = 김치(남김) · False = 배경(가림)
    out = apply_roi(img_bgr, keep, cfg)   # 배경을 fill 색으로 칠한 사진 (크기 · 라벨 좌표 그대로)
    tiles = make_tiles(keep, cfg)         # 1280 창 나누기 + 김치 창 고르기 (bundle02)
    labels = boxes_in_tile(gt, tile, cfg) # 정답 박스 → 창 좌표 라벨

    # 창 추론 (20번 평가 · ai-server 가 같이 씀 → 결과가 같음)
    tiles = kimchi_tiles(img_bgr, cfg)                         # 김치 창 (하나도 없으면 전체 창)
    pred = predict_tiles(model, img_bgr, tiles, imgsz=1280, conf=0.25)   # [(클래스, 점수, (x1,y1,x2,y2))]
"""
from pathlib import Path

import cv2
import numpy as np
import yaml

DEFAULT_CFG = Path(__file__).resolve().parents[1] / "configs" / "roi.yaml"


def load_cfg(path=DEFAULT_CFG) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def _kernel(px: float):
    k = max(1, int(round(px))) | 1          # 홀수
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))


def make_mask(img: np.ndarray, cfg: dict) -> np.ndarray:
    """원본 크기 bool 마스크 (True = 남길 곳)."""
    H, W = img.shape[:2]
    sc = min(1.0, cfg["work_long_side"] / max(H, W))
    small = cv2.resize(img, (round(W * sc), round(H * sc)), interpolation=cv2.INTER_AREA) if sc < 1 else img
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    m = ((hsv[..., 1] >= cfg["s_min"]) & (hsv[..., 2] >= cfg["v_min"])).astype(np.uint8) * 255

    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, _kernel(cfg["open_px"] * sc))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, _kernel(cfg["close_px"] * sc))

    # 구멍 메우기: 테두리에서 바깥 배경을 채운 뒤, 남은 0 = 덩어리 안 구멍
    pad = cv2.copyMakeBorder(m, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0)
    cv2.floodFill(pad, None, (0, 0), 255)
    m = m | cv2.bitwise_not(pad)[1:-1, 1:-1]

    # 작은 조각 버리기
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    big = np.where(stats[1:, cv2.CC_STAT_AREA] >= cfg["min_area_ratio"] * m.size)[0] + 1
    m = np.isin(lab, big).astype(np.uint8) * 255

    m = cv2.dilate(m, _kernel(cfg["margin_px"] * sc))
    if sc < 1:
        m = cv2.resize(m, (W, H), interpolation=cv2.INTER_NEAREST)
    return m > 0


def apply_roi(img: np.ndarray, keep: np.ndarray, cfg: dict) -> np.ndarray:
    out = img.copy()
    out[~keep] = cfg["fill_bgr"]
    return out


def masked_ratio(keep: np.ndarray, box) -> float:
    """박스(x1, y1, x2, y2) 안에서 가려지는 비율 (0~1)."""
    H, W = keep.shape
    x1, y1 = max(0, int(box[0])), max(0, int(box[1]))
    x2, y2 = min(W, int(np.ceil(box[2]))), min(H, int(np.ceil(box[3])))
    if x2 <= x1 or y2 <= y1:
        return 0.0
    return 1.0 - float(keep[y1:y2, x1:x2].mean())


# ---------- 창(타일) 나누기 ----------
def _starts(length: int, tile: int, stride: int):
    if length <= tile:
        return [0]
    s = list(range(0, length - tile, stride))
    s.append(length - tile)                 # 마지막 창은 끝에 맞춤
    return sorted(set(s))


def make_tiles(keep: np.ndarray, cfg: dict):
    """모든 창 [(x1, y1, x2, y2, 김치비율, 남김여부)] (원본 좌표)."""
    H, W = keep.shape
    t = cfg["tile"]
    stride = max(1, int(t * (1 - cfg["overlap"])))
    out = []
    for y in _starts(H, t, stride):
        for x in _starts(W, t, stride):
            x2, y2 = min(W, x + t), min(H, y + t)
            r = float(keep[y:y2, x:x2].mean())
            out.append((x, y, x2, y2, r, r >= cfg["min_kimchi_ratio"]))
    return out


def boxes_in_tile(boxes, tile, cfg):
    """정답 [(cls, (x1,y1,x2,y2))] → 창 안 라벨 [(cls, 창 좌표 박스, 들어온 비율)] (box_keep_ratio 이상만)."""
    tx1, ty1, tx2, ty2 = tile[:4]
    out = []
    for c, (x1, y1, x2, y2) in boxes:
        ix1, iy1, ix2, iy2 = max(x1, tx1), max(y1, ty1), min(x2, tx2), min(y2, ty2)
        if ix2 <= ix1 or iy2 <= iy1:
            continue
        r = (ix2 - ix1) * (iy2 - iy1) / max(1e-9, (x2 - x1) * (y2 - y1))
        if r >= cfg["box_keep_ratio"]:
            out.append((c, (ix1 - tx1, iy1 - ty1, ix2 - tx1, iy2 - ty1), r))
    return out


# ---------- 창 추론 (20번 평가 · ai-server 공통) ----------
def kimchi_tiles(img: np.ndarray, cfg: dict):
    """추론에 쓸 창: 김치 비율 기준을 넘는 창. 하나도 없으면(김치가 안 보이는 사진) 모든 창을 써서
    이물이 있는데도 검사를 건너뛰는 일이 없게 한다."""
    tiles = make_tiles(make_mask(img, cfg), cfg)
    kept = [t for t in tiles if t[5]]
    return kept or tiles


def merge_boxes(pred, iou_thr=0.5, ios_thr=0.7):
    """창끼리 겹친 곳의 중복 박스 합치기: 같은 클래스에서 점수 높은 것부터 남기고,
    IoU ≥ 0.5 이거나 작은 박스의 70% 이상이 겹치면(창 경계에서 잘린 조각) 버림.
    점수 높은 박스는 낮은 박스에 지워지지 않으므로, conf 0.001 로 합친 뒤 0.25 로 거른 결과 = 0.25 로 합친 결과."""
    keep = []
    for c in sorted({k for k, _, _ in pred}):
        items = sorted([(s, b) for k, s, b in pred if k == c], key=lambda x: -x[0])
        sc = np.array([s for s, _ in items])
        bx = np.array([b for _, b in items], dtype=float).reshape(-1, 4)
        area = (bx[:, 2] - bx[:, 0]) * (bx[:, 3] - bx[:, 1])
        alive = np.ones(len(items), bool)
        for i in range(len(items)):
            if not alive[i]:
                continue
            keep.append((c, float(sc[i]), tuple(float(v) for v in bx[i])))
            r = np.where(alive)[0]
            r = r[r > i]
            if not len(r):
                break
            iw = np.clip(np.minimum(bx[r, 2], bx[i, 2]) - np.maximum(bx[r, 0], bx[i, 0]), 0, None)
            ih = np.clip(np.minimum(bx[r, 3], bx[i, 3]) - np.maximum(bx[r, 1], bx[i, 1]), 0, None)
            inter = iw * ih
            iou_v = inter / np.maximum(area[r] + area[i] - inter, 1e-9)
            ios_v = inter / np.maximum(np.minimum(area[r], area[i]), 1e-9)
            alive[r[(iou_v >= iou_thr) | (ios_v >= ios_thr)]] = False
    return keep


def predict_tiles(model, img: np.ndarray, tiles, imgsz: int = 1280, conf: float = 0.25, iou: float = 0.7):
    """창마다 원래 크기로 추론 → 원래 사진 좌표로 옮김 → 겹친 박스 합치기.
    반환: [(클래스, 점수, (x1, y1, x2, y2))] (원본 사진 픽셀)."""
    crops = [img[t[1]:t[3], t[0]:t[2]] for t in tiles]
    pred = []
    for t, r in zip(tiles, model.predict(crops, imgsz=imgsz, conf=conf, iou=iou, verbose=False)):
        for c, s, b in zip(r.boxes.cls.tolist(), r.boxes.conf.tolist(), r.boxes.xyxy.tolist()):
            pred.append((int(c), float(s), (b[0] + t[0], b[1] + t[1], b[2] + t[0], b[3] + t[1])))
    return merge_boxes(pred)
