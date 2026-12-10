// ==============================
// ④ 로그인 (JWT STEP 05 · 06)
// 1. 로그인 버튼 → POST /acc/api/token/ → access · refresh 받기
// 2. localStorage 에 저장 (api.js 의 com_save_tokens)
// 3. 토큰으로 내 정보 확인 GET /acc/api/me/ → 화면 바꾸기
//    (토큰이 있다고 로그인 상태는 아님 → 서버가 토큰을 검증해야 확정)
// ==============================
document.addEventListener("DOMContentLoaded", function () {
    const usernameInput = document.getElementById("username");
    const passwordInput = document.getElementById("password");
    const loginBtn = document.getElementById("loginBtn");

    const loginBox = document.getElementById("loginBox");
    const userBox = document.getElementById("userBox");
    const userName = document.getElementById("userName");

    // ------------------------------
    // 로그인 상태에 따라 화면 바꾸기 (logout.js · api.js 도 사용)
    // ------------------------------
    function acc_render_auth(isAuthenticated, username = "", isStaff = false) {
        if (isAuthenticated) {
            loginBox.style.display = "none";
            userBox.style.display = "block";
            userName.textContent = username;
        } else {
            loginBox.style.display = "block";
            userBox.style.display = "none";
            userName.textContent = "";
        }

        // inference.js · device.js 에 알림 → ② 버튼 켜고 끄기, ⑥ 장치 목록
        com_notify_auth_changed(isAuthenticated, username, isStaff);
    }
    window.acc_render_auth = acc_render_auth;

    // ------------------------------
    // 로그인 상태 확인 (화면 처음 열릴 때 · 로그인 직후)
    // GET /acc/api/me/ (api.js 가 Bearer 토큰 첨부)
    // ------------------------------
    async function acc_check_login() {
        if (!com_get_access_token()) {   // 토큰 없음 → 로그인 칸
            acc_render_auth(false);
            return;
        }

        try {
            const response = await api.get("/acc/api/me/");
            acc_render_auth(true, response.data.username, response.data.is_staff);
        } catch (error) {
            // access · refresh 둘 다 만료 · 잘못됨 → 401 (api.js 가 재발급을 먼저 시도함)
            console.error("로그인 상태 확인 실패:", error.response?.data || error);
            com_clear_tokens();
            acc_render_auth(false);
        }
    }

    // ------------------------------
    // ④ 로그인
    // POST /acc/api/token/ → 200 { access, refresh } · 틀리면 401
    // ------------------------------
    async function acc_login() {
        if (loginBtn.disabled) return;   // 요청 중 (Enter 키도 같은 함수) · RF61
        const username = usernameInput.value.trim();
        const password = passwordInput.value;

        if (!username || !password) {
            alert("ID와 PW를 입력해주세요.");
            return;
        }

        loginBtn.disabled = true;   // 요청 중 중복 클릭 막기 (RF61)
        try {
            const response = await api.post("/acc/api/token/", { username, password });
            com_save_tokens(response.data.access, response.data.refresh);   // 성공했을 때만 저장
            passwordInput.value = "";
            await acc_check_login();
        } catch (error) {
            console.error("로그인 실패:", error.response?.data || error);
            alert("로그인 실패: " + com_get_error_message(error));
        } finally {
            loginBtn.disabled = false;
        }
    }

    loginBtn.addEventListener("click", acc_login);

    // PW 입력칸에서 Enter 키 → 로그인
    passwordInput.addEventListener("keydown", function acc_login_on_enter(e) {
        if (e.key === "Enter") {
            acc_login();
        }
    });

    acc_check_login();
});