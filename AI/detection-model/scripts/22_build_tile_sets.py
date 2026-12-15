"""bundle02 창(타일) 학습 폴더 만들기 — A · B 학습 사진과 Val 을 1280 창으로 잘라 저장한다.

21_roi_tiles_check.py 로 확인한 설정(configs/roi.yaml) 그대로 쓴다. 학습은 하지 않는다.

남기는 창 (2026-12-14 결정):
    학습(A · B): 김치 비율 ≥ min_kimchi_ratio 인 창 + 정답 박스가 들어 있는 창 (250513 이물만 찍은 사진 보호)
                 빈 창(이물 없는 창)도 전부 씀 (A · B 같은 기준)
    Val       : 김치 비율 기준만 (추론 때와 같음 · 정답을 모르는 상황)

사용법 (detection-model 폴더에서 · venv 켠 뒤):
    python scripts/22_build_tile_sets.py --check-only   # 원본 · 설정만 확인 (저장 안 함)
    python scripts/22_build_tile_sets.py                # 만들기 (이미 만든 창은 건너뜀 · 중간에 멈춰도 다시 실행하면 이어감)
    python scripts/22_build_tile_sets.py --overwrite    # roi.yaml 을 바꿨을 때 처음부터 다시

결과 (NDA · 저장소 밖 · Git 금지):
    kimchi_data/aug_v2/tile_sets/
        pool/images/<원본이름>__x<x>_y<y>.jpg     창 사진 (A · B 가 같이 씀 · 같은 사진을 두 번 저장하지 않음)
        pool/labels/<원본이름>__x<x>_y<y>.txt     창 라벨 (YOLO · 창 기준 좌표 · 빈 창은 빈 파일)
        val/images · val/labels                    Val 창
        A_train.txt · B_train.txt                  학습 창 목록
        A_data.yaml · B_data.yaml                  train · val 만 (Final 없음)
        roi_used.yaml                              만들 때 쓴 roi.yaml 사본 (설정이 바뀌면 --overwrite 없이는 멈춤)
    reports/tile_sets_summary.csv                  묶음별 창 · 라벨 수 (Git)
"""
from pathlib import Path
import argparse
import csv
import shutil
import sys
import time

import cv2
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from roi_mask import load_cfg, make_mask, make_tiles, boxes_in_tile   # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SETS_ROOT = Path("/mnt/c/Users/user1/Documents/kimchi_data/aug_v2/train_sets")
OUT = Path("/mnt/c/Users/user1/Documents/kimchi_data/aug_v2/tile_sets")
SRC = {"A": SETS_ROOT / "A" / "images" / "train",
       "B": SETS_ROOT / "B" / "images" / "train",
       "val": SETS_ROOT / "A" / "images" / "val"}


def read_gt(lbl: Path, w: int, h: int):
    out = []
    if lbl.exists():
        for line in lbl.read_text().splitlines():
            if line.strip():
                c, cx, cy, bw, bh = line.split()
                cx, cy, bw, bh = float(cx) * w, float(cy) * h, float(bw) * w, float(bh) * h
                out.append((int(c), (cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2)))
    return out


def label_of(img_path: Path) -> Path:
    return img_path.parent.parent.parent / "labels" / img_path.parent.name / f"{img_path.stem}.txt"


def cut_image(img_path: Path, cfg: dict, img_dir: Path, lbl_dir: Path, is_train: bool):
    """한 장을 창으로 잘라 저장 → (저장한 창 경로 목록, 라벨 수, 이물 있는 창 수)."""
    names_done = sorted(img_dir.glob(f"{img_path.stem}__x*_y*.jpg"))
    marker = lbl_dir / f"{img_path.stem}.done"
    if marker.exists():                                    # 이어 하기: 이미 끝난 사진
        n_lab = n_pos = 0
        for p in names_done:
            k = len([l for l in (lbl_dir / f"{p.stem}.txt").read_text().splitlines() if l.strip()])
            n_lab += k
            n_pos += 1 if k else 0
        return names_done, n_lab, n_pos

    img = cv2.imread(str(img_path))
    if img is None:
        sys.exit(f"[중단] 사진을 못 읽음: {img_path}")
    h, w = img.shape[:2]
    gt = read_gt(label_of(img_path), w, h)
    keep = make_mask(img, cfg)
    saved, n_lab, n_pos = [], 0, 0
    for t in make_tiles(keep, cfg):
        x1, y1, x2, y2, _, kimchi_ok = t
        labs = boxes_in_tile(gt, t, cfg)
        if not (kimchi_ok or (is_train and labs)):
            continue
        tw, th = x2 - x1, y2 - y1
        stem = f"{img_path.stem}__x{x1}_y{y1}"
        cv2.imwrite(str(img_dir / f"{stem}.jpg"), img[y1:y2, x1:x2], [cv2.IMWRITE_JPEG_QUALITY, 95])
        lines = [f"{c} {(bx1 + bx2) / 2 / tw:.6f} {(by1 + by2) / 2 / th:.6f} {(bx2 - bx1) / tw:.6f} {(by2 - by1) / th:.6f}"
                 for c, (bx1, by1, bx2, by2), _ in labs]
        (lbl_dir / f"{stem}.txt").write_text("\n".join(lines) + ("\n" if lines else ""))
        saved.append(img_dir / f"{stem}.jpg")
        n_lab += len(lines)
        n_pos += 1 if lines else 0
    marker.write_text("ok\n")
    return saved, n_lab, n_pos


def main():
    ap = argparse.ArgumentParser(description="bundle02 창 학습 폴더 만들기")
    ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()

    cfg = load_cfg()
    src_yaml = SETS_ROOT / "A" / "data.yaml"
    names = yaml.safe_load(src_yaml.read_text(encoding="utf-8"))["names"]
    counts = {k: len(list(v.glob("*.jpg"))) for k, v in SRC.items()}
    print("원본:", " · ".join(f"{k} {n}장" for k, n in counts.items()))
    if counts["val"] != 74 or counts["A"] == 0 or counts["B"] == 0:
        sys.exit("[중단] 원본 장수가 이상해요 (Val 은 74장 · A · B 는 16번 결과)")
    a_names = {p.name for p in SRC["A"].glob("*.jpg")}
    b_names = {p.name for p in SRC["B"].glob("*.jpg")}
    if not a_names <= b_names:
        sys.exit("[중단] B 에 A 사진이 다 들어 있지 않아요 (B = Train 600 + A 여야 함)")
    if a_names & {p.name for p in SRC["val"].glob("*.jpg")}:
        sys.exit("[중단] 학습과 Val 사진 이름이 겹쳐요")

    used = OUT / "roi_used.yaml"
    if used.exists() and yaml.safe_load(used.read_text(encoding="utf-8")) != cfg and not args.overwrite:
        sys.exit("[중단] roi.yaml 이 tile_sets 를 만들 때와 달라요 → --overwrite 로 처음부터 다시")
    if args.check_only:
        print("확인 끝 (저장 안 함) · 설정:", {k: cfg[k] for k in ("tile", "overlap", "min_kimchi_ratio", "box_keep_ratio")})
        return
    if args.overwrite and OUT.exists():
        shutil.rmtree(OUT)
    for d in ("pool/images", "pool/labels", "val/images", "val/labels"):
        (OUT / d).mkdir(parents=True, exist_ok=True)
    used.write_text(yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")

    t0 = time.time()
    pool = {}                                              # 원본 이름 → (창 목록, 라벨 수, 이물 있는 창 수)
    b_imgs = sorted(SRC["B"].glob("*.jpg"))
    for i, p in enumerate(b_imgs, 1):                      # B ⊇ A 이므로 B 를 한 번 자르면 A 도 끝
        pool[p.name] = cut_image(p, cfg, OUT / "pool/images", OUT / "pool/labels", is_train=True)
        if i % 50 == 0 or i == len(b_imgs):
            print(f"  학습 {i}/{len(b_imgs)} · {time.time() - t0:.0f}초")
    val = {}
    v_imgs = sorted(SRC["val"].glob("*.jpg"))
    for p in v_imgs:
        val[p.name] = cut_image(p, cfg, OUT / "val/images", OUT / "val/labels", is_train=False)
    print(f"  Val {len(v_imgs)} · {time.time() - t0:.0f}초")

    rows = []
    for set_name, src_names in (("A", a_names), ("B", b_names)):
        tiles = [str(t) for n in sorted(src_names) for t in pool[n][0]]
        (OUT / f"{set_name}_train.txt").write_text("\n".join(tiles) + "\n")
        d = {"path": str(OUT), "train": str(OUT / f"{set_name}_train.txt"), "val": str(OUT / "val" / "images"),
             "names": names}
        (OUT / f"{set_name}_data.yaml").write_text(
            "# 22_build_tile_sets.py 결과 · bundle02 · Final Test 없음\n" + yaml.safe_dump(d, allow_unicode=True, sort_keys=False),
            encoding="utf-8")
        n_lab = sum(pool[n][1] for n in src_names)
        n_pos = sum(pool[n][2] for n in src_names)
        rows.append({"set": set_name, "images": len(src_names), "tiles": len(tiles), "tiles_with_objects": n_pos,
                     "empty_tiles": len(tiles) - n_pos, "labels": n_lab})
    v_tiles = sum(len(v[0]) for v in val.values())
    v_pos = sum(v[2] for v in val.values())
    rows.append({"set": "val", "images": len(val), "tiles": v_tiles, "tiles_with_objects": v_pos,
                 "empty_tiles": v_tiles - v_pos, "labels": sum(v[1] for v in val.values())})

    with open(PROJECT_ROOT / "reports" / "tile_sets_summary.csv", "w", encoding="utf-8-sig", newline="") as f:
        wr = csv.DictWriter(f, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    for r in rows:
        print(f"{r['set']:<4} 사진 {r['images']} → 창 {r['tiles']} (이물 있는 창 {r['tiles_with_objects']} · 빈 창 {r['empty_tiles']}) · 라벨 {r['labels']}")
    print(f"\n{time.time() - t0:.0f}초 · 저장: {OUT} · reports/tile_sets_summary.csv")


if __name__ == "__main__":
    main()
