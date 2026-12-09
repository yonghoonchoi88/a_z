// ==============================
// 로그아웃 (JWT STEP 10)
// - 브라우저에 저장된 access · refresh 토큰을 지우고 로그인 칸으로 (api.js 의 com_clear_tokens)
// - 서버에 보낼 요청은 없음 (JWT 는 서버가 로그인 상태를 저장하지 않음)
// - 주의: 이미 복사된 토큰은 만료 전까지 유효 → access 를 10분으로 짧게 둠
//   (refresh 블랙리스트는 심화 단계)
// ==============================
document.addEventListener("DOMContentLoaded", function () {
    const logoutBtn = document.getElementById("logoutBtn");

    logoutBtn.addEventListener("click", function acc_logout() {
        com_clear_tokens();
        acc_render_auth(false);   // login.js → 로그인 칸 · ② 버튼 끄기 · ⑥ 장치 목록 비우기
    });
});