document.addEventListener("DOMContentLoaded", function () {
    const deviceBox = document.getElementById("deviceBox");
    const deviceSelect = document.getElementById("deviceSelect");
    const deviceOnToggle = document.getElementById("deviceOnToggle");
    const deviceStateText = document.getElementById("deviceStateText");
    const deviceHint = document.getElementById("deviceHint");

    let devices = [];      // [{code, name, type, is_device_on, can_turn_off}, ...]
    let isStaff = false;   // 관리자만 켜기/끄기 가능

    // 지금 드롭다운에서 고른 장치
    function insp_get_selected_device() {
        return devices.find((d) => d.code === deviceSelect.value) || null;
    }

    // ------------------------------
    // inference.js 에 알리기 → 꺼진 장치면 ② 아래에 안내 문구
    // ------------------------------
    function insp_notify_device_changed() {
        const device = insp_get_selected_device();
        document.dispatchEvent(
            new CustomEvent("device:changed", {
                detail: {
                    code: device ? device.code : "",
                    isOn: device ? device.is_device_on : true,
                },
            })
        );
    }

    // ------------------------------
    // 고른 장치의 켜짐/꺼짐 표시
    // ------------------------------
    function insp_render_device_state() {
        const device = insp_get_selected_device();
        if (!device) return;

        deviceOnToggle.checked = device.is_device_on;
        deviceOnToggle.disabled = !isStaff || !device.can_turn_off;
        deviceStateText.textContent = device.is_device_on ? "켜짐" : "꺼짐";
        deviceStateText.className = device.is_device_on ? "state-on" : "state-off";

        if (!device.can_turn_off) {
            deviceHint.textContent = "웹 업로드는 항상 사용 가능합니다.";
        } else {
            deviceHint.textContent = isStaff ? "" : "켜짐/꺼짐은 관리자만 바꿀 수 있습니다.";
        }

        insp_notify_device_changed();
    }

    // 드롭다운 다시 그리기 (고르던 장치는 유지)
    // 장치 이름 · 코드는 textContent 로 (HTML 로 해석하지 않음 · 07 공통개발규약 6장 "안전한 표시")
    function insp_render_device_options() {
        const current = deviceSelect.value;

        deviceSelect.replaceChildren();
        devices.forEach(function (d) {
            const option = document.createElement("option");
            option.value = d.code;
            option.textContent = `${d.name} (${d.code})`;
            deviceSelect.appendChild(option);
        });

        if (devices.some((d) => d.code === current)) {
            deviceSelect.value = current;
        }
        insp_render_device_state();
    }

    // ------------------------------
    // 장치 목록 불러오기
    // GET /insp/api/devices/
    // ------------------------------
    async function insp_load_devices() {
        try {
            const response = await api.get("/insp/api/devices/");
            devices = response.data;
            insp_render_device_options();
        } catch (error) {
            console.error("장치 목록 불러오기 실패:", error.response?.data || error);
            deviceHint.textContent = "장치 목록을 불러오지 못했습니다.";
        }
    }

    // login.js 의 acc_render_auth() 가 로그인 상태를 알리면 받음 (api.js 의 com_notify_auth_changed)
    // 로그인 · 새로고침 확인 · 로그아웃(logout.js) · 토큰 만료 모두 acc_render_auth() 를 거침
    document.addEventListener("auth:changed", function insp_sync_devices(e) {
        isStaff = Boolean(e.detail.isStaff);

        if (e.detail.isAuthenticated) {
            deviceBox.style.display = "block";
            insp_load_devices();
        } else {
            deviceBox.style.display = "none";
            devices = [];
            deviceSelect.replaceChildren();
            insp_notify_device_changed();
        }
    });

    // 다른 장치를 고르면 그 장치 상태 표시
    deviceSelect.addEventListener("change", insp_render_device_state);

    // ------------------------------
    // ⑥ 켜기 / 끄기 (관리자만)
    // PATCH /insp/api/devices/<code>/
    // ------------------------------
    deviceOnToggle.addEventListener("change", async function insp_change_device_state() {
        const device = insp_get_selected_device();
        if (!device) return;

        const nextState = deviceOnToggle.checked;
        deviceOnToggle.disabled = true;

        try {
            const response = await api.patch(
                `/insp/api/devices/${encodeURIComponent(device.code)}/`,
                { is_device_on: nextState }
            );
            device.is_device_on = response.data.is_device_on;
        } catch (error) {
            console.error("장치 상태 변경 실패:", error.response?.data || error);
            alert("장치 상태 변경 실패: " + com_get_error_message(error));
        } finally {
            insp_render_device_state();   // 실패하면 원래 상태로 되돌려 표시
        }
    });

    // inference.js 가 요청 보낼 때 사용
    window.insp_get_selected_device_code = function () {
        return deviceSelect.value || "";
    };
});