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
    let listRequestNo = 0;  // 목록 요청 번호 — 마지막 요청의 응답만 그림 (RF62)

    const PAGE_SIZE = 15;   // ⑱ 한 페이지 건수 (서버 paginations.py 와 같게)
    let lastQuery = {};     // 마지막으로 조회에 성공한 조건 (페이지를 넘겨도 같은 조건)
    let currentPage = 1;
    let totalPages = 1;

    // ------------------------------
    // 표시용 도우미
    // ------------------------------
    // 확신도 0 ~ 1 → "77.33%" (값 없으면 -) · 05 KPI 2장
    function dash_to_percent(value) {
        return value === null || value === undefined ? "-" : `${(value * 100).toFixed(2)}%`;
    }

    // 비율(이미 %) → "50.00%" (분모 0 이면 N/A)
    function dash_to_rate(value) {
        return value === null || value === undefined ? "N/A" : `${value.toFixed(2)}%`;
    }

    // "2026-12-04T13:01:02.123+09:00" → "12-04 13:01" (서버가 한국시간으로 줌)
    function dash_to_short_time(iso) {
        return `${iso.slice(5, 10)} ${iso.slice(11, 16)}`;
    }

    // 태그 하나 만들기 (글자는 textContent)
    function dash_el(tag, className, text) {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (text !== undefined) node.textContent = text;
        return node;
    }

    // 표 한 줄 안내 ("기록이 없습니다." 등)
    function dash_message_row(colspan, text) {
        const tr = dash_el("tr");
        const td = dash_el("td", "muted", text);
        td.colSpan = colspan;
        tr.appendChild(td);
        return tr;
    }

    // 클래스 표 한 줄 (⑬ 상세 · ⑯ 기간 분석이 같이 씀)
    // 비율 = 이 클래스 개수 ÷ 전체 이물 개수 (⑬ 은 이미지 1장, ⑯ 은 기간 전체)
    function dash_class_row(c, totalBoxes) {
        const tr = dash_el("tr");
        const ratio = totalBoxes ? dash_to_rate((c.box_count / totalBoxes) * 100) : "N/A";
        [c.label, String(c.box_count), ratio, dash_to_percent(c.avg_confidence), dash_to_percent(c.max_confidence), dash_to_percent(c.min_confidence)]
            .forEach((text) => tr.appendChild(dash_el("td", "", text)));
        return tr;
    }

    // 판정 배지 : 실패는 NG 와 구분해서 회색 + 이유
    function dash_badge(item) {
        const box = dash_el("span");
        if (item.status === "FAILED") {
            box.appendChild(dash_el("span", "badge badge-fail", "실패"));
            box.appendChild(dash_el("span", "fail-reason", item.is_device_on ? "AI 서버 장애" : "장치 꺼짐"));
        } else if (item.decision === "NG") {
            box.appendChild(dash_el("span", "badge badge-ng", "이물 검출"));
        } else {
            box.appendChild(dash_el("span", "badge badge-ok", "정상"));
        }
        return box;
    }

    // ⑨ ⑩ 조회 조건 → ?from=&to=&user= (빈 값은 서버가 "조건 없음"으로 처리)
    function dash_query_params() {
        const params = { from: fromDate.value, to: toDate.value };
        if (isStaff) {
            params.user = userSelect.value;
        }
        return params;
    }

    // ------------------------------
    // ⑪ 이미지 목록 (SCR-002-F02) — 한 페이지씩
    // GET /dash/api/images/?...&page=&page_size=15
    // ------------------------------
    // 반환: 그렸으면 true, 더 나중 요청이 있어서 버렸으면 false
    async function dash_load_images(query, page) {
        const requestNo = ++listRequestNo;
        const response = await api.get("/dash/api/images/", {
            params: { ...query, page: page, page_size: PAGE_SIZE },
        });
        if (requestNo !== listRequestNo) return false;   // 늦게 온 이전 응답은 그리지 않음
        const items = response.data.results;
        const showUser = query.user === "all";   // 관리자 전체 조회면 회원 이름도

        listCount.textContent = response.data.count;   // 이 페이지가 아니라 전체 건수
        currentPage = page;
        totalPages = Math.max(1, Math.ceil(response.data.count / PAGE_SIZE));
        imageList.replaceChildren();

        if (!items.length) {
            imageList.appendChild(dash_message_row(3, "기록이 없습니다."));
            return true;
        }

        items.forEach(function (item) {
            const tr = dash_el("tr");
            tr.dataset.id = item.attempt_id;

            tr.appendChild(dash_el("td", "", dash_to_short_time(item.requested_at)));

            const fileCell = dash_el("td", "", item.file_name);
            if (showUser) {
                fileCell.appendChild(dash_el("span", "fail-reason", item.username));
            }
            tr.appendChild(fileCell);

            const badgeCell = dash_el("td");
            badgeCell.appendChild(dash_badge(item));
            tr.appendChild(badgeCell);

            imageList.appendChild(tr);
        });
        return true;
    }

    // ------------------------------
    // ⑭ ⑮ ⑯ 기간 분석 (SCR-002-F02)
    // GET /dash/api/summary/
    // ------------------------------
    function dash_render_summary_cards(s, r) {
        const cards = [
            ["검사", `전체 ${s.total}건 (성공 ${s.success}건)`],
            ["판정", `정상 ${s.ok} · 불량 ${s.ng} · 실패 ${s.failed}`],
            ["실패 원인", `장치 꺼짐 ${s.failed_device_off} · AI 서버 ${s.failed_ai_server}`],
            ["검출 이물", `${s.box_count}개`],
            ["불량 판정률", dash_to_rate(r.ng_rate)],
            ["작업 실패율", dash_to_rate(r.failed_rate)],
            ["평균 확신도", dash_to_percent(r.avg_confidence)],
            ["평균 추론 시간", r.avg_inference_ms === null ? "N/A" : `${r.avg_inference_ms.toFixed(1)} ms`],
        ];
        summaryCards.replaceChildren();
        cards.forEach(function ([name, value]) {
            const card = dash_el("div", "dash-card");
            card.appendChild(dash_el("span", "", name));
            card.appendChild(dash_el("strong", "", value));
            summaryCards.appendChild(card);
        });
    }

    // ⑮ 일별 막대 (정상 · 불량 · 실패를 쌓아서, 가장 많은 날 = 최대 높이)
    function dash_render_summary_daily(daily) {
        dailyChart.replaceChildren();
        if (!daily.length) {
            dailyChart.appendChild(dash_el("p", "muted", "기록이 없습니다."));
            return;
        }

        const maxTotal = Math.max(1, ...daily.map((d) => d.total));
        const unit = 110 / maxTotal;   // px

        daily.forEach(function (d) {
            const day = dash_el("div", "dash-day");
            day.title = `전체 ${d.total} · 정상 ${d.ok} · 불량 ${d.ng} · 실패 ${d.failed}`;
            day.appendChild(dash_el("strong", "", String(d.total)));

            const bar = dash_el("div", "dash-bar");
            [["seg-ok", d.ok], ["seg-ng", d.ng], ["seg-fail", d.failed]].forEach(function ([cls, count]) {
                const seg = dash_el("div", cls);
                seg.style.height = `${count * unit}px`;
                if (count > 0 && count * unit >= 12) {   // 칸이 글자보다 크면 숫자를 막대 안에
                    seg.textContent = count;
                }
                bar.appendChild(seg);
            });
            day.appendChild(bar);
            day.appendChild(dash_el("span", "", d.date.slice(5)));   // "12-04"
            dailyChart.appendChild(day);
        });
    }

    // ⑯ 클래스별 (박스 많은 순 · 서버가 정렬)
    function dash_render_summary_classes(classes, totalBoxes) {
        classTable.replaceChildren();
        if (!classes.length) {
            classTable.appendChild(dash_message_row(6, "검출된 이물이 없습니다."));
            return;
        }
        classes.forEach((c) => classTable.appendChild(dash_class_row(c, totalBoxes)));
    }

    async function dash_load_summary(query) {
        const response = await api.get("/dash/api/summary/", { params: query });
        const { inspection, rates, daily, classes } = response.data;

        dash_render_summary_cards(inspection, rates);
        dash_render_summary_daily(daily);
        dash_render_summary_classes(classes, inspection.box_count);
    }

    // 맨 위 줄은 자동으로 상세 (0건이면 ⑫ ⑬ 비움)
    function dash_select_first_image() {
        const firstRow = imageList.querySelector("tr[data-id]");
        if (firstRow) {
            dash_load_image_detail(firstRow.dataset.id);
        } else {
            dash_clear_image_detail("");
        }
    }

    // 조회 · 페이지 이동이 실패했을 때
    function dash_show_search_error(error) {
        if (error.response?.status === 401) {   // 재발급도 실패
            dash_show_login_notice();
            return;
        }
        console.error("조회 실패:", error.response?.data || error);
        dashMessage.textContent = `조회 실패: ${com_get_error_message(error)}`;
    }

    // ------------------------------
    // ⑨ 조회 (SCR-002-F02) — 목록 1페이지와 기간 분석을 함께
    // ------------------------------
    async function dash_search() {
        const query = dash_query_params();
        dashMessage.textContent = "";
        searchBtn.disabled = true;   // 조회 중 중복 클릭 막기
        dash_set_pager_busy();

        try {
            const [drawn] = await Promise.all([dash_load_images(query, 1), dash_load_summary(query)]);
            if (!drawn) return;   // 그 사이 다른 목록 요청이 있었음
            lastQuery = query;   // 성공한 조건만 기억 (⑱ 이 사용)
            dash_select_first_image();
        } catch (error) {
            dash_show_search_error(error);
        } finally {
            searchBtn.disabled = false;
            dash_render_pager();
        }
    }

    searchBtn.addEventListener("click", dash_search);

    // ------------------------------
    // ⑱ 페이지 이동 (SCR-002-F06) — 목록만 다시 받음 (기간 분석은 기간 전체라 그대로)
    // ------------------------------
    function dash_render_pager() {
        pageInfo.textContent = `${currentPage} / ${totalPages}`;
        prevPageBtn.disabled = currentPage <= 1;
        nextPageBtn.disabled = currentPage >= totalPages;
    }

    function dash_set_pager_busy() {   // 받는 중에는 두 버튼 모두 막기 (중복 클릭 막기)
        prevPageBtn.disabled = true;
        nextPageBtn.disabled = true;
    }

    async function dash_go_page(page) {
        dashMessage.textContent = "";
        dash_set_pager_busy();

        try {
            const drawn = await dash_load_images(lastQuery, page);   // 입력칸이 바뀌었어도 마지막 조회 조건 그대로
            if (!drawn) return;   // 그 사이 [조회] 등 다른 목록 요청이 있었음
            dash_select_first_image();
        } catch (error) {
            dash_show_search_error(error);
        } finally {
            dash_render_pager();
        }
    }

    prevPageBtn.addEventListener("click", function dash_go_prev_page() { dash_go_page(currentPage - 1); });
    nextPageBtn.addEventListener("click", function dash_go_next_page() { dash_go_page(currentPage + 1); });

    // ------------------------------
    // ⑫ ⑬ 상세 (SCR-002-F03 · F04)
    // ------------------------------
    // ⑫ ⑬ 비우고 안내 글자만
    function dash_clear_image_detail(text) {
        detailFileName.textContent = "";
        detailCanvas.style.display = "none";
        detailPlaceholder.style.display = "block";
        detailPlaceholder.textContent = text;
        detailBox.replaceChildren();
    }

    // F03 : GET /dash/api/images/<id>/
    async function dash_load_image_detail(attemptId) {
        currentId = String(attemptId);
        imageList.querySelectorAll("tr").forEach(function (tr) {
            tr.classList.toggle("selected", tr.dataset.id === currentId);
        });
        dash_clear_image_detail("이미지를 불러오는 중입니다...");

        try {
            const detail = (await api.get(`/dash/api/images/${attemptId}/`)).data;
            if (String(attemptId) !== currentId) return;   // 그 사이 다른 줄을 고름

            const who = isStaff ? ` · ${detail.username}` : "";
            // 1줄 파일 이름, 2줄 장치 · 시각 (· 회원) — CSS white-space: pre-line
            detailFileName.textContent = `${detail.file_name}\n${detail.device_code} · ${dash_to_short_time(detail.requested_at)}${who}`;
            dash_render_image_detail(detail);
            dash_draw_image(detail);
        } catch (error) {
            if (String(attemptId) !== currentId) return;
            if (error.response?.status === 401) {
                dash_show_login_notice();
                return;
            }
            dash_clear_image_detail("");
            detailBox.appendChild(dash_el("p", "error-text", com_get_error_message(error)));   // 403 · 404 서버 문장
        }
    }

    // ⑬ 상세 지표 (05 KPI 4장) — 실패한 검사는 이유만
    function dash_render_image_detail(detail) {
        const result = detail.result;
        detailBox.replaceChildren();

        if (!result) {
            const top = dash_el("p");
            top.appendChild(dash_badge(detail));
            detailBox.appendChild(top);
            detailBox.appendChild(dash_el("p", "error-text", detail.error_message));
            detailBox.appendChild(dash_el("p", "hint", "실패한 검사는 이미지와 실패 이유만 표시합니다."));
            return;
        }

        const top = dash_el("p");
        top.appendChild(dash_badge({ status: detail.status, decision: result.decision }));
        top.appendChild(dash_el("strong", "", `  박스 ${result.box_count}개`));
        detailBox.appendChild(top);

        detailBox.appendChild(dash_el("p", "",
            `확신도 최고 ${dash_to_percent(result.max_confidence)} · 최저 ${dash_to_percent(result.min_confidence)} · 평균 ${dash_to_percent(result.avg_confidence)}`));

        const table = dash_el("table", "dash-table");
        const head = dash_el("tr");
        ["클래스", "개수", "비율", "평균", "최고", "최저"].forEach((text) => head.appendChild(dash_el("th", "", text)));
        table.appendChild(dash_el("thead")).appendChild(head);
        const body = table.appendChild(dash_el("tbody"));
        if (result.classes.length) {
            result.classes.forEach((c) => body.appendChild(dash_class_row(c, result.box_count)));
        } else {
            body.appendChild(dash_message_row(6, "검출된 이물이 없습니다."));
        }
        detailBox.appendChild(table);

        detailBox.appendChild(dash_el("p", "hint", `모델 ${detail.model_key} · 추론 ${result.inference_ms} ms`));
    }

    // 박스 라벨이 이미지 폭보다 길면 글씨를 줄이고, 그래도 길면 끝을 "…" 로 (STEP 05)
    function dash_fit_label(ctx, text, maxWidth) {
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
    async function dash_draw_image(detail) {
        const attemptId = String(detail.attempt_id);
        const boxes = detail.result ? detail.result.boxes : [];

        let blob;
        try {
            blob = (await api.get(detail.file_url, { responseType: "blob" })).data;
        } catch (error) {
            if (attemptId !== currentId) return;
            const status = error.response?.status;
            if (status === 401) {
                dash_show_login_notice();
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

                const label = dash_fit_label(ctx, `${b.label} ${dash_to_percent(b.confidence)}`, detailCanvas.width);   // canvas 글자라 HTML 로 해석 안 됨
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
    imageList.addEventListener("click", function dash_select_image(e) {
        const row = e.target.closest("tr[data-id]");
        if (!row) return;
        dash_load_image_detail(row.dataset.id);
    });

    // ------------------------------
    // 화면 열기 (SCR-002-F01)
    // 토큰 확인 → GET /acc/api/me/ → (관리자면) GET /acc/api/users/ → 조회 1번
    // ------------------------------
    function dash_show_login_notice() {
        loginNotice.style.display = "block";
        dashBody.style.display = "none";
        userFilter.style.display = "none";
        loginInfo.textContent = "";
    }

    // ⑩ 회원 선택 : 전체 + 회원 (아이디순), 기본 = 본인 — 이름은 textContent
    function dash_render_user_options(users, myId) {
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

    async function dash_init() {
        if (!com_get_access_token()) {   // 토큰 없음 → API 를 부르지 않고 안내만
            dash_show_login_notice();
            return;
        }

        try {
            const me = (await api.get("/acc/api/me/")).data;

            isStaff = me.is_staff;
            loginInfo.textContent = `${me.username} 님 로그인 중`;
            loginNotice.style.display = "none";
            dashBody.style.display = "grid";

            if (isStaff) {
                const users = (await api.get("/acc/api/users/")).data;
                dash_render_user_options(users, me.id);
            }
        } catch (error) {
            if (error.response?.status === 401) {   // access · refresh 모두 만료 (api.js 가 재발급을 먼저 시도함)
                dash_show_login_notice();
                return;
            }
            console.error("화면 열기 실패:", error.response?.data || error);
            dashMessage.textContent = `화면을 불러오지 못했습니다: ${com_get_error_message(error)}`;
            return;
        }

        dash_search();   // 처음 한 번은 자동 조회 (전체 기간)
    }

    dash_init();
});