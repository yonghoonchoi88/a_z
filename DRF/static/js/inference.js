document.addEventListener("DOMContentLoaded", function () {
    const imageInput = document.getElementById("imageInput");
    const fileBtn = document.getElementById("fileBtn");
    const inferBtn = document.getElementById("inferBtn");
    const inferHint = document.getElementById("inferHint");

    const imagePreview = document.getElementById("imagePreview");
    const imagePlaceholder = document.getElementById("imagePlaceholder");
    const fileName = document.getElementById("fileName");
    const resultBox = document.getElementById("resultBox");

    let isLoggedIn = false;
    let isDeviceOn = true;   // device.js 가 알려주는 선택 장치 상태
    let isInferring = false; // 추론 요청 중 → 다른 이벤트가 와도 ② 를 다시 켜지 않음 (RF60)

    const MAX_UPLOAD_BYTES = 10 * 1024 * 1024;   // 10MB (서버 serializers.py 와 같은 기준 · RF35)

    // 0~1 값을 % 로 표시
    function insp_to_percent(value) {
        return `${(Number(value || 0) * 100).toFixed(1)}%`;
    }

    // ------------------------------
    // ② 버튼 켜고 끄기
    // - 로그인 했고, 이미지를 불러왔을 때만 사용 가능
    // ------------------------------
    function insp_update_infer_button() {
        const hasImage = imageInput.files.length > 0;
        inferBtn.disabled = isInferring || !(isLoggedIn && hasImage);

        if (!isLoggedIn) {
            inferHint.textContent = "로그인 후 AI 추론을 사용할 수 있습니다.";
        } else if (!hasImage) {
            inferHint.textContent = "파일 불러오기로 이미지를 먼저 선택해주세요.";
        } else if (!isDeviceOn) {
            // 버튼은 막지 않음 → 서버가 꺼짐을 확인하고 실패로 처리 (7번부터 기록)
            inferHint.textContent = "선택한 장치가 꺼져 있습니다. 추론하면 실패로 처리됩니다.";
        } else {
            inferHint.textContent = "";
        }
    }

    // 태그 하나 만들기 (글자는 textContent → HTML 로 해석하지 않음 · 15 공통개발규약 5장)
    function insp_el(tag, className, text) {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (text !== undefined) node.textContent = text;
        return node;
    }

    // ⑦ 결과 칸에 문장 한 줄만
    function insp_show_message(className, text) {
        resultBox.replaceChildren(insp_el("p", className, text));
    }

    // "신뢰도: 91.0%" 처럼 굵은 이름 + 값
    function insp_labeled_line(name, value) {
        const p = insp_el("p");
        p.appendChild(insp_el("strong", "", `${name}:`));
        p.appendChild(document.createTextNode(` ${value}`));
        return p;
    }

    // login.js 의 acc_render_auth() 가 로그인 상태를 알리면 받음 (api.js 의 com_notify_auth_changed)
    document.addEventListener("auth:changed", function insp_sync_infer_login(e) {
        isLoggedIn = e.detail.isAuthenticated;
        insp_update_infer_button();
    });

    // device.js 에서 장치를 바꾸거나 켜고 끄면 받음
    document.addEventListener("device:changed", function insp_sync_infer_device(e) {
        isDeviceOn = e.detail.isOn;
        insp_update_infer_button();
    });

    // ------------------------------
    // ⑤ 파일 불러오기 → 숨겨둔 파일 선택창 열기
    // ------------------------------
    fileBtn.addEventListener("click", function insp_open_file() {
        imageInput.click();
    });

    // ------------------------------
    // ① 자리에 미리보기
    // ------------------------------
    imageInput.addEventListener("change", function insp_preview_image() {
        const file = imageInput.files[0];

        if (!file) {
            imagePreview.style.display = "none";
            imagePlaceholder.style.display = "block";
            fileName.textContent = "";
            insp_update_infer_button();
            return;
        }

        const reader = new FileReader();
        reader.onload = function (event) {
            imagePreview.src = event.target.result;
            imagePreview.style.display = "block";
            imagePlaceholder.style.display = "none";
        };
        reader.readAsDataURL(file);

        fileName.textContent = file.name;

        // 새 이미지를 불러오면 이전 결과는 지움
        insp_show_message("muted", "AI 추론 버튼을 눌러주세요.");
        insp_update_infer_button();
    });

    // ------------------------------
    // ⑦ 결과 표시 — 파일 이름 · 라벨 등 글자는 모두 textContent
    // ------------------------------
    function insp_render_inference_result(data) {
        const detections = data.detections || [];
        resultBox.replaceChildren();

        const badgeLine = insp_el("p");
        badgeLine.appendChild(data.is_defect
            ? insp_el("span", "badge badge-ng", "이물 검출")
            : insp_el("span", "badge badge-ok", "정상"));
        resultBox.appendChild(badgeLine);

        resultBox.appendChild(insp_labeled_line("신뢰도", insp_to_percent(data.confidence)));
        resultBox.appendChild(insp_labeled_line("검출 수", `${detections.length}개`));

        if (detections.length) {
            const list = insp_el("ul", "detection-list");
            detections.forEach(function (d) {
                list.appendChild(insp_el("li", "", `${d.label || "-"} (${insp_to_percent(d.confidence)})`));
            });
            resultBox.appendChild(list);
        }

        resultBox.appendChild(insp_el("p", "muted",
            `파일: ${data.file_name} (${data.width} × ${data.height}) · 장치: ${data.device_code}`));
        resultBox.appendChild(insp_el("p", "muted",
            `모델: ${data.model_name} · 분석 시간 ${data.inference_ms} ms`));
    }

    // ------------------------------
    // ② AI 추론
    // POST /insp/api/inference/
    // ------------------------------
    inferBtn.addEventListener("click", async function insp_run_inference() {
        const file = imageInput.files[0];

        if (!file) {
            alert("파일 불러오기로 이미지를 먼저 선택해주세요.");
            return;
        }
        if (file.size > MAX_UPLOAD_BYTES) {   // 큰 파일은 보내기 전에 막음 (서버와 같은 문장)
            insp_show_message("error-text", "추론 실패: 이미지는 10MB 이하만 올릴 수 있습니다.");
            return;
        }

        isInferring = true;
        inferBtn.disabled = true;
        inferBtn.textContent = "추론 중...";
        insp_show_message("muted", "AI 추론 중입니다...");

        try {
            const formData = new FormData();
            formData.append("image", file);

            // ⑥ 에서 고른 장치 (고르지 않았으면 서버가 web-upload 로 처리)
            const deviceCode = window.insp_get_selected_device_code ? window.insp_get_selected_device_code() : "";
            if (deviceCode) {
                formData.append("device_code", deviceCode);
            }

            // FormData 를 보내면 axios 가 multipart/form-data 헤더를 자동으로 붙입니다.
            const response = await api.post("/insp/api/inference/", formData);

            if (imageInput.files[0] !== file) return;   // 그 사이 다른 파일을 고름 → 늦은 결과는 그리지 않음
            insp_render_inference_result(response.data);
        } catch (error) {
            console.error("AI 추론 실패:", error.response?.data || error);
            if (imageInput.files[0] !== file) return;
            insp_show_message("error-text", `추론 실패: ${com_get_error_message(error)}`);
        } finally {
            isInferring = false;
            inferBtn.textContent = "AI 추론";
            insp_update_infer_button();
        }
    });
});