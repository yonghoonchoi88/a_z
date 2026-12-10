// ==============================
// ③ 회원가입 (JWT STEP 03)
// POST /acc/api/signup/  →  성공 201
// - 로그인 전에 쓰는 기능 (토큰 필요 없음)
// - 성공하면 같은 칸에서 ④ 로그인 버튼을 누르면 됨
// ==============================
document.addEventListener("DOMContentLoaded", function () {
    const usernameInput = document.getElementById("username");
    const passwordInput = document.getElementById("password");
    const signupBtn = document.getElementById("signupBtn");

    signupBtn.addEventListener("click", async function acc_signup() {
        const username = usernameInput.value.trim();
        const password = passwordInput.value;

        if (!username || !password) {
            alert("ID와 PW를 입력해주세요.");
            return;
        }

        signupBtn.disabled = true;   // 요청 중 중복 클릭 막기 (RF61)
        try {
            await api.post("/acc/api/signup/", { username, password });
            alert("회원가입이 완료되었습니다. 로그인 버튼을 눌러주세요.");
        } catch (error) {
            console.error("회원가입 실패:", error.response?.data || error);
            alert("회원가입 실패: " + com_get_error_message(error));
        } finally {
            signupBtn.disabled = false;
        }
    });
});