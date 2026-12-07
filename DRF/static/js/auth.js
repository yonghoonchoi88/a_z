// ==============================
// 로그아웃 (세션 방식 · JWT STEP 10 에서 logout.js 로 옮기고 이 파일은 삭제)
// - 로그인 · 로그인 상태 확인 · 화면 바꾸기는 login.js 로 옮김 (JWT STEP 05 · 06)
// ==============================
document.addEventListener("DOMContentLoaded", function () {
    const logoutBtn = document.getElementById("logoutBtn");

    // ------------------------------
    // 로그아웃
    // POST /accounts/api/logout/
    // ------------------------------
    logoutBtn.addEventListener("click", async function () {
        try {
            await api.post("/accounts/api/logout/");
        } catch (error) {
            console.error("로그아웃 실패:", error.response?.data || error);
        }
        renderAuth(false);   // login.js
    });
});