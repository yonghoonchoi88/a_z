"""ROI 창 나누기 확인 (bundle02 준비) — 학습 · Val 사진을 1280 창으로 나누고, 김치가 있는 창만 고르면 어떻게 되는지 본다.

학습은 하지 않는다 (GPU 필요 없음). 설정은 configs/roi.yaml 하나.

사용법 (detection-model 폴더에서 · venv 켠 뒤):
    python scripts/21_roi_tiles_check.py                 # A · B 학습 + Val 전부 확인 · 확인용 사진 12장
    python scripts/21_roi_tiles_check.py --preview 30    # 확인용 사진 개수 바꾸기
    python scripts/21_roi_tiles_check.py --sets val      # Val 만

보는 것:
    - 사진 1장당 창 수 (전체 · 남김) → 학습 폴더 크기 · 학습 시간 예상
    - 잃는 박스: 남긴 창 어디에도 (box_keep_ratio 이상) 안 들어가는 정답 박스 → 0개여야 안전
    - 잘리는 박스: 남긴 창에 들어가긴 하지만 일부만 들어가는 박스 (다른 창에 온전히 들어가면 괜찮음)

결과:
    reports/roi_tiles_check.md          요약 (Git)
    reports/roi_tiles_lost.csv          잃는 박스 목록 (사진 이름 · 클래스 · Git)
    kimchi_data/roi_preview/*.jpg       확인용 사진 (NDA · 저장소 밖 · Git 금지)
        초록 칸 = 남긴 창 · 빨간 칠 = 버린 창 · 파란 박스 = 정답 · 빨간 굵은 박스 = 잃는 박스
"""
from pathlib import Path
import argparse
import csv
import sys
import time

import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent))
from roi_mask import load_cfg, make_mask, make_tiles, boxes_in_tile   # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SETS_ROOT = Path("/mnt/c/Users/user1/Documents/kimchi_data/aug_v2/train_sets")
PREVIEW_DIR = Path("/mnt/c/Users/user1/Documents/kimchi_data/roi_preview")
SETS = {"A": SETS_ROOT / "A" / "images" / "train",
        "B": SETS_ROOT / "B" / "images" / "train",
        "val": SETS_ROOT / "A" / "images" / "val"}
NAMES = {0: "leaf_paper", 1: "plastic_stone_metal", 2: "branch", 3: "insect",
         4: "rubber_glove_unused", 5: "disease_browning", 6: "green_onion_pepper"}


def read_gt(lbl: Path, w: int, h: int):
    out = []
    if lbl.exists():
        for line in lbl.read_text().splitlines():
            if line.strip():
                c, cx, cy, bw, bh = line.split()
                cx, cy, bw, bh = float(cx) * w, float(cy) * h, float(bw) * w, float(bh) * h
                out.append((int(c), (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)))
    return out


def check_image(img_path: Path, cfg: dict):
    img = cv2.imread(str(img_path))
    if img is None:
        sys.exit(f"[중단] 사진을 못 읽음: {img_path}")
    h, w = img.shape[:2]
    lbl = img_path.parent.parent.parent / "labels" / img_path.parent.name / f"{img_path.stem}.txt"
    gt = read_gt(lbl, w, h)
    keep = make_mask(img, cfg)
    tiles = make_tiles(keep, cfg)
    kept = [t for t in tiles if t[5]]
    best = [0.0] * len(gt)                     # 박스마다 남긴 창 중 가장 많이 들어온 비율
    for t in kept:
        for i, (c, (x1, y1, x2, y2)) in enumerate(gt):
            ix1, iy1, ix2, iy2 = max(x1, t[0]), max(y1, t[1]), min(x2, t[2]), min(y2, t[3])
            if ix2 > ix1 and iy2 > iy1:
                best[i] = max(best[i], (ix2 - ix1) * (iy2 - iy1) / max(1e-9, (x2 - x1) * (y2 - y1)))
    lost = [(gt[i][0], best[i]) for i in range(len(gt)) if best[i] < cfg["box_keep_ratio"]]
    cut = sum(1 for b in best if cfg["box_keep_ratio"] <= b < 0.999)
    per_tile = [len(boxes_in_tile(gt, t, cfg)) for t in kept]
    n_labels, n_pos = sum(per_tile), sum(1 for n in per_tile if n)
    return {"img": img, "keep": keep, "tiles": tiles, "gt": gt, "best": best, "lost": lost, "cut": cut,
            "n_tiles": len(tiles), "n_kept": len(kept), "n_gt": len(gt), "n_labels": n_labels, "n_pos": n_pos,
            "masked": 1.0 - float(keep.mean())}


def draw_preview(r: dict, cfg: dict, out: Path):
    img = r["img"].copy()
    ov = img.copy()
    for t in r["tiles"]:
        if not t[5]:
            ov[t[1]:t[3], t[0]:t[2]] = (0, 0, 255)
    img = cv2.addWeighted(img, 0.6, ov, 0.4, 0)
    for t in r["tiles"]:
        if t[5]:
            cv2.rectangle(img, (t[0] + 6, t[1] + 6), (t[2] - 6, t[3] - 6), (0, 200, 0), 6)
            cv2.putText(img, f"{t[4]:.2f}", (t[0] + 20, t[1] + 70), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 200, 0), 5)
    for (c, b), bb in zip(r["gt"], r["best"]):
        lost = bb < cfg["box_keep_ratio"]
        cv2.rectangle(img, (int(b[0]), int(b[1])), (int(b[2]), int(b[3])),
                      (0, 0, 255) if lost else (255, 120, 0), 14 if lost else 5)
    h, w = img.shape[:2]
    cv2.imwrite(str(out), cv2.resize(img, (1600, round(h * 1600 / w)), interpolation=cv2.INTER_AREA),
                [cv2.IMWRITE_JPEG_QUALITY, 85])


def main():
    ap = argparse.ArgumentParser(description="ROI 창 나누기 확인 (학습 안 함)")
    ap.add_argument("--sets", nargs="+", default=["A", "B", "val"], choices=list(SETS))
    ap.add_argument("--preview", type=int, default=12, help="확인용 사진 수 (잃는 박스가 있는 사진은 따로 전부 저장)")
    args = ap.parse_args()

    cfg = load_cfg()
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    cache, lost_rows, summary = {}, [], []
    t0 = time.time()
    for name in args.sets:
        imgs = sorted(SETS[name].glob("*.jpg"))
        if not imgs:
            sys.exit(f"[중단] 사진 없음: {SETS[name]}")
        step = max(1, len(imgs) // max(1, args.preview))
        tot = {"imgs": len(imgs), "tiles": 0, "kept": 0, "pos": 0, "gt": 0, "labels": 0, "lost": 0, "cut": 0, "masked": 0.0}
        lost_cls = {}
        for i, p in enumerate(imgs):
            key = (str(p.parent.name), p.name)
            r = cache.get(key) if name != "val" else None
            if r is None:
                r = check_image(p, cfg)
            for k_src, k_dst in (("n_tiles", "tiles"), ("n_kept", "kept"), ("n_gt", "gt"),
                                 ("n_labels", "labels"), ("n_pos", "pos"), ("cut", "cut")):
                tot[k_dst] += r[k_src]
            tot["masked"] += r["masked"]
            tot["lost"] += len(r["lost"])
            for c, b in r["lost"]:
                lost_cls[NAMES[c]] = lost_cls.get(NAMES[c], 0) + 1
                lost_rows.append({"set": name, "file": p.name, "class": NAMES[c], "best_ratio": round(b, 3)})
            if (i % step == 0 and i // step < args.preview) or r["lost"]:
                if "img" not in r:                   # B 에서 A 와 같은 사진은 숫자만 남아 있으므로 다시 읽음
                    r = check_image(p, cfg)
                draw_preview(r, cfg, PREVIEW_DIR / f"{name}_{'LOST_' if r['lost'] else ''}{p.stem}.jpg")
            r.pop("img", None); r.pop("keep", None)   # 메모리 아끼기 (숫자만 남김)
            cache[key] = r
        tot["masked"] = round(100 * tot["masked"] / len(imgs), 1)
        tot["lost_by_class"] = ", ".join(f"{k} {v}" for k, v in sorted(lost_cls.items())) or "-"
        summary.append((name, tot))
        print(f"{name:<4} 사진 {tot['imgs']} → 창 {tot['tiles']} 중 남김 {tot['kept']} "
              f"(1장당 {tot['kept'] / len(imgs):.1f}) · 가린 면적 평균 {tot['masked']}% · "
              f"정답 {tot['gt']} · 잃는 박스 {tot['lost']} ({tot['lost_by_class']}) · 잘리는 박스 {tot['cut']} · "
              f"창 라벨 {tot['labels']} · 이물 있는 창 {tot['pos']} / 빈 창 {tot['kept'] - tot['pos']}")

    out = PROJECT_ROOT / "reports"
    with open(out / "roi_tiles_lost.csv", "w", encoding="utf-8-sig", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=["set", "file", "class", "best_ratio"])
        wr.writeheader()
        wr.writerows(lost_rows)
    md = ["# ROI 창 나누기 확인 (bundle02 준비 · 학습 안 함)", "",
          f"> 21_roi_tiles_check.py · 창 {cfg['tile']}px · 겹침 {cfg['overlap']} · 김치 비율 ≥ {cfg['min_kimchi_ratio']} 창만 남김"
          f" · 박스 {cfg['box_keep_ratio']} 이상 들어와야 라벨 · s_min {cfg['s_min']} · close {cfg['close_px']}px · margin {cfg['margin_px']}px", "",
          "| 묶음 | 사진 | 창 전체 | 남긴 창 | 1장당 | 가린 면적 | 정답 박스 | 잃는 박스 | 잘리는 박스 | 창 라벨 | 이물 있는 창 | 빈 창 |",
          "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for name, t in summary:
        md.append(f"| {name} | {t['imgs']} | {t['tiles']} | {t['kept']} | {t['kept'] / t['imgs']:.1f} | {t['masked']}% | "
                  f"{t['gt']} | {t['lost']} ({t['lost_by_class']}) | {t['cut']} | {t['labels']} | {t['pos']} | {t['kept'] - t['pos']} |")
    md += ["", "- 잃는 박스: 남긴 창 어디에도 절반 이상 들어가지 않는 정답 → 0개가 목표 (있으면 roi.yaml 의 margin_px · min_kimchi_ratio 조정)",
           "- 잘리는 박스: 어떤 창에서는 일부만 보이는 박스 (겹침 덕분에 다른 창에 온전히 들어가면 문제 없음)",
           "- 빈 창(이물 없는 창)은 오검출을 줄이는 데 필요하지만 너무 많으면 학습만 길어짐 → 22번에서 일부만 쓸지 정함",
           "- 확인용 사진: kimchi_data/roi_preview/ (NDA · Git 금지)"]
    (out / "roi_tiles_check.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n{time.time() - t0:.0f}초 · 저장: reports/roi_tiles_check.md · reports/roi_tiles_lost.csv · 확인용 사진 {PREVIEW_DIR}")


if __name__ == "__main__":
    main()
