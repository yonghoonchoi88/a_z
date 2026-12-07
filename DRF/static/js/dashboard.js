// ==============================
// 검사 기록 · 분석 화면 (SCR-002) — 02 화면설계서 3장
// 화면 개발 STEP 04 : 기존 API 연결 (모든 요청은 api.js 의 api → Bearer 자동)
// - 04-1 화면 열기 (SCR-002-F01) : 로그인 확인 · 관리자면 ⑩ 회원 목록
// - 04-2 조회 (SCR-002-F02) : ⑪ 이미지 목록 · ⑭ ⑮ ⑯ 기간 분석
// - ⑪ 목록 줄 click 은 아직 STEP 03 연결 확인 (04-3 에서 실제 상세)
// 글자는 모두 textContent 로 넣음 (15 공통개발규약 5장)
// ==============================
document.addEventListener("DOMContentLoaded", function () {
    const fromDate = document.getElementById("fromDate");
    const toDate = document.getElementById("toDate");
    const searchBtn = document.getElementById("searchBtn");
    const dashMessage = document.getElementById("dashMessage");
    const listCount = document.getElementById("listCount");
    const imageList = document.getElementById("imageList");
    const detailPlaceholder = document.getElementById("detailPlaceholder");

    const userFilter = document.getElementById("userFilter");
    const userSelect = document.getElementById("userSelect");
    const loginInfo = document.getElementById("loginInfo");
    const loginNotice = document.getElementById("loginNotice");
    const dashBody = document.getElementById("dashBody");

    const summaryCards = document.getElementById("summaryCards");
    const dailyChart = document.getElementById("dailyChart");
    const classTable = document.getElementById("classTable");

    let isStaff = false;   // 관리자면 ⑩ 회원 선택 · user 조건을 보냄

    // ------------------------------
    // 표시용 도우미
    // ------------------------------
    // 확신도 0 ~ 1 → "77.33%" (값 없으면 -) · 05 KPI 2장
    function toPercent(value) {
        return value === null || value === undefined ? "-" : `${(value * 100).toFixed(2)}%`;
    }

    // 비율(이미 %) → "50.00%" (분모 0 이면 N/A)
    function toRate(value) {
        return value === null || value === undefined ? "N/A" : `${value.toFixed(2)}%`;
    }

    // "2026-12-04T13:01:02.123+09:00" → "12-04 13:01" (서버가 한국시간으로 줌)
    function toShortTime(iso) {
        return `${iso.slice(5, 10)} ${iso.slice(11, 16)}`;
    }

    // 태그 하나 만들기 (글자는 textContent)
    function el(tag, className, text) {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (text !== undefined) node.textContent = text;
        return node;
    }

    // 표 한 줄 안내 ("기록이 없습니다." 등)
    function messageRow(colspan, text) {
        const tr = el("tr");
        const td = el("td", "muted", text);
        td.colSpan = colspan;
        tr.appendChild(td);
        return tr;
    }

    // 판정 배지 : 실패는 NG 와 구분해서 회색 + 이유
    function badge(item) {
        const box = el("span");
        if (item.status === "FAILED") {
            box.appendChild(el("span", "badge badge-fail", "실패"));
            box.appendChild(el("span", "fail-reason", item.is_device_on ? "AI 서버 장애" : "장치 꺼짐"));
        } else if (item.decision === "NG") {
            box.appendChild(el("span", "badge badge-ng", "이물 검출"));
        } else {
            box.appendChild(el("span", "badge badge-ok", "정상"));
        }
        return box;
    }

    // ⑨ ⑩ 조회 조건 → ?from=&to=&user= (빈 값은 서버가 "조건 없음"으로 처리)
    function queryParams() {
        const params = { from: fromDate.value, to: toDate.value };
        if (isStaff) {
            params.user = userSelect.value;
        }
        return params;
    }

    // ------------------------------
    // ⑪ 이미지 목록 (SCR-002-F02)
    // GET /dashboard/api/images/
    // ------------------------------
    async function loadList() {
        const response = await api.get("/dashboard/api/images/", { params: queryParams() });
        const items = response.data.results;
        const showUser = isStaff && userSelect.value === "all";   // 전체 조회면 회원 이름도

        listCount.textContent = response.data.count;
        imageList.replaceChildren();

        if (!items.length) {
            imageList.appendChild(messageRow(3, "기록이 없습니다."));
            return;
        }

        items.forEach(function (item) {
            const tr = el("tr");
            tr.dataset.id = item.attempt_id;

            tr.appendChild(el("td", "", toShortTime(item.requested_at)));

            const fileCell = el("td", "", item.file_name);
            if (showUser) {
                fileCell.appendChild(el("span", "fail-reason", item.username));
            }
            tr.appendChild(fileCell);

            const badgeCell = el("td");
            badgeCell.appendChild(badge(item));
            tr.appendChild(badgeCell);

            imageList.appendChild(tr);
        });
    }

    // ------------------------------
    // ⑭ ⑮ ⑯ 기간 분석 (SCR-002-F02)
    // GET /dashboard/api/summary/
    // ------------------------------
    function renderCards(s, r) {
        const cards = [
            ["검사", `전체 ${s.total}건 (성공 ${s.success}건)`],
            ["판정", `정상 ${s.ok} · 불량 ${s.ng} · 실패 ${s.failed}`],
            ["실패 원인", `장치 꺼짐 ${s.failed_device_off} · AI 서버 ${s.failed_ai_server}`],
            ["검출 이물", `${s.box_count}개`],
            ["불량 판정률", toRate(r.ng_rate)],
            ["작업 실패율", toRate(r.failed_rate)],
            ["평균 확신도", toPercent(r.avg_confidence)],
            ["평균 추론 시간", r.avg_inference_ms === null ? "N/A" : `${r.avg_inference_ms.toFixed(1)} ms`],
        ];
        summaryCards.replaceChildren();
        cards.forEach(function ([name, value]) {
            const card = el("div", "dash-card");
            card.appendChild(el("span", "", name));
            card.appendChild(el("strong", "", value));
            summaryCards.appendChild(card);
        });
    }

    // ⑮ 일별 막대 (정상 · 불량 · 실패를 쌓아서, 가장 많은 날 = 최대 높이)
    function renderDaily(daily) {
        dailyChart.replaceChildren();
        if (!daily.length) {
            dailyChart.appendChild(el("p", "muted", "기록이 없습니다."));
            return;
        }

        const maxTotal = Math.max(1, ...daily.map((d) => d.total));
        const unit = 110 / maxTotal;   // px

        daily.forEach(function (d) {
            const day = el("div", "dash-day");
            day.title = `전체 ${d.total} · 정상 ${d.ok} · 불량 ${d.ng} · 실패 ${d.failed}`;
            day.appendChild(el("strong", "", String(d.total)));

            const bar = el("div", "dash-bar");
            [["seg-ok", d.ok], ["seg-ng", d.ng], ["seg-fail", d.failed]].forEach(function ([cls, count]) {
                const seg = el("div", cls);
                seg.style.height = `${count * unit}px`;
                bar.appendChild(seg);
            });
            day.appendChild(bar);
            day.appendChild(el("span", "", d.date.slice(5)));   // "12-04"
            dailyChart.appendChild(day);
        });
    }

    // ⑯ 클래스별 (박스 많은 순 · 서버가 정렬)
    function renderClasses(classes) {
        classTable.replaceChildren();
        if (!classes.length) {
            classTable.appendChild(messageRow(5, "검출된 이물이 없습니다."));
            return;
        }
        classes.forEach(function (c) {
            const tr = el("tr");
            [c.label, String(c.box_count), toPercent(c.avg_confidence), toPercent(c.max_confidence), toPercent(c.min_confidence)]
                .forEach((text) => tr.appendChild(el("td", "", text)));
            classTable.appendChild(tr);
        });
    }

    async function loadSummary() {
        const response = await api.get("/dashboard/api/summary/", { params: queryParams() });
        const { inspection, rates, daily, classes } = response.data;

        renderCards(inspection, rates);
        renderDaily(daily);
        renderClasses(classes);
    }

    // ------------------------------
    // ⑨ 조회 (SCR-002-F02) — 목록과 기간 분석을 함께
    // ------------------------------
    async function search() {
        dashMessage.textContent = "";
        searchBtn.disabled = true;   // 조회 중 중복 클릭 막기

        try {
            await Promise.all([loadList(), loadSummary()]);
        } catch (error) {
            if (error.response?.status === 401) {   // 재발급도 실패
                showLoginNotice();
                return;
            }
            console.error("조회 실패:", error.response?.data || error);
            dashMessage.textContent = `조회 실패: ${getErrorMessage(error)}`;
        } finally {
            searchBtn.disabled = false;
        }
    }

    searchBtn.addEventListener("click", search);

    // ------------------------------
    // ⑪ 목록 줄 click (SCR-002-F03) — 줄마다가 아니라 tbody 한 곳에서 받음
    // (04-3 에서 실제 상세로 바뀜)
    // ------------------------------
    imageList.addEventListener("click", function (e) {
        const row = e.target.closest("tr[data-id]");
        if (!row) return;

        imageList.querySelectorAll("tr").forEach(function (tr) {
            tr.classList.toggle("selected", tr === row);
        });
        detailPlaceholder.textContent = `${row.dataset.id}번 검사 선택 (STEP 04-3 에서 원본 이미지와 상세)`;
    });

    // ------------------------------
    // 화면 열기 (SCR-002-F01)
    // 토큰 확인 → GET /accounts/api/me/ → (관리자면) GET /accounts/api/users/ → 조회 1번
    // ------------------------------
    function showLoginNotice() {
        loginNotice.style.display = "block";
        dashBody.style.display = "none";
        userFilter.style.display = "none";
        loginInfo.textContent = "";
    }

    // ⑩ 회원 선택 : 전체 + 회원 (아이디순), 기본 = 본인 — 이름은 textContent
    function renderUserOptions(users, myId) {
        userSelect.replaceChildren();

        const all = document.createElement("option");
        all.value = "all";
        all.textContent = "전체";
        userSelect.appendChild(all);

        users.forEach(function (u) {
            const option = document.createElement("option");
            option.value = u.id;
            option.textContent = u.username;
            userSelect.appendChild(option);
        });

        userSelect.value = String(myId);
        userFilter.style.display = "inline-flex";
    }

    async function init() {
        if (!getAccessToken()) {   // 토큰 없음 → API 를 부르지 않고 안내만
            showLoginNotice();
            return;
        }

        try {
            const me = (await api.get("/accounts/api/me/")).data;

            isStaff = me.is_staff;
            loginInfo.textContent = `${me.username} 님 로그인 중`;
            loginNotice.style.display = "none";
            dashBody.style.display = "grid";

            if (isStaff) {
                const users = (await api.get("/accounts/api/users/")).data;
                renderUserOptions(users, me.id);
            }
        } catch (error) {
            if (error.response?.status === 401) {   // access · refresh 모두 만료 (api.js 가 재발급을 먼저 시도함)
                showLoginNotice();
                return;
            }
            console.error("화면 열기 실패:", error.response?.data || error);
            dashMessage.textContent = `화면을 불러오지 못했습니다: ${getErrorMessage(error)}`;
            return;
        }

        search();   // 처음 한 번은 자동 조회 (전체 기간)
    }

    init();
});