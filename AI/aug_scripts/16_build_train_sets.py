# ==================================================================
# 16단계: 학습 폴더 만들기 (A안 · B안)
# ------------------------------------------------------------------
# - A안 train = 학습 실제 80 + 증강(기록표 PASS)            · val = Val 74
# - B안 train = Train 600 + 학습 실제 80 + 증강(기록표 PASS) · val = Val 74 (A안과 같은 파일)
# - 증강은 기록표(aug_manifest_v2.csv) 의 qa_status == PASS 만 넣는다.
#   교차검수 전 시험(--smoke)용으로만 --allow-pending 을 쓴다 → 폴더 이름에 _pending 이 붙는다.
# - data.yaml 에는 train · val 만 적는다. Final Test 70 은 넣지 않는다 (마지막에 딱 1번 · 따로 평가).
# - 복사 전에 검사하고, 하나라도 틀리면 아무것도 복사하지 않고 멈춘다.
#   (1) 파일 있음 (2) 이름 · 내용(md5) 겹침 0: train ↔ Val · Final Test · 보존분
#   (3) 증강의 바탕 · 붙인 조각 출처가 모두 학습 실제 80 안 (4) 라벨 형식 (클래스 0~6 · 좌표 0~1)
# - 원본은 읽기만 한다. 결과는 aug_v2/train_sets/ (Git 밖 · NDA). 요약은 reports/train_sets_summary.csv
# 실행 (a_z/AI/aug_scripts 에서):
#   python 16_build_train_sets.py                 # A · B 둘 다 (PASS 만)
#   python 16_build_train_sets.py --plan A        # A 만
#   python 16_build_train_sets.py --allow-pending # 교차검수 전 시험용
#   python 16_build_train_sets.py --check-only    # 검사만 (복사 안 함)
#   python 16_build_train_sets.py --overwrite     # 이미 있는 폴더를 지우고 다시
# 표준 라이브러리만 씀 (pandas · cv2 없어도 됨)
# ==================================================================

import argparse
import csv
import hashlib
import shutil
import sys
from collections import Counter
from pathlib import Path

# ---------- 1. 경로 ----------
BASE = Path("/mnt/c/Users/user1/Documents/kimchi_data")
AUG_V2 = BASE / "aug_v2"
FINAL = BASE / "final"                                  # 원본 900장 (Val 74 · 보존분을 여기서 읽음)
V1_CSV = BASE / "data_v1" / "kimchi_v1_split.csv"       # role: train · val · test · bridge
RESERVE_CSV = BASE / "data_v3" / "bridge_reserve_v3.csv"
MANIFEST = AUG_V2 / "aug_manifest_v2.csv"
OUT_ROOT = AUG_V2 / "train_sets"
SUMMARY = AUG_V2 / "reports" / "train_sets_summary.csv"

NAMES = {0: "leaf_paper", 1: "plastic_stone_metal", 2: "branch", 3: "insect",
         4: "rubber_glove_unused", 5: "disease_browning", 6: "green_onion_pepper"}   # configs/dataset.yaml 과 같음


# ---------- 2. 도구 ----------
def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def md5(path):
    return hashlib.md5(path.read_bytes()).hexdigest()


def pair(img_dir, lbl_dir, name):
    """사진 이름 → (사진 경로, 라벨 경로)"""
    return img_dir / name, lbl_dir / f"{Path(name).stem}.txt"


def from_folder(folder):
    """aug_v2/<folder>/images · labels 안의 모든 사진"""
    img_dir, lbl_dir = AUG_V2 / folder / "images", AUG_V2 / folder / "labels"
    return [pair(img_dir, lbl_dir, p.name) for p in sorted(img_dir.glob("*.jpg"))]


def from_final(names):
    """원본 final/ 에서 이름 목록만"""
    return [pair(FINAL / "images", FINAL / "labels", n) for n in sorted(names)]


def label_problems(lbl):
    """라벨 한 파일의 형식 문제 (클래스 번호 · 좌표 범위)"""
    bad = []
    for i, line in enumerate(lbl.read_text().splitlines(), 1):
        if not line.strip():
            continue
        p = line.split()
        if len(p) != 5 or int(p[0]) not in NAMES or not all(0 <= float(v) <= 1 for v in p[1:]):
            bad.append(f"{lbl.name}:{i}")
    return bad


def box_counts(items):
    c = Counter()
    for _, lbl in items:
        for line in lbl.read_text().splitlines():
            if line.strip():
                c[int(line.split()[0])] += 1
    return c


# ---------- 3. 묶음 모으기 ----------
parser = argparse.ArgumentParser(description="A안 · B안 학습 폴더 만들기")
parser.add_argument("--plan", choices=["A", "B", "both"], default="both")
parser.add_argument("--allow-pending", action="store_true", help="PENDING 증강도 넣음 (교차검수 전 시험용)")
parser.add_argument("--check-only", action="store_true", help="검사만 하고 복사하지 않음")
parser.add_argument("--overwrite", action="store_true", help="이미 있는 결과 폴더를 지우고 다시 만듦")
args = parser.parse_args()

v1 = read_csv(V1_CSV)
real = from_folder("train_real")
t600 = from_folder("train_600")
final_test = from_folder("final_test")
val = from_final(r["file_name"] for r in v1 if r["role"] == "val")
reserve = from_final(r["file_name"] for r in read_csv(RESERVE_CSV))

man = read_csv(MANIFEST)
ok_status = {"PASS", "PENDING"} if args.allow_pending else {"PASS"}
picked = [r for r in man if r["qa_status"] in ok_status]
aug = [pair(AUG_V2 / "aug" / "images", AUG_V2 / "aug" / "labels", r["aug_file"]) for r in picked]
print(f"기록표 {len(man)}줄 · 상태 {dict(Counter(r['qa_status'] for r in man))} → 넣을 증강 {len(aug)}장 ({'/'.join(sorted(ok_status))})")

plans = {"A": real + aug, "B": t600 + real + aug}
if args.plan != "both":
    plans = {args.plan: plans[args.plan]}

# ---------- 4. 검사 (하나라도 틀리면 복사하지 않음) ----------
problems = []
real_names = {img.name for img, _ in real}

# (1) 파일 있음
for title, items in [("train_real", real), ("train_600", t600), ("aug", aug), ("val", val),
                     ("final_test", final_test), ("reserve", reserve)]:
    miss = [str(p) for img, lbl in items for p in (img, lbl) if not p.exists()]
    if miss:
        problems.append(f"[없는 파일] {title} {len(miss)}개 · 예: {miss[:3]}")
    print(f"  {title:<11} {len(items):>4}장")
if len(val) != 74 or len(final_test) != 70 or len(real) != 80:
    problems.append(f"[장수] Val {len(val)} (74) · Final {len(final_test)} (70) · 실제 {len(real)} (80)")
if not aug:
    problems.append("[증강 0장] PASS 가 없어요. 교차검수 뒤에 다시 실행하거나, 시험만 할 때는 --allow-pending")

# (3) 증강 출처: 바탕(source_file) · 붙인 조각(paste_sources 의 '파일명#번호') 이 모두 학습 실제 80 안
for r in picked:
    srcs = [r["source_file"]] + [s.split("#")[0] for s in (r.get("paste_sources") or "").split(";") if s]
    out = [s for s in srcs if s not in real_names]
    if out:
        problems.append(f"[출처 위반] {r['aug_file']} ← {out}")

if not problems:
    # (2) 이름 · 내용 겹침: train 쪽 ↔ 평가 · 보존 쪽
    hold = {"val": val, "final_test": final_test, "reserve": reserve}
    hold_hash = {k: {md5(img): img.name for img, _ in v} for k, v in hold.items()}
    hold_name = {k: {img.name for img, _ in v} for k, v in hold.items()}
    for plan, items in plans.items():
        for k in hold:
            same_name = [img.name for img, _ in items if img.name in hold_name[k]]
            same_body = [img.name for img, _ in items if md5(img) in hold_hash[k]]
            if same_name or same_body:
                problems.append(f"[겹침] {plan} ↔ {k}: 이름 {len(same_name)} · 내용 {len(same_body)} · 예: {(same_name + same_body)[:3]}")
    # (4) 라벨 형식
    bad = [b for items in [real, t600, aug, val] for _, lbl in items for b in label_problems(lbl)]
    if bad:
        problems.append(f"[라벨 형식] {len(bad)}줄 · 예: {bad[:5]}")

if problems:
    print("\n검사 실패 → 복사하지 않고 멈춤")
    for p in problems:
        print(" ", p)
    sys.exit(1)
print("검사 통과: 파일 있음 · 겹침 0 (이름 · md5) · 증강 출처 = 실제 80 · 라벨 형식")

# ---------- 5. 요약 (박스 수) ----------
rows = []
for plan, items in plans.items():
    for split, its in [("train", items), ("val", val)]:
        c = box_counts(its)
        rows.append({"plan": plan, "split": split, "images": len(its), "boxes": sum(c.values()),
                     **{NAMES[k]: c.get(k, 0) for k in NAMES}})
        print(f"  {plan} {split:<5} 사진 {len(its):>4} · 박스 {sum(c.values()):>5} · "
              + " ".join(f"{k}:{c.get(k, 0)}" for k in NAMES))
if args.check_only:
    print("--check-only: 복사하지 않음")
    sys.exit(0)

# ---------- 6. 복사 · data.yaml ----------
suffix = "_pending" if args.allow_pending else ""
for plan, items in plans.items():
    out = OUT_ROOT / f"{plan}{suffix}"
    if out.exists():
        if not args.overwrite:
            sys.exit(f"[중단] {out} 가 이미 있어요. 다시 만들려면 --overwrite")
        assert out.parent == OUT_ROOT       # 안전장치: train_sets/ 아래만 지움
        shutil.rmtree(out)
    for split, its in [("train", items), ("val", val)]:
        (out / "images" / split).mkdir(parents=True)
        (out / "labels" / split).mkdir(parents=True)
        for img, lbl in its:
            shutil.copy2(img, out / "images" / split / img.name)
            shutil.copy2(lbl, out / "labels" / split / lbl.name)
    yaml = [f"# {plan}안 학습 폴더 · 16_build_train_sets.py 가 만듦 · Final Test 는 넣지 않음",
            f"path: {out}", "train: images/train", "val: images/val", "names:"]
    yaml += [f"  {k}: {v}" for k, v in NAMES.items()]
    (out / "data.yaml").write_text("\n".join(yaml) + "\n", encoding="utf-8")
    n = len(list((out / "images" / "train").glob("*.jpg")))
    print(f"{out.name}: train {n} (기대 {len(items)}) · val {len(val)} · data.yaml")
    if n != len(items):
        sys.exit("[확인 필요] 복사된 장수가 달라요 (이름이 겹치는 파일이 있을 수 있음)")

SUMMARY.parent.mkdir(parents=True, exist_ok=True)
with open(SUMMARY, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print(f"요약: {SUMMARY}")
