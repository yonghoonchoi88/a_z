"""묶음 실험 학습 (bundle) — 여러 개선을 한 번에 넣어 학습한다.

14_train_experiment.py 는 "변수 하나" 원칙이라 그대로 두고, 묶음은 이 스크립트로 따로 한다.
바꾼 것은 설정 파일의 changes 목록에 적고, 결과는 "묶음 효과" 로만 해석한다 (어느 하나의 효과로 나누지 않음).

사용법 (detection-model 폴더에서 · venv 켠 뒤):
    python scripts/19_train_bundle.py --config configs/bundle01_A.yaml --dry-run   # ① 검사 + 모델 만들기 · 가중치 옮긴 수 (학습 안 함)
    python scripts/19_train_bundle.py --config configs/bundle01_A.yaml --smoke     # ② 1 epoch 시험 (GPU 메모리 · 시간) · 기록 안 남김
    python scripts/19_train_bundle.py --config configs/bundle01_A.yaml             # ③ 본 학습 (설정의 confirmed: true 일 때만)

결과:
    runs/<name>/                          Ultralytics 결과 (Git 제외)
    models/bundle/<name>_best.pt          best.pt 보관 (Git 제외)
    reports/<name>_condition.md           바꾼 것 · 검사 · 실행 기록 (Git)
    reports/<name>_results.csv            results.csv 사본 (숫자만 · Git)

지키는 것:
    - data.yaml 에 test 가 있으면 멈춘다 (Final Test 는 학습 · 비교에 쓰지 않음 · 마지막에 1번만 따로).
    - 증강 PENDING 폴더(_pending)는 --smoke · --dry-run 에서만 쓴다.
    - runs/<name> 이 이미 있으면 멈춘다 (덮어쓰기 방지).
"""
from pathlib import Path
from datetime import datetime
import argparse
import hashlib
import shutil
import sys
import time

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
RUNS_DIR = PROJECT_ROOT / "runs"
MODEL_DIR = PROJECT_ROOT / "models" / "bundle"
REPORT_DIR = PROJECT_ROOT / "reports"
GPU_GB = 12.0                                     # RTX 3060 12GB


def gpu_peak_gb() -> float:
    try:
        import torch
        return torch.cuda.max_memory_reserved() / 1e9 if torch.cuda.is_available() else 0.0
    except ImportError:
        return 0.0


def checks(cfg: dict, mode: str) -> list[tuple[str, bool, str]]:
    """(항목, 통과, 설명) 목록"""
    out = []
    data = Path(cfg["data"])
    out.append(("data.yaml 있음", data.exists(), str(data)))
    if data.exists():
        d = yaml.safe_load(data.read_text(encoding="utf-8"))
        out.append(("data.yaml 에 test 없음 (Final Test 보호)", "test" not in d, f"키: {sorted(d)}"))
        out.append(("클래스 7개", len(d.get("names", {})) == 7, str(d.get("names"))))
    pending = "_pending" in str(data)
    out.append(("PENDING 폴더는 시험에서만", not pending or mode != "full", "train_sets/*_pending" if pending else "PASS 폴더"))
    out.append(("시작 가중치 있음", (PROJECT_ROOT / cfg["base_weights"]).exists(), cfg["base_weights"]))
    out.append(("모델 설정 있음", (PROJECT_ROOT / cfg["model_cfg"]).exists(), cfg["model_cfg"]))
    if mode == "full":
        out.append(("confirmed: true (팀 확정)", cfg.get("confirmed") is True, "설정 파일에서 true 로 바꾼 뒤"))
        out.append((f"runs/{cfg['name']} 아직 없음", not (RUNS_DIR / cfg["name"]).exists(), "덮어쓰기 방지"))
    return out


def build_model(cfg: dict):
    """P2 모델을 만들고 exp001 가중치를 옮긴다. (모델, 옮긴 수, 전체 수)

    - Ultralytics 의 model.load() 로 옮겨야 한다. load() 가 체크포인트(ckpt)를 기억해 두어야
      model.train() 이 "옮긴 가중치" 에서 학습을 시작한다.
    - state_dict 를 직접 넣으면 ckpt 가 비어 있어서, train() 이 설정 파일로 모델을 새로 만들고
      가중치를 모두 버린다 (무작위로 시작 · 2026-12-14 bundle01_A 첫 학습 mAP50 0.004 의 원인).
    """
    import torch
    from ultralytics import YOLO

    if cfg["model_cfg"] == cfg["base_weights"]:
        # 구조가 시작 가중치와 같을 때 (예: exp001 그대로 이어 학습) → .pt 를 바로 열면 전부 옮겨짐
        model = YOLO(str(PROJECT_ROOT / cfg["base_weights"]))
        n = len(model.model.state_dict())
        return model, n, n
    model = YOLO(str(PROJECT_ROOT / cfg["model_cfg"]))
    before = {k: v.clone() for k, v in model.model.state_dict().items()}
    model.load(str(PROJECT_ROOT / cfg["base_weights"]))
    if not model.ckpt:
        sys.exit("[중단] 가중치를 옮겼지만 ckpt 가 비어 있어요 → train() 이 무작위로 시작해요")
    after = model.model.state_dict()
    changed = sum(1 for k, v in after.items() if v.dtype.is_floating_point and not torch.equal(v, before[k]))
    return model, changed, len(after)


def write_md(cfg: dict, rows: list, run: dict | None, transferred: str):
    lines = [f"# {cfg['name']} — 묶음 실험 학습 조건", "",
             f"> 19_train_bundle.py · {datetime.now():%Y-%m-%d %H:%M} · 설정 `{cfg['_config']}`", "",
             "## 바꾼 것 (exp001 대비 · 묶음 효과로만 해석)", ""]
    lines += [f"- {c}" for c in cfg["changes"]]
    lines += ["", "## 학습 설정", "", "| 키 | 값 |", "| --- | --- |"]
    lines += [f"| {k} | {v} |" for k, v in cfg["train"].items()]
    lines += ["", f"- 모델: `{cfg['model_cfg']}` · 시작 가중치: `{cfg['base_weights']}` · 옮긴 가중치: {transferred}",
              f"- 데이터: `{cfg['data']}`", "", "## 학습 전 검사", "", "| 항목 | 결과 | 설명 |", "| --- | --- | --- |"]
    lines += [f"| {n} | {'통과' if ok else '실패'} | {d} |" for n, ok, d in rows]
    if run:
        lines += ["", "## 실행 기록", "", "| 항목 | 값 |", "| --- | --- |"]
        lines += [f"| {k} | {v} |" for k, v in run.items()]
    (REPORT_DIR / f"{cfg['name']}_condition.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description="묶음 실험 학습")
    p.add_argument("--config", required=True)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--dry-run", action="store_true", help="검사 + 모델 만들기만")
    g.add_argument("--smoke", action="store_true", help="1 epoch 시험 · 기록 안 남김")
    args = p.parse_args()

    cfg = yaml.safe_load((PROJECT_ROOT / args.config).read_text(encoding="utf-8"))
    cfg["_config"] = args.config
    mode = "dry" if args.dry_run else "smoke" if args.smoke else "full"

    rows = checks(cfg, mode)
    print(f"=== {cfg['name']} · {mode} ===")
    for n, ok, d in rows:
        print(f"  {'✅' if ok else '❌'} {n} · {d}")
    if not all(ok for _, ok, _ in rows):
        sys.exit("검사 실패 → 멈춤")

    model, n_same, n_all = build_model(cfg)
    transferred = f"{n_same} / {n_all} (값이 바뀐 가중치 수 · 0 ~ 16 층은 모두 옮겨져야 함 · 학습 로그의 Transferred 줄과 같이 확인)"
    print(f"  가중치 옮김: {transferred}")
    if mode == "dry":
        write_md(cfg, rows, None, transferred)
        print(f"--dry-run: 학습 안 함 · reports/{cfg['name']}_condition.md (초안)")
        return

    train = dict(cfg["train"])
    name = cfg["name"]
    if mode == "smoke":
        train["epochs"], name = 1, f"{name}_smoke"
        if (RUNS_DIR / name).exists():
            assert (RUNS_DIR / name).resolve().parent == RUNS_DIR.resolve()
            shutil.rmtree(RUNS_DIR / name)

    start = time.time()
    model.train(data=cfg["data"], project=str(RUNS_DIR), name=name, exist_ok=False, **train)
    save_dir = Path(model.trainer.save_dir)
    minutes, peak = round((time.time() - start) / 60, 1), round(gpu_peak_gb(), 2)
    print(f"\n끝: {minutes}분 · GPU 최고 {peak} / {GPU_GB} GB · {save_dir}")
    if save_dir.name != name:
        sys.exit(f"[확인 필요] 결과 폴더 이름이 {save_dir.name} (기대 {name})")
    if mode == "smoke":
        print("--smoke: 기록 안 남김. GPU 가 12GB 에 가까우면 batch 를 줄이고 changes 에 적기")
        return

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    best = MODEL_DIR / f"{name}_best.pt"
    shutil.copy2(save_dir / "weights" / "best.pt", best)
    shutil.copy2(save_dir / "results.csv", REPORT_DIR / f"{name}_results.csv")
    run = {"학습 시간(분)": minutes, "GPU 최고(GB)": peak, "결과 폴더": f"runs/{name}/ (Git 제외)",
           "best.pt": f"models/bundle/{best.name} · sha {hashlib.sha256(best.read_bytes()).hexdigest()[:12]}",
           "results.csv": f"reports/{name}_results.csv"}
    write_md(cfg, rows, run, transferred)
    print(f"기록: reports/{name}_condition.md · reports/{name}_results.csv · {best}")


if __name__ == "__main__":
    main()
