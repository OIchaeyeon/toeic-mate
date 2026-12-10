import io
import os
import re
import math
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
    """전체 웹: iOS 미니멀 무드 + 사이드바 순수 버튼형 네비게이션 / 학습지: 카드형 양면 교재"""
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

        /* 1. 전체 웹 페이지: iOS 미니멀 색감 유지 (#F2F2F7) */
        .stApp {{
            background-color: #F2F2F7 !important;
            color: #1D1D1F !important;
            font-family: {ff} !important;
        }}
        .block-container {{
            padding-top: 2rem !important;
            padding-bottom: 3.5rem !important;
            max-width: 1280px !important;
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
            line-height: 1.75 !important;
            letter-spacing: 0.01em !important;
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

        /* 2. iOS 사이드바 & 순수 버튼형 메뉴 스타일 (라디오 불릿 원천 제거) */
        section[data-testid="stSidebar"] {{
            background-color: rgba(255, 255, 255, 0.96) !important;
            backdrop-filter: blur(20px) !important;
            border-right: 1px solid #E5E5EA !important;
        }}
        section[data-testid="stSidebar"] .stButton > button {{
            width: 100% !important;
            justify-content: flex-start !important;
            text-align: left !important;
            border-radius: 14px !important;
            padding: 0.65rem 1rem !important;
            margin-bottom: 2px !important;
            border: 1px solid transparent !important;
            background-color: transparent !important;
            color: #1D1D1F !important;
            font-weight: 500 !important;
            box-shadow: none !important;
        }}
        section[data-testid="stSidebar"] .stButton > button:hover {{
            background-color: #F2F2F7 !important;
            color: #007AFF !important;
            border-color: transparent !important;
        }}
        section[data-testid="stSidebar"] .stButton > button[kind="primary"] {{
            background-color: #007AFF !important;
            color: #FFFFFF !important;
            font-weight: 600 !important;
            box-shadow: 0 3px 12px rgba(0, 122, 255, 0.25) !important;
        }}
        section[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {{
            background-color: #0066D6 !important;
            color: #FFFFFF !important;
        }}
        section[data-testid="stSidebar"] .stButton > button[kind="primary"] p {{
            color: #FFFFFF !important;
            font-weight: 600 !important;
        }}

        /* 3. iOS 기본 카드 컨테이너 */
        div[data-testid="stVerticalBlockBorderWrapper"],
        div[data-testid="stForm"] {{
            background-color: #FFFFFF !important;
            border: 1px solid rgba(0, 0, 0, 0.06) !important;
            border-radius: 20px !important;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.03) !important;
            padding: 1.4rem !important;
        }}

        /* ★ 학습지 양면 펼침 모드: 좌우 페이지 종이 질감 & 넉넉한 안쪽 여백 */
        div[data-testid="stHorizontalBlock"]:has(.lesson-header-box) > div[data-testid="column"]:nth-child(1) div[data-testid="stVerticalBlockBorderWrapper"],
        div[data-testid="stHorizontalBlock"]:has(.exercises-title) > div[data-testid="column"]:nth-child(1) div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: #FAF8F3 !important;
            background-image: radial-gradient(#E5E0D5 0.65px, transparent 0.65px) !important;
            background-size: 18px 18px !important;
            border: 1px solid #DFD9CC !important;
            border-right: 2px solid #D3CCBE !important;
            border-radius: 18px 4px 4px 18px !important;
            box-shadow: -6px 8px 24px rgba(0, 0, 0, 0.05), inset -12px 0 18px -10px rgba(0, 0, 0, 0.06) !important;
            padding: 1.8rem 1.7rem !important;
        }}
        div[data-testid="stHorizontalBlock"]:has(.exercises-title) > div[data-testid="column"]:nth-child(2) div[data-testid="stVerticalBlockBorderWrapper"] {{
            background-color: #FAF8F3 !important;
            background-image: radial-gradient(#E5E0D5 0.65px, transparent 0.65px) !important;
            background-size: 18px 18px !important;
            border: 1px solid #DFD9CC !important;
            border-left: 2px solid #D3CCBE !important;
            border-radius: 4px 18px 18px 4px !important;
            box-shadow: 6px 8px 24px rgba(0, 0, 0, 0.05), inset 12px 0 18px -10px rgba(0, 0, 0, 0.06) !important;
            padding: 1.8rem 1.7rem !important;
        }}

        /* ★ 학습지 가독성을 높이는 개별 단어/문항 구획 카드 및 넓은 줄간격 */
        .ws-vocab-card {{
            background: rgba(255, 255, 255, 0.88);
            border: 1px solid #E5DFD2;
            border-radius: 12px;
            padding: 14px 16px;
            margin-top: 12px;
            margin-bottom: 8px;
            line-height: 1.85;
            letter-spacing: 0.015em;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.02);
        }}
        .ws-vocab-word {{
            font-size: {px + 2}px;
            font-weight: 700;
            color: #1D1D1F;
            letter-spacing: 0.01em;
        }}
        .ws-vocab-meaning {{
            font-size: {px}px;
            font-weight: 600;
            color: #2C2C2E;
            margin-left: 6px;
        }}
        .ws-vocab-example {{
            font-size: {px - 1}px;
            color: #48484A;
            margin-top: 8px;
            padding-top: 8px;
            border-top: 1px dashed #E2DDD2;
            line-height: 1.8;
        }}
        .ws-vocab-memo {{
            font-size: {px - 2}px;
            color: #007AFF;
            margin-top: 6px;
            line-height: 1.7;
        }}
        .ws-question-box {{
            background: rgba(255, 255, 255, 0.88);
            border: 1px solid #E5DFD2;
            border-left: 3.5px solid #007AFF;
            border-radius: 12px;
            padding: 14px 16px;
            margin-top: 14px;
            margin-bottom: 10px;
            line-height: 1.85;
            letter-spacing: 0.015em;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.02);
        }}
        .ws-divider-space {{
            height: 14px;
            border-bottom: 1px dashed #DFD9CC;
            margin-bottom: 14px;
        }}
        .block-container div[data-testid="stRadio"] div[role="radiogroup"] {{
            gap: 14px !important;
            padding: 4px 2px 8px 2px !important;
        }}

        /* 4. iOS Metric 위젯 */
        div[data-testid="stMetric"] {{
            background-color: #FFFFFF !important;
            border-radius: 18px !important;
            padding: 1.1rem 1.3rem !important;
            box-shadow: 0 4px 16px rgba(0, 0, 0, 0.03) !important;
            border: 1px solid rgba(0, 0, 0, 0.05) !important;
        }}

        /* 5. 본문 영역 iOS 캡슐 버튼 */
        .block-container .stButton > button {{
            border-radius: 980px !important;
            font-weight: 500 !important;
            padding: 0.45rem 1.25rem !important;
            border: 1px solid #D1D1D6 !important;
            background-color: #FFFFFF !important;
            color: #1D1D1F !important;
            transition: all 0.18s ease !important;
        }}
        .block-container .stButton > button:hover {{
            background-color: #F2F2F7 !important;
            border-color: #007AFF !important;
            color: #007AFF !important;
        }}
        .block-container .stButton > button[kind="primary"],
        div[data-testid="stFormSubmitButton"] > button {{
            background-color: #007AFF !important;
            color: #FFFFFF !important;
            border: none !important;
            border-radius: 980px !important;
            font-weight: 600 !important;
            box-shadow: 0 3px 12px rgba(0, 122, 255, 0.25) !important;
        }}
        .block-container .stButton > button[kind="primary"]:hover {{
            background-color: #0066D6 !important;
            color: #FFFFFF !important;
        }}
        .block-container .stButton > button[kind="primary"] p {{
            color: #FFFFFF !important;
        }}

        /* 6. 입력창 */
        .stTextInput input,
        .stNumberInput input,
        .stTextArea textarea,
        div[data-baseweb="select"] > div {{
            background-color: #FFFFFF !important;
            border: 1px solid #D1D1D6 !important;
            border-radius: 12px !important;
            padding: 0.5rem 0.9rem !important;
        }}
        .stTextInput input:focus,
        .stTextArea textarea:focus {{
            border: 1.5px solid #007AFF !important;
            box-shadow: 0 0 0 3px rgba(0, 122, 255, 0.15) !important;
        }}

        /* 7. 서점에 책등(Spine)이 착착 꽂혀 있는 iOS 톤 책장 UI */
        .bookshelf-wrapper {{
            background: #FFFFFF;
            border: 1px solid #E5E5EA;
            border-radius: 22px;
            padding: 1.6rem 1.4rem 0 1.4rem;
            box-shadow: 0 6px 24px rgba(0, 0, 0, 0.04);
            margin-bottom: 1rem;
        }}
        .bookshelf-row {{
            display: flex;
            align-items: flex-end;
            justify-content: center;
            gap: 14px;
            padding: 0.8rem 1rem 0 1rem;
            overflow-x: auto;
        }}
        .book-spine {{
            width: 84px;
            height: 230px;
            border-radius: 8px 8px 2px 2px;
            padding: 14px 8px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            align-items: center;
            text-align: center;
            position: relative;
            box-shadow: -3px 0 8px rgba(0,0,0,0.06), inset 3px 0 6px rgba(255,255,255,0.6), inset -3px 0 6px rgba(0,0,0,0.08);
            transition: transform 0.22s ease;
        }}
        .book-spine:hover {{
            transform: translateY(-6px);
        }}
        .book-spine-done {{
            background: linear-gradient(180deg, #E8F3FF 0%, #D1E7FF 100%);
            border: 1px solid #99C9FF;
            color: #0055B3;
        }}
        .book-spine-active {{
            background: linear-gradient(180deg, #3395FF 0%, #007AFF 100%);
            border: 1px solid #0062CC;
            color: #FFFFFF;
            height: 244px;
            box-shadow: 0 10px 22px rgba(0, 122, 255, 0.28), inset 3px 0 6px rgba(255,255,255,0.35);
        }}
        .book-spine-locked {{
            background: linear-gradient(180deg, #F2F2F7 0%, #E5E5EA 100%);
            border: 1px solid #D1D1D6;
            color: #8E8E93;
        }}
        .spine-band {{
            width: 100%;
            height: 4px;
            background: rgba(255,255,255,0.45);
            border-radius: 2px;
        }}
        .spine-vertical-title {{
            writing-mode: vertical-rl;
            text-orientation: mixed;
            font-weight: 700;
            font-size: 13px;
            letter-spacing: 0.04em;
            max-height: 120px;
        }}
        .bookshelf-ledge {{
            height: 14px;
            background: linear-gradient(180deg, #E5E5EA 0%, #D1D1D6 100%);
            border-radius: 0 0 14px 14px;
            margin: 0 -1.4rem;
            box-shadow: inset 0 2px 4px rgba(0,0,0,0.06);
        }}

        /* 8. 블라인드 가림막 시트 */
        .blind-cover-sheet {{
            background: linear-gradient(180deg, #F9F9FB 0%, #EFEFF4 100%);
            border: 1.5px dashed #C7C7CC;
            border-radius: 14px;
            padding: 6rem 1.5rem;
            text-align: center;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
        }}

        /* 9. 실제 종이 교재 헤더 및 섹션 스타일 */
        .lesson-header-box {{
            display: flex;
            align-items: center;
            gap: 14px;
            border-bottom: 2px solid #2C2C2E;
            padding-bottom: 12px;
            margin-bottom: 18px;
        }}
        .lesson-badge {{
            background: #007AFF;
            color: #FFFFFF;
            font-weight: 800;
            font-size: 16px;
            padding: 6px 12px;
            border-radius: 8px;
            font-family: -apple-system, sans-serif;
        }}
        .section-alpha-bar {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            background: #EFECE4;
            border-top: 1.5px solid #2C2C2E;
            border-bottom: 1px solid #C7C2B6;
            padding: 8px 10px;
            margin: 22px 0 12px 0;
            border-radius: 4px;
            font-size: 14.5px;
            font-weight: 700;
            color: #1D1D1F;
            line-height: 1.6;
        }}
        .alpha-square {{
            display: inline-block;
            width: 22px;
            height: 22px;
            line-height: 22px;
            text-align: center;
            border: 1.3px solid #2C2C2E;
            font-size: 12px;
            font-weight: 800;
            margin-right: 8px;
            background: #FFFFFF;
            border-radius: 4px;
        }}
        .focus-pill {{
            background: #2C2C2E;
            color: #FFFFFF;
            font-size: 11px;
            padding: 2px 8px;
            border-radius: 4px;
            font-family: -apple-system, sans-serif;
        }}
        .grammar-rule-box {{
            background: #F2EFE7;
            border: 1px solid #DCD6C8;
            border-radius: 10px;
            padding: 12px 14px;
            font-size: 13.5px;
            color: #3A3A3C;
            line-height: 1.8;
            margin-top: 14px;
            margin-bottom: 14px;
        }}
        .exercises-title {{
            text-align: center;
            font-size: 20px;
            font-weight: 800;
            letter-spacing: 0.16em;
            color: #1D1D1F;
            border-bottom: 2px solid #2C2C2E;
            padding-bottom: 10px;
            margin-bottom: 16px;
            font-family: -apple-system, sans-serif;
        }}

        /* 10. 문제 바로 위 빨간펜 O / X 인라인 채점 표시 */
        .inline-grade-ok {{
            display: inline-block;
            color: #D93829;
            border: 2px solid #D93829;
            border-radius: 999px;
            padding: 2px 12px;
            font-size: 13px;
            font-weight: 800;
            margin-top: 8px;
            margin-bottom: 4px;
            background: rgba(255, 255, 255, 0.95);
        }}
        .inline-grade-wrong {{
            display: inline-block;
            color: #D93829;
            background: #FFF0F0;
            border: 1.5px solid #D93829;
            border-radius: 8px;
            padding: 4px 12px;
            font-size: 13px;
            font-weight: 700;
            margin-top: 8px;
            margin-bottom: 4px;
            line-height: 1.6;
        }}
        .highlighter-yellow {{
            background: linear-gradient(transparent 45%, #FFF066 45%);
            padding: 0 4px;
            font-weight: 700;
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

def generate_dynamic_chapters(total_words_count: int, unlocked_chapter: int):
    """단어 수와 누적 학습량에 따라 Chapter 1 ~ N 무한 자동 확장 생성"""
    base_themes = [
        ("기초 어휘 정착", "핵심 빈출 & 품사 패턴"),
        ("문맥 추론 완성", "Part 5 실전 문장 적용"),
        ("청취 & 스펠링", "다국적 발음 인출 훈련"),
        ("고득점 패러프레이징", "유사 의미 & 파생어 정복"),
        ("실전 마스터 종합", "장기 기억 최종 검증"),
        ("비즈니스 계약·협상", "심화 실무 어휘 확장"),
        ("재무·회계·공고", "고난도 독해 핵심 표현"),
        ("취약 어휘 집중 돌파", "오답 & 지연 단어 완전 정복"),
    ]
    by_words = max(5, math.ceil(total_words_count / 10))
    total_chapters = max(by_words, unlocked_chapter + 2)
    total_chapters = math.ceil(total_chapters / 5) * 5

    chapters = []
    for c_num in range(1, total_chapters + 1):
        theme_title, theme_sub = base_themes[(c_num - 1) % len(base_themes)]
        chapters.append({
            "num": c_num,
            "title": f"Chapter {c_num} · {theme_title}",
            "sub": theme_sub,
        })
    return chapters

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
                                    const submitBtn = buttons.find(b => b.innerText.includes("학습지 채점하기"));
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

# 기본 iOS 디자인 시스템 적용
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
                "개인 맞춤형 토익 워크북"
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
if st.sidebar.button("로그아웃", key="sidebar_logout_btn", use_container_width=True):
    st.session_state.clear()
    st.rerun()

st.sidebar.markdown("---")
st.sidebar.caption("MENU")

# ★ 라디오 동그라미(불릿)를 완전히 없앤 순수 iOS 파란색 버튼형 메뉴
for idx, item_label in enumerate(MENU_ITEMS):
    is_selected = (st.session_state.nav_menu == item_label)
    if st.sidebar.button(
        item_label,
        key=f"nav_btn_{idx}",
        type="primary" if is_selected else "secondary",
        use_container_width=True,
    ):
        st.session_state.nav_menu = item_label
        st.rerun()

menu = st.session_state.nav_menu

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
            st.caption("아직 시험 기록이 없습니다. WORKSHEET 탭에서 챕터 학습지를 펼쳐 학습을 시작해보세요.")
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
# 2. WORKSHEET (자투리 시간 비례 가변 출제 + 무한 챕터 확장 서가 + 양면 교재 + 블라인드 시점 타이머)
# ---------------------------------------------------------
elif menu == "WORKSHEET · 아날로그 학습지 & 시험":
    today_dt = datetime.now()
    today_str = today_dt.strftime("%Y-%m-%d")
    weekday_str = today_dt.strftime("%Y. %m. %d (%a)")

    quiz_logs = logs_df.dropna(subset=["quiz_result"]).copy()

    total_solved_q = len(quiz_logs)
    unlocked_chapter = (total_solved_q // 16) + 1
    CHAPTERS = generate_dynamic_chapters(len(words_df), unlocked_chapter)
    total_shelf_pages = math.ceil(len(CHAPTERS) / 5)

    if "ws_unfolded" not in st.session_state:
        st.session_state.ws_unfolded = False
    if "active_chapter" not in st.session_state:
        st.session_state.active_chapter = unlocked_chapter
    if "shelf_page_idx" not in st.session_state:
        st.session_state.shelf_page_idx = (unlocked_chapter - 1) // 5
    if "ws_pages" not in st.session_state:
        st.session_state.ws_pages = []
    if "ws_page_idx" not in st.session_state:
        st.session_state.ws_page_idx = 0

    def create_new_worksheet_page(chapter_num: int):
        # ★ 자투리 시간(avail_min)에 비례하여 create_smart_deck이 계산한 단어 수 그대로 반영!
        ws_deck, est_t = create_smart_deck(analyzed_df, available_minutes=float(avail_min))
        deck_slice = list(ws_deck)

        all_meanings = words_df["meaning"].dropna().unique().tolist()
        all_words = words_df["word"].dropna().unique().tolist()
        mc_choices = {}
        audio_cache = {}

        for idx, item in enumerate(deck_slice):
            w = item["word"]
            try:
                audio_cache[w] = generate_toeic_audio(w)
            except Exception:
                audio_cache[w] = None

            q_type = idx % 4
            if q_type == 0:
                distractors = [m for m in all_meanings if m != item["meaning"]]
                opts = random.sample(distractors, min(3, len(distractors))) + [item["meaning"]]
                random.shuffle(opts)
                mc_choices[f"A_{w}"] = opts
            elif q_type == 1:
                distractors = [x for x in all_words if x.lower() != w.lower()]
                opts = random.sample(distractors, min(3, len(distractors))) + [w]
                random.shuffle(opts)
                mc_choices[f"B_{w}"] = opts

        return {
            "chapter": chapter_num,
            "avail_min": avail_min,
            "deck": deck_slice,
            "est_time": est_t,
            "mc_choices": mc_choices,
            "audio_cache": audio_cache,
            "start_time": time.time(),
            "blind_prev": False,
            "timer_started_by_blind": False,
            "q_timestamps": {},
            "graded": False,
            "grade_results": {},
            "avg_sec": 0.0,
            "score_pct": 0.0,
            "margin_note": "",
        }

    def record_ws_timestamp(q_idx: int):
        pages = st.session_state.get("ws_pages", [])
        p_idx = st.session_state.get("ws_page_idx", 0)
        if 0 <= p_idx < len(pages):
            pages[p_idx]["q_timestamps"][q_idx] = time.time()

    # -----------------------------------------------------
    # [상태 A] 대기 상태: 무한 확장 챕터 서가 (5권씩 책장 넘기기 지원)
    # -----------------------------------------------------
    if not st.session_state.ws_unfolded:
        st.title(f"{display_name} 님의 토익 학습지 서가")
        st.caption(
            f"단어({len(words_df)}개)와 학습량에 맞춰 새 챕터가 자동 확장됩니다. "
            f"(현재 Chapter {unlocked_chapter}까지 해제됨 · 설정된 자투리 시간 {avail_min}분 기준 학습지 편성)"
        )

        shelf_idx = min(max(st.session_state.shelf_page_idx, 0), total_shelf_pages - 1)
        st.session_state.shelf_page_idx = shelf_idx
        visible_chapters = CHAPTERS[shelf_idx * 5 : (shelf_idx + 1) * 5]
        start_ch_num = visible_chapters[0]["num"]
        end_ch_num = visible_chapters[-1]["num"]

        sh_c1, sh_c2, sh_c3 = st.columns([1.2, 2.0, 1.2])
        with sh_c1:
            if shelf_idx > 0:
                if st.button("◀ 이전 책장 (Ch.1~)", use_container_width=True):
                    st.session_state.shelf_page_idx = shelf_idx - 1
                    st.rerun()
        with sh_c2:
            st.markdown(
                f"<div style='text-align:center; padding-top:6px; font-size:14px; font-weight:600; color:#3A3A3C;'>"
                f"Shelf {shelf_idx + 1} / {total_shelf_pages} &nbsp;·&nbsp; Chapter {start_ch_num} ~ Chapter {end_ch_num}"
                f"</div>",
                unsafe_allow_html=True,
            )
        with sh_c3:
            if shelf_idx < total_shelf_pages - 1:
                if st.button(f"다음 책장 (Ch.{end_ch_num + 1}~) ▶", use_container_width=True):
                    st.session_state.shelf_page_idx = shelf_idx + 1
                    st.rerun()

        spines_html = ""
        for ch in visible_chapters:
            c_num = ch["num"]
            if c_num < unlocked_chapter:
                status_cls = "book-spine-done"
                badge_txt = "✓ 완료"
            elif c_num == unlocked_chapter:
                status_cls = "book-spine-active"
                badge_txt = "▶ 학습중"
            else:
                status_cls = "book-spine-locked"
                badge_txt = "🔒 잠금"

            spines_html += f"""
            <div class="book-spine {status_cls}">
                <div>
                    <div style="font-size:10px; font-weight:800; letter-spacing:0.05em;">CH.{c_num}</div>
                    <div class="spine-band" style="margin-top:5px;"></div>
                </div>
                <div class="spine-vertical-title">Chapter {c_num}</div>
                <div>
                    <div class="spine-band" style="margin-bottom:5px;"></div>
                    <div style="font-size:10px; font-weight:700;">{badge_txt}</div>
                </div>
            </div>
            """

        st.markdown(
            f"""
            <div class="bookshelf-wrapper">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                    <span style="font-size:14px; font-weight:700; color:#1D1D1F;">TOEIC Mate Series · Chapter {start_ch_num} ~ {end_ch_num} (총 {len(CHAPTERS)}권 편성)</span>
                    <span style="font-size:12px; color:#8E8E93;">누적 풀이 {total_solved_q}문항 · 정답률 {my_acc}%</span>
                </div>
                <div class="bookshelf-row">
                    {spines_html}
                </div>
                <div class="bookshelf-ledge"></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        ch_cols = st.columns(len(visible_chapters))
        for idx, ch in enumerate(visible_chapters):
            c_num = ch["num"]
            with ch_cols[idx]:
                with st.container(border=True):
                    st.markdown(f"**Chapter {c_num}**")
                    st.caption(ch["sub"])
                    if c_num < unlocked_chapter:
                        if st.button("다시 펼치기", key=f"open_ch_{c_num}", use_container_width=True):
                            st.session_state.active_chapter = c_num
                            st.session_state.ws_pages = [create_new_worksheet_page(c_num)]
                            st.session_state.ws_page_idx = 0
                            st.session_state.ws_unfolded = True
                            st.rerun()
                    elif c_num == unlocked_chapter:
                        if st.button("학습지 꺼내기", key=f"open_ch_{c_num}", type="primary", use_container_width=True):
                            st.session_state.active_chapter = c_num
                            st.session_state.ws_pages = [create_new_worksheet_page(c_num)]
                            st.session_state.ws_page_idx = 0
                            st.session_state.ws_unfolded = True
                            st.rerun()
                    else:
                        st.button("🔒 잠금됨", key=f"lock_ch_{c_num}", disabled=True, use_container_width=True)

    # -----------------------------------------------------
    # [상태 B] 학습지를 펼친 후: 자투리 시간 변경 시 즉시 반영 + 블라인드 시점 타이머 시작
    # -----------------------------------------------------
    else:
        active_ch = st.session_state.active_chapter
        if not st.session_state.ws_pages:
            st.session_state.ws_pages = [create_new_worksheet_page(active_ch)]
            st.session_state.ws_page_idx = 0

        p_idx = st.session_state.ws_page_idx
        cur_page = st.session_state.ws_pages[p_idx]

        # ★ 채점 전 상태에서 사이드바 자투리 시간(avail_min)을 조절하면 즉시 해당 시간 분량으로 학습지 재편성!
        if not cur_page["graded"] and cur_page.get("avail_min") != avail_min:
            st.session_state.ws_pages[p_idx] = create_new_worksheet_page(active_ch)
            cur_page = st.session_state.ws_pages[p_idx]

        ws_deck = cur_page["deck"]
        total_q = len(ws_deck)
        is_graded = cur_page["graded"]
        grade_results = cur_page["grade_results"]

        for item in ws_deck:
            w_key = item["word"]
            if w_key not in cur_page["audio_cache"]:
                try:
                    cur_page["audio_cache"][w_key] = generate_toeic_audio(w_key)
                except Exception:
                    cur_page["audio_cache"][w_key] = None

        bar1, bar2, bar3 = st.columns([2.2, 1.5, 1.3])
        with bar1:
            st.markdown(f"### Chapter {active_ch} · Page {p_idx + 1}")
            st.caption(f"{weekday_str} · 자투리 시간 {avail_min}분 맞춤 출제 ({total_q}단어 / 예상 {cur_page['est_time']}분)")
        with bar2:
            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
            prev_blind = cur_page.get("blind_prev", False)
            blind_left = st.toggle(
                "왼쪽 단어 노트 가리기 (블라인드)",
                value=prev_blind,
                key=f"blind_toggle_{p_idx}_{avail_min}"
            )
            # ★ 블라인드 토글을 OFF -> ON으로 켜는 순간 1번 문항 인지 시간 측정 시작
            if blind_left and not prev_blind and not is_graded:
                cur_page["start_time"] = time.time()
                cur_page["q_timestamps"] = {}
                cur_page["timer_started_by_blind"] = True
            cur_page["blind_prev"] = blind_left

            if not is_graded:
                if cur_page.get("timer_started_by_blind", False):
                    st.caption("⏱️ 블라인드 활성화 시점부터 1번 문항 인지 시간 측정 중")
                else:
                    st.caption("💡 왼쪽 단어 노트를 학습한 뒤 블라인드를 켜면 1번 문항 시간 측정이 시작됩니다")
        with bar3:
            st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
            if st.button("서가(책장)로 돌아가기", use_container_width=True):
                st.session_state.ws_unfolded = False
                st.rerun()

        left_page, right_page = st.columns([1.0, 1.15], gap="medium")

        # =================================================
        # [왼쪽 페이지] 어휘 정리 노트 (전 단어 원어민 듣기 + 카드형 구획 + 넓은 줄간격)
        # =================================================
        with left_page:
            with st.container(border=True):
                if blind_left:
                    st.markdown(
                        """
                        <div class="blind-cover-sheet">
                            <div style="font-size:34px; margin-bottom:12px;">🙈</div>
                            <div style="font-size:18px; font-weight:700; color:#1D1D1F;">왼쪽 단어 노트 블라인드 중 · 인지 시간 측정 시작</div>
                            <div style="font-size:14px; color:#8E8E93; margin-top:10px; max-width:290px; line-height:1.75;">
                                지금부터 1번 문항의 순수 인지 시간이 정밀 측정됩니다.<br>
                                힌트 없이 스스로 기억을 떠올려 오른쪽 문제를 풀어보세요.
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"""
                        <div class="lesson-header-box">
                            <div class="lesson-badge">CH {active_ch}-{p_idx + 1}</div>
                            <div>
                                <div style="font-size:11px; color:#007AFF; font-weight:700; letter-spacing:0.06em;">DAILY LESSON · AUDIO ENABLED</div>
                                <div style="font-size:19px; font-weight:700; color:#1D1D1F;">핵심 어휘 & 원어민 발음 노트</div>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    section_meta = [
                        ("A", "핵심 어휘 및 품사 정리", "Focus 001"),
                        ("B", "Part 5 실전 문맥 예문", "Focus 002"),
                        ("C", "원어민 발음 청취 & 강세", "Focus 003"),
                        ("D", "고득점 파생어 & 학습 메모", "Focus 004"),
                    ]

                    for sec_idx, (sec_char, sec_title, focus_code) in enumerate(section_meta):
                        sec_items = [(i + 1, ws_deck[i]) for i in range(len(ws_deck)) if i % 4 == sec_idx]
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

                        for q_num, item in sec_items:
                            w = item["word"]
                            pos = item["part_of_speech"]
                            m = item["meaning"]
                            ex = item.get("example", "")
                            memo = item.get("last_memo", "")

                            ex_html = f"<div class='ws-vocab-example'>· <i>{ex}</i></div>" if ex else ""
                            memo_html = f"<div class='ws-vocab-memo'>✎ 메모: {memo}</div>" if memo else ""

                            st.markdown(
                                f"""
                                <div class="ws-vocab-card">
                                    <div>
                                        <span style="color:#8E8E93; font-weight:700; margin-right:6px;">#{q_num}</span>
                                        <span class="highlighter-yellow ws-vocab-word">{w}</span>
                                        <code style="margin-left:6px;">({pos})</code>
                                        <span class="ws-vocab-meaning">— {m}</span>
                                    </div>
                                    {ex_html}
                                    {memo_html}
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )

                            audio_data = cur_page["audio_cache"].get(w)
                            if audio_data:
                                audio_bytes, accent_label = audio_data
                                st.caption(f"🔊 원어민 발음 듣기 · {accent_label}")
                                st.audio(audio_bytes, format="audio/mp3")

                            st.markdown("<div style='height: 6px;'></div>", unsafe_allow_html=True)

                        if sec_idx == 0:
                            st.markdown(
                                """
                                <div class="grammar-rule-box">
                                    <b>① 품사별 자리 공식:</b> 부사(<code>-ly</code>)는 형용사·동사를 수식하며, 명사 앞에는 형용사가 위치합니다.<br>
                                    <b>② 인출 연습 팁:</b> 발음을 듣고 뜻을 익힌 뒤 상단 <b>블라인드 스위치</b>를 켜면 1번 문항 시간 측정이 시작되며 장기 기억이 강화됩니다.
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )

                    st.markdown("<div style='height:10px;'></div>", unsafe_allow_html=True)
                    st.markdown("**✎ Margin Note (여백 필기란)**")
                    cur_page["margin_note"] = st.text_area(
                        "여백 필기",
                        value=cur_page.get("margin_note", ""),
                        placeholder="오른쪽 문제를 풀면서 헷갈리는 선지 이유나 문장 구조를 적어보세요...",
                        height=90,
                        label_visibility="collapsed",
                        key=f"ws_margin_note_{p_idx}_{avail_min}"
                    )

        # =================================================
        # [오른쪽 페이지] EXERCISES 실전 문제지 (카드형 문제 구획 + 넓은 간격)
        # =================================================
        with right_page:
            with st.container(border=True):
                st.markdown('<div class="exercises-title">EXERCISES</div>', unsafe_allow_html=True)

                user_answers = []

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

                        if is_graded and q_num in grade_results:
                            res = grade_results[q_num]
                            if res["ok"]:
                                st.markdown(
                                    f"<div class='inline-grade-ok'>⭕ 정답 ({res['sec']}초)</div>",
                                    unsafe_allow_html=True,
                                )
                            else:
                                st.markdown(
                                    f"<div class='inline-grade-wrong'>❌ 오답 · 내 답안: <s>{res['user_ans'] or '미입력'}</s> → 정답: <b>{res['correct_disp']}</b></div>",
                                    unsafe_allow_html=True,
                                )

                        if q_type == 0:
                            st.markdown(
                                f"<div class='ws-question-box'><b>({q_num})</b> <code>[{item['part_of_speech']}]</code> <b style='font-size:18px;'>{w}</b></div>",
                                unsafe_allow_html=True,
                            )
                            opts = cur_page["mc_choices"].get(f"A_{w}", [item["meaning"]])
                            sel = st.radio(
                                f"{q_num}번 선택",
                                opts,
                                index=None,
                                horizontal=True,
                                key=f"ws_p{p_idx}_m{avail_min}_q{q_num}_{w}",
                                label_visibility="collapsed",
                                disabled=is_graded,
                                on_change=record_ws_timestamp,
                                args=(q_num,)
                            )
                            user_answers.append((q_num, q_type, item, sel or ""))

                        elif q_type == 1:
                            blank_ex = make_blank_sentence(w, ex)
                            q_body = blank_ex if blank_ex else f"<code>[{item['part_of_speech']}]</code> <b>'{item['meaning']}'</b>에 해당하는 영단어는?"
                            st.markdown(
                                f"<div class='ws-question-box'><b>({q_num})</b> {q_body}</div>",
                                unsafe_allow_html=True,
                            )
                            opts = cur_page["mc_choices"].get(f"B_{w}", [w])
                            sel = st.radio(
                                f"{q_num}번 선택",
                                opts,
                                index=None,
                                horizontal=True,
                                key=f"ws_p{p_idx}_m{avail_min}_q{q_num}_{w}",
                                label_visibility="collapsed",
                                disabled=is_graded,
                                on_change=record_ws_timestamp,
                                args=(q_num,)
                            )
                            user_answers.append((q_num, q_type, item, sel or ""))

                        elif q_type == 2:
                            st.markdown(
                                f"<div class='ws-question-box'><b>({q_num})</b> 원어민 발음을 듣고 스펠링을 적으세요.<br><span style='font-size:14px; color:#6E6E73;'>힌트 뜻: {item['meaning']}</span></div>",
                                unsafe_allow_html=True,
                            )
                            audio_data = cur_page["audio_cache"].get(w)
                            if audio_data:
                                audio_bytes, accent_label = audio_data
                                st.caption(f"발음 억양: {accent_label}")
                                st.audio(audio_bytes, format="audio/mp3")
                            typed = st.text_input(
                                f"{q_num}번 주관식 답안",
                                key=f"ws_p{p_idx}_m{avail_min}_q{q_num}_{w}",
                                label_visibility="collapsed",
                                disabled=is_graded,
                                placeholder=f"({q_num}) 들리는 영단어 입력 (Enter로 다음 칸)",
                                on_change=record_ws_timestamp,
                                args=(q_num,)
                            )
                            user_answers.append((q_num, q_type, item, typed.strip()))

                        else:
                            blank_ex = make_blank_sentence(w, ex)
                            if blank_ex:
                                q_body = f"{blank_ex}<br><span style='font-size:14px; color:#6E6E73;'>우리말 뜻: {item['meaning']}</span>"
                            else:
                                q_body = f"<code>[{item['part_of_speech']}]</code> <b>{item['meaning']}</b>"
                            st.markdown(
                                f"<div class='ws-question-box'><b>({q_num})</b> {q_body}</div>",
                                unsafe_allow_html=True,
                            )
                            typed = st.text_input(
                                f"{q_num}번 주관식 답안",
                                key=f"ws_p{p_idx}_m{avail_min}_q{q_num}_{w}",
                                label_visibility="collapsed",
                                disabled=is_graded,
                                placeholder=f"({q_num}) 알맞은 영단어 입력 (Enter로 다음 칸)",
                                on_change=record_ws_timestamp,
                                args=(q_num,)
                            )
                            user_answers.append((q_num, q_type, item, typed.strip()))

                        st.markdown("<div class='ws-divider-space'></div>", unsafe_allow_html=True)

                st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
                if not is_graded:
                    grade_ws_btn = st.button("학습지 채점하기", type="primary", use_container_width=True)
                else:
                    grade_ws_btn = False
                    st.success(f"채점 완료 · 점수: {cur_page['score_pct']}점 (문항 위 빨간펜 O/X 표시를 확인하세요)")

        if not is_graded:
            enable_worksheet_enter_navigation()

        if grade_ws_btn:
            submit_time = time.time()
            start_time = cur_page.get("start_time", submit_time)
            ts_dict = cur_page.get("q_timestamps", {})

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
            results_map = {}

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
                else:
                    words_df.loc[words_df["word"] == w, "wrong_count"] += 1

                memo_hint = item["last_memo"] if item["last_memo"] else f"품사 [{item['part_of_speech']}] 문맥과 예문을 복습하세요."
                results_map[q_num] = {
                    "ok": bool(is_ok),
                    "word": w,
                    "user_ans": u_ans,
                    "correct_disp": correct_disp,
                    "sec": q_sec,
                    "slow": is_slow,
                    "comment": memo_hint,
                }

                memo_save = f"Chapter {active_ch} - Page {p_idx + 1}"
                if cur_page.get("margin_note", "").strip():
                    memo_save += f" | {cur_page['margin_note'].strip()[:30]}"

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

            cur_page["graded"] = True
            cur_page["grade_results"] = results_map
            cur_page["avg_sec"] = current_avg_sec
            cur_page["score_pct"] = round(correct_cnt / max(len(user_answers), 1) * 100, 1)
            st.rerun()

        # 하단 1: 채점 후 소요 시간 및 복습 우선순위 세부 내역
        if is_graded and grade_results:
            st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
            with st.container(border=True):
                st.markdown(f"**문항별 소요 시간 & 복습 우선순위 세부 내역** *(이번 페이지 평균 인지 시간: {cur_page['avg_sec']}초)*")
                detail_rows = []
                for q_num in sorted(grade_results.keys()):
                    r = grade_results[q_num]
                    status_str = "정답" if r["ok"] else "오답"
                    if r["ok"] and r["slow"]:
                        priority_str = "시간 지연 → 다음 학습지 우선 출제"
                    elif not r["ok"]:
                        priority_str = "오답 → 집중 복습 대상"
                    else:
                        priority_str = "안정적 기억 정착"

                    detail_rows.append({
                        "문항": f"({q_num})",
                        "단어": r["word"],
                        "채점": status_str,
                        "소요 시간": f"{r['sec']}초",
                        "학습 분석": priority_str,
                        "학습 코멘트": r["comment"]
                    })
                st.dataframe(pd.DataFrame(detail_rows), use_container_width=True, hide_index=True)

        # 하단 2: 전 / 후 페이지 이동 내비게이션
        st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
        nav_c1, nav_c2, nav_c3 = st.columns([1.3, 1.4, 1.3])
        with nav_c1:
            if p_idx > 0:
                if st.button("◀ 이전 페이지 (풀이 기록 보기)", use_container_width=True):
                    st.session_state.ws_page_idx = p_idx - 1
                    st.rerun()
            else:
                st.button("◀ 첫 페이지입니다", disabled=True, use_container_width=True)

        with nav_c2:
            st.markdown(
                f"<div style='text-align:center; padding-top:8px; font-weight:600; color:#3A3A3C;'>"
                f"Chapter {active_ch} &nbsp;·&nbsp; {p_idx + 1} / {len(st.session_state.ws_pages)} 페이지"
                f"</div>",
                unsafe_allow_html=True,
            )

        with nav_c3:
            if p_idx < len(st.session_state.ws_pages) - 1:
                if st.button("다음 페이지로 이동 ▶", use_container_width=True):
                    st.session_state.ws_page_idx = p_idx + 1
                    st.rerun()
            else:
                if st.button("다음 새 페이지 이어서 풀기 ▶", type="primary", use_container_width=True):
                    latest_analyzed, _ = analyze_performance(words_df, logs_df)
                    analyzed_df[:] = latest_analyzed[:]
                    st.session_state.ws_pages.append(create_new_worksheet_page(active_ch))
                    st.session_state.ws_page_idx = len(st.session_state.ws_pages) - 1
                    st.rerun()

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
        st.session_state.ws_pages = []
        st.success("변경사항이 저장되었습니다.")
        st.rerun()

    with st.expander("내 단어장 및 학습 기록 초기화 옵션"):
        rc1, rc2, rc3 = st.columns(3)
        if rc1.button("내 학습 기록만 리셋", use_container_width=True):
            words_df["wrong_count"] = 0
            empty_logs = pd.DataFrame(columns=["date", "word", "part_of_speech", "minutes", "response_sec", "quiz_result", "understanding", "memo"])
            save_data(words_df, empty_logs, current_user)
            st.session_state.pop("study_deck", None)
            st.session_state.ws_pages = []
            st.rerun()
        if rc2.button("내 모든 단어 비우기", use_container_width=True):
            empty_words = pd.DataFrame(columns=["word", "meaning", "part_of_speech", "wrong_count", "example"])
            empty_logs = pd.DataFrame(columns=["date", "word", "part_of_speech", "minutes", "response_sec", "quiz_result", "understanding", "memo"])
            save_data(empty_words, empty_logs, current_user)
            st.session_state.pop("study_deck", None)
            st.session_state.ws_pages = []
            st.rerun()
        if rc3.button("기본 샘플 단어장 복구 (50단어)", use_container_width=True):
            w_path, l_path = get_user_files(current_user)
            if os.path.exists(w_path):
                os.remove(w_path)
            if os.path.exists(l_path):
                os.remove(l_path)
            st.session_state.pop("study_deck", None)
            st.session_state.ws_pages = []
            st.rerun()

# ---------------------------------------------------------
# 4. STUDY (학습 모드)
# ---------------------------------------------------------
elif menu == "STUDY · 발음 & 문맥 학습":
    st.title("단어 학습 모드")
    st.caption("원어민 발음(gTTS), 실전 문맥 예문, 출제 포인트 메모를 함께 학습합니다.")

    # ★ 자투리 시간(avail_min) 변경 시에도 학습 단어 목록이 즉시 재계산되도록 연결
    if (
        "study_deck" not in st.session_state
        or st.session_state.get("study_avail_min") != avail_min
        or st.button("새로운 학습 단어 불러오기")
    ):
        deck, est_time = create_smart_deck(analyzed_df, available_minutes=float(avail_min))
        st.session_state.study_deck = deck
        st.session_state.study_est_time = est_time
        st.session_state.study_avail_min = avail_min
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
                show_test.columns = ["단어", "품사", "뜻", "채점 결과", "개별 응답 시간(초)", "챕터/메모"]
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