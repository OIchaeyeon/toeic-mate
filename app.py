import io
import os
import re
import time
import random
import streamlit as st
import pandas as pd
import streamlit.components.v1 as components
from datetime import datetime
from gtts import gTTS

from data_io import (
    load_data,
    save_data,
    register_user,
    authenticate_user,
    get_user_files,
)
from analyze import analyze_performance
from smart_deck import create_smart_deck

st.set_page_config(page_title="TOEIC Mate · macOS Edition", layout="wide")

# 크롬 자동 번역으로 인한 React removeChild 충돌 방지
components.html(
    """
    <script>
    const htmlEl = window.parent.document.documentElement;
    htmlEl.setAttribute('translate', 'no');
    htmlEl.classList.add('notranslate');
    </script>
    """,
    height=0,
)

def apply_macos_finder_design_system(size_label: str, font_family_label: str):
    """macOS Finder 윈도우 + 하늘색 폴더 + iOS 캡슐 위젯 디자인 시스템"""
    size_map = {
        "작게 (14px)": 14,
        "보통 (16px)": 16,
        "크게 (18px)": 18,
        "아주 크게 (20px)": 20,
    }
    family_map = {
        "기본 산세리프 (SF Pro / Pretendard)": "-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'SF Pro Text', 'Pretendard', 'Apple SD Gothic Neo', sans-serif",
        "고딕체 (Pretendard / 맑은 고딕)": "'Pretendard', 'Malgun Gothic', 'Apple SD Gothic Neo', sans-serif",
        "명조체 (지문 가독성)": "'Noto Serif KR', 'Batang', Georgia, serif",
    }
    px = size_map.get(size_label, 16)
    ff = family_map.get(font_family_label, family_map["기본 산세리프 (SF Pro / Pretendard)"])

    st.markdown(
        f"""
        <style>
        /* 1. 전체 바탕 (macOS 데스크탑 캔버스 #F5F5F7) */
        .stApp {{
            background-color: #F5F5F7 !important;
            color: #1D1D1F !important;
            font-family: {ff} !important;
        }}
        .block-container {{
            padding-top: 2rem !important;
            padding-bottom: 3.5rem !important;
            max-width: 1180px !important;
        }}
        .stMarkdown p,
        .stMarkdown li,
        .stRadio div[role="radiogroup"] label p,
        .stTextInput input,
        .stSelectbox div[data-baseweb="select"] span,
        .stAlert p,
        .stCaption {{
            font-size: {px}px !important;
            font-family: {ff} !important;
            line-height: 1.6 !important;
            color: #1D1D1F;
        }}
        .stCaption {{
            color: #86868B !important;
        }}
        h1 {{
            font-size: {px + 12}px !important;
            font-weight: 700 !important;
            letter-spacing: -0.025em !important;
            color: #1D1D1F !important;
        }}
        h2 {{
            font-size: {px + 6}px !important;
            font-weight: 600 !important;
            letter-spacing: -0.02em !important;
        }}
        h3, h4 {{
            font-size: {px + 2}px !important;
            font-weight: 600 !important;
        }}

        /* 2. 사이드바 (macOS Finder 좌측 반투명 사이드바) */
        section[data-testid="stSidebar"] {{
            background-color: #FBFBFD !important;
            border-right: 1px solid #E5E5EA !important;
        }}
        section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label {{
            padding: 7px 12px !important;
            border-radius: 9px !important;
            transition: all 0.15s ease;
        }}
        section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label:hover {{
            background-color: rgba(0, 122, 255, 0.08) !important;
        }}

        /* 3. 순백색 macOS 카드 컨테이너 */
        div[data-testid="stVerticalBlockBorderWrapper"],
        div[data-testid="stForm"] {{
            background-color: #FFFFFF !important;
            border: 1px solid #E5E5EA !important;
            border-radius: 16px !important;
            box-shadow: 0 6px 24px rgba(0, 0, 0, 0.04) !important;
            padding: 1.35rem !important;
        }}

        /* 4. Metric 카드 */
        div[data-testid="stMetric"] {{
            background-color: #FFFFFF !important;
            border-radius: 16px !important;
            padding: 1.1rem 1.3rem !important;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.03) !important;
            border: 1px solid #E5E5EA !important;
        }}

        /* 5. 버튼 (macOS / iOS 필 버튼 & 시스템 블루 #007AFF) */
        .stButton > button {{
            border-radius: 980px !important;
            font-weight: 500 !important;
            padding: 0.42rem 1.2rem !important;
            border: 1px solid #D2D2D7 !important;
            background-color: #FFFFFF !important;
            color: #1D1D1F !important;
            transition: all 0.18s ease !important;
            box-shadow: 0 1px 2px rgba(0,0,0,0.04) !important;
        }}
        .stButton > button:hover {{
            background-color: #F2F2F7 !important;
            border-color: #007AFF !important;
            color: #007AFF !important;
        }}
        .stButton > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button {{
            background: linear-gradient(180deg, #3395FF 0%, #007AFF 100%) !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 980px !important;
            font-weight: 600 !important;
            box-shadow: 0 3px 10px rgba(0, 122, 255, 0.28) !important;
        }}
        .stButton > button[kind="primary"]:hover {{
            background: linear-gradient(180deg, #1A88FF 0%, #0066D6 100%) !important;
            color: #FFFFFF !important;
        }}

        /* 6. 입력창 (iOS Spotlight 검색바 감성) */
        .stTextInput input,
        .stNumberInput input,
        .stTextArea textarea,
        div[data-baseweb="select"] > div {{
            background-color: #FFFFFF !important;
            border: 1px solid #D2D2D7 !important;
            border-radius: 12px !important;
            padding: 0.45rem 0.85rem !important;
        }}
        .stTextInput input:focus,
        .stTextArea textarea:focus {{
            border: 1.5px solid #007AFF !important;
            box-shadow: 0 0 0 3px rgba(0, 122, 255, 0.16) !important;
        }}

        /* 7. macOS 윈도우 열림 애니메이션 */
        @keyframes macWindowOpen {{
            0% {{
                opacity: 0;
                transform: scale(0.94) translateY(12px);
            }}
            100% {{
                opacity: 1;
                transform: scale(1) translateY(0px);
            }}
        }}
        .mac-window-animate {{
            animation: macWindowOpen 0.45s cubic-bezier(0.16, 1, 0.3, 1) forwards;
        }}

        /* 8. macOS Finder 상단 타이틀바 & 신호등 버튼 */
        .mac-titlebar {{
            background: linear-gradient(180deg, #F9F9FB 0%, #EFEFF4 100%);
            border: 1px solid #DCDCE0;
            border-radius: 14px 14px 0 0;
            padding: 11px 18px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            margin-bottom: 0px;
        }}
        .mac-traffic-lights {{
            display: flex;
            align-items: center;
            gap: 8px;
        }}
        .dot-red {{ width: 12px; height: 12px; border-radius: 50%; background: #FF5F56; border: 0.5px solid #E0443E; display: inline-block; }}
        .dot-yellow {{ width: 12px; height: 12px; border-radius: 50%; background: #FFBD2E; border: 0.5px solid #DEA123; display: inline-block; }}
        .dot-green {{ width: 12px; height: 12px; border-radius: 50%; background: #27C93F; border: 0.5px solid #1AAB29; display: inline-block; }}
        .mac-search-pill {{
            background: #FFFFFF;
            border: 1px solid #D2D2D7;
            border-radius: 999px;
            padding: 3px 14px;
            font-size: 12px;
            color: #86868B;
            min-width: 190px;
        }}

        /* 9. macOS 하늘색 폴더 아이콘 CSS (레퍼런스 이미지 기반) */
        .mac-folder-card {{
            background: #FFFFFF;
            border: 1px solid #EAEAEF;
            border-radius: 16px;
            padding: 18px 14px 14px 14px;
            text-align: center;
            transition: transform 0.2s ease, box-shadow 0.2s ease;
            margin-bottom: 8px;
        }}
        .mac-folder-card:hover {{
            transform: translateY(-3px);
            box-shadow: 0 8px 20px rgba(0, 122, 255, 0.12);
            border-color: #7AD3FF;
        }}
        .mac-folder-icon {{
            width: 84px;
            height: 60px;
            margin: 8px auto 12px auto;
            position: relative;
            background: linear-gradient(180deg, #76D6FF 0%, #38B6FF 100%);
            border-radius: 6px 10px 10px 10px;
            box-shadow: 0 6px 14px rgba(56, 182, 255, 0.28), inset 0 2px 0 rgba(255,255,255,0.45);
        }}
        .mac-folder-icon::before {{
            content: "";
            position: absolute;
            top: -8px;
            left: 0;
            width: 34px;
            height: 10px;
            background: #54C5FF;
            border-radius: 6px 6px 0 0;
        }}
        .mac-folder-icon::after {{
            content: "";
            position: absolute;
            bottom: 6px;
            left: 6px;
            right: 6px;
            height: 2px;
            background: rgba(255, 255, 255, 0.45);
            border-radius: 2px;
        }}

        /* 10. iOS 알림 & 캡슐 위젯 스타일 */
        .ios-banner {{
            background: #F2F2F7;
            border: 1px solid #E5E5EA;
            border-radius: 14px;
            padding: 10px 14px;
            margin-bottom: 12px;
        }}
        .ios-pill-gray {{
            background: #AEAEB2;
            color: #FFFFFF;
            border-radius: 999px;
            padding: 10px 16px;
            text-align: center;
            margin-bottom: 8px;
        }}
        .ios-blue-header {{
            background: linear-gradient(180deg, #4DC4FF 0%, #1CA8FF 100%);
            color: #FFFFFF;
            padding: 8px 14px;
            border-radius: 11px;
            font-weight: 600;
            font-size: 14px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
        }}
        .ios-segment-tag {{
            background: #F2F2F7;
            border: 1px solid #DCDCE0;
            border-radius: 8px;
            padding: 4px 10px;
            font-size: 12px;
            font-weight: 600;
            color: #1D1D1F;
            display: inline-block;
            margin-bottom: 8px;
        }}
        .stProgress > div > div > div > div {{
            background-color: #007AFF !important;
            border-radius: 999px !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

def guess_part_of_speech(word: str) -> str:
    w = word.strip().lower()
    if " " in w:
        return "phr"
    if w.endswith("ly"):
        return "adv"
    if w.endswith(("tion", "sion", "ment", "ness", "ity", "ance", "ence", "ship")):
        return "n"
    if w.endswith(("able", "ible", "ous", "ive", "ful", "less", "ic", "al", "ary")):
        return "adj"
    if w.endswith(("ate", "ize", "ise", "fy", "en")):
        return "v"
    return "n"

def generate_toeic_audio(word: str):
    accents = [
        ("미국식 (US)", "com"),
        ("영국식 (UK)", "co.uk"),
        ("호주식 (AU)", "com.au")
    ]
    accent_label, tld = random.choice(accents)
    tts = gTTS(text=word, lang="en", tld=tld)
    fp = io.BytesIO()
    tts.write_to_fp(fp)
    fp.seek(0)
    return fp.read(), accent_label

def make_blank_sentence(word: str, example: str) -> str:
    if not example:
        return ""
    pattern = re.compile(re.escape(word) + r"[a-z]*", re.IGNORECASE)
    if pattern.search(example):
        return pattern.sub("_______", example, count=1)
    return ""

def enable_keyboard_flow():
    components.html(
        """
        <script>
        const doc = window.parent.document;
        setTimeout(() => {
            const labels = [
                "1. 영어 단어 (필수)",
                "2. 한글 뜻 (필수)",
                "3. 품사 (n/v/adj/adv/phr, 비우면 자동분류)",
                "4. 실전 예문 (선택)",
                "5. 메모 (선택 — 입력 후 Enter 시 즉시 저장)"
            ];
            const inputs = labels
                .map(lbl => doc.querySelector(`input[aria-label="${lbl}"]`))
                .filter(el => el !== null);

            if (inputs.length === 5) {
                if (!inputs[0].value && doc.activeElement.tagName !== 'INPUT') {
                    inputs[0].focus();
                }

                inputs.forEach((input, idx) => {
                    if (input.dataset.enterBound === "true") return;
                    input.dataset.enterBound = "true";

                    input.addEventListener("keydown", function(e) {
                        if (e.key === "Enter") {
                            e.preventDefault();
                            e.stopPropagation();
                            if (idx < inputs.length - 1) {
                                inputs[idx + 1].focus();
                            } else {
                                input.blur();
                                setTimeout(() => {
                                    const buttons = Array.from(doc.querySelectorAll("button"));
                                    const saveBtn = buttons.find(b => b.innerText.includes("단어장에 저장하기"));
                                    if (saveBtn) saveBtn.click();
                                }, 80);
                            }
                        }
                    }, true);
                });
            }
        }, 150);
        </script>
        """,
        height=0,
    )

def enable_quiz_enter_navigation():
    components.html(
        """
        <script>
        const doc = window.parent.document;
        setTimeout(() => {
            const allTextInputs = Array.from(doc.querySelectorAll('input[type="text"]'));
            const quizInputs = allTextInputs.filter(el => {
                const label = el.getAttribute("aria-label") || "";
                return label.includes("한글 뜻 입력") ||
                       label.includes("알맞은 영어 단어 입력") ||
                       label.includes("들리는 영어 단어(스펠링)") ||
                       label.includes("단어의 한글 뜻");
            });

            if (quizInputs.length > 0) {
                const hasEmptyAll = quizInputs.every(el => !el.value);
                if (hasEmptyAll && doc.activeElement.tagName !== 'INPUT') {
                    quizInputs[0].focus();
                }

                quizInputs.forEach((input, idx) => {
                    if (input.dataset.quizBound === "true") return;
                    input.dataset.quizBound = "true";

                    input.addEventListener("keydown", function(e) {
                        if (e.key === "Enter") {
                            e.preventDefault();
                            e.stopPropagation();
                            if (idx < quizInputs.length - 1) {
                                quizInputs[idx + 1].focus();
                            } else {
                                input.blur();
                                setTimeout(() => {
                                    const buttons = Array.from(doc.querySelectorAll("button"));
                                    const submitBtn = buttons.find(b => b.innerText.includes("답안 제출 및 채점하기"));
                                    if (submitBtn) submitBtn.click();
                                }, 100);
                            }
                        }
                    }, true);
                });
            }
        }, 150);
        </script>
        """,
        height=0,
    )

def enable_worksheet_enter_navigation():
    components.html(
        """
        <script>
        const doc = window.parent.document;
        setTimeout(() => {
            const allTextInputs = Array.from(doc.querySelectorAll('input[type="text"]'));
            const wsInputs = allTextInputs.filter(el => {
                const label = el.getAttribute("aria-label") || "";
                return label.includes("번 정답 입력");
            });

            if (wsInputs.length > 0) {
                const hasEmptyAll = wsInputs.every(el => !el.value);
                if (hasEmptyAll && doc.activeElement.tagName !== 'INPUT') {
                    wsInputs[0].focus();
                }

                wsInputs.forEach((input, idx) => {
                    if (input.dataset.wsBound === "true") return;
                    input.dataset.wsBound = "true";

                    input.addEventListener("keydown", function(e) {
                        if (e.key === "Enter") {
                            e.preventDefault();
                            e.stopPropagation();
                            if (idx < wsInputs.length - 1) {
                                wsInputs[idx + 1].focus();
                            } else {
                                input.blur();
                                setTimeout(() => {
                                    const buttons = Array.from(doc.querySelectorAll("button"));
                                    const submitBtn = buttons.find(b => b.innerText.includes("학습지 완료 및 폴더에 저장하기"));
                                    if (submitBtn) submitBtn.click();
                                }, 100);
                            }
                        }
                    }, true);
                });
            }
        }, 150);
        </script>
        """,
        height=0,
    )

# 기본 macOS 디자인 시스템 적용
apply_macos_finder_design_system("보통 (16px)", "기본 산세리프 (SF Pro / Pretendard)")

# =========================================================
# 0. 사용자 인증(로그인 / 회원가입) 게이트
# =========================================================
if "current_user" not in st.session_state:
    st.session_state.current_user = None
    st.session_state.display_name = ""

if not st.session_state.current_user:
    st.markdown("<br>", unsafe_allow_html=True)
    col_left, col_center, col_right = st.columns([1.05, 1.9, 1.05])
    with col_center:
        st.markdown(
            """
            <div class="mac-titlebar">
                <div class="mac-traffic-lights">
                    <span class="dot-red"></span>
                    <span class="dot-yellow"></span>
                    <span class="dot-green"></span>
                </div>
                <div style="font-size:13px; font-weight:600; color:#3A3A3C;">TOEIC Mate · macOS Workspace</div>
                <div style="width:42px;"></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.container(border=True):
            st.markdown("<h1 style='text-align: center; margin-top: 0.2rem;'>TOEIC Mate</h1>", unsafe_allow_html=True)
            st.markdown(
                "<p style='text-align: center; color: #86868B; margin-bottom: 1.2rem;'>"
                "개인 맞춤형 토익 어휘 & 데일리 학습지 폴더 시스템"
                "</p>",
                unsafe_allow_html=True,
            )

            tab_login, tab_signup = st.tabs(["로그인", "신규 회원가입"])

            with tab_login:
                with st.form("login_form"):
                    login_id = st.text_input("아이디", placeholder="가입한 아이디를 입력하세요")
                    login_pw = st.text_input("비밀번호", type="password", placeholder="비밀번호를 입력하세요")
                    st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)
                    login_submit = st.form_submit_button("로그인", type="primary", use_container_width=True)

                if login_submit:
                    ok, safe_id, info_msg = authenticate_user(login_id, login_pw)
                    if ok:
                        st.session_state.current_user = safe_id
                        st.session_state.display_name = info_msg
                        st.rerun()
                    else:
                        st.error(info_msg)

            with tab_signup:
                with st.form("signup_form"):
                    new_id = st.text_input("사용할 아이디 (2자 이상)", placeholder="예: chaeyeon")
                    new_name = st.text_input("닉네임 / 이름 (선택)", placeholder="예: 채연")
                    new_pw = st.text_input("비밀번호 (4자 이상)", type="password", placeholder="4자리 이상 입력")
                    new_pw_chk = st.text_input("비밀번호 확인", type="password", placeholder="비밀번호 다시 입력")
                    st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)
                    signup_submit = st.form_submit_button("계정 생성 및 시작하기", type="primary", use_container_width=True)

                if signup_submit:
                    if new_pw != new_pw_chk:
                        st.error("비밀번호와 비밀번호 확인이 일치하지 않습니다.")
                    else:
                        ok, result_msg = register_user(new_id, new_pw, new_name)
                        if ok:
                            st.session_state.current_user = result_msg
                            st.session_state.display_name = new_name.strip() or result_msg
                            st.success("환영합니다. 나만의 전용 Finder 단어장이 생성되었습니다.")
                            st.rerun()
                        else:
                            st.error(result_msg)

    st.stop()

# =========================================================
# 로그인 완료 후: 해당 사용자 전용 데이터 로드
# =========================================================
current_user = st.session_state.current_user
display_name = st.session_state.display_name

words_df, logs_df = load_data(current_user)
analyzed_df, my_acc = analyze_performance(words_df, logs_df)
if "memory_stage" not in analyzed_df.columns:
    analyzed_df["memory_stage"] = "미학습 (New)"

MENU_ITEMS = [
    "HOME · 기억 정착 & 성장",
    "WORKSHEET · 오늘의 학습지",
    "VOCAB · 단어장 관리",
    "STUDY · 발음 & 문맥 학습",
    "TEST · 실전 스피드 퀴즈",
    "RECORDS · 일별 학습 기록",
    "CHALLENGE · 목표 & 뱃지",
    "WRONG NOTE · 취약 오답노트"
]

if "nav_menu" not in st.session_state:
    st.session_state.nav_menu = "WORKSHEET · 오늘의 학습지"

st.sidebar.markdown("<h2 style='margin-bottom: 0.2rem;'>TOEIC Mate</h2>", unsafe_allow_html=True)
st.sidebar.caption(f"User · {display_name} ({current_user})")
if st.sidebar.button("로그아웃", use_container_width=True):
    st.session_state.clear()
    st.rerun()

st.sidebar.markdown("---")
menu = st.sidebar.radio(
    "MENU",
    MENU_ITEMS,
    index=MENU_ITEMS.index(st.session_state.nav_menu),
    key="sidebar_radio_menu"
)
st.session_state.nav_menu = menu

st.sidebar.markdown("---")
avail_min = st.sidebar.slider("자투리 시간 설정 (분)", min_value=1, max_value=30, value=10)

with st.sidebar.expander("화면 글씨 및 서체 설정", expanded=False):
    font_size_choice = st.select_slider(
        "글자 크기",
        options=["작게 (14px)", "보통 (16px)", "크게 (18px)", "아주 크게 (20px)"],
        value="보통 (16px)"
    )
    font_family_choice = st.selectbox(
        "글꼴 스타일",
        ["기본 산세리프 (SF Pro / Pretendard)", "고딕체 (Pretendard / 맑은 고딕)", "명조체 (지문 가독성)"],
        index=0
    )
apply_macos_finder_design_system(font_size_choice, font_family_choice)

with st.sidebar.expander("데이터 백업 및 복원", expanded=False):
    st.download_button(
        label="단어장 CSV 다운로드",
        data=words_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig"),
        file_name=f"{current_user}_words.csv",
        mime="text/csv",
        use_container_width=True
    )
    st.download_button(
        label="학습기록 CSV 다운로드",
        data=logs_df.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig"),
        file_name=f"{current_user}_logs.csv",
        mime="text/csv",
        use_container_width=True
    )
    uploaded_words = st.file_uploader("단어장 CSV 불러오기", type=["csv"], key="up_words")
    if uploaded_words is not None:
        if st.button("단어장 덮어쓰기 적용", use_container_width=True):
            restored_df = pd.read_csv(uploaded_words, encoding="utf-8-sig")
            if {"word", "meaning", "part_of_speech"}.issubset(restored_df.columns):
                if "wrong_count" not in restored_df.columns:
                    restored_df["wrong_count"] = 0
                if "example" not in restored_df.columns:
                    restored_df["example"] = ""
                save_data(restored_df, logs_df, current_user)
                st.success("단어장이 복원되었습니다.")
                st.rerun()
            else:
                st.error("올바른 단어장 CSV 양식이 아닙니다.")

st.sidebar.markdown("---")
st.sidebar.caption("데이터 및 음성 출처\n· 어휘/예문: 토익 기출 빈출 어휘 50선 기반 자체 제작\n· 음성 엔진: Google Text-to-Speech (gTTS)")

# ---------------------------------------------------------
# 1. HOME (기억 정착도 + 날짜별 풀이량/정답률 성장 그래프)
# ---------------------------------------------------------
if menu == "HOME · 기억 정착 & 성장":
    st.title(f"{display_name} 님의 학습 대시보드")
    st.caption("날짜별 학습 추이 · 문항별 인지 응답 속도 · 품사별 취약점을 한눈에 확인하세요.")

    total_words = len(words_df)
    quiz_logs = logs_df.dropna(subset=["quiz_result"]).copy()
    total_tested = len(quiz_logs)
    mastered_cnt = len(analyzed_df[analyzed_df["memory_stage"] == "장기 기억 정착 (Mastered)"])
    avg_sec = round(analyzed_df[analyzed_df["attempts"] >= 1]["avg_response_sec"].mean(), 1) if total_tested > 0 else 0.0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("전체 어휘 수", f"{total_words}개")
    c2.metric("누적 정답률", f"{my_acc}%")
    c3.metric("평균 문항 인지 시간", f"{avg_sec}초")
    c4.metric("장기 기억 정착 단어", f"{mastered_cnt}개")

    st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        target_acc = st.slider("나의 목표 정답률 설정 (%)", 50, 100, 80)
        st.progress(min(my_acc / target_acc, 1.0) if target_acc > 0 else 0.0)
        if total_tested == 0:
            st.caption("아직 시험 기록이 없습니다. WORKSHEET, STUDY 또는 TEST 탭에서 학습을 시작하면 성장 그래프가 기록됩니다.")
        elif my_acc >= target_acc:
            st.success(f"목표 정답률({target_acc}%)을 달성했습니다. (현재 {my_acc}%)")
        else:
            st.info(f"목표 정답률({target_acc}%)까지 **{round(target_acc - my_acc, 1)}%p** 남았습니다.")

    st.markdown("---")
    st.subheader("날짜별 학습량 & 정답률 성장 기록")
    if quiz_logs.empty:
        st.caption("학습지나 시험을 치르면 날짜별 푼 문제 수, 정답 수, 정답률 변화 그래프가 누적됩니다.")
    else:
        quiz_logs["quiz_result"] = quiz_logs["quiz_result"].astype(float)
        daily_stats = quiz_logs.groupby("date").agg(
            푼_문제수=("quiz_result", "count"),
            정답수=("quiz_result", "sum")
        ).reset_index()
        daily_stats["정답수"] = daily_stats["정답수"].astype(int)
        daily_stats["정답률(%)"] = (daily_stats["정답수"] / daily_stats["푼_문제수"] * 100).round(1)

        g1, g2 = st.columns(2)
        with g1:
            with st.container(border=True):
                st.markdown("**일별 정답률(%) 추이**")
                st.line_chart(daily_stats.set_index("date")["정답률(%)"])
        with g2:
            with st.container(border=True):
                st.markdown("**일별 푼 문제 수 vs 정답 수 추이**")
                st.line_chart(daily_stats.set_index("date")[["푼_문제수", "정답수"]])

    st.markdown("---")
    chart_col1, chart_col2 = st.columns(2)
    with chart_col1:
        with st.container(border=True):
            st.subheader("기억 정착 단계 분포")
            stage_counts = analyzed_df["memory_stage"].value_counts().reset_index()
            stage_counts.columns = ["기억 단계", "단어 수"]
            st.bar_chart(stage_counts.set_index("기억 단계"))

    with chart_col2:
        with st.container(border=True):
            st.subheader("품사별 평균 정답률 (%)")
            tested_words = analyzed_df[analyzed_df["attempts"] >= 1]
            if tested_words.empty:
                st.caption("퀴즈를 1회 이상 풀면 품사별 정답률 그래프가 표시됩니다.")
            else:
                pos_perf = tested_words.groupby("part_of_speech")["accuracy"].mean().round(1).reset_index()
                pos_perf.columns = ["품사", "평균 정답률(%)"]
                st.bar_chart(pos_perf.set_index("품사"))

# ---------------------------------------------------------
# 2. WORKSHEET (macOS Finder 폴더 아카이브 + iOS 위젯 3단 학습지)
# ---------------------------------------------------------
elif menu == "WORKSHEET · 오늘의 학습지":
    today_dt = datetime.now()
    today_str = today_dt.strftime("%Y-%m-%d")
    weekday_str = today_dt.strftime("%Y. %m. %d (%a)")

    quiz_logs = logs_df.dropna(subset=["quiz_result"]).copy()
    ws_only_logs = quiz_logs[quiz_logs["memo"].astype(str).str.contains("학습지", na=False)].copy()

    # 누적 완료 회차(호수) 및 권수 계산 (10회차 = 1권 완성)
    completed_issues = ws_only_logs["date"].nunique() if not ws_only_logs.empty else 0
    today_ws_done = ws_only_logs[ws_only_logs["date"] == today_str]
    current_issue = completed_issues if not today_ws_done.empty else completed_issues + 1

    volume_num = ((current_issue - 1) // 10) + 1
    page_in_vol = ((current_issue - 1) % 10) + 1

    all_study_dates = sorted(logs_df["date"].dropna().unique().tolist())
    streak_days = len(all_study_dates)
    user_level = max(1, (len(quiz_logs) // 15) + 1)

    if "ws_unfolded" not in st.session_state:
        st.session_state.ws_unfolded = False

    # -----------------------------------------------------
    # [상태 A] macOS Finder 창: 하늘색 학습지 폴더 모음 & 오늘의 폴더 열기
    # -----------------------------------------------------
    if not st.session_state.ws_unfolded:
        st.markdown(
            f"""
            <div class="mac-titlebar">
                <div class="mac-traffic-lights">
                    <span class="dot-red"></span>
                    <span class="dot-yellow"></span>
                    <span class="dot-green"></span>
                    <span style="margin-left:12px; color:#86868B; font-size:15px;">&lt; &nbsp; &gt;</span>
                </div>
                <div style="font-size:14px; font-weight:600; color:#1D1D1F;">
                    {display_name}_토익학습지_보관함
                </div>
                <div class="mac-search-pill">Search · 제 {volume_num}권 {page_in_vol}호</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.container(border=True):
            st.caption(f"Finder · 학습을 거듭할수록 하늘색 학습지 폴더의 파일이 채워지고 새로운 권수 폴더가 생성됩니다. (누적 {completed_issues}회 완료)")

            # macOS Finder 스타일 하늘색 폴더 그리드 (최소 4개 표시, 권수 늘어나면 자동 확장)
            total_folders = max(volume_num + 2, 4)
            folder_cols = st.columns(4)
            for v in range(1, total_folders + 1):
                with folder_cols[(v - 1) % 4]:
                    if v < volume_num:
                        st.markdown(
                            f"""
                            <div class="mac-folder-card">
                                <div class="mac-folder-icon"></div>
                                <div style="font-size:13px; font-weight:600; color:#1D1D1F;">제 {v}권_학습지_완독</div>
                                <div style="font-size:11px; color:#007AFF; margin-top:2px;">10 / 10 files · 완료</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    elif v == volume_num:
                        st.markdown(
                            f"""
                            <div class="mac-folder-card" style="border: 1.5px solid #38B6FF; background: #F7FCFF;">
                                <div class="mac-folder-icon"></div>
                                <div style="font-size:13px; font-weight:700; color:#1D1D1F;">제 {v}권_오늘의학습지</div>
                                <div style="font-size:11px; color:#007AFF; font-weight:600; margin-top:2px;">{page_in_vol} / 10 files · 진행 중</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
                    else:
                        st.markdown(
                            f"""
                            <div class="mac-folder-card" style="opacity: 0.55;">
                                <div class="mac-folder-icon" style="filter: grayscale(40%);"></div>
                                <div style="font-size:13px; font-weight:500; color:#6E6E73;">제 {v}권_예정폴더</div>
                                <div style="font-size:11px; color:#86868B; margin-top:2px;">0 / 10 files · 대기</div>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

            st.markdown("<div style='height: 14px;'></div>", unsafe_allow_html=True)
            c_btn1, c_btn2, c_btn3 = st.columns([1.2, 1.6, 1.2])
            with c_btn2:
                if st.button(f"제 {volume_num}권 ({page_in_vol}호) 학습지 폴더 열기", type="primary", use_container_width=True):
                    ws_deck, _ = create_smart_deck(analyzed_df, available_minutes=6.0)
                    st.session_state.worksheet_deck = ws_deck[:10]
                    st.session_state.ws_start_time = time.time()
                    st.session_state.ws_unfolded = True
                    st.rerun()

    # -----------------------------------------------------
    # [상태 B] 폴더를 연 후: macOS 윈도우 + iOS 위젯 3단 학습지
    # -----------------------------------------------------
    else:
        if "worksheet_deck" not in st.session_state or not st.session_state.worksheet_deck:
            ws_deck, _ = create_smart_deck(analyzed_df, available_minutes=6.0)
            st.session_state.worksheet_deck = ws_deck[:10]
            st.session_state.ws_start_time = time.time()

        ws_deck = st.session_state.get("worksheet_deck", [])
        checked_words = st.session_state.get("ws_checked_words", set())
        checked_cnt = sum(1 for item in ws_deck if item["word"] in checked_words)
        total_ws_cnt = len(ws_deck)

        st.markdown('<div class="mac-window-animate">', unsafe_allow_html=True)

        # 상단 macOS Finder 타이틀바
        st.markdown(
            f"""
            <div class="mac-titlebar">
                <div class="mac-traffic-lights">
                    <span class="dot-red"></span>
                    <span class="dot-yellow"></span>
                    <span class="dot-green"></span>
                    <span style="margin-left:12px; color:#86868B; font-size:14px;">&lt; &nbsp; &gt;</span>
                </div>
                <div style="font-size:14px; font-weight:600; color:#1D1D1F;">
                    제 {volume_num}권_오늘의학습지 / {current_issue}호차 ({weekday_str})
                </div>
                <div class="mac-search-pill">Goal · 정답률 90% 달성</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # 상단 액션 바 (iOS Cut / Copy / Paste 느낌의 세그먼트 컨트롤 버튼)
        act1, act2, act3 = st.columns([2.6, 1.2, 1.2])
        with act1:
            st.caption("오늘 분량 10문항을 풀고 완료 버튼을 누르면 하늘색 폴더에 자동 저장됩니다.")
        with act2:
            if st.button("Finder 폴더로 돌아가기", use_container_width=True):
                st.session_state.ws_unfolded = False
                st.rerun()
        with act3:
            if st.button("새 문제지 다시 뽑기", use_container_width=True):
                ws_deck, _ = create_smart_deck(analyzed_df, available_minutes=6.0)
                st.session_state.worksheet_deck = ws_deck[:10]
                st.session_state.ws_checked_words = set()
                st.session_state.ws_start_time = time.time()
                st.rerun()

        # 3단 레이아웃 + 우측 Quick Tab
        col_left, col_mid, col_right, col_tabs = st.columns([1.15, 1.85, 2.15, 0.45])

        # [좌측 컬럼] iOS 위젯 스타일 요약 카드 (뮤직 진행바 · 알림 배너 · Focus 캡슐)
        with col_left:
            with st.container(border=True):
                # iOS Messages 알림 스타일 카드
                st.markdown(
                    f"""
                    <div class="ios-banner">
                        <div style="display:flex; justify-content:space-between; font-size:11px; color:#86868B; margin-bottom:3px;">
                            <span><b style="color:#34C759;">●</b> TOEIC MATE</span>
                            <span>now</span>
                        </div>
                        <div style="font-size:13px; font-weight:600; color:#1D1D1F;">
                            {display_name} 님, 제 {volume_num}권 {page_in_vol}번째 학습지입니다!
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                # iOS 뮤직 플레이어 진행바 스타일 위젯 (Today's Progress)
                st.markdown("**Today's Progress**")
                st.markdown(
                    f"<div style='text-align:center; font-size:22px; font-weight:700; color:#1D1D1F; margin:4px 0;'>{checked_cnt} / {total_ws_cnt} <span style='font-size:13px; color:#86868B;'>words</span></div>",
                    unsafe_allow_html=True,
                )
                st.progress(checked_cnt / total_ws_cnt if total_ws_cnt > 0 else 0.0)
                st.markdown(
                    f"<div style='display:flex; justify-content:space-between; font-size:11px; color:#86868B; margin-top:-8px;'><span>0:00</span><span>-{max(total_ws_cnt - checked_cnt, 0)}:00</span></div>",
                    unsafe_allow_html=True,
                )

                st.markdown("---")
                # iOS Focus Mode 캡슐 스타일 My Record
                st.markdown(
                    f"""
                    <div class="ios-pill-gray">
                        <div style="font-size:13px; font-weight:600;">Accuracy · {my_acc}%</div>
                        <div style="font-size:11px; opacity:0.9;">누적 정답률 기록</div>
                    </div>
                    <div class="ios-pill-gray" style="background:#8E8E93;">
                        <div style="font-size:13px; font-weight:600;">Vol.{volume_num} · Lv.{user_level}</div>
                        <div style="font-size:11px; opacity:0.9;">{streak_days}일째 학습 중</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

        # [중앙 컬럼] Vocabulary Check + New Message 스타일 메모 위젯
        with col_mid:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div class="ios-blue-header">
                        <span>Vocabulary Check</span>
                        <span>{checked_cnt} / {total_ws_cnt}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.caption("암기한 단어는 왼쪽 체크박스를 눌러 표시하세요.")

                new_checked = set()
                for idx, item in enumerate(ws_deck):
                    w = item["word"]
                    c_chk, c_w, c_m = st.columns([0.35, 1.3, 1.6])
                    is_chk = c_chk.checkbox("", value=(w in checked_words), key=f"ws_chk_{w}_{idx}", label_visibility="collapsed")
                    if is_chk:
                        new_checked.add(w)
                    c_w.markdown(f"**{w}**")
                    c_m.markdown(f"<span style='font-size:13px; color:#3A3A3C;'>{item['meaning']}</span>", unsafe_allow_html=True)

                st.session_state.ws_checked_words = new_checked

            st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

            # iOS New Message 창 스타일 메모 카드
            with st.container(border=True):
                st.markdown(
                    """
                    <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid #EFEFF4; padding-bottom:6px; margin-bottom:8px;">
                        <span style="font-size:13px; font-weight:700; color:#1D1D1F;">New Note</span>
                        <span style="font-size:12px; color:#007AFF; font-weight:600;">SAVE</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                ws_note = st.text_area(
                    "오늘의 학습 메모",
                    placeholder="오늘 헷갈린 어휘나 동의어를 메모해 두세요...",
                    height=105,
                    label_visibility="collapsed",
                    key="ws_daily_note"
                )

        # [우측 컬럼] Practice 문제지 (하늘색 헤더 + 깔끔한 화이트 카드)
        with col_right:
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div class="ios-blue-header">
                        <span>Practice · 실전 학습지</span>
                        <span>1 - {total_ws_cnt}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                ws_answers = []
                for idx, item in enumerate(ws_deck, 1):
                    w = item["word"]
                    ex = item.get("example", "")
                    blank_ex = make_blank_sentence(w, ex)

                    if idx == 1:
                        st.markdown('<span class="ios-segment-tag">Part 5 · 문맥 빈칸 추론 (1-5)</span>', unsafe_allow_html=True)
                    elif idx == 6:
                        st.markdown('<span class="ios-segment-tag">Part 6 · 어휘 및 예문 적용 (6-10)</span>', unsafe_allow_html=True)

                    if blank_ex and idx <= 5:
                        st.markdown(f"**{idx}.** {blank_ex}")
                        st.caption(f"뜻 힌트: `[{item['part_of_speech']}]` {item['meaning']}")
                    else:
                        st.markdown(f"**{idx}.** `[{item['part_of_speech']}]` **{item['meaning']}**")
                        if ex:
                            st.caption(f"예문: {ex}")

                    ans = st.text_input(
                        f"{idx}번 정답 입력",
                        key=f"ws_ans_{idx}_{w}",
                        label_visibility="collapsed",
                        placeholder=f"{idx}번 영단어 입력 (Enter로 다음 칸)"
                    )
                    ws_answers.append((item, ans.strip()))
                    if idx < total_ws_cnt:
                        st.markdown("<hr style='margin: 0.65rem 0 !important;'>", unsafe_allow_html=True)

                st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
                ws_submit = st.button("학습지 완료 및 폴더에 저장하기", type="primary", use_container_width=True)

            enable_worksheet_enter_navigation()

            if ws_submit:
                elapsed = round(max(time.time() - st.session_state.get("ws_start_time", time.time()), 1.0), 1)
                per_sec = round(elapsed / max(total_ws_cnt, 1), 1)
                correct_cnt = 0
                new_rows = []
                wrong_items = []

                for item, u_ans in ws_answers:
                    w = item["word"]
                    ok = 1 if u_ans.lower() == w.lower() else 0
                    if ok:
                        correct_cnt += 1
                    else:
                        words_df.loc[words_df["word"] == w, "wrong_count"] += 1
                        wrong_items.append(f"**{w}** ({item['meaning']})")

                    memo_text = f"제{volume_num}권 {page_in_vol}호 학습지"
                    if ws_note.strip():
                        memo_text += f" | {ws_note.strip()[:30]}"

                    new_rows.append({
                        "date": today_str,
                        "word": w,
                        "part_of_speech": item["part_of_speech"],
                        "minutes": round(per_sec / 60.0, 2),
                        "response_sec": per_sec,
                        "quiz_result": ok,
                        "understanding": 3 if ok else 2,
                        "memo": memo_text
                    })

                logs_df = pd.concat([logs_df, pd.DataFrame(new_rows)], ignore_index=True)
                save_data(words_df, logs_df, current_user)
                st.session_state.pop("worksheet_deck", None)
                st.session_state.ws_unfolded = False

                score_pct = int(round(correct_cnt / max(total_ws_cnt, 1) * 100))
                if wrong_items:
                    st.warning(f"제 {volume_num}권 {page_in_vol}호 폴더 저장 완료! ({score_pct}점 · {correct_cnt}/{total_ws_cnt}) | 오답: {', '.join(wrong_items)}")
                else:
                    st.success(f"완벽 정복! 제 {volume_num}권 {page_in_vol}호 학습지 100점 달성!")
                time.sleep(1.2)
                st.rerun()

        # [우측 퀵 탭] macOS 독/사이드 퀵 이동 버튼
        with col_tabs:
            st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
            index_tabs = [
                ("Home", "HOME · 기억 정착 & 성장"),
                ("Voca", "VOCAB · 단어장 관리"),
                ("Study", "STUDY · 발음 & 문맥 학습"),
                ("Quiz", "TEST · 실전 스피드 퀴즈"),
                ("Note", "WRONG NOTE · 취약 오답노트"),
                ("Logs", "RECORDS · 일별 학습 기록"),
            ]
            for tab_label, target_menu in index_tabs:
                if st.button(tab_label, key=f"idx_tab_{tab_label}", use_container_width=True):
                    st.session_state.nav_menu = target_menu
                    st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)

# ---------------------------------------------------------
# 3. VOCAB (Enter 키 커서 점프 & 단어장 크기 조절 기능)
# ---------------------------------------------------------
elif menu == "VOCAB · 단어장 관리":
    st.title(f"{display_name} 님의 전용 단어장")
    st.caption("1번 칸부터 Enter를 누르면 다음 입력 칸으로 이동하며, 5번 칸에서 Enter를 누르면 즉시 저장됩니다.")

    def save_word_callback():
        w_clean = st.session_state.get("in_word", "").strip()
        m_clean = st.session_state.get("in_meaning", "").strip()
        if not w_clean or not m_clean:
            st.session_state.vocab_msg = ("error", "1번(영어 단어)과 2번(한글 뜻)은 반드시 입력해야 합니다.")
            return
        cur_w, cur_l = load_data(current_user)
        if w_clean.lower() in cur_w["word"].str.lower().values:
            st.session_state.vocab_msg = ("warning", f"'{w_clean}' 단어는 이미 단어장에 등록되어 있습니다.")
            return

        pos_raw = st.session_state.get("in_pos", "").strip()
        final_pos = guess_part_of_speech(w_clean) if (not pos_raw or pos_raw == "자동") else pos_raw
        ex_clean = st.session_state.get("in_example", "").strip()
        memo_clean = st.session_state.get("in_memo", "").strip()

        new_w_row = pd.DataFrame([{
            "word": w_clean, "meaning": m_clean, "part_of_speech": final_pos,
            "wrong_count": 0, "example": ex_clean
        }])
        cur_w = pd.concat([cur_w, new_w_row], ignore_index=True)

        today_str = datetime.now().strftime("%Y-%m-%d")
        new_l_row = pd.DataFrame([{
            "date": today_str, "word": w_clean, "part_of_speech": final_pos,
            "minutes": 0.5, "response_sec": 0.0, "quiz_result": None,
            "understanding": 3, "memo": memo_clean
        }])
        cur_l = pd.concat([cur_l, new_l_row], ignore_index=True)
        save_data(cur_w, cur_l, current_user)

        st.session_state.in_word = ""
        st.session_state.in_meaning = ""
        st.session_state.in_pos = ""
        st.session_state.in_example = ""
        st.session_state.in_memo = ""
        st.session_state.vocab_msg = ("success", f"**'{w_clean}'** ({final_pos} · {m_clean}) 등록이 완료되었습니다.")

    with st.container(border=True):
        st.subheader("키보드 연속 단어 등록")
        c1, c2, c3 = st.columns([2, 2, 1.5])
        with c1:
            st.text_input("1. 영어 단어 (필수)", key="in_word", placeholder="예: highly (입력 후 Enter)")
        with c2:
            st.text_input("2. 한글 뜻 (필수)", key="in_meaning", placeholder="예: 매우, 대단히 (입력 후 Enter)")
        with c3:
            st.text_input("3. 품사 (n/v/adj/adv/phr, 비우면 자동분류)", key="in_pos", placeholder="비우면 자동분류 (Enter)")

        c4, c5 = st.columns([1.2, 1])
        with c4:
            st.text_input("4. 실전 예문 (선택)", key="in_example", placeholder="예: She is a highly skilled engineer. (Enter)")
        with c5:
            st.text_input("5. 메모 (선택 — 입력 후 Enter 시 즉시 저장)", key="in_memo", placeholder="문법 포인트 등 입력 후 Enter")

        st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)
        st.button("단어장에 저장하기", type="primary", on_click=save_word_callback)
        enable_keyboard_flow()

        if "vocab_msg" in st.session_state:
            msg_type, msg_text = st.session_state.pop("vocab_msg")
            if msg_type == "success":
                st.success(msg_text)
            elif msg_type == "warning":
                st.warning(msg_text)
            else:
                st.error(msg_text)

    st.markdown("---")
    vh1, vh2 = st.columns([2.5, 1.5])
    with vh1:
        st.subheader(f"등록된 단어장 목록 (총 {len(words_df)}개)")
        st.caption("출처: 토익 기출 빈출 어휘 50선 기반 자체 제작 예문 및 사용자 직접 등록 데이터")
    with vh2:
        table_height = st.slider("단어장 표 높이 조절 (px)", min_value=300, max_value=900, value=550, step=50)

    edited_df = st.data_editor(
        words_df,
        num_rows="dynamic",
        use_container_width=True,
        height=table_height,
        key="inline_word_editor"
    )

    if st.button("수정 / 삭제 변경사항 저장"):
        remaining_words = set(edited_df["word"].dropna().tolist())
        cleaned_logs = logs_df[logs_df["word"].isin(remaining_words)].copy()
        save_data(edited_df.dropna(subset=["word", "meaning"]), cleaned_logs, current_user)
        st.session_state.pop("quiz_deck", None)
        st.session_state.pop("study_deck", None)
        st.session_state.pop("worksheet_deck", None)
        st.success("변경사항이 저장되었습니다.")
        st.rerun()

    with st.expander("내 단어장 및 학습 기록 초기화 옵션"):
        rc1, rc2, rc3 = st.columns(3)
        if rc1.button("내 학습 기록만 리셋", use_container_width=True):
            words_df["wrong_count"] = 0
            empty_logs = pd.DataFrame(columns=["date", "word", "part_of_speech", "minutes", "response_sec", "quiz_result", "understanding", "memo"])
            save_data(words_df, empty_logs, current_user)
            st.session_state.pop("quiz_deck", None)
            st.session_state.pop("study_deck", None)
            st.session_state.pop("worksheet_deck", None)
            st.rerun()
        if rc2.button("내 모든 단어 비우기", use_container_width=True):
            empty_words = pd.DataFrame(columns=["word", "meaning", "part_of_speech", "wrong_count", "example"])
            empty_logs = pd.DataFrame(columns=["date", "word", "part_of_speech", "minutes", "response_sec", "quiz_result", "understanding", "memo"])
            save_data(empty_words, empty_logs, current_user)
            st.session_state.pop("quiz_deck", None)
            st.session_state.pop("study_deck", None)
            st.session_state.pop("worksheet_deck", None)
            st.rerun()
        if rc3.button("기본 샘플 단어장 복구 (50단어)", use_container_width=True):
            w_path, l_path = get_user_files(current_user)
            if os.path.exists(w_path):
                os.remove(w_path)
            if os.path.exists(l_path):
                os.remove(l_path)
            st.session_state.pop("quiz_deck", None)
            st.session_state.pop("study_deck", None)
            st.session_state.pop("worksheet_deck", None)
            st.rerun()

# ---------------------------------------------------------
# 4. STUDY (학습 모드)
# ---------------------------------------------------------
elif menu == "STUDY · 발음 & 문맥 학습":
    st.title("단어 학습 모드")
    st.caption("원어민 발음(gTTS), 실전 문맥 예문, 출제 포인트 메모를 함께 학습합니다.")

    if "study_deck" not in st.session_state or st.button("새로운 학습 단어 불러오기"):
        deck, est_time = create_smart_deck(analyzed_df, available_minutes=float(avail_min))
        st.session_state.study_deck = deck
        st.session_state.study_est_time = est_time
        st.session_state.study_audio_cache = {}

    deck = st.session_state.study_deck
    st.info(f"자투리 시간 **{avail_min}분** 맞춤형 학습 단어 **{len(deck)}개** (예상 소요: {st.session_state.study_est_time}분)")

    if deck:
        for item in deck:
            w = item["word"]
            if w not in st.session_state.study_audio_cache:
                try:
                    st.session_state.study_audio_cache[w] = generate_toeic_audio(w)
                except Exception:
                    st.session_state.study_audio_cache[w] = None

        with st.form("study_form"):
            inputs = []
            for idx, item in enumerate(deck, 1):
                w = item["word"]
                st.markdown(f"#### {idx}. **{w}** `({item['part_of_speech']})` — **{item['meaning']}**")
                if item.get("example"):
                    st.markdown(f"> *예문:* {item['example']}")

                audio_data = st.session_state.study_audio_cache.get(w)
                if audio_data:
                    audio_bytes, accent_label = audio_data
                    st.caption(f"원어민 발음 듣기 ({accent_label})")
                    st.audio(audio_bytes, format="audio/mp3")

                c1, c2 = st.columns([3, 1])
                memo = c1.text_input("메모 (오답 시 힌트로 제공)", value=item["last_memo"], key=f"s_memo_{w}")
                und = c2.slider("이해도 (1~5)", 1, 5, 3, key=f"s_und_{w}")
                inputs.append((item, memo, und))
                st.divider()

            if st.form_submit_button("학습 완료 및 기록 저장"):
                today_str = datetime.now().strftime("%Y-%m-%d")
                new_rows = [{
                    "date": today_str, "word": item["word"], "part_of_speech": item["part_of_speech"],
                    "minutes": 0.5, "response_sec": 0.0, "quiz_result": None, "understanding": und, "memo": memo
                } for item, memo, und in inputs]
                logs_df = pd.concat([logs_df, pd.DataFrame(new_rows)], ignore_index=True)
                save_data(words_df, logs_df, current_user)
                st.success("학습 내용과 메모가 저장되었습니다.")

# ---------------------------------------------------------
# 5. TEST (문항별 응답 타임스탬프 정밀 측정 + 현재 테스트 평균 비교)
# ---------------------------------------------------------
elif menu == "TEST · 실전 스피드 퀴즈":
    st.title("맞춤형 스피드 덱 시험 모드")
    st.caption("문항별 실제 풀이 시간(초)을 측정하여, 현재 테스트 평균보다 오래 걸린 단어를 다음 복습에서 우선 노출합니다.")

    with st.container(border=True):
        col_t1, col_t2 = st.columns(2)
        with col_t1:
            quiz_domain = st.radio(
                "1. 출제 영역 선택",
                [
                    "RC 어휘 모드 (영어 단어 보고 뜻 맞히기)",
                    "Part 5 문맥 모드 (문맥/뜻 보고 영어 단어 맞히기)",
                    "LC 리스닝 모드 (미국·영국·호주 발음 청취)"
                ],
                key="sel_domain"
            )
        with col_t2:
            quiz_format = st.radio(
                "2. 문제 유형 선택",
                ["객관식 (4지선다 선택)", "주관식 (직접 입력)"],
                key="sel_format"
            )

    current_mode_sig = f"{quiz_domain}_{quiz_format}_{avail_min}"
    if st.session_state.get("last_mode_sig") != current_mode_sig:
        st.session_state.test_started = False
        st.session_state.last_mode_sig = current_mode_sig

    if "test_started" not in st.session_state:
        st.session_state.test_started = False

    def record_question_timestamp(q_idx: int):
        now_t = time.time()
        ts_dict = st.session_state.get("q_timestamps", {})
        ts_dict[q_idx] = now_t
        st.session_state.q_timestamps = ts_dict

    if not st.session_state.test_started:
        st.markdown("<div style='height: 8px;'></div>", unsafe_allow_html=True)
        st.info("설정을 확인한 뒤 아래 버튼을 누르면 문제가 출제되며 문항별 시간 측정이 시작됩니다.")
        if st.button("테스트 시작하기", type="primary", use_container_width=True):
            deck, est_time = create_smart_deck(analyzed_df, available_minutes=float(avail_min))
            st.session_state.quiz_deck = deck
            st.session_state.est_time = est_time
            st.session_state.audio_cache = {}
            st.session_state.mc_choices = {}
            st.session_state.quiz_start_time = time.time()
            st.session_state.q_timestamps = {}
            st.session_state.test_started = True
            st.rerun()

    else:
        top_c1, top_c2 = st.columns([3, 1])
        deck = st.session_state.get("quiz_deck", [])
        top_c1.info(f"테스트 진행 중 · 총 **{len(deck)}문제** (문항별 풀이 시간 정밀 기록 중)")
        if top_c2.button("테스트 중단 / 다시 설정"):
            st.session_state.test_started = False
            st.rerun()

        if deck:
            is_lc_mode = quiz_domain.startswith("LC")
            is_part5_mode = quiz_domain.startswith("Part 5")
            is_mc_mode = quiz_format.startswith("객관식")

            if is_lc_mode:
                for item in deck:
                    w = item["word"]
                    if w not in st.session_state.audio_cache:
                        try:
                            st.session_state.audio_cache[w] = generate_toeic_audio(w)
                        except Exception:
                            st.session_state.audio_cache[w] = None

            if is_mc_mode:
                all_meanings = words_df["meaning"].dropna().unique().tolist()
                all_words = words_df["word"].dropna().unique().tolist()
                for item in deck:
                    w = item["word"]
                    cache_key = f"{'P5' if is_part5_mode else 'STD'}_{w}"
                    if cache_key not in st.session_state.mc_choices:
                        if is_part5_mode:
                            distractors = [x for x in all_words if x.lower() != w.lower()]
                            wrong_opts = random.sample(distractors, min(3, len(distractors)))
                            options = wrong_opts + [w]
                        else:
                            correct_m = item["meaning"]
                            distractors = [m for m in all_meanings if m != correct_m]
                            wrong_opts = random.sample(distractors, min(3, len(distractors)))
                            options = wrong_opts + [correct_m]
                        random.shuffle(options)
                        st.session_state.mc_choices[cache_key] = options

            with st.container(border=True):
                user_responses = []
                for idx, item in enumerate(deck, 1):
                    w = item["word"]
                    ex = item.get("example", "")

                    if is_part5_mode:
                        blank_ex = make_blank_sentence(w, ex)
                        if blank_ex:
                            st.markdown(f"**Q{idx}. [Part 5 문맥 빈칸]** 다음 문장의 빈칸에 들어갈 알맞은 영어 단어를 고르세요. *(힌트: {item['meaning']})*")
                            st.markdown(f"> {blank_ex}")
                        else:
                            st.markdown(f"**Q{idx}. [Part 5 어휘]** `[{item['part_of_speech']}]` **'{item['meaning']}'**의 뜻을 가진 영어 단어는?")
                    elif not is_lc_mode:
                        st.markdown(f"**Q{idx}. [{item['part_of_speech']}] {w}**")
                    else:
                        st.markdown(f"**Q{idx}. [LC 리스닝]** 원어민 발음을 듣고 알맞은 답을 고르거나 입력하세요.")
                        audio_data = st.session_state.audio_cache.get(w)
                        if audio_data:
                            audio_bytes, accent_label = audio_data
                            st.caption(f"출제 성우 억양: **{accent_label}**")
                            st.audio(audio_bytes, format="audio/mp3")

                    if is_mc_mode:
                        cache_key = f"{'P5' if is_part5_mode else 'STD'}_{w}"
                        opts = st.session_state.mc_choices.get(cache_key, [w if is_part5_mode else item["meaning"]])
                        selected_opt = st.radio(
                            "정답 선택:",
                            opts,
                            index=None,
                            key=f"mc_{idx}_{cache_key}",
                            on_change=record_question_timestamp,
                            args=(idx,)
                        )
                        user_responses.append((item, selected_opt or "", selected_opt or ""))
                    else:
                        if is_part5_mode:
                            ans_word = st.text_input(
                                f"Q{idx} 알맞은 영어 단어 입력",
                                key=f"p5_{idx}_{w}",
                                on_change=record_question_timestamp,
                                args=(idx,)
                            )
                            user_responses.append((item, ans_word.strip(), item["meaning"]))
                        elif not is_lc_mode:
                            ans_meaning = st.text_input(
                                f"Q{idx} 한글 뜻 입력",
                                key=f"rc_sub_{idx}_{w}",
                                on_change=record_question_timestamp,
                                args=(idx,)
                            )
                            user_responses.append((item, w, ans_meaning.strip()))
                        else:
                            c1, c2 = st.columns(2)
                            ans_spell = c1.text_input(
                                f"Q{idx} 들리는 영어 단어(스펠링)",
                                key=f"lc_sp_{idx}_{w}",
                                on_change=record_question_timestamp,
                                args=(idx,)
                            )
                            ans_meaning = c2.text_input(
                                f"Q{idx} 단어의 한글 뜻",
                                key=f"lc_mn_{idx}_{w}",
                                on_change=record_question_timestamp,
                                args=(idx,)
                            )
                            user_responses.append((item, ans_spell.strip(), ans_meaning.strip()))
                    st.divider()

                grade_btn = st.button("답안 제출 및 채점하기", type="primary", use_container_width=True)

            if not is_mc_mode:
                enable_quiz_enter_navigation()

            if grade_btn:
                submit_time = time.time()
                start_time = st.session_state.get("quiz_start_time", submit_time)
                ts_dict = st.session_state.get("q_timestamps", {})

                item_secs = []
                prev_t = start_time
                for idx in range(1, len(deck) + 1):
                    if idx in ts_dict and ts_dict[idx] >= prev_t:
                        diff = round(max(ts_dict[idx] - prev_t, 0.3), 1)
                        prev_t = ts_dict[idx]
                    else:
                        rem_questions = max(len(deck) - idx + 1, 1)
                        diff = round(max((submit_time - prev_t) / rem_questions, 0.3), 1)
                        prev_t = min(prev_t + diff, submit_time)
                    item_secs.append(diff)

                current_test_avg = round(sum(item_secs) / len(item_secs), 1)

                today_str = datetime.now().strftime("%Y-%m-%d")
                new_logs = []
                correct_cnt = 0

                st.info(f"**이번 테스트 문항 평균 인지 시간: {current_test_avg}초** (평균보다 오래 걸린 단어는 복습 우선순위가 상향됩니다)")

                for (item, u_spell, u_meaning), q_sec in zip(user_responses, item_secs):
                    w = item["word"]
                    m = item["meaning"]
                    q_min = max(round(q_sec / 60.0, 2), 0.1)

                    if is_part5_mode:
                        is_correct = 1 if (u_spell.lower() == w.lower()) else 0
                    elif is_mc_mode:
                        is_correct = 1 if (u_meaning == m) else 0
                    else:
                        if not is_lc_mode:
                            is_correct = 1 if (u_meaning and u_meaning in m) else 0
                        else:
                            spell_ok = (u_spell.lower() == w.lower())
                            meaning_ok = bool(u_meaning and u_meaning in m)
                            is_correct = 1 if (spell_ok and meaning_ok) else 0

                    is_slow = q_sec > current_test_avg

                    if is_correct:
                        correct_cnt += 1
                        if is_slow:
                            st.warning(f"[정답 · 시간 지연] **{w}** ({m}) — **{q_sec}초** (이번 평균 {current_test_avg}초 초과 → 복습 우선 노출 반영)")
                        else:
                            st.success(f"[정답] **{w}** ({m}) — **{q_sec}초** (평균 이내 빠른 인지)")
                    else:
                        words_df.loc[words_df["word"] == w, "wrong_count"] += 1
                        memo_val = item["last_memo"]
                        hint_msg = f"메모 힌트: '{memo_val}'" if memo_val else "저장된 메모 없음"
                        st.error(f"[오답] **{w}** ({m}) — **{q_sec}초** | {hint_msg}")

                    recorded_und = 2 if (is_correct and is_slow) else 3

                    new_logs.append({
                        "date": today_str, "word": w, "part_of_speech": item["part_of_speech"],
                        "minutes": q_min, "response_sec": q_sec,
                        "quiz_result": is_correct, "understanding": recorded_und, "memo": item["last_memo"]
                    })

                logs_df = pd.concat([logs_df, pd.DataFrame(new_logs)], ignore_index=True)
                save_data(words_df, logs_df, current_user)
                st.session_state.test_started = False
                st.subheader(f"채점 완료: {len(deck)}문제 중 {correct_cnt}개 정답 ({round(correct_cnt/len(deck)*100, 1)}% · 평균 {current_test_avg}초)")

# ---------------------------------------------------------
# 6. RECORDS (날짜별 학습한 단어 · 시험 본 단어 · 정답 수 상세 기록 창)
# ---------------------------------------------------------
elif menu == "RECORDS · 일별 학습 기록":
    st.title(f"{display_name} 님의 일별 학습 & 시험 기록")
    st.caption("날짜별로 학습한 단어 수, 시험 본 단어 수, 정답 수 및 단어별 상세 결과를 확인합니다.")

    if logs_df.empty:
        st.info("아직 저장된 학습 및 시험 기록이 없습니다. WORKSHEET, STUDY 또는 TEST를 진행하면 이곳에 자동 기록됩니다.")
    else:
        today_str = datetime.now().strftime("%Y-%m-%d")
        all_dates = sorted(logs_df["date"].dropna().unique().tolist(), reverse=True)

        today_all = logs_df[logs_df["date"] == today_str]
        today_studied = today_all[today_all["quiz_result"].isna()]
        today_tested = today_all[today_all["quiz_result"].notna()].copy()
        today_correct = int(today_tested["quiz_result"].astype(float).sum()) if not today_tested.empty else 0

        st.subheader(f"오늘({today_str})의 활동 요약")
        sc1, sc2, sc3, sc4 = st.columns(4)
        sc1.metric("오늘 학습한 단어", f"{today_studied['word'].nunique()}개")
        sc2.metric("오늘 시험 본 문제", f"{len(today_tested)}문제")
        sc3.metric("오늘 맞힌 정답 수", f"{today_correct}개")
        today_rate = round(today_correct / len(today_tested) * 100, 1) if len(today_tested) > 0 else 0.0
        sc4.metric("오늘 시험 정답률", f"{today_rate}%")

        st.markdown("---")
        st.subheader("전체 날짜별 요약 기록표")
        summary_rows = []
        for d in all_dates:
            sub = logs_df[logs_df["date"] == d]
            s_part = sub[sub["quiz_result"].isna()]
            t_part = sub[sub["quiz_result"].notna()]
            t_cnt = len(t_part)
            c_cnt = int(t_part["quiz_result"].astype(float).sum()) if t_cnt > 0 else 0
            w_cnt = t_cnt - c_cnt
            acc_val = round(c_cnt / t_cnt * 100, 1) if t_cnt > 0 else 0.0

            summary_rows.append({
                "날짜": d,
                "학습한 단어 수": s_part["word"].nunique(),
                "시험 본 문제 수": t_cnt,
                "정답 수": c_cnt,
                "오답 수": w_cnt,
                "정답률(%)": acc_val
            })
        summary_df = pd.DataFrame(summary_rows)
        st.dataframe(summary_df, use_container_width=True, hide_index=True)

        st.markdown("---")
        st.subheader("날짜별 상세 단어 기록 조회")
        selected_date = st.selectbox("조회할 날짜를 선택하세요", all_dates, index=0)
        day_logs = logs_df[logs_df["date"] == selected_date].copy()

        tab_d_test, tab_d_study = st.tabs(["해당 날짜 시험 · 학습지 내역", "해당 날짜 학습 모드 내역"])

        with tab_d_test:
            d_test = day_logs[day_logs["quiz_result"].notna()].copy()
            if d_test.empty:
                st.caption("해당 날짜에는 시험 기록이 없습니다.")
            else:
                d_test["결과"] = d_test["quiz_result"].apply(lambda x: "정답" if float(x) == 1.0 else "오답")
                meaning_map = dict(zip(words_df["word"], words_df["meaning"]))
                d_test["뜻"] = d_test["word"].map(meaning_map).fillna("-")
                show_test = d_test[["word", "part_of_speech", "뜻", "결과", "response_sec", "memo"]].iloc[::-1]
                show_test.columns = ["단어", "품사", "뜻", "채점 결과", "개별 응답 시간(초)", "폴더/메모"]
                st.dataframe(show_test, use_container_width=True, hide_index=True)

        with tab_d_study:
            d_study = day_logs[day_logs["quiz_result"].isna()].copy()
            if d_study.empty:
                st.caption("해당 날짜에는 학습 모드 기록이 없습니다.")
            else:
                meaning_map = dict(zip(words_df["word"], words_df["meaning"]))
                d_study["뜻"] = d_study["word"].map(meaning_map).fillna("-")
                show_study = d_study[["word", "part_of_speech", "뜻", "understanding", "memo"]].iloc[::-1]
                show_study.columns = ["단어", "품사", "뜻", "설정 이해도(1~5)", "메모"]
                st.dataframe(show_study, use_container_width=True, hide_index=True)

# ---------------------------------------------------------
# 7. CHALLENGE (나와의 대결 & 성공 뱃지)
# ---------------------------------------------------------
elif menu == "CHALLENGE · 목표 & 뱃지":
    st.title("나와의 대결 (Self-Challenge) & 성공 뱃지")
    st.caption("어제의 나와 경쟁하며 장기 기억 뱃지를 모아보세요.")

    quiz_logs = logs_df.dropna(subset=["quiz_result"]).copy()
    total_q = len(quiz_logs)
    today_str = datetime.now().strftime("%Y-%m-%d")

    st.subheader("어제의 나 vs 오늘의 나")
    if total_q == 0:
        st.info("아직 퀴즈 기록이 없습니다. 학습지나 시험을 한 번 치르면 기록 비교가 시작됩니다.")
    else:
        quiz_logs["quiz_result"] = quiz_logs["quiz_result"].astype(float)
        today_logs = quiz_logs[quiz_logs["date"] == today_str]
        past_logs = quiz_logs[quiz_logs["date"] < today_str]

        today_acc = round(today_logs["quiz_result"].mean() * 100, 1) if not today_logs.empty else 0.0
        past_acc = round(past_logs["quiz_result"].mean() * 100, 1) if not past_logs.empty else 0.0

        c1, c2 = st.columns(2)
        c1.metric("과거(어제까지) 평균 정답률", f"{past_acc}%")
        c2.metric("오늘의 정답률", f"{today_acc}%", delta=f"{round(today_acc - past_acc, 1)}%p")

    st.markdown("---")
    st.subheader("나의 성취 뱃지 컬렉션")
    goal_target = st.number_input("달성하고 싶은 목표 정답률(%) 입력", min_value=50, max_value=100, value=85, step=5)
    mastered_cnt = len(analyzed_df[analyzed_df["memory_stage"] == "장기 기억 정착 (Mastered)"])

    badges = [
        ("Level 1 · 첫 발걸음", "첫 번째 학습지/퀴즈 응시 완료", total_q >= 1),
        ("Level 2 · 꾸준한 학습자", "누적 20문제 이상 풀이 달성", total_q >= 20),
        (f"Level 3 · 목표 달성 ({goal_target}%)", f"누적 정답률 {goal_target}% 이상 돌파", total_q >= 5 and my_acc >= goal_target),
        ("Level 4 · 장기 기억 정착가", "장기 기억 정착 단어 5개 이상 달성", mastered_cnt >= 5),
        ("Level 5 · 토익 어휘 고수", "누적 50문제 이상 & 정답률 90% 이상", total_q >= 50 and my_acc >= 90.0),
    ]

    cols = st.columns(len(badges))
    for col, (title, desc, unlocked) in zip(cols, badges):
        if unlocked:
            col.success(f"**{title}**\n\n[획득 완료]\n\n({desc})")
        else:
            col.warning(f"**{title}**\n\n[미달성]\n\n({desc})")

# ---------------------------------------------------------
# 8. WRONG NOTE (정답률 60% 미만 오답노트)
# ---------------------------------------------------------
elif menu == "WRONG NOTE · 취약 오답노트":
    st.title("복습 필요 단어장 (정답률 60% 미만)")
    vulnerable_df = analyzed_df[
        (analyzed_df["attempts"] >= 1) & (analyzed_df["accuracy"] < 60.0)
    ].sort_values(by="accuracy", ascending=True)

    if vulnerable_df.empty:
        st.success("현재 누적 정답률 60% 미만인 취약 단어가 없습니다.")
    else:
        display_df = vulnerable_df[["word", "part_of_speech", "meaning", "attempts", "accuracy", "avg_response_sec", "last_memo"]]
        display_df.columns = ["단어", "품사", "뜻", "시도횟수", "정답률(%)", "평균응답(초)", "메모"]
        st.dataframe(display_df, use_container_width=True, hide_index=True)