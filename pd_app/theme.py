"""전역 테마: CSS + 정적 에셋 + 몇 가지 단방향 JS. 소유: WP5.

**모든 CSS 는 이 파일 단독 소유** (PLAN §6). 다른 WP 는 `st.markdown("<style>")` 를
호출하지 말고 클래스 훅만 요청할 것.

- 폰트는 base64 로 인라인하지 않고 `static/` 정적 서빙을 쓴다 (PLAN §7).
- 화면은 흰 바탕에 얇은 회색 선과 강조색 하나만 쓴다. 배경 사진은 머리글 뒤에만 옅게 깔고, 유리 효과와
  상자는 쓰지 않는다.

`install()` 은 멱등하므로 app.py(WP9)와 layout 양쪽에서 불려도 안전하다.
"""

from __future__ import annotations

import base64
import hashlib
from functools import lru_cache
from pathlib import Path

import streamlit as st

from pd_app.constants import ACCENT

APP_DIR = Path(__file__).resolve().parent.parent

# Streamlit 정적 서빙 경로 (앱 루트 기준 상대 URL). base64 인라인 금지.
_STATIC = "app/static"

_LOGO_FILE = APP_DIR / "static" / "logo.png"

# 번들 폰트: CDN(@import) 의존을 끊고 static/fonts/ 에서 직접 서빙한다. 오프라인·배포
# 환경 어디서든 동일하게 렌더된다. Myriad Pro 는 OTF 원본, Pretendard 는 웹 최적 woff2.
# 파일이 없으면 @font-face 를 생략 -> font stack 의 다음 폰트로 자연 폴백.
_FONTS_URL = f"{_STATIC}/fonts"
_FONTS_DIR = APP_DIR / "static" / "fonts"

# Myriad Pro: 표준 너비(standard width)의 정체·이탤릭 5굵기. 너비 변형
# (Cond/SemiCn/SemiExt)은 CSS 로 선택할 수단(font-stretch)이 없어 제외한다 —
# 같은 'Myriad Pro' 이름에 함께 넣으면 일반 굵기 자리에 압축체가 물릴 수 있다.
# (weight, style, 파일, local() 이름)
_MYRIAD_FACES = [
    (300, "normal", "MyriadPro-Light.otf",      "Myriad Pro Light"),
    (400, "normal", "MyriadPro-Regular.otf",    "Myriad Pro"),
    (600, "normal", "MyriadPro-Semibold.otf",   "Myriad Pro Semibold"),
    (700, "normal", "MyriadPro-Bold.otf",       "Myriad Pro Bold"),
    (900, "normal", "MyriadPro-Black.otf",      "Myriad Pro Black"),
    (300, "italic", "MyriadPro-LightIt.otf",    "Myriad Pro Light Italic"),
    (400, "italic", "MyriadPro-It.otf",         "Myriad Pro Italic"),
    (600, "italic", "MyriadPro-SemiboldIt.otf", "Myriad Pro Semibold Italic"),
    (700, "italic", "MyriadPro-BoldIt.otf",     "Myriad Pro Bold Italic"),
    (900, "italic", "MyriadPro-BlackIt.otf",    "Myriad Pro Black Italic"),
]
_PRETENDARD_WEIGHTS = {400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold"}

_font_faces: list[str] = []
for _wght, _style, _file, _local in _MYRIAD_FACES:
    if (_FONTS_DIR / _file).exists():
        _font_faces.append(
            f"@font-face{{font-family:'Myriad Pro';font-weight:{_wght};"
            f"font-style:{_style};font-display:swap;"
            f"src:local('{_local}'),url('{_FONTS_URL}/{_file}') format('opentype');}}"
        )
for _wght, _name in _PRETENDARD_WEIGHTS.items():
    if (_FONTS_DIR / f"Pretendard-{_name}.woff2").exists():
        _font_faces.append(
            f"@font-face{{font-family:'Pretendard';font-weight:{_wght};font-display:swap;"
            f"src:local('Pretendard {_name}'),url('{_FONTS_URL}/Pretendard-{_name}.woff2') format('woff2');}}"
        )
_FONT_FACES = "\n".join(_font_faces)


def _header_bg() -> str:
    """머리글 배경의 CSS url(). liquid_bg.jpg 를 잘라 줄인 약 10KB 사본을 인라인한다
    (Streamlit Cloud 의 정적 서빙이 jpg 에 500 을 준 적이 있어 URL 로 두지 않는다)."""
    f = APP_DIR / "static" / "header_bg.jpg"
    if not f.exists():
        return "linear-gradient(#fdf0ec, #ffffff)"
    return "url(data:image/jpeg;base64," + base64.b64encode(f.read_bytes()).decode() + ")"


_HEADER_BG = _header_bg()


@lru_cache(maxsize=1)
def logo_url() -> str | None:
    """헤더 로고(data URL). 에셋이 없으면 None (레이아웃이 로고를 생략한다).

    로고만은 인라인한다. 5KB 라 부담이 없고, Streamlit Cloud 의 정적 서빙이
    png/jpg/woff2 에 500 을 돌려주는 경우가 있었다 (2026-12-29 배포본에서 확인).
    """
    if not _LOGO_FILE.exists():
        return None
    return "data:image/png;base64," + base64.b64encode(_LOGO_FILE.read_bytes()).decode()


# ===========================================================================
# CSS
# ===========================================================================
_CSS = f"""
<style>
{_FONT_FACES}

html, body, [class*="css"], .stApp, button, input, textarea, select {{
    font-family: 'Myriad Pro', 'Pretendard', 'Nanum Gothic', -apple-system, sans-serif !important;
}}

/* 색은 흰 바탕 + 회색 선 + 강조색 하나. 상자 대신 여백과 얇은 선으로 구획한다.
   (Raman Mapping Studio · FETs Studio 와 같은 규칙) */
/* 배경: 위쪽 머리글 뒤에만 옅게 깔고 아래로 갈수록 흰색이 된다 */
.stApp {{
    background:
        linear-gradient(180deg, rgba(255,255,255,0.42) 0, rgba(255,255,255,0.72) 90px, #ffffff 180px),
        {_HEADER_BG} top center / 100% 180px no-repeat, #ffffff; color: #1a1a1a;
}}
[data-testid="stHeader"], [data-testid="stToolbar"] {{ background: transparent !important; }}

.main .block-container, [data-testid="stAppViewContainer"] .block-container {{
    max-width: 1560px !important;
    margin: 0 auto;
    padding: 2.4rem 2.5rem 2rem !important;
}}
[data-testid="stAppViewContainer"] [data-testid="stVerticalBlock"] {{ gap: 0.5rem; }}

/* ---------------- 머리글: 로고 + 이름 한 줄 ---------------- */
.app-head {{ display: flex; align-items: center; gap: 10px; }}
.app-head img {{ height: 28px; width: auto; }}
.app-head b {{ font-size: 1.25rem; font-weight: 700; color: #1a1a1a;
               letter-spacing: -0.3px; white-space: nowrap; }}

.st-key-pd_filebar {{ border-bottom: 1px solid #ebe6e3; padding-bottom: 12px; margin-bottom: 6px; }}

/* ---------------- 좌: 편집 영역 ----------------
   탭이 길어져도 그래프가 화면에 남도록 이 칸만 따로 스크롤한다. 최소 높이는
   그래프 높이(--pd-panel-h, panel_height() 가 주입)에 맞춘다. */
.st-key-pd_edit_panel {{
    max-height: max(var(--pd-panel-h, 520px), calc(100vh - 170px));
    overflow-y: auto; overflow-x: hidden;
    padding-right: 14px;
    scrollbar-width: thin; scrollbar-color: #ddd6d2 transparent;
}}

/* 탭: 선택한 것만 강조색 */
.stTabs [data-baseweb="tab-list"] {{ gap: 18px; }}
.stTabs [data-baseweb="tab"] {{ background: transparent !important; padding: 6px 0; color: #7a716c; }}
.stTabs [aria-selected="true"] {{ color: {ACCENT} !important; }}

/* ---------------- 우: 그래프 ----------------
   ⚠️ CSS transform: scale() 로 줄이지 말 것. plotly.js 가 자기 크기를 축소된 rect 로
   오측정해 X축 눈금 라벨이 겹친다. 축소는 figure 의 px_scale 이 담당한다. */
.st-key-pd_graph_stage {{ overflow-x: auto; }}
.st-key-pd_graph_stage .js-plotly-plot {{ background: #FFFFFF; }}
.st-key-pd_scale_row {{ color: #7a716c; }}

/* 접는 메뉴: 테두리 없이 얇은 선 하나 */
[data-testid="stExpander"] details {{ border: 0; border-top: 1px solid #ebe6e3; border-radius: 0; }}
[data-testid="stExpander"] summary {{ padding: 0.7rem 0; font-weight: 600; background: transparent; }}
[data-testid="stExpanderDetails"] {{ padding: 0 0 1rem; }}

/* 사용 설명서 단추 */
.st-key-pd_help_btn button {{ background: #fdece6; color: #c53a17; border: 1px solid #f9d3c6; font-weight: 600; white-space: nowrap; }}

/* 버튼 */
.stButton > button:hover, .stDownloadButton > button:hover {{ border-color: {ACCENT}; color: {ACCENT}; }}
.stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {{
    background: linear-gradient(135deg, {ACCENT}, #f68b21); border: 0; color: #fff;
}}
.stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover {{ color: #fff; }}

/* 마크업 안내문: 작고 흐린 회색으로 조용하게 */
.mk-help {{
    display: block; font-size: 0.78rem; color: #8a8a8f;
    line-height: 1.5; margin: 2px 0 8px;
}}
.mk-help code {{
    background: rgba(237,84,43,0.08); color: #a85a42;
    padding: 0 3px; border-radius: 4px;
}}

/* color_picker 스와치 — 30px 정사각형 + 좌측 정렬 */
[data-testid="stColorPickerBlock"] {{
    width: 30px !important;
    height: 30px !important;
    min-width: 30px !important;
    min-height: 30px !important;
    aspect-ratio: 1 / 1 !important;
    border-radius: 6px !important;
}}
[data-testid="stColorPicker"] {{
    display: flex;
    align-items: center;
    justify-content: flex-start;
}}
/* 컬러 피커 내부 컨테이너의 불필요한 높이/여백 제거 */
[data-testid="stColorPicker"] > div {{
    min-height: 30px !important;
    padding: 0 !important;
}}

/* 트레이스 행 "표시" 체크박스: 숨은 마진 제거 및 강제 중앙 정렬 */
[data-testid="stCheckbox"] {{ 
    display: flex; align-items: center; 
    min-height: 38px !important; /* 옆에 있는 selectbox 높이(38px)에 완벽 동기화 */
    margin: 0 !important; padding: 0 !important;
}}
[data-testid="stCheckbox"] label {{ 
    display: flex !important; align-items: center !important; 
    min-height: 38px !important; margin: 0 !important; padding: 0 !important;
}}
/* 체크박스 네모 상자 위쪽에 Streamlit이 몰래 넣는 마진 제거 */
[data-testid="stCheckbox"] label > div:first-child {{
    margin-top: 0 !important;
}}

</style>
"""


# 창 닫기·새로고침 이탈 경고. 세션 상태(업로드 파일·서식·프리셋)는 새로고침하면
# 사라지므로 실수로 날리는 걸 막는다.
#
# - 리스너는 **한 번만** 붙이고, 켜고 끄기는 window.__pdGuard 플래그로 한다.
#   매 rerun 마다 addEventListener 를 다시 부르면 핸들러가 쌓인다.
# - Streamlit 의 rerun 은 websocket 통신이라 페이지 unload 가 아니다 → 안 걸린다.
# - 경고 문구는 브라우저가 자체 문구로 대체한다(사양). 커스텀 메시지 지정 불가.
_UNLOAD_GUARD_JS = """
<script>
(function () {
  window.__pdGuard = %s;
  if (!window.__pdGuardBound) {
    window.__pdGuardBound = true;
    window.addEventListener('beforeunload', function (e) {
      if (!window.__pdGuard) return;
      e.preventDefault();
      e.returnValue = '';   // 크롬/사파리 호환용
      return '';
    });
  }
})();
</script>
"""


def unload_guard(enabled: bool) -> None:
    """창 닫기·새로고침 시 확인창을 띄운다. 올린 파일이 없으면 끈다.

    매 run 호출해도 안전하다 (리스너는 최초 1회만 등록, 이후엔 플래그만 갱신).
    """
    st.html(_UNLOAD_GUARD_JS % ("true" if enabled else "false"),
            unsafe_allow_javascript=True)


# 원본 보기 — 버튼을 **누르고 있는 동안만** 보정 전 그래프를 겹쳐 보여준다.
#
# Streamlit 버튼은 누를 때마다 rerun(서버 왕복)이라 "누르고 있기" 에 못 쓴다. 그래서
# 원본 figure 를 미리 차트 위에 투명 오버레이로 깔아 두고, mousedown/up 에 불투명도만
# 바꾼다 — 서버 왕복이 없어 즉시 전환된다.
#
# V2(PLAN §0): st.html(unsafe_allow_javascript=True) 는 **메인 문서에서** 실행되고
# window.Plotly 도 노출되므로 iframe 우회가 필요 없다.
_PEEK_JS = """
<button id="pd-peek-btn" type="button" title="누르고 있는 동안 보정 전 원본이 보입니다">원본 보기</button>
<script>
(function () {
  var doc = document;
  var btn = doc.getElementById('pd-peek-btn');
  if (!btn) return;
  // 내용 폭에 맞춘 작은 버튼 (width:100% 면 컬럼 전체를 쓸데없이 차지한다)
  btn.style.cssText = 'display:inline-block;width:auto;height:26px;padding:0 9px;margin:0;'
    + 'border-radius:.4rem;cursor:pointer;white-space:nowrap;line-height:24px;'
    + 'border:1px solid rgba(49,51,63,.2);background:#fff;color:rgb(49,51,63);'
    + 'font-size:12px;user-select:none;-webkit-user-select:none;touch-action:none;'
    + "font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;";

  var fig = __PD_RAW_FIG__;
  var SIG = '__PD_RAW_SIG__';
  var LABEL = '원본 보기';

  // 오버레이를 '필요할 때 보장' 한다. 그냥 한 번 만들어 두면 죽는 경우가 있다:
  //   · 원본 figure 는 보정 설정과 **무관**하므로, 보정을 바꿔도 주입 HTML 이 그대로다
  //     → Streamlit(React)이 이 블록의 effect 를 다시 돌리지 않는다. 그 사이 차트 DOM 은
  //       새로 그려져, 옛 차트에 붙어 있던 오버레이가 고아가 된다.
  //   · 스크립트 실행 시점에 차트가 아직 배치 전이면 크기가 0 이다.
  // 그래서 만들어 두되, 누를 때마다 '지금 차트에 제대로 붙어 있는지' 확인하고
  // 아니면 그 자리에서 다시 만든다.
  function ensure() {
    var host = doc.querySelector('[data-testid="stPlotlyChart"]');
    if (!host || typeof Plotly === 'undefined') return null;
    var w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return null;

    var ov = doc.getElementById('pd-peek-overlay');
    // ov.data 확인이 핵심: 차트 컨테이너가 cloneNode 로 복제되면 오버레이도 같이 복사돼
    // 겉보기 조건은 다 통과하지만 Plotly 상태가 없는 껍데기다. 그런 건 다시 그린다.
    if (ov && host.contains(ov) && ov.data && ov.dataset.pdSig === SIG
        && ov.dataset.pdW === String(w) && ov.dataset.pdH === String(h)) {
      return ov;                       // 그대로 재사용 (다시 그리지 않는다)
    }
    if (ov) { try { Plotly.purge(ov); } catch (e) {} ov.remove(); }
    var ob = doc.querySelector('.pd-peek-badge');
    if (ob) ob.remove();

    host.style.position = 'relative';
    ov = doc.createElement('div');
    ov.id = 'pd-peek-overlay';
    ov.dataset.pdSig = SIG; ov.dataset.pdW = String(w); ov.dataset.pdH = String(h);
    // display:none 이면 Plotly 가 크기를 0 으로 잡는다 → 보이되 투명하게 두고
    // pointer-events:none 으로 아래 차트의 hover 를 막지 않는다.
    ov.style.cssText = 'position:absolute;left:0;top:0;opacity:0;pointer-events:none;'
      + 'z-index:5;background:#fff;transition:opacity .06s linear;';
    ov.style.width = w + 'px';
    ov.style.height = h + 'px';
    host.appendChild(ov);
    Plotly.newPlot(ov, fig.data, fig.layout,
                   {staticPlot: true, displayModeBar: false, responsive: false});

    // 보정량이 작으면 곡선만 봐서는 바뀐 줄 모른다 → 배지로 상태를 분명히 한다.
    var badge = doc.createElement('div');
    badge.className = 'pd-peek-badge';
    badge.textContent = '원본 (보정 전)';
    badge.style.cssText = 'position:absolute;left:8px;top:8px;z-index:6;padding:2px 8px;'
      + 'border-radius:10px;background:#ed542b;color:#fff;font-size:11px;font-weight:600;'
      + 'pointer-events:none;opacity:0;transition:opacity .06s linear;';
    host.appendChild(badge);
    return ov;
  }

  function show(on) {
    var ov = on ? ensure() : doc.getElementById('pd-peek-overlay');
    var badge = doc.querySelector('.pd-peek-badge');
    if (ov) ov.style.opacity = on ? '1' : '0';
    if (badge) badge.style.opacity = on ? '1' : '0';
    btn.textContent = on ? (ov ? '원본 표시 중' : '원본을 불러오지 못했습니다') : LABEL;
    btn.style.borderColor = on ? '#ed542b' : 'rgba(49,51,63,.2)';
    btn.style.color = on ? '#ed542b' : 'rgb(49,51,63)';
  }

  var onDown = function (e) { if (e) e.preventDefault(); show(true); };
  var onUp = function () { show(false); };
  btn.addEventListener('mousedown', onDown);
  btn.addEventListener('touchstart', onDown, {passive: false});
  btn.addEventListener('mouseleave', onUp);
  // 버튼 밖에서 손을 떼도 반드시 돌아오게 한다.
  window.addEventListener('mouseup', onUp);
  window.addEventListener('touchend', onUp);
  window.addEventListener('touchcancel', onUp);
  window.addEventListener('blur', onUp);

  // 첫 누름이 즉시 반응하도록 미리 만들어 둔다 (실패해도 누를 때 다시 시도한다).
  var tries = 0;
  (function warm() {
    if (ensure()) return;
    if (++tries < 40) requestAnimationFrame(warm);
  })();
})();
</script>
"""


def raw_peek(fig_json: str) -> None:
    """차트 위에 원본 figure 오버레이 + '누르고 있기' 버튼을 설치한다.

    `fig_json` 은 `figure.build_figure(..., raw=True).to_json()` 결과여야 한다.
    보정이 하나도 안 켜져 있으면 비교할 게 없으므로 호출하지 않는 것이 맞다.

    figure 가 바뀌었는지 판별할 서명을 함께 넘긴다 — 오버레이에 심어 두고, 누를 때
    현재 figure 와 다르면 다시 그린다.
    """
    sig = hashlib.sha1(fig_json.encode("utf-8")).hexdigest()[:12]
    st.html(_PEEK_JS.replace("__PD_RAW_FIG__", fig_json).replace("__PD_RAW_SIG__", sig),
            unsafe_allow_javascript=True)


def panel_height(px: int) -> None:
    """좌측 편집 패널 높이를 그래프 높이에 맞춘다 (px_scale 렌더로 그래프 높이는
    파이썬이 이미 알고 있다). 측정 ResizeObserver 없이 CSS 변수만 한 줄 주입한다 —
    단방향이라 rerun 도 busy 루프도 없다.
    """
    st.html(f"<style>:root {{ --pd-panel-h: {int(px)}px; }}</style>")


def install() -> None:
    """전역 CSS 설치. 뷰포트를 관측하는 JS 는 쓰지 않는다 — 그래프 축소는 figure 의
    px_scale 이, 편집 영역 높이는 panel_height() 가 단방향으로 정한다.
    사용 설명서는 layout.show_manual() 하나뿐이다."""
    st.markdown(_CSS, unsafe_allow_html=True)
