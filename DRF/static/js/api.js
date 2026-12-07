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
// - refresh_token : access 가 만료되면 새 access 를 받는 갱신권 (7일, STEP 09)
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

function getRefreshToken() {
    return localStorage.getItem(REFRESH_TOKEN_KEY);
}

function saveAccessToken(access) {
    localStorage.setItem(ACCESS_TOKEN_KEY, access);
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
// 응답 인터셉터 (JWT STEP 09) — access 만료(401) → refresh 로 새 access → 실패했던 요청 1번만 다시
// - 403(권한 부족)은 재발급하지 않음 (토큰 문제가 아님)
// - 로그인 · 재발급 요청 자체의 401 은 그대로 돌려줌 (무한 반복 방지)
// - 동시에 여러 요청이 401 이어도 재발급은 1번만 (refreshPromise 공유)
// - refresh 도 만료 · 잘못됨 → 토큰 삭제 후 로그인 칸으로 (login.js 의 renderAuth)
// ------------------------------
const TOKEN_URLS = ["/accounts/api/token/", "/accounts/api/token/refresh/"];
let refreshPromise = null;

function refreshAccessToken() {
    if (!refreshPromise) {
        // api 가 아니라 axios 로 보냄 → 이 요청은 위 인터셉터를 다시 타지 않음
        refreshPromise = axios
            .post("/accounts/api/token/refresh/", { refresh: getRefreshToken() })
            .then(function (response) {
                saveAccessToken(response.data.access);
                return response.data.access;
            })
            .finally(function () {
                refreshPromise = null;
            });
    }
    return refreshPromise;
}

api.interceptors.response.use(
    function (response) {
        return response;
    },
    async function (error) {
        const config = error.config;
        const isTokenUrl = config && TOKEN_URLS.includes(config.url);

        if (error.response?.status !== 401 || !config || config._retried || isTokenUrl || !getRefreshToken()) {
            return Promise.reject(error);
        }

        config._retried = true;   // 다시 보내는 건 1번만
        try {
            const access = await refreshAccessToken();
            config.headers["Authorization"] = `Bearer ${access}`;
            return api(config);   // 실패했던 요청 다시 보내기
        } catch (refreshError) {
            clearTokens();
            if (typeof window.renderAuth === "function") {
                window.renderAuth(false);   // 로그인 칸으로
            }
            return Promise.reject(error);
        }
    }
);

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
window.getRefreshToken = getRefreshToken;
window.clearTokens = clearTokens;