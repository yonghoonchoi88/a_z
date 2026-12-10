"""
흐름 그림(SVG) 만들기 — README 4장 · 06 README 2장 · 06 · 2-1 · 06 · 2-2 에서 씀

실행 (a_z 최상위에서) : python docs/images/pipeline/make_pipeline.py
- 표준 라이브러리만 씀 (설치할 것 없음). 결과는 이 폴더의 pipeline_*.svg
- 그림을 고칠 때는 아래 DIAGRAMS 의 상자(nodes) · 화살표(edges)만 고치고 다시 실행한다
- 격자: 레인(열) = 실행 위치(브라우저 · DRF · FastAPI · 저장소), 행 = 순서
- 색 의미 (07 공통개발규약 3-3): 레인 바탕 = 실행 위치(브라우저 보라 · Django 파랑 · FastAPI · 저장소 살구), 보라 상자 화면(JS) · 흰 상자 서버 코드 · 초록 저장소 · 빨강 점선 실패 경로
"""
import html
from pathlib import Path

PAL = {
  "ui":    ("#EFEAFF", "#8B7BE8", "#33268A"),
  "base":  ("#FFFFFF", "#94A3B8", "#1E293B"),
  "store": ("#ECFDF5", "#2FA67F", "#064E3B"),
  "err":   ("#FFF5F5", "#E5484D", "#8B1C1C"),
  "ext":   ("#FFF8EB", "#D79A2B", "#5C3B00"),
}
LANE_STYLE = {   # 레인 이름에 들어 있는 낱말 → (바탕, 테두리, 제목 글자)
    "브라우저": ("#F8F6FF", "#E4DEFA", "#4C3FA0"),
    "DRF":      ("#F2F8FF", "#D6E6FA", "#1F4E8C"),
    "":         ("#FFF8F0", "#F5E2CC", "#8A5A1F"),   # FastAPI · 저장소
}
EDGE = "#475569"; EDGE_ERR = "#E5484D"
FONT = "Pretendard, 'Noto Sans KR', 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif"
MONO = "'JetBrains Mono', Consolas, 'D2Coding', monospace"

def esc(s): return html.escape(s, quote=True)

def render(lanes, nodes, edges, title=None, legend=True, lane_w=None, row_h=78, box_w=None, box_h=58, lane_dx=None):
    lane_dx = lane_dx or [0]*len(lanes)
    lane_w = lane_w or [270]*len(lanes)
    box_w = box_w or [w-40 for w in lane_w]
    top = 44 + (26 if title else 0)
    rows = int(max(n["row"] + n.get("h", box_h)/row_h/2 - 0.5 for n in nodes.values()) + 0.999) + 1
    H = top + rows*row_h + 14 + (30 if legend else 0)
    W = sum(lane_w) + 20
    x0 = [10]
    for w in lane_w[:-1]: x0.append(x0[-1]+w)
    pos = {}
    for k,n in nodes.items():
        L = n["lane"]; bw = n.get("w", box_w[L]); bh = n.get("h", box_h)
        cx = x0[L] + lane_w[L]/2 + lane_dx[L] + n.get("dx",0); cy = top + n["row"]*row_h + row_h/2
        pos[k] = (cx, cy, bw, bh)
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="{FONT}">']
    o.append('<defs>'
             f'<marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{EDGE}"/></marker>'
             f'<marker id="e" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{EDGE_ERR}"/></marker>'
             '<filter id="s" x="-5%" y="-10%" width="110%" height="130%"><feDropShadow dx="0" dy="1" stdDeviation="1.2" flood-color="#0F172A" flood-opacity="0.10"/></filter>'
             '</defs>')
    o.append(f'<rect x="0" y="0" width="{W}" height="{H}" fill="#FFFFFF"/>')
    if title:
        o.append(f'<text x="14" y="26" font-size="16" font-weight="700" fill="#0F172A">{esc(title)}</text>')
    lt = top-34
    for i,(name) in enumerate(lanes):
        bg, line, txt = next(v for k, v in LANE_STYLE.items() if k in name)
        o.append(f'<rect x="{x0[i]+4}" y="{lt}" width="{lane_w[i]-8}" height="{H-lt-(36 if legend else 8)}" rx="10" fill="{bg}" stroke="{line}"/>')
        o.append(f'<text x="{x0[i]+lane_w[i]/2}" y="{lt+20}" text-anchor="middle" font-size="13" font-weight="700" fill="{txt}">{esc(name)}</text>')
    # edges first (under boxes)
    def side(k, s):
        cx,cy,bw,bh = pos[k]
        return {"l":(cx-bw/2,cy),"r":(cx+bw/2,cy),"t":(cx,cy-bh/2),"b":(cx,cy+bh/2)}[s]
    labels=[]
    for e in edges:
        a,b = e["from"], e["to"]
        ax,ay,_,_ = pos[a]; bx,by,_,_ = pos[b]
        sa = e.get("sa") or ("r" if bx>ax+5 else "l" if bx<ax-5 else ("b" if by>ay else "t"))
        sb = e.get("sb") or ("l" if bx>ax+5 else "r" if bx<ax-5 else ("t" if by>ay else "b"))
        p1 = side(a,sa); p2 = side(b,sb)
        oa = e.get("offa", e.get("off",0)); ob = e.get("offb", e.get("off",0))
        p1=(p1[0],p1[1]+oa) if sa in "lr" else (p1[0]+oa,p1[1])
        p2=(p2[0],p2[1]+ob) if sb in "lr" else (p2[0]+ob,p2[1])
        pts=[p1]
        if sa in "lr" and sb in "lr":
            if abs(p1[1]-p2[1])>1:
                mx = e.get("mx", (p1[0]+p2[0])/2); pts += [(mx,p1[1]),(mx,p2[1])]
        elif sa in "tb" and sb in "tb":
            if abs(p1[0]-p2[0])>1:
                my=(p1[1]+p2[1])/2; pts += [(p1[0],my),(p2[0],my)]
        elif sa in "lr" and sb in "tb": pts += [(p2[0],p1[1])]
        else: pts += [(p1[0],p2[1])]
        pts.append(p2)
        err = e.get("err",False)
        col = EDGE_ERR if err else EDGE
        d = "M"+" L".join(f"{x:.1f},{y:.1f}" for x,y in pts)
        dash = ' stroke-dasharray="5 4"' if err or e.get("dash") else ""
        both = ' marker-start="url(#a)"' if e.get("both") else ""
        o.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="1.6"{dash} marker-end="url(#{"e" if err else "a"})"{both}/>')
        if e.get("label"):
            # 라벨 위치: 가장 긴 구간의 가운데
            segs=[(pts[i],pts[i+1]) for i in range(len(pts)-1)]
            (x1,y1),(x2,y2)=segs[e["seg"]] if "seg" in e else max(segs,key=lambda s:abs(s[0][0]-s[1][0])+abs(s[0][1]-s[1][1]))
            lx,ly=(x1+x2)/2+e.get("lx",0),(y1+y2)/2+e.get("ly",0)
            labels.append((lx,ly,e["label"],col))
    for k,n in nodes.items():
        cx,cy,bw,bh = pos[k]; f,s,t = PAL[n.get("style","base")]
        shape = n.get("shape","box")
        if shape=="db":
            ry=7
            o.append(f'<path d="M{cx-bw/2},{cy-bh/2+ry} A{bw/2},{ry} 0 0 1 {cx+bw/2},{cy-bh/2+ry} L{cx+bw/2},{cy+bh/2-ry} A{bw/2},{ry} 0 0 1 {cx-bw/2},{cy+bh/2-ry} Z" fill="{f}" stroke="{s}" stroke-width="1.5" filter="url(#s)"/>')
            o.append(f'<path d="M{cx-bw/2},{cy-bh/2+ry} A{bw/2},{ry} 0 0 0 {cx+bw/2},{cy-bh/2+ry}" fill="none" stroke="{s}" stroke-width="1.5"/>')
        else:
            nd = ' stroke-dasharray="5 4"' if n.get("dash") else ""
            o.append(f'<rect x="{cx-bw/2}" y="{cy-bh/2}" width="{bw}" height="{bh}" rx="8" fill="{f}" stroke="{s}" stroke-width="1.5"{nd} filter="url(#s)"/>')
        lines=[(n["title"],True)]+[(x,False) for x in n.get("sub",[])]
        lh=17; y=cy-(len(lines)-1)*lh/2+5+(4 if shape=="db" else 0)   # 원통은 윗면 곡선만큼 글자를 내림
        for txt,bold in lines:
            txt = txt.strip("`"); fam = ""
            o.append(f'<text x="{cx}" y="{y}" text-anchor="middle" font-size="{13.5 if bold else 12.5}"{fam} font-weight="{700 if bold else 400}" fill="{t}">{esc(txt)}</text>')
            y+=lh
    def tw(s, fs): return sum((fs*0.98 if ord(ch)>0x1100 else fs*0.56) for ch in s)
    for lx,ly,txt,col in labels:
        ls=txt.split("\n"); fs=11.5; lh=14
        w=max(tw(s,fs) for s in ls)+14; h=len(ls)*lh+6
        o.append(f'<rect x="{lx-w/2:.1f}" y="{ly-h/2:.1f}" width="{w:.1f}" height="{h}" rx="{min(10,h/2)}" fill="#FFFFFF" stroke="{col}" stroke-width="1"/>')
        y=ly-(len(ls)-1)*lh/2+4
        for s in ls:
            o.append(f'<text x="{lx:.1f}" y="{y:.1f}" text-anchor="middle" font-size="{fs}" font-weight="600" fill="{col}">{esc(s)}</text>'); y+=lh
    if legend:
        used={n.get("style","base") for n in nodes.values()} | ({"err"} if any(e.get("err") for e in edges) else set())
        ly=H-16; items=[(k,v) for k,v in [("ui","화면 (JS)"),("store","저장소"),("err","실패 경로")] if k in used]
        x=14
        for st,name in items:
            f,s,t=PAL[st]
            o.append(f'<rect x="{x}" y="{ly-10}" width="16" height="12" rx="3" fill="{f}" stroke="{s}" stroke-width="1.3"/>')
            o.append(f'<text x="{x+22}" y="{ly}" font-size="12" fill="#475569">{esc(name)}</text>')
            x+=22+sum(12*0.98 if ord(ch)>0x1100 else 12*0.56 for ch in name)+24
    o.append('</svg>')
    return "\n".join(o)


# ─────────────────────────────────────────────
# 그림 5개 (06 · 2-1 의 1-1 ~ 1-5)
# ─────────────────────────────────────────────
def B(lane, row, title, *sub, style="base", **kw):
    return dict(lane=lane, row=row, title=title, sub=list(sub), style=style, **kw)

def E(a, b, label="", **kw):
    return {"from": a, "to": b, "label": label, **kw}

SCR1 = ["브라우저 · SCR-001", "Django DRF 웹 서버", "저장소"]
SCR2 = ["브라우저 · SCR-002", "Django DRF 웹 서버", "저장소"]

DIAGRAMS = {
    "pipeline_1-1_signup.svg": dict(
        lanes=SCR1,
        nodes={
            "js": B(0, 0, "③ 회원가입 클릭", "signup.js", "acc_signup()", style="ui", h=64),
            "v":  B(1, 0, "AccSignupView", "AllowAny (토큰 필요 없음)"),
            "s":  B(1, 1, "AccSignupSerializer", "아이디 중복 확인 · create_user()"),
            "t":  B(2, 1, "acc_user", "INSERT 1줄 · 비밀번호 해시", style="store", shape="db"),
            "w":  B(1, 2, "201 응답", "{id, username, message}"),
            "e":  B(0, 1, "회원가입 실패: …", "알림 (아이디 중복 · 빈칸)", style="err"),
            "r":  B(0, 2, "알림", "회원가입이 완료되었습니다", style="ui"),
        },
        edges=[
            E("js", "v", "① POST\n/acc/api/signup/"),
            E("v", "s"),
            E("s", "t", "② 저장"),
            E("s", "e", "400", err=True),
            E("s", "w"),
            E("w", "r", "③ 201"),
        ],
    ),
    "pipeline_1-2_login.svg": dict(
        lanes=["브라우저 · SCR-001", "Django DRF 웹 서버"],
        nodes={
            "js":  B(0, 0, "④ 로그인 클릭", "login.js", "acc_login() · Enter 도 같음", style="ui", h=64),
            "v":   B(1, 0, "TokenObtainPairView", "Simple JWT · acc_user 확인"),
            "tok": B(0, 1, "com_save_tokens()", "→ acc_check_login()", style="ui"),
            "me":  B(1, 1, "AccMeView", "JWTAuthentication → request.user"),
            "r":   B(0, 2, "acc_render_auth(true)", "auth:changed → ⑥ 장치 · ② 버튼", style="ui"),
            "ref": B(0, 3, "com_refresh_access_token()", "api.js · access 만료(401) 때 1번", style="ui"),
            "rv":  B(1, 3, "TokenRefreshView", "refresh → 새 access"),
            "out": B(0, 4, "로그아웃 acc_logout()", "com_clear_tokens() · 서버 요청 없음", style="ui"),
        },
        edges=[
            E("js", "v", "① POST /acc/api/token/", off=-8, ly=-22),
            E("v", "js", "401 ID · PW 틀림", err=True, off=8, ly=22),
            E("v", "tok", "② access · refresh", sa="b", sb="t", lx=-175),
            E("tok", "me", "③ GET /acc/api/me/", off=-8, ly=-22),
            E("me", "tok", "④ {id, username, is_staff}", off=8, ly=22),
            E("tok", "r", "⑤"),
            E("ref", "rv", "/acc/api/token/refresh/", off=-8, ly=-22),
            E("rv", "ref", "새 access → 요청 다시 1번", off=8, ly=22),
        ],
        lane_w=[340, 340], box_w=[240, 240], lane_dx=[-30, 30], row_h=100,
    ),
    "pipeline_1-3_inference.svg": dict(
        lanes=["브라우저 · SCR-001", "Django DRF 웹 서버", "FastAPI AI 서버 · 저장소"],
        nodes={
            "js": B(0, 0, "② AI 추론 클릭", "inference.js", "insp_run_inference()", style="ui", h=64),
            "v":  B(1, 0, "InspInferenceView", "Serializer: 이미지 · 10MB · 장치"),
            "s":  B(1, 1, "insp_run_inference()", "장치 켜짐 확인"),
            "g":  B(1, 2, "aig_analyze_image()", "원본 그대로 전송 · 8초 제한"),
            "p":  B(2, 2, "POST /predict", "YOLO11 final_best.pt"),
            "j":  B(1, 3, "_insp_judge_inference()", "불량 박스 1개 이상 = NG"),
            "w":  B(1, 4, "_insp_save_inference()", "한 트랜잭션 · 실패도 저장"),
            "t":  B(2, 4, "DB 6개 테이블", "insp_ · dash_ · media/raw/", style="store", shape="db", h=64),
            "e":  B(0, 2, "추론 실패: …", "409 · 503 (NG 와 구분)", style="err"),
            "r":  B(0, 4, "결과 표시", "insp_render_inference_result()", "배지 · 신뢰도 · 검출 목록", style="ui", h=64),
        },
        edges=[
            E("js", "v", "① POST\n/insp/api/inference/"),
            E("v", "s"),
            E("s", "g"),
            E("g", "p", "② 이미지", off=-10, ly=-14),
            E("p", "g", "③ 검출 JSON", off=10, ly=14),
            E("g", "j"),
            E("j", "w"),
            E("w", "t", "④ 저장"),
            E("w", "r", "⑤ 200\n판정 · 결과"),
            E("s", "e", "장치 꺼짐 · 409", err=True, sa="l", sb="t"),
            E("g", "e", "AI 실패 4가지\n503", err=True),
        ],
    ),
    "pipeline_1-4_images.svg": dict(
        lanes=SCR2,
        nodes={
            "js1": B(0, 0, "⑨ 조회 · ⑱ 페이지", "dash_search() · dash_go_page()", "→ dash_load_images()", style="ui", h=64),
            "lv":  B(1, 0, "DashImageListView", "RecordQuery · Pagination 15건"),
            "ls":  B(1, 1, "dash_list_images()", "최신순 · 본인 / 관리자 선택"),
            "d1":  B(2, 1, "insp_inference_attempt", "· insp_inference_result", style="store", shape="db", h=64),
            "r1":  B(0, 1, "⑪ 목록 · ⑱ 1 / N", "dash_render_pager()", style="ui"),
            "js2": B(0, 2, "⑪ 줄 클릭", "dash_select_image()", "→ dash_load_image_detail()", style="ui", h=64),
            "dv":  B(1, 2, "DashImageDetailView", "_dash_get_visible_image()"),
            "ds":  B(1, 3, "dash_get_image_detail()", "dash_get_image_stats()"),
            "d2":  B(2, 3, "insp_inference_result", "· insp_detection_box", style="store", shape="db", h=64),
            "r2":  B(0, 3, "⑬ 상세 지표", "dash_render_image_detail()", style="ui"),
            "fv":  B(1, 4, "DashImageFileView", "dash_get_image_file()"),
            "d3":  B(2, 4, "dash_lakehouse_raw", "+ media/raw/ 원본", style="store", shape="db", h=64),
            "r3":  B(0, 4, "⑫ 원본 + 박스", "dash_draw_image() · canvas", style="ui"),
        },
        edges=[
            E("js1", "lv", "① GET\n/dash/api/images/"),
            E("lv", "ls"),
            E("ls", "d1", "읽기"),
            E("ls", "r1", "② 200 목록"),
            E("js2", "dv", "③ GET /images/<id>/", off=-8, ly=-22),
            E("dv", "ds"),
            E("ds", "d2", "읽기"),
            E("ds", "r2", "④ 200 상세"),
            E("r2", "fv", "⑤ GET …/file/ (blob)", sa="b", sb="t"),
            E("fv", "d3", "파일"),
            E("fv", "r3", "⑥ 이미지", off=10, ly=14),
            E("dv", "js2", "남의 것 403 · 없음 404", err=True, off=8, ly=22),
        ],
        row_h=90,
    ),
    "pipeline_1-5_summary.svg": dict(
        lanes=SCR2,
        nodes={
            "js1": B(0, 0, "화면 열기", "dash_init() → me", "관리자면 회원 목록", style="ui", h=64),
            "uv":  B(1, 0, "AccUserListView", "IsAdminUser (일반 403)"),
            "u":   B(2, 0, "acc_user", "읽기", style="store", shape="db"),
            "r1":  B(0, 1, "⑩ 회원 선택", "dash_render_user_options()", style="ui"),
            "js2": B(0, 2, "⑨ 조회", "dash_search()", "→ dash_load_summary()", style="ui", h=64),
            "sv":  B(1, 2, "DashSummaryView", "DashRecordQuerySerializer"),
            "ss":  B(1, 3, "dash_get_summary()", "마트 2개만 읽어 KPI 계산"),
            "m":   B(2, 3, "dash_inspection_mart", "· dash_class_mart", style="store", shape="db", h=64),
            "r2":  B(0, 3, "⑭ 카드 · ⑮ 일별 · ⑯ 클래스", "dash_render_summary_cards()", "· _daily() · _classes()", style="ui", h=64),
        },
        edges=[
            E("js1", "uv", "① GET\n/acc/api/users/"),
            E("uv", "u", "읽기"),
            E("uv", "r1", "② 200 회원 목록"),
            E("js2", "sv", "③ GET /dash/api/summary/", off=-8, ly=-22),
            E("sv", "ss"),
            E("ss", "m", "읽기"),
            E("ss", "r2", "④ 200 KPI"),
            E("sv", "js2", "날짜 400 · user=all 403", err=True, off=8, ly=22),
        ],
    ),
}

# ─────────────────────────────────────────────
# 그림 6개 (README 4장 · 06 README 2장 · 06 · 2-2 의 2-1 · 2-3 · 3장 · 5장)
# ─────────────────────────────────────────────
LANE3 = ["브라우저", "Django DRF 웹 서버", "FastAPI AI 서버 · 저장소"]

DIAGRAMS.update({
    "overview_architecture.svg": dict(
        lanes=LANE3,
        nodes={
            "u":  B(0, 1, "브라우저 (일반 · 관리자)", "SCR-001 메인", "SCR-002 기록 · 분석", style="ui", h=64),
            "a":  B(0, 4, "브라우저 (관리자)", "SCR-003 /admin/", style="ui"),
            "ac": B(1, 0, "accounts", "회원 · JWT 발급 · 재발급"),
            "in": B(1, 1, "inspections", "검사 · 장치 · 검사 1회 저장"),
            "gw": B(1, 2, "ai_gateway", "AI 서버 호출 · 8초 제한"),
            "db": B(1, 3, "dashboard", "원본 · 마트 저장 · 조회"),
            "ad": B(1, 4, "Django admin", "기준 정보 관리 · 기록 보기"),
            "p":  B(2, 2, "POST /predict", "YOLO11 추론"),
            "s":  B(2, 3.5, "DB", "운영 · 원본(Bronze) · 마트", "", "media/raw/", "원본 이미지 (Git 제외)", style="store", shape="db", h=128),
        },
        edges=[
            E("u", "ac", "로그인", mx=290),
            E("u", "in", "Bearer JWT"),
            E("u", "db", "Bearer JWT", mx=290),
            E("a", "ad", "세션 로그인 (is_staff)"),
            E("in", "gw"),
            E("gw", "p", "① 이미지", off=-10, ly=-14),
            E("p", "gw", "② 검출 결과", off=10, ly=14),
            E("db", "s", "읽기 · 쓰기", seg=0),
            E("ad", "s"),
        ],
        row_h=84,
    ),
    "overview_code_flow.svg": dict(
        lanes=["브라우저 · 화면", "Django DRF 웹 서버", "FastAPI AI 서버 · 저장소"],
        nodes={
            "h":  B(0, 0, "HTML", "templates/", style="ui"),
            "j":  B(0, 1, "JS", "static/js/*.js", style="ui"),
            "a":  B(0, 2, "api.js", "Bearer 붙이기 · 401 때 재발급", style="ui"),
            "u":  B(1, 0, "urls.py", "/acc · /insp · /dash 주소"),
            "v":  B(1, 1, "views.py", "APIView · permission_classes"),
            "s":  B(1, 2, "serializers.py", "입력 검사 → 400", dx=-112, w=200),
            "sv": B(1, 2, "services.py", "검사 흐름 · 저장 · 집계", dx=112, w=200),
            "g":  B(1, 3, "ai_gateway", "AI 검사만", dx=112, w=200),
            "d":  B(2, 2, "DB", "운영 · 원본 · 마트", style="store", shape="db"),
            "p":  B(2, 3, "FastAPI /predict", "YOLO11"),
        },
        edges=[
            E("h", "j"),
            E("j", "a", both=True),
            E("a", "u", "① HTTP 요청", offa=-10, offb=0, mx=290, seg=2),
            E("u", "v"),
            E("v", "s", sa="b", sb="t"),
            E("v", "sv", sa="b", sb="t"),
            E("sv", "d", "저장 · 집계"),
            E("sv", "g"),
            E("g", "p", "이미지 → 결과"),
            E("v", "a", "② JSON 응답", sa="l", sb="r", offa=0, offb=10, mx=330, seg=0),
        ],
        lane_w=[300, 500, 280], box_w=[220, 230, 200], lane_dx=[0, 0, 0],
    ),
    "pipeline_2-1_jwt_login.svg": dict(
        lanes=["브라우저 · SCR-001", "Django DRF 웹 서버"],
        nodes={
            "a":  B(0, 0, "④ 로그인 클릭", "login.js · acc_login()", style="ui"),
            "b":  B(1, 0, "TokenObtainPairView", "POST /acc/api/token/"),
            "c":  B(0, 1, "localStorage", "access_token · refresh_token", style="ui"),
            "d":  B(0, 2, "api.js 요청 인터셉터", "Authorization: Bearer access", style="ui"),
            "e":  B(1, 2, "JWTAuthentication", "서명 · 만료 확인 → request.user"),
            "f":  B(1, 3, "permission_classes", "IsAuthenticated · IsAdminUser · 소유자"),
            "x":  B(0, 3, "403 권한 없음", "재발급하지 않음", style="err"),
            "g":  B(1, 4, "view → service", "검사 · 조회 (업무 처리)"),
            "ok": B(0, 4, "결과 표시", "200 · 201 · 409 · 503", style="ui"),
        },
        edges=[
            E("a", "b", "① ID · PW", off=-8, ly=-22),
            E("b", "a", "401 틀림 · 토큰 저장 안 함", err=True, off=8, ly=22),
            E("b", "c", "② 200 access · refresh", sa="b", sb="t", lx=-175),
            E("c", "d", "③"),
            E("d", "e", "④ 업무 API 요청", off=-8, ly=-22),
            E("e", "d", "401 토큰 없음 · 만료 → 재발급 (2-2)", err=True, off=8, ly=22),
            E("e", "f", "통과"),
            E("f", "x", "403", err=True),
            E("f", "g", "통과"),
            E("g", "ok", "⑤ 응답"),
        ],
        lane_w=[340, 360], box_w=[240, 260], lane_dx=[-30, 30], row_h=92,
    ),
    "pipeline_2-3_jwt_logout.svg": dict(
        lanes=["브라우저 · SCR-001", "Django DRF 웹 서버"],
        nodes={
            "a": B(0, 0, "로그아웃 클릭", "logout.js · acc_logout()", style="ui"),
            "b": B(0, 1, "com_clear_tokens()", "access_token · refresh_token 삭제", style="ui"),
            "c": B(0, 2, "로그인 칸으로", "acc_render_auth(false)", style="ui"),
            "n": B(1, 0, "서버 요청 없음", "브라우저 안에서만 끝남", dash=True),
            "d": B(0, 3, "그 뒤 업무 API 요청", "Bearer 없음", style="ui"),
            "e": B(1, 3, "JWTAuthentication", "토큰 없음"),
        },
        edges=[
            E("a", "b"),
            E("b", "c"),
            E("c", "d"),
            E("d", "e", "요청", off=-8, ly=-22),
            E("e", "d", "401", err=True, off=8, ly=22),
        ],
        lane_w=[340, 340], box_w=[240, 240], lane_dx=[-30, 30],
    ),
    "pipeline_3_data_overview.svg": dict(
        lanes=["브라우저 · 입력", "Django DRF 웹 서버", "FastAPI AI 서버 · 저장소"],
        nodes={
            "web": B(0, 0, "웹 업로드", "화면 ⑤ 불러오기 → ② AI 추론", style="ui"),
            "cam": B(0, 1, "컨베이어 카메라", "(나중 · F-16)", dash=True),
            "api": B(1, 0, "추론 API", "POST /insp/api/inference/"),
            "run": B(1, 1, "insp_run_inference()", "장치 확인 · AI 호출 · 판정"),
            "svc": B(1, 2, "_insp_save_inference()", "한 트랜잭션 (5장)"),
            "ai":  B(2, 1, "POST /predict", "YOLO11", dx=-30),
            "sil": B(2, 2, "운영 DB (Silver 역할)", "추론 시도 · 추론 결과 · 상세 결과", style="store", shape="db", dx=-110, w=210, h=66),
            "raw": B(2, 3, "Bronze 원본 행", "dash_save_raw()", "위치 · 해시 · 업로드 정보", style="store", shape="db", dx=-110, w=210, h=76),
            "fil": B(2, 3, "media/raw/", "이미지 파일 한 벌", style="store", shape="db", dx=125, w=170, h=66),
            "mrt": B(2, 4, "Mart", "dash_build_mart()", "검사 마트 · 클래스별 마트", style="store", shape="db", dx=-110, w=210, h=76),
            "sum": B(1, 5, "기간 분석 API = Gold", "GET /dash/api/summary/", "조회할 때 GROUP BY", h=64),
            "lst": B(1, 6, "이미지 조회 API", "GET /dash/api/images/ …", "목록 · 상세 · 파일", h=64),
            "s1":  B(0, 5, "⑭ 카드 · ⑮ 일별 · ⑯ 클래스", "F-13 · F-14 · F-15", style="ui"),
            "s2":  B(0, 6, "⑪ 목록 · ⑬ 상세 · ⑫ 원본", "F-09 · F-10 · F-22", style="ui"),
        },
        edges=[
            E("web", "api", off=-8),
            E("cam", "api", "", dash=True, sb="l", offa=0, offb=14, mx=290),
            E("api", "run"),
            E("run", "ai", "ai_gateway · 이미지", off=-10, ly=-14),
            E("ai", "run", "검출 결과 JSON", off=10, ly=14),
            E("run", "svc"),
            E("svc", "sil", "저장"),
            E("svc", "raw", mx=650),
            E("svc", "mrt", mx=650),
            E("raw", "fil", "object_uri"),
            E("mrt", "sum", "마트 2개만 읽기", sa="r", sb="r", mx=1000),
            E("sil", "lst", "운영 DB + 원본 읽기", sa="r", sb="r", mx=1130, off=0),
            E("raw", "lst", "", sa="r", sb="r", mx=1130),
            E("sum", "s1", "200"),
            E("lst", "s2", "200"),
        ],
        lane_w=[300, 320, 520], box_w=[230, 240, 210], lane_dx=[0, 0, 0], row_h=86,
    ),
    "pipeline_5_save_order.svg": dict(
        lanes=["Django DRF · _insp_save_inference() 한 트랜잭션", "저장소"],
        nodes={
            "t0": B(0, 0, "트랜잭션 시작", "transaction.atomic()"),
            "t1": B(0, 1, "① 추론 시도", "장치 상태 · 모델 · 요청 시각"),
            "t2": B(0, 2, "② 원본 (Bronze)", "dash_save_raw()"),
            "t3": B(0, 3, "AI 결과 있음?", "실패 검사는 ③ 건너뜀"),
            "t4": B(0, 4, "③ 추론 결과 + 상세 결과", "박스 N개"),
            "t5": B(0, 5, "④ 검사 마트", "dash_build_mart()"),
            "t6": B(0, 6, "⑤ 클래스별 마트", "dash_build_class_mart() · 박스 없으면 0줄"),
            "t7": B(0, 7, "커밋", "하나라도 실패하면 전부 되돌림"),
            "d1": B(1, 1, "insp_inference_attempt", "1줄", style="store", shape="db"),
            "d2": B(1, 2, "media/raw/ 파일 1벌", "+ dash_lakehouse_raw 1줄", style="store", shape="db"),
            "d4": B(1, 4, "insp_inference_result 1줄", "+ insp_detection_box N줄", style="store", shape="db"),
            "d5": B(1, 5, "dash_inspection_mart", "1줄", style="store", shape="db"),
            "d6": B(1, 6, "dash_class_mart", "클래스 종류 수만큼", style="store", shape="db"),
        },
        edges=[
            E("t0", "t1"), E("t1", "t2"), E("t2", "t3"),
            E("t3", "t4", "예"),
            E("t3", "t5", "아니오", sa="l", sb="l", mx=58),
            E("t4", "t5"), E("t5", "t6"), E("t6", "t7"),
            E("t1", "d1"), E("t2", "d2"), E("t4", "d4"), E("t5", "d5"), E("t6", "d6"),
        ],
        lane_w=[440, 320], box_w=[290, 240], lane_dx=[40, 0], row_h=72, box_h=56,
    ),
})


if __name__ == "__main__":
    here = Path(__file__).parent
    for name, d in DIAGRAMS.items():
        d = dict(d)
        d.setdefault("lane_w", [340, 300, 290][:len(d["lanes"])])
        d.setdefault("box_w", [210, 220, 200][:len(d["lanes"])])
        d.setdefault("lane_dx", [-50, 0, 28][:len(d["lanes"])])
        (here / name).write_text(render(d.pop("lanes"), d.pop("nodes"), d.pop("edges"), **d), encoding="utf-8")
        print("만듦:", name)
