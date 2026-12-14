# bundle01_B — 묶음 실험 학습 조건

> 19_train_bundle.py · 2026-12-14 12:52 · 설정 `configs/bundle01_B.yaml`

## 바꾼 것 (exp001 대비 · 묶음 효과로만 해석)

- 데이터: B안 (16_build_train_sets.py · 증강 PASS)
- 모델: 그대로 yolo11n (P2 는 검출 층 번호가 바뀌어 이어 학습이 안 됨 → 처음부터 학습하는 다음 묶음으로 · 2026-12-14)
- 출발: yolo11n.pt (COCO) → exp001_best.pt 이어 학습
- 학습률: 0.000909 → 0.0001 · epoch 50 → 30
- 색 증강: hsv_h 0.015 → 0 · hsv_s 0.7 → 0.2 · hsv_v 0.4 → 0.3 (갈변 색 · 채도 단서 보호)
- 예열: warmup_epochs 3 → 1 · warmup_bias_lr 0.1 → 0.0001 (이어 학습)

## 학습 설정

| 키 | 값 |
| --- | --- |
| epochs | 30 |
| patience | 30 |
| imgsz | 1280 |
| batch | 16 |
| workers | 2 |
| optimizer | AdamW |
| lr0 | 0.0001 |
| warmup_epochs | 1 |
| warmup_bias_lr | 0.0001 |
| seed | 42 |
| deterministic | True |
| amp | True |
| hsv_h | 0.0 |
| hsv_s | 0.2 |
| hsv_v | 0.3 |

- 모델: `models/improved/exp001_best.pt` · 시작 가중치: `models/improved/exp001_best.pt` · 옮긴 가중치: 499 / 499 (값이 바뀐 가중치 수 · 0 ~ 16 층은 모두 옮겨져야 함 · 학습 로그의 Transferred 줄과 같이 확인)
- 데이터: `/mnt/c/Users/user1/Documents/kimchi_data/aug_v2/train_sets/B/data.yaml`

## 학습 전 검사

| 항목 | 결과 | 설명 |
| --- | --- | --- |
| data.yaml 있음 | 통과 | /mnt/c/Users/user1/Documents/kimchi_data/aug_v2/train_sets/B/data.yaml |
| data.yaml 에 test 없음 (Final Test 보호) | 통과 | 키: ['names', 'path', 'train', 'val'] |
| 클래스 7개 | 통과 | {0: 'leaf_paper', 1: 'plastic_stone_metal', 2: 'branch', 3: 'insect', 4: 'rubber_glove_unused', 5: 'disease_browning', 6: 'green_onion_pepper'} |
| PENDING 폴더는 시험에서만 | 통과 | PASS 폴더 |
| 시작 가중치 있음 | 통과 | models/improved/exp001_best.pt |
| 모델 설정 있음 | 통과 | models/improved/exp001_best.pt |
| confirmed: true (팀 확정) | 통과 | 설정 파일에서 true 로 바꾼 뒤 |
| runs/bundle01_B 아직 없음 | 통과 | 덮어쓰기 방지 |

## 실행 기록

| 항목 | 값 |
| --- | --- |
| 학습 시간(분) | 18.6 |
| GPU 최고(GB) | 10.16 |
| 결과 폴더 | runs/bundle01_B/ (Git 제외) |
| best.pt | models/bundle/bundle01_B_best.pt · sha ec5e95d5fc6c |
| results.csv | reports/bundle01_B_results.csv |
