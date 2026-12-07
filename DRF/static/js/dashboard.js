// ==============================
// 검사 기록 · 분석 화면 (SCR-002) — 02 화면설계서 3장
// 화면 개발 STEP 04 : 기존 API 연결 (모든 요청은 api.js 의 api → Bearer 자동)
// - 04-1 화면 열기 (SCR-002-F01) : 로그인 확인 · 관리자면 ⑩ 회원 목록
// - 04-2 조회 (SCR-002-F02) : ⑪ 이미지 목록 · ⑭ ⑮ ⑯ 기간 분석
// - 04-3 상세 (SCR-002-F03 · F04) : ⑪ 줄 click → ⑫ 원본 + 박스 · ⑬ 상세 지표
// - 04-4 페이지 이동 (SCR-002-F06) : ⑱ 이전 · 다음 (15건씩)
// STEP 05 꾸미기 : ⑮ 범례 · 막대 안 숫자, ⑬ ⑯ 비율 칸, 라벨 · 파일 정보 줄바꿈
// 글자는 모두 textContent 로 넣음 (15 공통개발규약 5장)
// ==============================
document.addEventListener("DOMContentLoaded", function () {
    const fromDate = document.getElementById("fromDate");
    const toDate = document.getElementById("toDate");
    const searchBtn = document.getElementById("searchBtn");
    const dashMessage = document.getElementById("dashMessage");
    const listCount = document.getElementById("listCount");
    const imageList = document.getElementById("imageList");
    const prevPageBtn = document.getElementById("prevPageBtn");
    const nextPageBtn = document.getElementById("nextPageBtn");
    const pageInfo = document.getElementById("pageInfo");
    const detailPlaceholder = document.getElementById("detailPlaceholder");
    const detailFileName = document.getElementById("detailFileName");
    const detailCanvas = document.getElementById("detailCanvas");
    const detailBox = document.getElementById("detailBox");

    const userFilter = document.getElementById("userFilter");
    const userSelect = document.getElementById("userSelect");
    const loginInfo = document.getElementById("loginInfo");
    const loginNotice = document.getElementById("loginNotice");
    const dashBody = document.getElementById("dashBody");

    const summaryCards = document.getElementById("summaryCards");
    const dailyChart = document.getElementById("dailyChart");
    const classTable = document.getElementById("classTable");

    let isStaff = false;   // 관리자면 ⑩ 회원 선택 · user 조건을 보냄
    let currentId = null;   // 마지막으로 고른 검사 번호 (늦게 온 이전 응답은 그리지 않음)

    const PAGE_SIZE = 15;   // ⑱ 한 페이지 건수 (서버 paginations.py 와 같게)
    let lastQuery = {};     // 마지막으로 조회에 성공한 조건 (페이지를 넘겨도 같은 조건)
    let currentPage = 1;
    let totalPages = 1;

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

    // 클래스 표 한 줄 (⑬ 상세 · ⑯ 기간 분석이 같이 씀)
    // 비율 = 이 클래스 개수 ÷ 전체 이물 개수 (⑬ 은 이미지 1장, ⑯ 은 기간 전체)
    function classRow(c, totalBoxes) {
        const tr = el("tr");
        const ratio = totalBoxes ? toRate((c.box_count / totalBoxes) * 100) : "N/A";
        [c.label, String(c.box_count), ratio, toPercent(c.avg_confidence), toPercent(c.max_confidence), toPercent(c.min_confidence)]
            .forEach((text) => tr.appendChild(el("td", "", text)));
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
    // ⑪ 이미지 목록 (SCR-002-F02) — 한 페이지씩
    // GET /dashboard/api/images/?...&page=&page_size=15
    // ------------------------------
    async function loadList(query, page) {
        const response = await api.get("/dashboard/api/images/", {
            params: { ...query, page: page, page_size: PAGE_SIZE },
        });
        const items = response.data.results;
        const showUser = query.user === "all";   // 관리자 전체 조회면 회원 이름도

        listCount.textContent = response.data.count;   // 이 페이지가 아니라 전체 건수
        currentPage = page;
        totalPages = Math.max(1, Math.ceil(response.data.count / PAGE_SIZE));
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
                if (count > 0 && count * unit >= 12) {   // 칸이 글자보다 크면 숫자를 막대 안에
                    seg.textContent = count;
                }
                bar.appendChild(seg);
            });
            day.appendChild(bar);
            day.appendChild(el("span", "", d.date.slice(5)));   // "12-04"
            dailyChart.appendChild(day);
        });
    }

    // ⑯ 클래스별 (박스 많은 순 · 서버가 정렬)
    function renderClasses(classes, totalBoxes) {
        classTable.replaceChildren();
        if (!classes.length) {
            classTable.appendChild(messageRow(6, "검출된 이물이 없습니다."));
            return;
        }
        classes.forEach((c) => classTable.appendChild(classRow(c, totalBoxes)));
    }

    async function loadSummary(query) {
        const response = await api.get("/dashboard/api/summary/", { params: query });
        const { inspection, rates, daily, classes } = response.data;

        renderCards(inspection, rates);
        renderDaily(daily);
        renderClasses(classes, inspection.box_count);
    }

    // 맨 위 줄은 자동으로 상세 (0건이면 ⑫ ⑬ 비움)
    function selectFirstRow() {
        const firstRow = imageList.querySelector("tr[data-id]");
        if (firstRow) {
            loadDetail(firstRow.dataset.id);
        } else {
            clearDetail("");
        }
    }

    // 조회 · 페이지 이동이 실패했을 때
    function showSearchError(error) {
        if (error.response?.status === 401) {   // 재발급도 실패
            showLoginNotice();
            return;
        }
        console.error("조회 실패:", error.response?.data || error);
        dashMessage.textContent = `조회 실패: ${getErrorMessage(error)}`;
    }

    // ------------------------------
    // ⑨ 조회 (SCR-002-F02) — 목록 1페이지와 기간 분석을 함께
    // ------------------------------
    async function search() {
        const query = queryParams();
        dashMessage.textContent = "";
        searchBtn.disabled = true;   // 조회 중 중복 클릭 막기
        setPagerBusy();

        try {
            await Promise.all([loadList(query, 1), loadSummary(query)]);
            lastQuery = query;   // 성공한 조건만 기억 (⑱ 이 사용)
            selectFirstRow();
        } catch (error) {
            showSearchError(error);
        } finally {
            searchBtn.disabled = false;
            renderPager();
        }
    }

    searchBtn.addEventListener("click", search);

    // ------------------------------
    // ⑱ 페이지 이동 (SCR-002-F06) — 목록만 다시 받음 (기간 분석은 기간 전체라 그대로)
    // ------------------------------
    function renderPager() {
        pageInfo.textContent = `${currentPage} / ${totalPages}`;
        prevPageBtn.disabled = currentPage <= 1;
        nextPageBtn.disabled = currentPage >= totalPages;
    }

    function setPagerBusy() {   // 받는 중에는 두 버튼 모두 막기 (중복 클릭 막기)
        prevPageBtn.disabled = true;
        nextPageBtn.disabled = true;
    }

    async function goPage(page) {
        dashMessage.textContent = "";
        setPagerBusy();

        try {
            await loadList(lastQuery, page);   // 입력칸이 바뀌었어도 마지막 조회 조건 그대로
            selectFirstRow();
        } catch (error) {
            showSearchError(error);
        } finally {
            renderPager();
        }
    }

    prevPageBtn.addEventListener("click", () => goPage(currentPage - 1));
    nextPageBtn.addEventListener("click", () => goPage(currentPage + 1));

    // ------------------------------
    // ⑫ ⑬ 상세 (SCR-002-F03 · F04)
    // ------------------------------
    // ⑫ ⑬ 비우고 안내 글자만
    function clearDetail(text) {
        detailFileName.textContent = "";
        detailCanvas.style.display = "none";
        detailPlaceholder.style.display = "block";
        detailPlaceholder.textContent = text;
        detailBox.replaceChildren();
    }

    // F03 : GET /dashboard/api/images/<id>/
    async function loadDetail(attemptId) {
        currentId = String(attemptId);
        imageList.querySelectorAll("tr").forEach(function (tr) {
            tr.classList.toggle("selected", tr.dataset.id === currentId);
        });
        clearDetail("이미지를 불러오는 중입니다...");

        try {
            const detail = (await api.get(`/dashboard/api/images/${attemptId}/`)).data;
            if (String(attemptId) !== currentId) return;   // 그 사이 다른 줄을 고름

            const who = isStaff ? ` · ${detail.username}` : "";
            // 1줄 파일 이름, 2줄 장치 · 시각 (· 회원) — CSS white-space: pre-line
            detailFileName.textContent = `${detail.file_name}\n${detail.device_code} · ${toShortTime(detail.requested_at)}${who}`;
            renderDetail(detail);
            drawImage(detail);
        } catch (error) {
            if (String(attemptId) !== currentId) return;
            if (error.response?.status === 401) {
                showLoginNotice();
                return;
            }
            clearDetail("");
            detailBox.appendChild(el("p", "error-text", getErrorMessage(error)));   // 403 · 404 서버 문장
        }
    }

    // ⑬ 상세 지표 (05 KPI 4장) — 실패한 검사는 이유만
    function renderDetail(detail) {
        const result = detail.result;
        detailBox.replaceChildren();

        if (!result) {
            const top = el("p");
            top.appendChild(badge(detail));
            detailBox.appendChild(top);
            detailBox.appendChild(el("p", "error-text", detail.error_message));
            detailBox.appendChild(el("p", "hint", "실패한 검사는 이미지와 실패 이유만 표시합니다."));
            return;
        }

        const top = el("p");
        top.appendChild(badge({ status: detail.status, decision: result.decision }));
        top.appendChild(el("strong", "", `  박스 ${result.box_count}개`));
        detailBox.appendChild(top);

        detailBox.appendChild(el("p", "",
            `확신도 최고 ${toPercent(result.max_confidence)} · 최저 ${toPercent(result.min_confidence)} · 평균 ${toPercent(result.avg_confidence)}`));

        const table = el("table", "dash-table");
        const head = el("tr");
        ["클래스", "개수", "비율", "평균", "최고", "최저"].forEach((text) => head.appendChild(el("th", "", text)));
        table.appendChild(el("thead")).appendChild(head);
        const body = table.appendChild(el("tbody"));
        if (result.classes.length) {
            result.classes.forEach((c) => body.appendChild(classRow(c, result.box_count)));
        } else {
            body.appendChild(messageRow(6, "검출된 이물이 없습니다."));
        }
        detailBox.appendChild(table);

        detailBox.appendChild(el("p", "hint", `모델 ${detail.model_key} · 추론 ${result.inference_ms} ms`));
    }

    // 박스 라벨이 이미지 폭보다 길면 글씨를 줄이고, 그래도 길면 끝을 "…" 로 (STEP 05)
    function fitLabel(ctx, text, maxWidth) {
        for (const size of [12, 10]) {
            ctx.font = `${size}px sans-serif`;
            if (ctx.measureText(text).width + 6 <= maxWidth) return text;
        }
        let short = text;
        while (short.length > 1 && ctx.measureText(`${short}…`).width + 6 > maxWidth) {
            short = short.slice(0, -1);
        }
        return `${short}…`;
    }

    // F04 : 원본 이미지 + 박스
    // <img src> 는 Bearer 를 못 붙이므로 api 로 바이트(blob)를 받아 canvas 에 그림 (15 공통개발규약 5장)
    async function drawImage(detail) {
        const attemptId = String(detail.attempt_id);
        const boxes = detail.result ? detail.result.boxes : [];

        let blob;
        try {
            blob = (await api.get(detail.file_url, { responseType: "blob" })).data;
        } catch (error) {
            if (attemptId !== currentId) return;
            const status = error.response?.status;
            if (status === 401) {
                showLoginNotice();
            } else if (status === 404) {
                detailPlaceholder.textContent = "원본 이미지를 찾을 수 없습니다.";
            } else {
                // blob 응답은 detail 글자를 바로 못 읽으므로 상태 번호로 안내
                detailPlaceholder.textContent = status ? `원본 이미지를 불러오지 못했습니다. (${status})` : "서버에 연결할 수 없습니다.";
            }
            return;
        }
        if (attemptId !== currentId) return;

        const url = URL.createObjectURL(blob);   // 브라우저 안 임시 주소
        const image = new Image();

        image.onload = function () {
            URL.revokeObjectURL(url);   // 다 읽었으니 임시 주소 해제
            if (attemptId !== currentId) return;

            // 칸 너비 · 높이 480px 안에 들어가게 줄임 (박스 좌표는 원본 픽셀 기준 → 같은 비율로 줄임)
            const maxWidth = detailCanvas.parentElement.clientWidth;
            const scale = Math.min(1, maxWidth / image.naturalWidth, 480 / image.naturalHeight);

            detailCanvas.width = Math.round(image.naturalWidth * scale);
            detailCanvas.height = Math.round(image.naturalHeight * scale);

            const ctx = detailCanvas.getContext("2d");
            ctx.drawImage(image, 0, 0, detailCanvas.width, detailCanvas.height);

            ctx.lineWidth = 2;
            boxes.forEach(function (b) {
                const x = b.x1 * scale;
                const y = b.y1 * scale;
                ctx.strokeStyle = "#dc2626";
                ctx.strokeRect(x, y, (b.x2 - b.x1) * scale, (b.y2 - b.y1) * scale);

                const label = fitLabel(ctx, `${b.label} ${toPercent(b.confidence)}`, detailCanvas.width);   // canvas 글자라 HTML 로 해석 안 됨
                const labelWidth = ctx.measureText(label).width + 6;
                const labelX = Math.max(0, Math.min(x, detailCanvas.width - labelWidth));   // 오른쪽 끝에서 잘리지 않게
                ctx.fillStyle = "#dc2626";
                ctx.fillRect(labelX, Math.max(0, y - 16), labelWidth, 16);
                ctx.fillStyle = "#ffffff";
                ctx.fillText(label, labelX + 3, Math.max(12, y - 4));
            });

            detailCanvas.style.display = "block";
            detailPlaceholder.style.display = "none";
        };

        image.onerror = function () {   // 이미지가 아닌 파일 등
            URL.revokeObjectURL(url);
            if (attemptId !== currentId) return;
            detailPlaceholder.textContent = "원본 이미지를 찾을 수 없습니다.";
        };

        image.src = url;
    }

    // ⑪ 목록 줄 click — 줄마다가 아니라 tbody 한 곳에서 받음
    imageList.addEventListener("click", function (e) {
        const row = e.target.closest("tr[data-id]");
        if (!row) return;
        loadDetail(row.dataset.id);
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