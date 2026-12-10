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

st.set_page_config(page_title="TOEIC Mate · iOS & Analog Workbook", layout="wide")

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

def apply_ios_and_analog_workbook_system(size_label: str, font_family_label: str):
    """전체 웹: iOS 미니멀 무드 / 학습지: 3D 책장 주르륵 펼침 + 양면 종이 교재 아날로그 무드"""
    size_map = {
        "작게 (14px)": 14,
        "보통 (16px)": 16,
        "크게 (18px)": 18,
        "아주 크게 (20px)": 20,
    }
    family_map = {
        "기본 산세리프 (SF Pro / Pretendard)": "-apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Pretendard', 'Apple SD Gothic Neo', sans-serif",
        "고딕체 (Pretendard / 맑은 고딕)": "'Pretendard', 'Malgun Gothic', 'Apple SD Gothic Neo', sans-serif",
        "명조체 (지문 가독성)": "'Noto Serif KR', 'Batang', Georgia, serif",
    }
    px = size_map.get(size_label, 16)
    ff = family_map.get(font_family_label, family_map["기본 산세리프 (SF Pro / Pretendard)"])

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Caveat:wght@600;700&family=Noto+Serif+KR:wght@400;600;700&display=swap');

        /* 1. 전체 웹 페이지: 깔끔한 iOS 무드 (#F2F2F7) */
        .stApp {{
            background-color: #F2F2F7 !important;
            color: #1D1D1F !important;
            font-family: {ff} !important;
        }}
        .block-container {{
            padding-top: 2rem !important;
            padding-bottom: 3.5rem !important;
            max-width: 1220px !important;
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
            color: #8E8E93 !important;
        }}
        h1 {{
            font-size: {px + 12}px !important;
            font-weight: 700 !important;
            letter-spacing: -0.025em !important;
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

        /* 2. iOS 사이드바 */
        section[data-testid="stSidebar"] {{
            background-color: rgba(255, 255, 255, 0.92) !important;
            backdrop-filter: blur(20px) !important;
            border-right: 1px solid #E5E5EA !important;
        }}
        section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label {{
            padding: 8px 12px !important;
            border-radius: 11px !important;
            transition: background-color 0.15s ease;
        }}
        section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label:hover {{
            background-color: #F2F2F7 !important;
        }}

        /* 3. iOS 기본 카드 컨테이너 */
        div[data-testid="stVerticalBlockBorderWrapper"],
        div[data-testid="stForm"] {{
            background-color: #FFFFFF !important;
            border: 1px solid rgba(0, 0, 0, 0.06) !important;
            border-radius: 20px !important;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.03) !important;
            padding: 1.35rem !important;
        }}

        /* 4. iOS Metric 위젯 */
        div[data-testid="stMetric"] {{
            background-color: #FFFFFF !important;
            border-radius: 18px !important;
            padding: 1.1rem 1.3rem !important;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.03) !important;
            border: 1px solid rgba(0, 0, 0, 0.05) !important;
        }}

        /* 5. iOS 캡슐 버튼 */
        .stButton > button {{
            border-radius: 980px !important;
            font-weight: 500 !important;
            padding: 0.45rem 1.25rem !important;
            border: 1px solid #D1D1D6 !important;
            background-color: #FFFFFF !important;
            color: #1D1D1F !important;
            transition: all 0.18s ease !important;
        }}
        .stButton > button:hover {{
            background-color: #F2F2F7 !important;
            border-color: #007AFF !important;
            color: #007AFF !important;
        }}
        .stButton > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button {{
            background-color: #007AFF !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 980px !important;
            font-weight: 600 !important;
            box-shadow: 0 3px 12px rgba(0, 122, 255, 0.25) !important;
        }}
        .stButton > button[kind="primary"]:hover {{
            background-color: #0066D6 !important;
            color: #FFFFFF !important;
        }}

        /* 6. 입력창 */
        .stTextInput input,
        .stNumberInput input,
        .stTextArea textarea,
        div[data-baseweb="select"] > div {{
            background-color: #F9F9FB !important;
            border: 1px solid #D1D1D6 !important;
            border-radius: 12px !important;
            padding: 0.45rem 0.85rem !important;
        }}
        .stTextInput input:focus,
        .stTextArea textarea:focus {{
            background-color: #FFFFFF !important;
            border: 1.5px solid #007AFF !important;
            box-shadow: 0 0 0 3px rgba(0, 122, 255, 0.15) !important;
        }}

        /* 7. 1번째 레퍼런스 이미지: 주르륵 펼쳐지는 책장(Accordion Spread) 뷰어 */
        .book-shelf-stage {{
            background: linear-gradient(180deg, #3D455C 0%, #2C3345 100%);
            border-radius: 24px;
            padding: 2.2rem 1.5rem 2.4rem 1.5rem;
            color: #FFFFFF;
            text-align: center;
            box-shadow: 0 18px 40px rgba(28, 33, 48, 0.18);
            margin-bottom: 1.2rem;
            overflow: hidden;
        }}
        .accordion-fan {{
            display: flex;
            justify-content: center;
            align-items: center;
            gap: 0px;
            margin: 1.6rem auto 1.2rem auto;
            perspective: 1400px;
        }}
        .fan-leaf-left {{
            width: 34px;
            height: 230px;
            border-radius: 8px 0 0 8px;
            box-shadow: -4px 6px 14px rgba(0,0,0,0.28);
            transform: rotateY(28deg);
            margin-right: -12px;
            border-left: 1px solid rgba(255,255,255,0.25);
        }}
        .fan-leaf-right {{
            width: 34px;
            height: 230px;
            border-radius: 0 8px 8px 0;
            box-shadow: 4px 6px 14px rgba(0,0,0,0.28);
            transform: rotateY(-28deg);
            margin-left: -12px;
            border-right: 1px solid rgba(255,255,255,0.25);
        }}
        .fan-center-spread {{
            width: 340px;
            height: 256px;
            background: #FAF8F3;
            border-radius: 12px;
            display: flex;
            box-shadow: 0 16px 36px rgba(0,0,0,0.38);
            z-index: 10;
            color: #1D1D1F;
            position: relative;
            overflow: hidden;
            border: 1px solid #E5DFD3;
        }}
        .fan-center-spread::after {{
            content: "";
            position: absolute;
            top: 0;
            bottom: 0;
            left: 50%;
            width: 18px;
            transform: translateX(-50%);
            background: linear-gradient(90deg, rgba(0,0,0,0) 0%, rgba(0,0,0,0.08) 50%, rgba(0,0,0,0) 100%);
        }}

        /* 8. 양면 학습지 펼침 애니메이션 */
        @keyframes spreadPagesOpen {{
            0% {{
                opacity: 0;
                transform: perspective(1600px) scaleX(0.86) rotateX(4deg);
            }}
            100% {{
                opacity: 1;
                transform: perspective(1600px) scaleX(1) rotateX(0deg);
            }}
        }}
        .analog-spread-animate {{
            animation: spreadPagesOpen 0.55s cubic-bezier(0.22, 1, 0.36, 1) forwards;
        }}

        /* 9. 4번째 레퍼런스 이미지: 실제 종이 교재 양면 레이아웃 (Left & Right Pages) */
        .paper-page-left {{
            background-color: #FAF8F3;
            background-image: radial-gradient(#E5E0D5 0.6px, transparent 0.6px);
            background-size: 16px 16px;
            border: 1px solid #DFD9CC;
            border-right: 2px solid #D3CCBE;
            border-radius: 14px 4px 4px 14px;
            padding: 1.6rem 1.5rem;
            box-shadow: -6px 8px 24px rgba(0, 0, 0, 0.06), inset -12px 0 18px -10px rgba(0, 0, 0, 0.07);
            font-family: 'Noto Serif KR', 'Pretendard', serif;
        }}
        .paper-page-right {{
            background-color: #FAF8F3;
            background-image: radial-gradient(#E5E0D5 0.6px, transparent 0.6px);
            background-size: 16px 16px;
            border: 1px solid #DFD9CC;
            border-left: 2px solid #D3CCBE;
            border-radius: 4px 14px 14px 4px;
            padding: 1.6rem 1.5rem;
            box-shadow: 6px 8px 24px rgba(0, 0, 0, 0.06), inset 12px 0 18px -10px rgba(0, 0, 0, 0.07);
            font-family: 'Noto Serif KR', 'Pretendard', serif;
        }}
        .lesson-header-box {{
            display: flex;
            align-items: center;
            gap: 12px;
            border-bottom: 2px solid #2C2C2E;
            padding-bottom: 10px;
            margin-bottom: 16px;
        }}
        .lesson-badge {{
            background: #89B4C4;
            color: #FFFFFF;
            font-weight: 800;
            font-size: 18px;
            padding: 6px 12px;
            border-radius: 6px;
            font-family: -apple-system, sans-serif;
        }}
        .section-alpha-bar {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            border-top: 1.5px solid #2C2C2E;
            border-bottom: 1px solid #C7C2B6;
            padding: 5px 4px;
            margin: 14px 0 10px 0;
            font-size: 14px;
            font-weight: 700;
            color: #1D1D1F;
        }}
        .alpha-square {{
            display: inline-block;
            width: 20px;
            height: 20px;
            line-height: 20px;
            text-align: center;
            border: 1.2px solid #2C2C2E;
            font-size: 12px;
            font-weight: 700;
            margin-right: 6px;
            background: #FFFFFF;
        }}
        .focus-pill {{
            background: #2C2C2E;
            color: #FFFFFF;
            font-size: 10px;
            padding: 2px 7px;
            border-radius: 3px;
            font-family: -apple-system, sans-serif;
            letter-spacing: 0.04em;
        }}
        .grammar-rule-box {{
            background: #F2EFE7;
            border: 1px solid #DCD6C8;
            border-radius: 6px;
            padding: 9px 12px;
            font-size: 13px;
            color: #3A3A3C;
            margin-top: 8px;
            margin-bottom: 12px;
        }}
        .exercises-title {{
            text-align: center;
            font-size: 20px;
            font-weight: 800;
            letter-spacing: 0.14em;
            color: #3A3A3C;
            border-bottom: 2px solid #2C2C2E;
            padding-bottom: 8px;
            margin-bottom: 14px;
            font-family: -apple-system, sans-serif;
        }}

        /* 10. 2·3번째 레퍼런스 이미지: 빨간 펜 손글씨 & 형광펜 첨삭 효과 */
        .red-pen-check {{
            color: #D93829;
            font-family: 'Caveat', cursive;
            font-size: 22px;
            font-weight: 700;
        }}
        .red-pen-note {{
            color: #C92A2A;
            background: rgba(255, 235, 235, 0.75);
            border-left: 3px solid #D93829;
            padding: 6px 10px;
            border-radius: 4px;
            font-size: 13px;
            margin-top: 4px;
            margin-bottom: 8px;
        }}
        .highlighter-yellow {{
            background: linear-gradient(transparent 45%, #FFF066 45%);
            padding: 0 3px;
            font-weight: 600;
        }}
        .highlighter-green {{
            background: linear-gradient(transparent 45%, #B8F2A6 45%);
            padding: 0 3px;
            font-weight: 600;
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
        return pattern.sub("(          )", example, count=1)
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

def enable_worksheet_enter_navigation():
    components.html(
        """
        <script>
        const doc = window.parent.document;
        setTimeout(() => {
            const allTextInputs = Array.from(doc.querySelectorAll('input[type="text"]'));
            const wsInputs = allTextInputs.filter(el => {
                const label = el.getAttribute("aria-label") || "";
                return label.includes("번 주관식 답안");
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
                                    const submitBtn = buttons.find(b => b.innerText.includes("학습지 채점 및 빨간펜 첨삭하기"));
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

# 기본 디자인 시스템 적용
apply_ios_and_analog_workbook_system("보통 (16px)", "기본 산세리프 (SF Pro / Pretendard)")

# =========================================================
# 0. 사용자 인증(로그인 / 회원가입) 게이트 (iOS 스타일)
# =========================================================
if "current_user" not in st.session_state:
    st.session_state.current_user = None
    st.session_state.display_name = ""

if not st.session_state.current_user:
    st.markdown("<br>", unsafe_allow_html=True)
    col_left, col_center, col_right = st.columns([1.1, 1.8, 1.1])
    with col_center:
        with st.container(border=True):
            st.markdown("<h1 style='text-align: center;'>TOEIC Mate</h1>", unsafe_allow_html=True)
            st.markdown(
                "<p style='text-align: center; color: #8E8E93; margin-bottom: 1.4rem;'>"
                "iOS 미니멀 인터페이스와 아날로그 종이 학습지가 결합된 개인 맞춤형 토익 워크북"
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
                            st.success("환영합니다. 나만의 전용 단어장과 학습지가 생성되었습니다.")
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

# 스피드 덱 시험을 학습지(WORKSHEET · 스피드 덱 학습지) 안으로 통합한 7개 메뉴
MENU_ITEMS = [
    "HOME · 기억 정착 & 성장",
    "WORKSHEET · 아날로그 학습지 & 시험",
    "VOCAB · 단어장 관리",
    "STUDY · 발음 & 문맥 학습",
    "RECORDS · 일별 학습 기록",
    "CHALLENGE · 목표 & 뱃지",
    "WRONG NOTE · 취약 오답노트"
]

if "nav_menu" not in st.session_state:
    st.session_state.nav_menu = "WORKSHEET · 아날로그 학습지 & 시험"

st.sidebar.markdown("<h2 style='margin-bottom: 0.2rem;'>TOEIC Mate</h2>", unsafe_allow_html=True)
st.sidebar.caption(f"User · {display_name} ({current_user})")
if st.sidebar.button("로그아웃", use_container_width=True):
    st.session_state.clear()
    st.rerun()

st.sidebar.markdown("---")
menu = st.sidebar.radio(
    "MENU",
    MENU_ITEMS,
    index=MENU_ITEMS.index(st.session_state.nav_menu) if st.session_state.nav_menu in MENU_ITEMS else 1,
    key="sidebar_radio_menu"
)
st.session_state.nav_menu = menu

st.sidebar.markdown("---")
avail_min = st.sidebar.slider("자투리 시간 / 학습지 분량 설정 (분)", min_value=2, max_value=20, value=6)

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
apply_ios_and_analog_workbook_system(font_size_choice, font_family_choice)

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
# 1. HOME (iOS 스타일 대시보드)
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
            st.caption("아직 시험 기록이 없습니다. WORKSHEET 탭에서 오늘의 학습지를 펼쳐 학습을 시작해보세요.")
        elif my_acc >= target_acc:
            st.success(f"목표 정답률({target_acc}%)을 달성했습니다. (현재 {my_acc}%)")
        else:
            st.info(f"목표 정답률({target_acc}%)까지 **{round(target_acc - my_acc, 1)}%p** 남았습니다.")

    st.markdown("---")
    st.subheader("날짜별 학습량 & 정답률 성장 기록")
    if quiz_logs.empty:
        st.caption("학습지를 풀면 날짜별 푼 문제 수, 정답 수, 정답률 변화 그래프가 누적됩니다.")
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
                st.caption("학습지 문제를 1회 이상 풀면 품사별 정답률 그래프가 표시됩니다.")
            else:
                pos_perf = tested_words.groupby("part_of_speech")["accuracy"].mean().round(1).reset_index()
                pos_perf.columns = ["품사", "평균 정답률(%)"]
                st.bar_chart(pos_perf.set_index("품사"))

# ---------------------------------------------------------
# 2. WORKSHEET (1번 사진 주르륵 펼침 책장 + 4번 사진 양면 종이 교재 + 2·3번 사진 아날로그 빨간펜 첨삭)
# ---------------------------------------------------------
elif menu == "WORKSHEET · 아날로그 학습지 & 시험":
    today_dt = datetime.now()
    today_str = today_dt.strftime("%Y-%m-%d")
    weekday_str = today_dt.strftime("%Y. %m. %d (%a)")

    quiz_logs = logs_df.dropna(subset=["quiz_result"]).copy()
    # 누적 완료 회차(호수) 및 권수 계산 (10회차 = 1권 완성)
    completed_sessions = len(quiz_logs) // 8 if not quiz_logs.empty else 0
    current_issue = completed_sessions + 1
    volume_num = ((current_issue - 1) // 10) + 1
    page_in_vol = ((current_issue - 1) % 10) + 1

    if "ws_unfolded" not in st.session_state:
        st.session_state.ws_unfolded = False

    def record_ws_timestamp(q_idx: int):
        now_t = time.time()
        ts_dict = st.session_state.get("ws_q_timestamps", {})
        ts_dict[q_idx] = now_t
        st.session_state.ws_q_timestamps = ts_dict

    # -----------------------------------------------------
    # [상태 A] 1번째 레퍼런스 이미지: 학습지가 주르륵 펼쳐져 쌓인 아코디언 책장 뷰
    # -----------------------------------------------------
    if not st.session_state.ws_unfolded:
        # 좌우로 쌓인 학습지 권/페이지 색상 팔레트 (1번 이미지처럼 다채로운 표지 결 표현)
        left_palette = ["#EAE6DF", "#1F293D", "#F4F1EA", "#D97B29", "#EFECE4", "#9AA5B1"]
        right_palette = ["#829AB1", "#FAF8F3", "#3E4C59", "#E6E2D8", "#52606D", "#D9E2EC"]

        # 학습 누적량에 따라 좌우에 쌓이는 페이지 장수 증가 (최소 3장 ~ 최대 6장)
        leaf_count = min(max(3, current_issue + 2), 6)
        left_leaves_html = "".join(
            f'<div class="fan-leaf-left" style="background:{left_palette[i % len(left_palette)]}; height:{215 + i*4}px;"></div>'
            for i in range(leaf_count)
        )
        right_leaves_html = "".join(
            f'<div class="fan-leaf-right" style="background:{right_palette[i % len(right_palette)]}; height:{235 - i*4}px;"></div>'
            for i in range(leaf_count)
        )

        st.markdown(
            f"""
            <div class="book-shelf-stage">
                <div style="font-size:26px; font-weight:700; letter-spacing:-0.02em;">Daily Workbook</div>
                <div style="font-size:13px; color:#CBD2D9; margin-top:4px;">
                    ✓ 제 {volume_num}권 · 누적 {current_issue}번째 학습지 (학습할수록 좌우 페이지가 두껍게 쌓입니다)
                </div>
                <div class="accordion-fan">
                    {left_leaves_html}
                    <div class="fan-center-spread">
                        <div style="flex:1; padding:18px 14px; text-align:left; border-right:1px dashed #D8D2C5;">
                            <div style="display:inline-block; background:#89B4C4; color:#FFF; font-size:10px; font-weight:700; padding:2px 7px; border-radius:4px;">LESSON {volume_num}-{page_in_vol}</div>
                            <div style="font-size:14px; font-weight:800; margin-top:6px; color:#1D1D1F;">오늘의 핵심 어휘</div>
                            <div style="font-size:10px; color:#6E6E73; margin-top:4px;">스피드 덱 알고리즘 선별</div>
                            <div style="margin-top:12px; font-family:'Caveat', cursive; font-size:16px; color:#4A4A45;">
                                Study Smart,<br>Every Single Day!
                            </div>
                            <div style="margin-top:16px; border-top:1px solid #E5DFD3; padding-top:8px; font-size:10px; color:#86868B;">
                                누적 정답률: {my_acc}%
                            </div>
                        </div>
                        <div style="flex:1; padding:18px 14px; text-align:left;">
                            <div style="font-size:11px; font-weight:800; letter-spacing:0.1em; color:#3A3A3C; text-align:center;">EXERCISES</div>
                            <div style="font-size:10px; color:#6E6E73; margin-top:8px;">A. 핵심 어휘 뜻 매칭</div>
                            <div style="font-size:10px; color:#6E6E73; margin-top:4px;">B. Part 5 문맥 빈칸 추론</div>
                            <div style="font-size:10px; color:#6E6E73; margin-top:4px;">C. 원어민 LC 발음 청취</div>
                            <div style="font-size:10px; color:#6E6E73; margin-top:4px;">D. 실전 영단어 쓰기</div>
                            <div style="margin-top:18px; text-align:right; font-family:'Caveat', cursive; font-size:18px; color:#D93829;">
                                Ready to unfold?
                            </div>
                        </div>
                    </div>
                    {right_leaves_html}
                </div>
                <div style="font-size:12px; color:#BCCCDC;">
                    {weekday_str} · {display_name} 님의 개인 맞춤형 아날로그 학습지 & 스피드 덱 시험
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        c_sp1, c_open, c_sp2 = st.columns([1.2, 1.6, 1.2])
        with c_open:
            if st.button(f"제 {volume_num}권 {page_in_vol}호 학습지 양면 펼치기", type="primary", use_container_width=True):
                ws_deck, est_t = create_smart_deck(analyzed_df, available_minutes=float(avail_min))
                # 양면 교재 구성을 위해 최소 4문제 ~ 최대 8문제(A, B, C, D 각 2문제씩) 구성
                target_len = min(max(len(ws_deck), 4), 8)
                st.session_state.worksheet_deck = ws_deck[:target_len]
                st.session_state.ws_est_time = est_t
                st.session_state.ws_mc_choices = {}
                st.session_state.ws_audio_cache = {}
                st.session_state.ws_start_time = time.time()
                st.session_state.ws_q_timestamps = {}
                st.session_state.ws_graded = False
                st.session_state.ws_unfolded = True
                st.rerun()

    # -----------------------------------------------------
    # [상태 B] 4번 사진(양면 교재 펼침) + 2·3번 사진(아날로그 종이 공부 & 빨간펜 첨삭)
    # -----------------------------------------------------
    else:
        if "worksheet_deck" not in st.session_state or not st.session_state.worksheet_deck:
            ws_deck, est_t = create_smart_deck(analyzed_df, available_minutes=float(avail_min))
            st.session_state.worksheet_deck = ws_deck[:8]
            st.session_state.ws_est_time = est_t
            st.session_state.ws_mc_choices = {}
            st.session_state.ws_audio_cache = {}
            st.session_state.ws_start_time = time.time()
            st.session_state.ws_q_timestamps = {}
            st.session_state.ws_graded = False

        ws_deck = st.session_state.get("worksheet_deck", [])
        total_q = len(ws_deck)

        # 객관식 보기 & 오디오 미리 캐싱
        all_meanings = words_df["meaning"].dropna().unique().tolist()
        all_words = words_df["word"].dropna().unique().tolist()
        for idx, item in enumerate(ws_deck):
            w = item["word"]
            # Section A(앞 25%): 객관식 뜻 고르기 / Section B(다음 25%): Part 5 객관식 빈칸 / Section C(다음 25%): LC 청취 / Section D(나머지): 주관식 스펠링
            q_type = idx % 4
            if q_type == 0:
                ck = f"A_{w}"
                if ck not in st.session_state.ws_mc_choices:
                    distractors = [m for m in all_meanings if m != item["meaning"]]
                    opts = random.sample(distractors, min(3, len(distractors))) + [item["meaning"]]
                    random.shuffle(opts)
                    st.session_state.ws_mc_choices[ck] = opts
            elif q_type == 1:
                ck = f"B_{w}"
                if ck not in st.session_state.ws_mc_choices:
                    distractors = [x for x in all_words if x.lower() != w.lower()]
                    opts = random.sample(distractors, min(3, len(distractors))) + [w]
                    random.shuffle(opts)
                    st.session_state.ws_mc_choices[ck] = opts
            elif q_type == 2:
                if w not in st.session_state.ws_audio_cache:
                    try:
                        st.session_state.ws_audio_cache[w] = generate_toeic_audio(w)
                    except Exception:
                        st.session_state.ws_audio_cache[w] = None

        # 상단 iOS 미니멀 컨트롤 바
        top_c1, top_c2, top_c3 = st.columns([2.6, 1.2, 1.2])
        with top_c1:
            st.caption(f"제 {volume_num}권 {page_in_vol}호 · 스피드 덱 맞춤 출제 ({total_q}문항 · 문항별 인지 속도 자동 측정 중)")
        with top_c2:
            if st.button("학습지 책장으로 돌아가기", use_container_width=True):
                st.session_state.ws_unfolded = False
                st.rerun()
        with top_c3:
            if st.button("새 학습지 다시 뽑기", use_container_width=True):
                ws_deck, est_t = create_smart_deck(analyzed_df, available_minutes=float(avail_min))
                st.session_state.worksheet_deck = ws_deck[:min(max(len(ws_deck), 4), 8)]
                st.session_state.ws_mc_choices = {}
                st.session_state.ws_audio_cache = {}
                st.session_state.ws_start_time = time.time()
                st.session_state.ws_q_timestamps = {}
                st.session_state.ws_graded = False
                st.rerun()

        st.markdown('<div class="analog-spread-animate">', unsafe_allow_html=True)

        # 4번 레퍼런스 이미지: 왼쪽 페이지(개념·어휘 정리 노트) & 오른쪽 페이지(EXERCISES 실전 문제지)
        left_page, right_page = st.columns([1.0, 1.15], gap="small")

        # =================================================
        # [왼쪽 페이지] LESSON 개념 및 핵심 어휘 정리 노트 (4번 사진 좌측 페이지 구조)
        # =================================================
        with left_page:
            st.markdown('<div class="paper-page-left">', unsafe_allow_html=True)
            st.markdown(
                f"""
                <div class="lesson-header-box">
                    <div class="lesson-badge">{volume_num}-{page_in_vol}</div>
                    <div>
                        <div style="font-size:11px; color:#89B4C4; font-weight:700; letter-spacing:0.06em;">DAILY LESSON</div>
                        <div style="font-size:20px; font-weight:700; color:#1D1D1F;">토익 빈출 어휘 & 문맥 패턴</div>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # 섹션별(A, B, C, D)로 왼쪽 페이지에 어휘·예문·출제 포인트 정리
            section_meta = [
                ("A", "핵심 어휘 및 품사 정리", "Focus 001"),
                ("B", "Part 5 실전 문맥 예문", "Focus 002"),
                ("C", "원어민 발음 청취 & 강세", "Focus 003"),
                ("D", "고득점 파생어 & 학습 메모", "Focus 004"),
            ]

            for sec_idx, (sec_char, sec_title, focus_code) in enumerate(section_meta):
                sec_items = [ws_deck[i] for i in range(len(ws_deck)) if i % 4 == sec_idx]
                if not sec_items:
                    continue

                st.markdown(
                    f"""
                    <div class="section-alpha-bar">
                        <div><span class="alpha-square">{sec_char}</span> {sec_title}</div>
                        <span class="focus-pill">{focus_code}</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                for item in sec_items:
                    w = item["word"]
                    pos = item["part_of_speech"]
                    m = item["meaning"]
                    ex = item.get("example", "")
                    memo = item.get("last_memo", "")

                    st.markdown(
                        f"<div><span class='highlighter-yellow'><b>{w}</b></span> <code>({pos})</code> — {m}</div>",
                        unsafe_allow_html=True,
                    )
                    if ex:
                        st.markdown(f"<div style='font-size:13px; color:#4A4A45; margin-left:10px;'>· <i>{ex}</i></div>", unsafe_allow_html=True)
                    if memo:
                        st.markdown(f"<div style='font-size:12px; color:#2B6CB0; margin-left:10px;'>✎ 메모: {memo}</div>", unsafe_allow_html=True)

                # 하단 문법/학습 팁 박스 (4번 이미지 좌측 하단 박스 디테일)
                if sec_idx == 0:
                    st.markdown(
                        """
                        <div class="grammar-rule-box">
                            <b>① 품사별 자리 공식:</b> 부사(<code>-ly</code>)는 형용사·동사를 수식하며, 명사 앞에는 형용사가 위치합니다.<br>
                            <b>② 오답 소거 팁:</b> 해석 전에 빈칸 앞뒤의 전치사·관사 구조를 먼저 확인하세요.
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

            # 아날로그 손글씨 여백 메모란 (2·3번 사진처럼 여백에 직접 필기하는 공간)
            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
            st.markdown("**✎ Margin Note (여백 필기란)**")
            ws_margin_note = st.text_area(
                "여백 필기",
                placeholder="오른쪽 문제를 풀면서 헷갈리는 선지 이유나 문장 구조를 여백에 적어보세요...",
                height=95,
                label_visibility="collapsed",
                key="ws_margin_note_input"
            )
            st.markdown('</div>', unsafe_allow_html=True)

        # =================================================
        # [오른쪽 페이지] EXERCISES 실전 문제지 (4번 사진 우측 페이지 구조 + 스피드 덱 시험 통합)
        # =================================================
        with right_page:
            st.markdown('<div class="paper-page-right">', unsafe_allow_html=True)
            st.markdown('<div class="exercises-title">EXERCISES</div>', unsafe_allow_html=True)

            user_answers = []

            # A, B, C, D 4가지 다양한 문제 형식으로 가독성 있게 배치
            exercise_groups = [
                (0, "A", "다음 영어 단어의 가장 알맞은 우리말 뜻을 고르세요."),
                (1, "B", "문맥상 빈칸 (     )에 들어갈 알맞은 어휘를 선택하세요."),
                (2, "C", "원어민 발음을 듣고 들리는 영어 단어의 철자를 적으세요."),
                (3, "D", "제시된 우리말 뜻과 예문을 보고 알맞은 영단어를 완성하세요."),
            ]

            for q_type, sec_char, sec_desc in exercise_groups:
                group_indices = [i for i in range(len(ws_deck)) if i % 4 == q_type]
                if not group_indices:
                    continue

                st.markdown(
                    f"""
                    <div class="section-alpha-bar">
                        <div><span class="alpha-square">{sec_char}</span> {sec_desc}</div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                for i in group_indices:
                    q_num = i + 1
                    item = ws_deck[i]
                    w = item["word"]
                    ex = item.get("example", "")

                    # 유형 A: 객관식 뜻 고르기
                    if q_type == 0:
                        st.markdown(f"**({q_num})** `[{item['part_of_speech']}]` **{w}**")
                        opts = st.session_state.ws_mc_choices.get(f"A_{w}", [item["meaning"]])
                        sel = st.radio(
                            f"{q_num}번 선택",
                            opts,
                            index=None,
                            horizontal=True,
                            key=f"ws_q_{q_num}_{w}",
                            label_visibility="collapsed",
                            on_change=record_ws_timestamp,
                            args=(q_num,)
                        )
                        user_answers.append((q_num, q_type, item, sel or ""))

                    # 유형 B: Part 5 문맥 빈칸 객관식
                    elif q_type == 1:
                        blank_ex = make_blank_sentence(w, ex)
                        if blank_ex:
                            st.markdown(f"**({q_num})** {blank_ex}")
                        else:
                            st.markdown(f"**({q_num})** `[{item['part_of_speech']}]` **'{item['meaning']}'**에 해당하는 영단어는?")
                        opts = st.session_state.ws_mc_choices.get(f"B_{w}", [w])
                        sel = st.radio(
                            f"{q_num}번 선택",
                            opts,
                            index=None,
                            horizontal=True,
                            key=f"ws_q_{q_num}_{w}",
                            label_visibility="collapsed",
                            on_change=record_ws_timestamp,
                            args=(q_num,)
                        )
                        user_answers.append((q_num, q_type, item, sel or ""))

                    # 유형 C: LC 발음 청취 후 주관식 스펠링 적기
                    elif q_type == 2:
                        st.markdown(f"**({q_num})** 발음을 듣고 스펠링을 적으세요. *(힌트: {item['meaning']})*")
                        audio_data = st.session_state.ws_audio_cache.get(w)
                        if audio_data:
                            audio_bytes, accent_label = audio_data
                            st.caption(f"발음 억양: {accent_label}")
                            st.audio(audio_bytes, format="audio/mp3")
                        typed = st.text_input(
                            f"{q_num}번 주관식 답안",
                            key=f"ws_q_{q_num}_{w}",
                            label_visibility="collapsed",
                            placeholder=f"({q_num}) 들리는 영단어 입력 (Enter로 다음 칸)",
                            on_change=record_ws_timestamp,
                            args=(q_num,)
                        )
                        user_answers.append((q_num, q_type, item, typed.strip()))

                    # 유형 D: 주관식 빈칸/영단어 완성하기
                    else:
                        blank_ex = make_blank_sentence(w, ex)
                        if blank_ex:
                            st.markdown(f"**({q_num})** {blank_ex} *(뜻: {item['meaning']})*")
                        else:
                            st.markdown(f"**({q_num})** `[{item['part_of_speech']}]` **{item['meaning']}**")
                        typed = st.text_input(
                            f"{q_num}번 주관식 답안",
                            key=f"ws_q_{q_num}_{w}",
                            label_visibility="collapsed",
                            placeholder=f"({q_num}) 알맞은 영단어 입력 (Enter로 다음 칸)",
                            on_change=record_ws_timestamp,
                            args=(q_num,)
                        )
                        user_answers.append((q_num, q_type, item, typed.strip()))

            st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
            grade_ws_btn = st.button("학습지 채점 및 빨간펜 첨삭하기", type="primary", use_container_width=True)
            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('</div>', unsafe_allow_html=True)
        enable_worksheet_enter_navigation()

        # =================================================
        # 채점 결과: 2·3번 레퍼런스 이미지의 아날로그 빨간펜 V 체크 & 손글씨 첨삭 피드백
        # =================================================
        if grade_ws_btn:
            submit_time = time.time()
            start_time = st.session_state.get("ws_start_time", submit_time)
            ts_dict = st.session_state.get("ws_q_timestamps", {})

            # 문항 번호순 정렬
            user_answers.sort(key=lambda x: x[0])

            item_secs = []
            prev_t = start_time
            for q_num, _, _, _ in user_answers:
                if q_num in ts_dict and ts_dict[q_num] >= prev_t:
                    diff = round(max(ts_dict[q_num] - prev_t, 0.3), 1)
                    prev_t = ts_dict[q_num]
                else:
                    rem = max(len(user_answers) - q_num + 1, 1)
                    diff = round(max((submit_time - prev_t) / rem, 0.3), 1)
                    prev_t = min(prev_t + diff, submit_time)
                item_secs.append(diff)

            current_avg_sec = round(sum(item_secs) / max(len(item_secs), 1), 1)
            new_logs = []
            correct_cnt = 0

            st.markdown("---")
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:10px;">
                        <span style="font-size:18px; font-weight:700;">빨간펜 채점 및 아날로그 오답 첨삭 리포트</span>
                        <span style="font-size:13px; color:#8E8E93;">문항 평균 인지 속도: {current_avg_sec}초</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

                for (q_num, q_type, item, u_ans), q_sec in zip(user_answers, item_secs):
                    w = item["word"]
                    m = item["meaning"]
                    q_min = max(round(q_sec / 60.0, 2), 0.1)

                    if q_type == 0:
                        is_ok = 1 if (u_ans == m) else 0
                        correct_disp = m
                    else:
                        is_ok = 1 if (u_ans.lower() == w.lower()) else 0
                        correct_disp = f"{w} ({m})"

                    is_slow = q_sec > current_avg_sec

                    if is_ok:
                        correct_cnt += 1
                        delay_tag = f" · <span style='color:#D97706;'>시간 지연({q_sec}초 > 평균 {current_avg_sec}초, 복습 우선순위 반영)</span>" if is_slow else f" · {q_sec}초"
                        st.markdown(
                            f"<div><span class='red-pen-check'>✓ ({q_num})</span> <b>{w}</b> — 정답! ({u_ans}){delay_tag}</div>",
                            unsafe_allow_html=True,
                        )
                    else:
                        words_df.loc[words_df["word"] == w, "wrong_count"] += 1
                        memo_hint = item["last_memo"] if item["last_memo"] else f"품사 [{item['part_of_speech']}] 문맥과 예문을 다시 확인하세요."
                        st.markdown(
                            f"""
                            <div class="red-pen-note">
                                <span class="red-pen-check">✗ ({q_num})</span> <b>{w}</b> — 내 답안: <s>{u_ans or '미입력'}</s> → <b>정답: {correct_disp}</b> ({q_sec}초)<br>
                                ✎ <b>빨간펜 코멘트:</b> {memo_hint}
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )

                    memo_save = f"제{volume_num}권 {page_in_vol}호 학습지"
                    if ws_margin_note.strip():
                        memo_save += f" | {ws_margin_note.strip()[:30]}"

                    new_logs.append({
                        "date": today_str,
                        "word": w,
                        "part_of_speech": item["part_of_speech"],
                        "minutes": q_min,
                        "response_sec": q_sec,
                        "quiz_result": is_ok,
                        "understanding": 2 if (is_ok and is_slow) else (3 if is_ok else 1),
                        "memo": memo_save
                    })

                logs_df = pd.concat([logs_df, pd.DataFrame(new_logs)], ignore_index=True)
                save_data(words_df, logs_df, current_user)

                score_pct = round(correct_cnt / max(len(user_answers), 1) * 100, 1)
                st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
                st.success(f"채점 완료! 총 {len(user_answers)}문항 중 {correct_cnt}개 정답 ({score_pct}점) — 학습지 책장에 자동 철해졌습니다.")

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
            st.session_state.pop("study_deck", None)
            st.session_state.pop("worksheet_deck", None)
            st.rerun()
        if rc2.button("내 모든 단어 비우기", use_container_width=True):
            empty_words = pd.DataFrame(columns=["word", "meaning", "part_of_speech", "wrong_count", "example"])
            empty_logs = pd.DataFrame(columns=["date", "word", "part_of_speech", "minutes", "response_sec", "quiz_result", "understanding", "memo"])
            save_data(empty_words, empty_logs, current_user)
            st.session_state.pop("study_deck", None)
            st.session_state.pop("worksheet_deck", None)
            st.rerun()
        if rc3.button("기본 샘플 단어장 복구 (50단어)", use_container_width=True):
            w_path, l_path = get_user_files(current_user)
            if os.path.exists(w_path):
                os.remove(w_path)
            if os.path.exists(l_path):
                os.remove(l_path)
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
# 5. RECORDS (날짜별 학습한 단어 · 시험 본 단어 · 정답 수 상세 기록 창)
# ---------------------------------------------------------
elif menu == "RECORDS · 일별 학습 기록":
    st.title(f"{display_name} 님의 일별 학습 & 시험 기록")
    st.caption("날짜별로 학습한 단어 수, 시험 본 단어 수, 정답 수 및 단어별 상세 결과를 확인합니다.")

    if logs_df.empty:
        st.info("아직 저장된 학습 및 시험 기록이 없습니다. WORKSHEET 또는 STUDY를 진행하면 이곳에 자동 기록됩니다.")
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
        sc2.metric("오늘 푼 학습지 문항", f"{len(today_tested)}문제")
        sc3.metric("오늘 맞힌 정답 수", f"{today_correct}개")
        today_rate = round(today_correct / len(today_tested) * 100, 1) if len(today_tested) > 0 else 0.0
        sc4.metric("오늘 학습지 정답률", f"{today_rate}%")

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
                "푼 학습지 문제 수": t_cnt,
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

        tab_d_test, tab_d_study = st.tabs(["해당 날짜 학습지 · 시험 내역", "해당 날짜 학습 모드 내역"])

        with tab_d_test:
            d_test = day_logs[day_logs["quiz_result"].notna()].copy()
            if d_test.empty:
                st.caption("해당 날짜에는 학습지 풀이 기록이 없습니다.")
            else:
                d_test["결과"] = d_test["quiz_result"].apply(lambda x: "정답" if float(x) == 1.0 else "오답")
                meaning_map = dict(zip(words_df["word"], words_df["meaning"]))
                d_test["뜻"] = d_test["word"].map(meaning_map).fillna("-")
                show_test = d_test[["word", "part_of_speech", "뜻", "결과", "response_sec", "memo"]].iloc[::-1]
                show_test.columns = ["단어", "품사", "뜻", "채점 결과", "개별 응답 시간(초)", "학습지 호수/메모"]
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
# 6. CHALLENGE (나와의 대결 & 성공 뱃지)
# ---------------------------------------------------------
elif menu == "CHALLENGE · 목표 & 뱃지":
    st.title("나와의 대결 (Self-Challenge) & 성공 뱃지")
    st.caption("어제의 나와 경쟁하며 장기 기억 뱃지를 모아보세요.")

    quiz_logs = logs_df.dropna(subset=["quiz_result"]).copy()
    total_q = len(quiz_logs)
    today_str = datetime.now().strftime("%Y-%m-%d")

    st.subheader("어제의 나 vs 오늘의 나")
    if total_q == 0:
        st.info("아직 풀이 기록이 없습니다. 오늘의 학습지를 한 번 풀면 기록 비교가 시작됩니다.")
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
        ("Level 1 · 첫 발걸음", "첫 번째 학습지 응시 완료", total_q >= 1),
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
# 7. WRONG NOTE (정답률 60% 미만 오답노트)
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