"""묶음 실험 비교 평가 (Val 74장 전용) — 여러 모델을 같은 기준으로 한 표에.

Final Test 는 여기서 쓰지 않는다 (Val 로 하나를 고른 뒤 따로 딱 1번).

사용법 (detection-model 폴더에서 · venv 켠 뒤):
    python scripts/20_evaluate_bundle.py                       # 기본 3개: exp001 · A(last) · B(best)
    python scripts/20_evaluate_bundle.py --tile                # 타일링(SAHI)도 같이 (pip install sahi 필요)
    python scripts/20_evaluate_bundle.py --models exp001=models/improved/exp001_best.pt B=models/bundle/bundle01_B_best.pt
    python scripts/20_evaluate_bundle.py --roi-models A2=models/bundle/bundle02_A_best.pt B2=models/bundle/bundle02_B_best.pt --out bundle02_val_compare
        # bundle02 (창 학습 모델): 김치 창(1280)으로 훑고 → 원래 좌표로 합쳐서 원본 Val 74장 기준으로 채점 · "+roi" 줄

재는 것 (모델마다 · 타일링을 켜면 "+tile" 줄이 하나 더):
    - mAP50 · mAP50-95  : Ultralytics val (학습 로그와 같은 계산 · 원본 사진 모델만)
    - 직접 mAP50 · mAP50-95 : 이 스크립트가 같은 방식(conf 0.001 · 101점 보간 · IoU 0.5~0.95)으로 직접 계산
                          → +roi 줄도 mAP 비교 가능 · 원본 모델 줄에서 Ultralytics 값과 거의 같은지로 계산법 검증
                          (타일링 +tile 줄은 없음)
    - 클래스별 정답 · 찾음(TP) · 놓침(FN) · 오검출(FP) · 재현율 : conf 0.25 · IoU 0.5 (예전 final_class_check 와 같은 기준)
    - 1장당 추론 시간(ms) : 같은 GPU · 처음 3장은 예열로 빼고 평균

결과 (--out 이름 · 기본 bundle01_val_compare):
    reports/<out>.csv   (모델 × 클래스 · Git)
    reports/<out>.md    (한눈 표 · Git)
"""
from pathlib import Path
import argparse
import csv
import sys
import time

PROJECT_ROOT = Path(__file__).resolve().parents[1]
VAL_ROOT = Path("/mnt/c/Users/user1/Documents/kimchi_data/aug_v2/train_sets/A")   # A · B 의 val 은 같은 74장
DATA_YAML = VAL_ROOT / "data.yaml"
NAMES = {0: "leaf_paper", 1: "plastic_stone_metal", 2: "branch", 3: "insect",
         4: "rubber_glove_unused", 5: "disease_browning", 6: "green_onion_pepper"}
DEFAULT_MODELS = ["exp001=models/improved/exp001_best.pt",
                  "A_last=models/bundle/bundle01_A_last.pt",
                  "B_best=models/bundle/bundle01_B_best.pt"]


def iou(a, b):
    ix1, iy1, ix2, iy2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, ix2 - ix1) * max(0, iy2 - iy1)
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def read_gt(lbl, w, h):
    out = []
    for line in lbl.read_text().splitlines():
        if line.strip():
            c, cx, cy, bw, bh = line.split()
            cx, cy, bw, bh = float(cx) * w, float(cy) * h, float(bw) * w, float(bh) * h
            out.append((int(c), (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)))
    return out


def count(gt, pred, stats, thr=0.5):
    """한 장: 클래스별로 conf 높은 예측부터 아직 안 짝지은 정답과 IoU ≥ 0.5 이면 TP."""
    for c in NAMES:
        g = [b for k, b in gt if k == c]
        p = sorted([(s, b) for k, s, b in pred if k == c], key=lambda x: -x[0])
        used = [False] * len(g)
        tp = 0
        for _, pb in p:
            best, j = 0.0, -1
            for i, gb in enumerate(g):
                if not used[i]:
                    v = iou(pb, gb)
                    if v > best:
                        best, j = v, i
            if best >= thr:
                used[j] = True
                tp += 1
        stats[c]["gt"] += len(g)
        stats[c]["tp"] += tp
        stats[c]["fp"] += len(p) - tp


def merge_boxes(pred, iou_thr=0.5, ios_thr=0.7):
    """창끼리 겹친 곳의 중복 박스 합치기: 같은 클래스에서 점수 높은 것부터 남기고,
    IoU ≥ 0.5 이거나 작은 박스의 70% 이상이 겹치면(창 경계에서 잘린 조각) 버림.
    점수 높은 박스는 낮은 박스에 지워지지 않으므로, conf 0.001 로 합친 뒤 0.25 로 거른 결과 = 0.25 로 합친 결과."""
    import numpy as np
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
            keep.append((c, float(sc[i]), tuple(bx[i])))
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


MAP_CONF = 0.001          # mAP 계산용 (Ultralytics val 과 같음)
IOU_THRS = [0.5 + 0.05 * i for i in range(10)]


def compute_map(all_pred, gts):
    """직접 mAP: 클래스 · IoU 기준마다 점수 높은 예측부터 아직 안 짝지은 정답과 짝짓기 → 정밀도-재현율 곡선 → 101점 보간 AP.
    정답이 있는 클래스만 평균 (Ultralytics 와 같음). 반환: (mAP50, mAP50-95, {클래스: AP50})"""
    import numpy as np
    trapz = getattr(np, "trapezoid", None) or np.trapz
    ap50, ap_all = {}, {}
    for c in NAMES:
        confs, tps, n_gt = [], [], 0
        for p, (_, _, gt) in gts.items():
            g = [b for k, b in gt if k == c]
            n_gt += len(g)
            pr = sorted([(s, b) for k, s, b in all_pred[p] if k == c], key=lambda x: -x[0])
            for s, _ in pr:
                confs.append(s)
            if not pr:
                continue
            ious = np.array([[iou(pb, gb) for gb in g] for _, pb in pr]).reshape(len(pr), len(g))
            t = np.zeros((len(pr), len(IOU_THRS)), bool)
            for j, thr in enumerate(IOU_THRS):
                used = np.zeros(len(g), bool)
                for i in range(len(pr)):
                    if not len(g):
                        break
                    cand = np.where((ious[i] >= thr) & ~used)[0]
                    if len(cand):
                        k = cand[np.argmax(ious[i, cand])]
                        used[k] = True
                        t[i, j] = True
            tps.append(t)
        if n_gt == 0:
            continue
        if not confs:
            ap50[c], ap_all[c] = 0.0, 0.0
            continue
        conf = np.array(confs)
        tp = np.concatenate(tps)
        order = np.argsort(-conf, kind="stable")
        tp = tp[order]
        aps = []
        for j in range(len(IOU_THRS)):
            tpc = np.cumsum(tp[:, j])
            fpc = np.cumsum(~tp[:, j])
            rec = tpc / n_gt
            prec = tpc / (tpc + fpc)
            mrec = np.concatenate(([0.0], rec, [1.0]))
            mpre = np.concatenate(([1.0], prec, [0.0]))
            mpre = np.flip(np.maximum.accumulate(np.flip(mpre)))
            x = np.linspace(0, 1, 101)
            aps.append(float(trapz(np.interp(x, mrec, mpre), x)))
        ap50[c], ap_all[c] = aps[0], float(np.mean(aps))
    return (round(float(np.mean(list(ap50.values()))), 4), round(float(np.mean(list(ap_all.values()))), 4), ap50)


def roi_predict(model, img_path, tiles, args, conf=None):
    """김치 창마다 원래 크기로 추론 → 원래 사진 좌표로 옮겨 합치기."""
    import cv2
    img = cv2.imread(str(img_path))
    crops = [img[t[1]:t[3], t[0]:t[2]] for t in tiles]
    pred = []
    for t, r in zip(tiles, model.predict(crops, imgsz=args.imgsz, conf=conf or args.conf, verbose=False)):
        for c, s, b in zip(r.boxes.cls.tolist(), r.boxes.conf.tolist(), r.boxes.xyxy.tolist()):
            pred.append((int(c), float(s), (b[0] + t[0], b[1] + t[1], b[2] + t[0], b[3] + t[1])))
    return merge_boxes(pred)


def main():
    ap = argparse.ArgumentParser(description="Val 74장 비교 평가 (Final Test 아님)")
    ap.add_argument("--models", nargs="+", default=DEFAULT_MODELS, help="이름=경로 (detection-model 기준)")
    ap.add_argument("--conf", type=float, default=0.25)
    ap.add_argument("--imgsz", type=int, default=1280)
    ap.add_argument("--tile", action="store_true", help="타일링(SAHI) 줄 추가")
    ap.add_argument("--slice", type=int, default=1280, help="타일 한 변 (원본 픽셀)")
    ap.add_argument("--overlap", type=float, default=0.2)
    ap.add_argument("--roi-models", nargs="*", default=[], help="창 학습 모델 이름=경로 (configs/roi.yaml 로 김치 창 훑기)")
    ap.add_argument("--out", default="bundle01_val_compare", help="reports/<out>.csv · .md")
    args = ap.parse_args()

    from PIL import Image
    from ultralytics import YOLO

    if "final" in str(VAL_ROOT).lower():
        sys.exit("[중단] Final Test 는 이 스크립트에서 쓰지 않아요")
    imgs = sorted((VAL_ROOT / "images" / "val").glob("*.jpg"))
    if len(imgs) != 74:
        sys.exit(f"[중단] Val 이 {len(imgs)}장 (74장이어야 함)")
    gts = {}
    for p in imgs:
        w, h = Image.open(p).size
        gts[p] = (w, h, read_gt(VAL_ROOT / "labels" / "val" / f"{p.stem}.txt", w, h))

    rows, summary = [], []
    jobs = [(s, False) for s in args.models] + [(s, True) for s in args.roi_models]
    roi_cfg, roi_tiles = None, {}
    if args.roi_models:
        import cv2
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from roi_mask import load_cfg, make_mask, make_tiles
        roi_cfg = load_cfg()
        for p in imgs:                                   # 김치 창은 모델과 상관없으니 한 번만
            roi_tiles[p] = [t for t in make_tiles(make_mask(cv2.imread(str(p)), roi_cfg), roi_cfg) if t[5]]
    for spec, is_roi in jobs:
        name, path = spec.split("=", 1)
        wpath = PROJECT_ROOT / path
        if not wpath.exists():
            sys.exit(f"[중단] 모델 없음: {wpath}")
        model = YOLO(str(wpath))
        if is_roi:
            maps = ("-", "-")                            # 창 학습 모델은 원본 전체 사진 val 이 맞지 않아 mAP 생략
            variants = [("+roi", "roi")]
        else:
            m = model.val(data=str(DATA_YAML), imgsz=args.imgsz, batch=16, plots=False, verbose=False)
            maps = (round(float(m.box.map50), 4), round(float(m.box.map), 4))
            variants = [("", None)]
        if args.tile and not is_roi:
            from sahi import AutoDetectionModel
            try:
                sm = AutoDetectionModel.from_pretrained(model_type="ultralytics", model_path=str(wpath),
                                                        confidence_threshold=args.conf, image_size=args.imgsz)
            except Exception:
                sm = AutoDetectionModel.from_pretrained(model_type="yolov8", model_path=str(wpath),
                                                        confidence_threshold=args.conf, image_size=args.imgsz)
            variants.append(("+tile", sm))

        for suffix, sm in variants:
            stats = {c: {"gt": 0, "tp": 0, "fp": 0} for c in NAMES}
            times = []
            for i, p in enumerate(imgs):
                w, h, gt = gts[p]
                t0 = time.perf_counter()
                if sm == "roi":
                    pred = roi_predict(model, p, roi_tiles[p], args)
                elif sm is None:
                    r = model.predict(str(p), imgsz=args.imgsz, conf=args.conf, verbose=False)[0]
                    pred = [(int(c), float(s), tuple(map(float, b)))
                            for c, s, b in zip(r.boxes.cls.tolist(), r.boxes.conf.tolist(), r.boxes.xyxy.tolist())]
                else:
                    from sahi.predict import get_sliced_prediction
                    res = get_sliced_prediction(str(p), sm, slice_height=args.slice, slice_width=args.slice,
                                                overlap_height_ratio=args.overlap, overlap_width_ratio=args.overlap,
                                                perform_standard_pred=True, verbose=0)
                    pred = [(o.category.id, o.score.value, tuple(o.bbox.to_xyxy())) for o in res.object_prediction_list]
                if i >= 3:
                    times.append((time.perf_counter() - t0) * 1000)
                count(gt, pred, stats)
            # 2번째 훑기: mAP 용 (conf 0.001 · 시간 재기에는 안 넣음) · 타일링(+tile)은 생략
            my_map = ("-", "-", {})
            if sm == "roi" or sm is None:
                all_pred = {}
                for p in imgs:
                    if sm == "roi":
                        all_pred[p] = roi_predict(model, p, roi_tiles[p], args, conf=MAP_CONF)
                    else:
                        r = model.predict(str(p), imgsz=args.imgsz, conf=MAP_CONF, verbose=False)[0]
                        all_pred[p] = [(int(c), float(s), tuple(map(float, b)))
                                       for c, s, b in zip(r.boxes.cls.tolist(), r.boxes.conf.tolist(), r.boxes.xyxy.tolist())]
                my_map = compute_map(all_pred, gts)
            label = name + suffix
            ms = round(sum(times) / len(times), 1)
            tot = {k: sum(s[k] for s in stats.values()) for k in ("gt", "tp", "fp")}
            for c, s in stats.items():
                if s["gt"] or s["fp"]:
                    rows.append({"model": label, "class": NAMES[c], "gt": s["gt"], "tp": s["tp"],
                                 "fn": s["gt"] - s["tp"], "fp": s["fp"],
                                 "recall": round(s["tp"] / s["gt"], 3) if s["gt"] else "",
                                 "ap50": round(my_map[2][c], 3) if c in my_map[2] else ""})
            summary.append({"model": label, "mAP50": maps[0] if suffix == "" else "-",
                            "mAP50-95": maps[1] if suffix == "" else "-",
                            "my_mAP50": my_map[0], "my_mAP50-95": my_map[1],
                            "recall": round(tot["tp"] / tot["gt"], 3), "fp": tot["fp"], "ms_per_image": ms})
            print(f"{label:<14} mAP50 {summary[-1]['mAP50']} · 직접 mAP50 {my_map[0]} / 50-95 {my_map[1]} · 재현율 {summary[-1]['recall']} · 오검출 {tot['fp']} · {ms}ms/장")

    out = PROJECT_ROOT / "reports"
    with open(out / f"{args.out}.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    labels = [s["model"] for s in summary]
    md = [f"# {args.out.replace('_val_compare', '')} Val 74장 비교 (Final Test 아님)", "",
          f"> 20_evaluate_bundle.py · conf {args.conf} · IoU 0.5 · imgsz {args.imgsz}"
          + (f" · 타일 {args.slice}px · 겹침 {args.overlap}" if args.tile else "")
          + (f" · +roi: 김치 창 {roi_cfg['tile']}px · 겹침 {roi_cfg['overlap']} · 합치기 IoU 0.5 / 작은 박스 기준 0.7" if roi_cfg else ""), "",
          "| 모델 | mAP50 | mAP50-95 | 직접 mAP50 | 직접 mAP50-95 | 재현율 | 오검출 | ms/장 |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    md += [f"| {s['model']} | {s['mAP50']} | {s['mAP50-95']} | {s['my_mAP50']} | {s['my_mAP50-95']} | {s['recall']} | {s['fp']} | {s['ms_per_image']} |"
           for s in summary]
    md += ["", "## 클래스별 AP50 (직접 계산)", "", "| 클래스 | " + " | ".join(labels) + " |", "| --- |" + " --- |" * len(labels)]
    for c in NAMES.values():
        cells = [next((str(x["ap50"]) for x in rows if x["model"] == lb and x["class"] == c and x["ap50"] != ""), "-")
                 for lb in labels]
        if any(x != "-" for x in cells):
            md.append(f"| {c} | " + " | ".join(cells) + " |")
    md += ["", "## 클래스별 재현율 (찾음 / 정답 · 오검출)", "", "| 클래스 | " + " | ".join(labels) + " |",
           "| --- |" + " --- |" * len(labels)]
    for c in NAMES.values():
        cells = []
        for lb in labels:
            r = next((x for x in rows if x["model"] == lb and x["class"] == c), None)
            cells.append(f"{r['tp']}/{r['gt']} · FP {r['fp']}" if r else "-")
        if any(x != "-" for x in cells):
            md.append(f"| {c} | " + " | ".join(cells) + " |")
    md += ["", "- 직접 mAP: conf 0.001 로 한 번 더 훑어 계산 (Ultralytics 와 짝짓기 방식이 조금 달라 ±0.01 정도 차이 가능 · 원본 모델 줄에서 비교해 확인)",
           "- Val 은 박스 389개 중 351개가 플라스틱 · 갈변 6 · 파고추 6 · 나뭇잎 7 · 나뭇가지 8 → 소수 클래스는 한두 개 차이로 크게 흔들림",
           "- 5%p 미만 차이는 \"같음\" (팀 기준) · 소수 클래스 판단은 Final Test 1회에서"]
    (out / f"{args.out}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n저장: reports/{args.out}.csv · reports/{args.out}.md")


if __name__ == "__main__":
    main()
