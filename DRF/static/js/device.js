document.addEventListener("DOMContentLoaded", function () {
    const deviceBox = document.getElementById("deviceBox");
    const deviceSelect = document.getElementById("deviceSelect");
    const deviceOnToggle = document.getElementById("deviceOnToggle");
    const deviceStateText = document.getElementById("deviceStateText");
    const deviceHint = document.getElementById("deviceHint");

    let devices = [];      // [{code, name, type, is_device_on, can_turn_off}, ...]
    let isStaff = false;   // 관리자만 켜기/끄기 가능

    // 지금 드롭다운에서 고른 장치
    function getSelectedDevice() {
        return devices.find((d) => d.code === deviceSelect.value) || null;
    }

    // ------------------------------
    // inference.js 에 알리기 → 꺼진 장치면 ② 아래에 안내 문구
    // ------------------------------
    function notifyDeviceChanged() {
        const device = getSelectedDevice();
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
    function renderState() {
        const device = getSelectedDevice();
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

        notifyDeviceChanged();
    }

    // 드롭다운 다시 그리기 (고르던 장치는 유지)
    function renderOptions() {
        const current = deviceSelect.value;

        deviceSelect.innerHTML = devices
            .map((d) => `<option value="${d.code}">${d.name} (${d.code})</option>`)
            .join("");

        if (devices.some((d) => d.code === current)) {
            deviceSelect.value = current;
        }
        renderState();
    }

    // ------------------------------
    // 장치 목록 불러오기
    // GET /inspections/api/devices/
    // ------------------------------
    async function loadDevices() {
        try {
            const response = await api.get("/inspections/api/devices/");
            devices = response.data;
            renderOptions();
        } catch (error) {
            console.error("장치 목록 불러오기 실패:", error.response?.data || error);
            deviceHint.textContent = "장치 목록을 불러오지 못했습니다.";
        }
    }

    // auth.js 에서 로그인 상태가 바뀌면 받음
    document.addEventListener("auth:changed", function (e) {
        isStaff = Boolean(e.detail.isStaff);

        if (e.detail.isAuthenticated) {
            deviceBox.style.display = "block";
            loadDevices();
        } else {
            deviceBox.style.display = "none";
            devices = [];
            deviceSelect.innerHTML = "";
            notifyDeviceChanged();
        }
    });

    // 다른 장치를 고르면 그 장치 상태 표시
    deviceSelect.addEventListener("change", renderState);

    // ------------------------------
    // ⑥ 켜기 / 끄기 (관리자만)
    // PATCH /inspections/api/devices/<code>/
    // ------------------------------
    deviceOnToggle.addEventListener("change", async function () {
        const device = getSelectedDevice();
        if (!device) return;

        const nextState = deviceOnToggle.checked;
        deviceOnToggle.disabled = true;

        try {
            const response = await api.patch(
                `/inspections/api/devices/${encodeURIComponent(device.code)}/`,
                { is_device_on: nextState }
            );
            device.is_device_on = response.data.is_device_on;
        } catch (error) {
            console.error("장치 상태 변경 실패:", error.response?.data || error);
            alert("장치 상태 변경 실패: " + getErrorMessage(error));
        } finally {
            renderState();   // 실패하면 원래 상태로 되돌려 표시
        }
    });

    // inference.js 가 요청 보낼 때 사용
    window.getSelectedDeviceCode = function () {
        return deviceSelect.value || "";
    };
});