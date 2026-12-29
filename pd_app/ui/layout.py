"""앱 레이아웃. 소유: WP5 / 배선: WP9.

`render_app()` 은 `app.py` 가 부르는 **유일한 진입점**이다 (PLAN §5.2 배치).
"""

from __future__ import annotations

import hashlib
from types import SimpleNamespace

import streamlit as st

from pd_app import figure, parsing, postproc, state, theme
from pd_app.ui import (
    panel_axes,
    panel_inset,
    panel_presets,
    panel_style,
    panel_traces,
    summary,
    toolbar,
)


@st.dialog("사용 설명서", width="large")
def show_manual() -> None:
    """사용 설명서 (우하단 ? 단추)."""
    st.markdown("""
    ### 1. 기본 사용 흐름
    1. 오른쪽 위 [파일 추가]를 눌러 Keithley 결과 파일(`.xls`, `.xlsx`)을 업로드합니다.
    2. 왼쪽 탭에서 **트레이스 서식, 축 범위, 스케일, 인셋 레전드** 등을 편집합니다.
    3. 결과는 오른쪽 그래프에 바로 반영됩니다. 여러 파일을 올렸다면 제목 아래에서 파일을 바꿔 가며 봅니다.
    
    ### 2. 파일 이름 작성 규칙
    * **작성 형식**: `(샘플명) [측정순서].xlsx` (예: `(Device_A) [d138].xlsx`)
    * **규칙 핵심**:
      * **소괄호 `(...)` 안의 글자**가 샘플 이름이 되어, 그래프 **우측 하단 샘플 이름 인셋에 자동으로 표시**됩니다.
      * **대괄호 `[...]` 안의 코드**가 측정 순서(파장)이며, 코드 글자 수가 엑셀 데이터 시트 개수와 **1:1로 정확히 일치**해야 합니다.
      * 소괄호 `()`와 대괄호 `[]` 밖의 문구(날짜·메모 등)는 무시됩니다.

    [대괄호 안의 코드별 파장 매핑 목록]
    * `d` : Dark (암전류)
    * `1` : 365 nm  |  `2` : 405 nm  |  `3` : 470 nm  |  `4` : 530 nm
    * `5` : 625 nm  |  `6` : 740 nm  |  `7` : 850 nm  |  `8` : 940 nm

    *예시: 샘플명이 DeviceA 이고, 암전류(d) 후 365nm(1), 470nm(3), 940nm(8)를 순서대로 측정하여 총 4개의 시트가 있는 경우*
    → **`(DeviceA) [d138].xlsx`**

    ### 3. 마크업 텍스트 서식 가이드
    축 제목이나 인셋 레이블 입력란에는 아래와 같은 리치 마크업 문법을 지원합니다.
    * **텍스트 굵게**: `**텍스트**`
    * **기울임꼴**: `*텍스트*`
    * **위첨자**: `^{텍스트}` (예: `cm^{2}` → cm²)
    * **아래첨자**: `_{텍스트}` (예: `V_{OP}` → V_OP)
    * **글자 색상**: `{#원하는Hex색상|텍스트}` (예: `{#FF0000|적색}`)

    ### 4. 데이터 내보내기
    * **개별 파일**: 왼쪽 [내보내기] 탭에서 저장합니다.
      * **엑셀 (.xlsx)** — Origin 에서 바로 열어 편집할 수 있는 형식. 트레이스마다 V/I 열 쌍이라 Origin 에서 X/Y 지정이 바로 됩니다. 시트 구성:
        * `Raw (원본)` — 측정 원본 그대로. 보정 전혀 없고 **전류 부호도 유지**
        * `Processed (보정본)` — 이어붙이기·스무딩 적용, 전 트레이스. **Origin 에서 다시 그릴 땐 보통 이걸 씁니다**
        * `Plot (화면 그대로)` — 앱 화면 그대로. `Processed` 와 **딱 두 가지만** 다릅니다 → ① Dark 0V 영점 보정을 켰으면 그만큼 뺀 값 ② 숨긴 트레이스 제외. 둘 다 아니면 `Processed` 와 완전히 같습니다
        * 각 시트가 무엇인지는 `Info` 시트 맨 위 [시트 안내] 에도 적혀 있습니다
        * X 축이 같은 트레이스는 **X 열 하나를 공유**합니다 — Origin 에서 X 를 한 번만 지정하면 됩니다.
        * 전류는 Origin 로그축에 바로 올릴 수 있게 **절댓값이 기본**입니다. 부호가 필요하면 `Raw` 시트를 쓰거나 [내보내기] 탭에서 끄세요.
        * `Metrics` — 성능지표 + 붙여넣기 블록 · `Info` — 측정 조건·후처리 설정
      * **CSV** — 요약·지표 리포트.
      * **PNG·JPG** — 출판용 고해상도(10×8인치, 300 dpi 상당).
    * **여러 파일 한 번에**: 파일을 2개 이상 올리면 [내보내기] 탭 아래쪽에 **일괄 내보내기**가 나타납니다. 성능지표 CSV(전체 통합 1개)·PNG·JPG를 받을 수 있습니다. 이미지는 **파일마다 개별 저장**되며, 브라우저가 다중 다운로드 허용을 물으면 **허용**하세요.
    * 성능지표 입력(동작전압·면적·조도)은 그래프 아래 [성능 지표] 패널에서 합니다.

    ### 4-1. 암전류가 0V 에서 끊길 때 — [서식] ▸ [보정]
    암전류를 `0→-1V` / `0→+1V` 로 나눠 재면 두 스윕의 영점이 달라 0V 에서 단차·꺾임이 생깁니다. [분할 측정 이어붙이기] 를 켜고 방식을 고르세요.
    * **자연스럽게 잇기** (기본) — 0V 기준 **좌·우 구간을 따로 정해** 그 안을 3차 곡선으로 다시 그립니다. 값과 기울기가 모두 이어지고, **구간 밖은 손대지 않아 골짜기가 제자리에 남습니다.**
    * **영점 정렬** — 조각마다 자기 0V 값을 빼 골짜기를 0V 에 세웁니다.
    * **평행이동 · 블렌드** — 조각을 통째로 옮기므로 골짜기도 함께 밀립니다.
    * 노이즈가 심하면 같은 탭의 **스무딩**(Savitzky-Golay 권장)을 함께 쓰세요.
    * ※ 이 보정들은 **그래프 표시 전용**입니다. 성능지표(R·D\\*)는 언제나 원본으로 계산되고, 원본은 엑셀 `Raw` 시트에 그대로 남습니다.

    ### 5. 프리셋(그래프 서식) 저장 — '앱에 저장' vs '파일로 내보내기'
    편집한 서식(색·축·인셋·폰트 등)을 프리셋으로 재사용할 수 있습니다. [포맷] 탭에서:
    * [앱에 저장 (임시)]: 현재 서식을 이 브라우저 세션의 프리셋 목록에 담습니다. 바로 다른 파일에 적용할 때 편리하지만, **새로고침하거나 창을 닫으면 사라집니다.**
    * [파일로 내보내기]: 프리셋을 내 컴퓨터에 `.json` 파일로 **영구 저장**합니다. 다음에 [프리셋 불러오기]에서 그 파일을 올리면 서식을 그대로 복원할 수 있습니다. **오래 보관하려면 이 방법을 쓰세요.**
    * 목록의 프리셋은 [현재 파일에 적용] 또는 [모든 파일에 적용]으로 그래프에 반영합니다.

    ### 6. 확인할 점
    * **Range I 가 다르다는 경고**: 트레이스마다 전류 레인지가 다르면 노이즈 바닥과 분해능이 달라 곡선을 나란히 비교하기 어렵습니다. 의도한 값인지 확인하세요.
    * **Range I 가 N/A**: Settings 블록 이름을 데이터 시트와 맞추지 못한 경우입니다. 순서로 추측하지 않고 비워 둡니다.
    * **로그 축에서 빠진 점**: 0 은 로그 축에 그릴 수 없어 제외하고, 제외한 개수를 그래프 아래에 적습니다.
    * **대괄호 글자 수가 시트 수와 다르거나 대괄호가 없으면** `Trace 1, 2 …` 로 이름을 붙입니다.
    """)


def _header() -> None:
    """머리글 한 줄: 로고·이름, 오른쪽에 파일 추가. 사용 설명서는 우하단 ? 단추."""
    if "uploader_key" not in st.session_state:
        st.session_state["uploader_key"] = 0

    c_title, c_upload = st.columns([8, 1.4], vertical_alignment="center")
    with c_title:
        logo = theme.logo_url()
        img = f"<img src='{logo}' alt=''/>" if logo else ""
        st.html(f"<div class='app-head'>{img}<b>Photodetector I-V Studio</b></div>")
    with c_upload:
        with st.container(key="pd_upload"):
            with st.popover("파일 추가", use_container_width=True):
                uploaded = st.file_uploader(
                    "Keithley 측정 파일 (.xls / .xlsx)",
                    accept_multiple_files=True,
                    type=["xls", "xlsx"],
                    key=f"pd_file_uploader_{st.session_state['uploader_key']}",
                )

    with st.container(key="pd_help"):
        if st.button("?", key="pd_help_btn", help="사용 설명서"):
            show_manual()
    _ingest(uploaded)


def _remove_active() -> None:
    fid = state.active_fid()
    if fid:
        state.remove_file(fid)
        st.session_state.pop("pd_banner_sel", None)
        st.session_state["uploader_key"] += 1


def _ingest(uploaded) -> None:
    if not uploaded:
        return
    existing = {f["sha"] for f in state.S()["files"].values()}
    added = False
    for uf in uploaded:
        data = uf.getvalue()
        sha = hashlib.sha1(data).hexdigest()
        if sha in existing:
            continue
        try:
            state.add_file(uf.name, data)
            existing.add(sha)
            added = True
        except Exception as exc:
            st.error(f"'{uf.name}' 을(를) 열지 못했습니다: {exc}")

    # add_file 이 새 파일을 활성으로 잡지만, 배너 segmented_control 의 key 가 이미 있으면
    # Streamlit 이 default= 를 무시해 옛 파일이 계속 선택된 것처럼 보인다(제거 경로와 동일
    # 함정). 키를 지워 다음 렌더에서 새 활성 파일이 default 로 선택되게 한다.
    if added and "pd_banner_sel" in st.session_state:
        del st.session_state["pd_banner_sel"]


def _banner() -> str | None:
    s = state.S()
    order = s["order"]
    if not order:
        return None

    files = s["files"]
    with st.container(key="pd_filebar"):
        c_files, c_del = st.columns([8, 1.4], vertical_alignment="center")
        with c_files:
            sel = st.segmented_control(
                "파일",
                order,
                format_func=lambda fid: files[fid]["name"],
                default=state.active_fid() or order[0],
                label_visibility="collapsed",
                key="pd_banner_sel",
            )
        with c_del:
            st.button("이 파일 닫기", key="pd_remove", use_container_width=True,
                      type="tertiary", on_click=_remove_active,
                      help="보고 있는 파일을 목록에서 뺍니다. 컴퓨터의 원본 파일은 그대로입니다.")
    if sel:
        state.set_active(sel)
            
    return state.active_fid()


def _empty_state() -> None:
    st.caption(
        "오른쪽 위 **파일 추가**에서 Keithley 측정 파일(.xls, .xlsx)을 올리면 "
        "I-V 그래프가 여기에 표시됩니다."
    )
    st.stop()


def _range_i_warning(parsed) -> None:
    traces = parsed["traces"]
    uniq = sorted({t["range_i"] for t in traces if t["range_i"]})
    if len(uniq) <= 1:
        return
    st.warning(
        f"트레이스마다 Range I(전류 레인지)가 다릅니다: {', '.join(uniq)}. "
        "각 값은 트레이스 탭의 이름 옆에 있습니다."
    )


def _build_ctx(fid) -> SimpleNamespace:
    settings = state.file_settings(fid)
    f = state.S()["files"][fid]
    parsed = parsing.parse_file(f["bytes"], f["name"])
    return SimpleNamespace(
        fid=fid,
        settings=settings,
        traces=settings["traces"],
        parsed=parsed,
        fig_px=figure.px_size(settings["geom"]),
        domains=figure.domains(settings["geom"]),
    )


def _edit_panel(ctx):
    """좌측 편집 패널. [내보내기] 탭 컨테이너는 **비워서 반환**한다.

    내보내기는 성능 지표 위젯(V_op·면적·E_e)이 써넣은 값을 읽어야 하는데 그 위젯은
    그래프 스테이지의 익스팬더 안에 있다. 좌측 컬럼이 먼저 그려지므로 여기서 바로
    채우면 값을 바꾼 첫 run 에 한 run 늦은 파일이 만들어진다. 호출자가 그래프
    스테이지를 그린 뒤 `with tab:` 으로 채운다 (Streamlit 컨테이너는 나중에 써도 된다).
    """
    with st.container(key="pd_edit_panel"):
        t_tr, t_ax, t_st, t_in, t_fmt, t_exp = st.tabs(
            ["트레이스", "축", "서식", "인셋", "포맷", "내보내기"]
        )
        with t_tr:
            panel_traces.render(ctx)
        with t_ax:
            panel_axes.render(ctx)
        with t_st:
            panel_style.render(ctx)
        with t_in:
            panel_inset.render(ctx)
        with t_fmt:
            panel_presets.render(ctx)
    return t_exp


def _display_scale() -> float:
    """그래프 아래 한 줄. 화면 크기만 바꾸므로 눈에 띄지 않는 자리에 둔다."""
    with st.container(key="pd_scale_row"):
        c_lab, c_num, _ = st.columns([1.1, 1.6, 6], vertical_alignment="center")
        c_lab.caption(
            "표시 배율",
            help="화면 미리보기 크기만 바꿉니다. 내보내기(PNG·JPG)는 항상 지정한 "
                 "페이지 크기 그대로입니다.",
        )
        return float(c_num.number_input(
            "표시 배율", min_value=0.30, max_value=1.00, value=0.76, step=0.02,
            format="%.2f", key="pd_display_scale", label_visibility="collapsed",
        ))


def _graph_stage(ctx) -> None:
    fid = ctx.fid
    stem = str(state.S()["files"][fid]["name"]).rsplit(".", 1)[0] or "graph"

    # 배율 입력칸은 그래프 아래에 보이지만 값은 그래프를 만들기 전에 필요하다.
    stage = st.container(key="pd_graph_stage")
    s = _display_scale()
    theme.panel_height(int(round(ctx.fig_px[1] * s)))

    with stage:
        fig = figure.build_figure(fid, px_scale=s)
        st.plotly_chart(
            fig,
            width="content",
            config={
                "displaylogo": False,
                "responsive": False,
                "toImageButtonOptions": {
                    "format": "png",
                    "width": int(ctx.fig_px[0]),
                    "height": int(ctx.fig_px[1]),
                    "scale": 3,
                    "filename": stem,
                },
            },
        )

    zeros = figure.zero_count(fig)
    if zeros > 0:
        st.caption(f"로그 스케일이라 0 이하인 점 {zeros}개는 표시에서 제외되었습니다.")

    # 보정이 켜져 있을 때만 '원본 보기'. 꺼져 있으면 비교할 게 없다.
    if postproc.enabled(ctx.settings) or ctx.settings.get("dark_offset"):
        try:
            raw_fig = figure.build_figure(fid, px_scale=s, raw=True)
            theme.raw_peek(raw_fig.to_json().replace("</script>", "<\\/script>"))
            st.caption(
                "버튼을 **누르고 있는 동안** 보정 전 원본이 보입니다 (떼면 복귀) · 현재 보정: "
                + postproc.describe(ctx.settings)
                + (" · Dark 0V 영점" if ctx.settings.get("dark_offset") else ""))
        except Exception:  # noqa: BLE001 — 원본 보기는 보조 기능이라 그래프를 막지 않는다
            pass

    with st.expander("성능 지표", expanded=False):
        summary.render_metrics(ctx)
    with st.expander("데이터 요약", expanded=False):
        summary.render(ctx)


def render_app() -> None:
    theme.install()

    _header()
    # ⚠️ 반드시 _header() **뒤**. 업로드를 세션에 반영하는 _ingest() 가 _header() 안에
    # 있어서, 앞에 두면 파일을 올린 그 run 에서는 order 가 아직 비어 있어 항상 꺼진
    # 상태로 찍힌다 (그 뒤 자동 rerun 이 없어 계속 꺼진 채 남는다).
    # _empty_state() 의 st.stop() 보다는 앞이라 파일을 다 지운 경우도 꺼짐이 반영된다.
    theme.unload_guard(bool(state.S()["order"]))

    fid = _banner()
    if fid is None:
        _empty_state()

    ctx = _build_ctx(fid)
    _range_i_warning(ctx.parsed)

    with st.container(key="pd_body"):
        col_l, col_mid = st.columns([5, 11], gap="large", vertical_alignment="top")

        with col_l:
            t_exp = _edit_panel(ctx)
        with col_mid:
            _graph_stage(ctx)
        # 성능 지표 위젯이 값을 써넣은 **뒤**에 내보내기를 채운다 (_edit_panel 주석 참조).
        with t_exp:
            summary.render_export(ctx)
            order = state.S()["order"]
            if len(order) >= 2:
                summary.render_bulk_export([_build_ctx(f) for f in order])
