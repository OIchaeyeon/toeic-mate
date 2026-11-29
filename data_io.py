import os
import re
import json
import hashlib
import pandas as pd

USER_DATA_DIR = "user_data"
USERS_FILE = os.path.join(USER_DATA_DIR, "users.json")

DEFAULT_TOEIC_POOL = [
    {"word": "compliment", "meaning": "칭찬하다", "part_of_speech": "v", "wrong_count": 0, "example": "The manager complimented the team on their outstanding sales performance."},
    {"word": "complement", "meaning": "보완하다", "part_of_speech": "v", "wrong_count": 0, "example": "The new software will complement our existing accounting system."},
    {"word": "mandatory", "meaning": "의무적인", "part_of_speech": "adj", "wrong_count": 0, "example": "Attendance at the safety training session is mandatory for all employees."},
    {"word": "reimburse", "meaning": "상환하다", "part_of_speech": "v", "wrong_count": 0, "example": "The company will reimburse employees for all approved travel expenses."},
    {"word": "fluctuate", "meaning": "변동하다", "part_of_speech": "v", "wrong_count": 0, "example": "Fuel prices tend to fluctuate depending on global market conditions."},
    {"word": "accommodate", "meaning": "수용하다", "part_of_speech": "v", "wrong_count": 0, "example": "The conference hall can accommodate up to 500 guests."},
    {"word": "comply", "meaning": "준수하다", "part_of_speech": "v", "wrong_count": 0, "example": "All contractors must comply with local building regulations."},
    {"word": "consecutive", "meaning": "연속적인", "part_of_speech": "adj", "wrong_count": 0, "example": "Our company achieved record profits for three consecutive quarters."},
    {"word": "deteriorate", "meaning": "악화되다", "part_of_speech": "v", "wrong_count": 0, "example": "Construction work was halted because weather conditions began to deteriorate."},
    {"word": "eligible", "meaning": "자격이 있는", "part_of_speech": "adj", "wrong_count": 0, "example": "Full-time staff members are eligible for annual health checkups."},
    {"word": "expedite", "meaning": "신속히 처리하다", "part_of_speech": "v", "wrong_count": 0, "example": "We hired extra staff to expedite the shipping of holiday orders."},
    {"word": "feasible", "meaning": "실현 가능한", "part_of_speech": "adj", "wrong_count": 0, "example": "The committee concluded that the proposed budget is financially feasible."},
    {"word": "implement", "meaning": "시행하다", "part_of_speech": "v", "wrong_count": 0, "example": "The firm plans to implement a new remote work policy next month."},
    {"word": "incentive", "meaning": "장려책, 혜택", "part_of_speech": "n", "wrong_count": 0, "example": "The company offers cash bonuses as an incentive for high productivity."},
    {"word": "lucrative", "meaning": "수익성이 좋은", "part_of_speech": "adj", "wrong_count": 0, "example": "They secured a lucrative contract with an overseas distributor."},
    {"word": "postpone", "meaning": "연기하다", "part_of_speech": "v", "wrong_count": 0, "example": "Due to heavy rain, the outdoor promotional event has been postponed."},
    {"word": "prerequisite", "meaning": "전제 조건", "part_of_speech": "n", "wrong_count": 0, "example": "Fluency in Spanish is a prerequisite for this regional manager position."},
    {"word": "scrutinize", "meaning": "면밀히 조사하다", "part_of_speech": "v", "wrong_count": 0, "example": "Auditors will carefully scrutinize the financial statements before approval."},
    {"word": "stringent", "meaning": "엄격한", "part_of_speech": "adj", "wrong_count": 0, "example": "All pharmaceutical products must pass stringent quality control tests."},
    {"word": "unanimous", "meaning": "만장일치의", "part_of_speech": "adj", "wrong_count": 0, "example": "The board of directors reached a unanimous decision to merge."},
]

def _ensure_dir():
    os.makedirs(USER_DATA_DIR, exist_ok=True)

def _hash_pw(password: str) -> str:
    return hashlib.sha256(password.strip().encode("utf-8")).hexdigest()

def _sanitize_user_id(user_id: str) -> str:
    """파일명 안전 처리를 위한 사용자 ID 정제"""
    cleaned = re.sub(r"[^a-zA-Z0-9가-힣_-]", "", user_id.strip())
    return cleaned

def load_users() -> dict:
    _ensure_dir()
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_users(users: dict):
    _ensure_dir()
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, ensure_ascii=False, indent=2)

def register_user(user_id: str, password: str, display_name: str = "") -> tuple[bool, str]:
    """신규 사용자 회원가입 및 전용 CSV 파일 초기화"""
    safe_id = _sanitize_user_id(user_id)
    if len(safe_id) < 2:
        return False, "아이디는 2글자 이상의 영문, 숫자 또는 한글로 입력해 주세요."
    if len(password.strip()) < 4:
        return False, "비밀번호는 4자리 이상으로 설정해 주세요."

    users = load_users()
    if safe_id in users:
        return False, "이미 사용 중인 아이디입니다. 다른 아이디를 입력해 주세요."

    users[safe_id] = {
        "password_hash": _hash_pw(password),
        "display_name": display_name.strip() or safe_id
    }
    save_users(users)
    init_user_data(safe_id)
    return True, safe_id

def authenticate_user(user_id: str, password: str) -> tuple[bool, str, str]:
    """사용자 로그인 검증 -> (성공여부, 정제된_아이디, 표시이름_또는_에러메시지)"""
    safe_id = _sanitize_user_id(user_id)
    users = load_users()
    if safe_id not in users:
        return False, "", "존재하지 않는 아이디입니다. [신규 회원가입] 탭에서 계정을 먼저 만들어 주세요."
    if users[safe_id]["password_hash"] != _hash_pw(password):
        return False, "", "비밀번호가 일치하지 않습니다."
    return True, safe_id, users[safe_id].get("display_name", safe_id)

def get_user_files(user_id: str) -> tuple[str, str]:
    _ensure_dir()
    safe_id = _sanitize_user_id(user_id)
    words_path = os.path.join(USER_DATA_DIR, f"{safe_id}_words.csv")
    logs_path = os.path.join(USER_DATA_DIR, f"{safe_id}_logs.csv")
    return words_path, logs_path

def init_user_data(user_id: str):
    """사용자별 전용 단어장 및 학습 로그 CSV 파일 초기화 (계정 간 완전 독립)"""
    words_path, logs_path = get_user_files(user_id)
    if not os.path.exists(words_path):
        # 예전 로컬 파일(toeic_words.csv)과 무관하게 항상 깨끗한 기본 20단어로 시작
        pd.DataFrame(DEFAULT_TOEIC_POOL).to_csv(words_path, index=False, encoding="utf-8-sig")

    if not os.path.exists(logs_path):
        empty_logs = pd.DataFrame(columns=[
            "date", "word", "part_of_speech", "minutes", "response_sec", "quiz_result", "understanding", "memo"
        ])
        empty_logs.to_csv(logs_path, index=False, encoding="utf-8-sig")

def load_data(user_id: str):
    """로그인한 사용자 전용 CSV 데이터를 읽어 반환"""
    init_user_data(user_id)
    words_path, logs_path = get_user_files(user_id)
    words_df = pd.read_csv(words_path, encoding="utf-8-sig")
    logs_df = pd.read_csv(logs_path, encoding="utf-8-sig")

    if "example" not in words_df.columns:
        words_df["example"] = ""
    words_df["example"] = words_df["example"].fillna("")

    if "response_sec" not in logs_df.columns:
        logs_df["response_sec"] = 5.0
    logs_df["memo"] = logs_df["memo"].fillna("")

    return words_df, logs_df

def save_data(words_df, logs_df, user_id: str):
    """로그인한 사용자 전용 CSV 파일에 데이터 저장"""
    words_path, logs_path = get_user_files(user_id)
    words_df.to_csv(words_path, index=False, encoding="utf-8-sig")
    logs_df.to_csv(logs_path, index=False, encoding="utf-8-sig")