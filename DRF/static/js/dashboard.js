// ==============================
// 검사 기록 · 분석 화면 (SCR-002) — 02 화면설계서 3장
// 화면 개발 STEP 03 : JS 이벤트만 연결 (API 는 STEP 04 에서)
// - ⑨ 조회 버튼 click → 안내 문구 + 연결 확인용 예시 줄
// - ⑪ 목록 줄 click → 고른 줄 강조 + ⑫ 안내 문구
// ==============================
document.addEventListener("DOMContentLoaded", function () {
    const fromDate = document.getElementById("fromDate");
    const toDate = document.getElementById("toDate");
    const searchBtn = document.getElementById("searchBtn");
    const dashMessage = document.getElementById("dashMessage");
    const listCount = document.getElementById("listCount");
    const imageList = document.getElementById("imageList");
    const detailPlaceholder = document.getElementById("detailPlaceholder");

    // 연결 확인용 예시 (STEP 04 에서 GET /dashboard/api/images/ 응답으로 바뀜)
    const SAMPLE_ROWS = [
        { attempt_id: 2, time: "12-04 13:05", file_name: "예시_02.jpg", label: "예시" },
        { attempt_id: 1, time: "12-04 13:01", file_name: "예시_01.jpg", label: "예시" },
    ];

    // 목록 그리기 — 글자는 textContent 로 넣음 (15 공통개발규약 5장)
    function renderRows(rows) {
        imageList.replaceChildren();
        rows.forEach(function (row) {
            const tr = document.createElement("tr");
            tr.dataset.id = row.attempt_id;
            [row.time, row.file_name, row.label].forEach(function (text) {
                const td = document.createElement("td");
                td.textContent = text;
                tr.appendChild(td);
            });
            imageList.appendChild(tr);
        });
        listCount.textContent = rows.length;
    }

    // ------------------------------
    // ⑨ 조회 버튼 (SCR-002-F02)
    // ------------------------------
    searchBtn.addEventListener("click", function () {
        const from = fromDate.value || "처음";
        const to = toDate.value || "오늘";
        dashMessage.textContent = `조회 버튼 연결 확인: ${from} ~ ${to} (STEP 04 에서 실제 조회)`;
        renderRows(SAMPLE_ROWS);
    });

    // ------------------------------
    // ⑪ 목록 줄 click (SCR-002-F03) — 줄마다가 아니라 tbody 한 곳에서 받음
    // ------------------------------
    imageList.addEventListener("click", function (e) {
        const row = e.target.closest("tr[data-id]");
        if (!row) return;

        imageList.querySelectorAll("tr").forEach(function (tr) {
            tr.classList.toggle("selected", tr === row);
        });
        detailPlaceholder.textContent = `${row.dataset.id}번 검사 선택 (STEP 04 에서 원본 이미지와 상세)`;
    });
});