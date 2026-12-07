// ------------------------------
// 쿠키 값 읽기
// 예: getCookie("csrftoken")
// ------------------------------
function getCookie(name) {
    const cookies = document.cookie ? document.cookie.split("; ") : [];

    for (const cookie of cookies) {
        const [key, ...rest] = cookie.split("=");
        if (key === name) {
            return decodeURIComponent(rest.join("="));
        }
    }
    return null;
}

// ------------------------------
// JWT 토큰 보관 (JWT STEP 05) — localStorage (교육용 저장 방식)
// - access_token  : API 를 부를 때 내는 출입증 (10분)
// - refresh_token : access 가 만료되면 새로 받는 갱신권 (7일, STEP 09)
// ------------------------------
const ACCESS_TOKEN_KEY = "access_token";
const REFRESH_TOKEN_KEY = "refresh_token";

function saveTokens(access, refresh) {
    localStorage.setItem(ACCESS_TOKEN_KEY, access);
    localStorage.setItem(REFRESH_TOKEN_KEY, refresh);
}

function getAccessToken() {
    return localStorage.getItem(ACCESS_TOKEN_KEY);
}

function clearTokens() {
    localStorage.removeItem(ACCESS_TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
}

// ------------------------------
// 공통 axios 인스턴스
// ------------------------------
const api = axios.create({
    timeout: 10000,
});

// ------------------------------
// 요청 인터셉터 (모든 요청이 보내지기 직전에 실행)
// 1. JWT STEP 06 : access 토큰이 있으면 Authorization: Bearer <토큰> 자동 첨부
// 2. POST / PUT / PATCH / DELETE 요청에 CSRF 토큰 자동 첨부
//    (로그인 후 csrftoken 값이 바뀌기 때문에 매번 쿠키에서 새로 읽습니다)
// ------------------------------
api.interceptors.request.use(function (config) {
    const accessToken = getAccessToken();
    if (accessToken) {
        config.headers["Authorization"] = `Bearer ${accessToken}`;
    }

    const method = (config.method || "get").toLowerCase();

    if (!["get", "head", "options"].includes(method)) {
        const csrftoken = getCookie("csrftoken");
        if (csrftoken) {
            config.headers["X-CSRFToken"] = csrftoken;
        }
    }

    return config;
});

// ------------------------------
// 에러 응답에서 사람이 읽을 메시지 꺼내기
// 예: {"username": ["이미 사용 중인 아이디입니다."]} → "이미 사용 중인 아이디입니다."
// ------------------------------
function getErrorMessage(error) {
    const data = error.response?.data;

    if (!data) {
        return "서버에 연결할 수 없습니다.";
    }
    if (data.detail) {
        return data.detail;
    }

    const firstKey = Object.keys(data)[0];
    const value = data[firstKey];
    return Array.isArray(value) ? value[0] : JSON.stringify(data);
}

// ------------------------------
// 로그인 상태가 바뀌었다고 다른 JS 에 알리기
// login.js 가 보내고 → inference.js 가 받아서 ② 버튼을 켜고 끔
//                   → device.js 가 받아서 ⑥ 장치 목록을 불러옴 (isStaff 면 켜기/끄기 가능)
// ------------------------------
function notifyAuthChanged(isAuthenticated, username = "", isStaff = false) {
    document.dispatchEvent(
        new CustomEvent("auth:changed", {
            detail: { isAuthenticated, username, isStaff },
        })
    );
}

// 전역으로 사용 가능하게 등록
window.api = api;
window.getErrorMessage = getErrorMessage;
window.notifyAuthChanged = notifyAuthChanged;
window.saveTokens = saveTokens;
window.getAccessToken = getAccessToken;
window.clearTokens = clearTokens;