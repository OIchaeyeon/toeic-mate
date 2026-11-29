from datetime import datetime

def create_smart_deck(analyzed_df, available_minutes=10.0):
    """정답률 + 인지 응답 시간 + 사용자 이해도(1~5점) + 망각곡선을 반영한 맞춤형 덱"""
    today = datetime.now().date()
    review_cycles = [1, 3, 7, 30]

    def calc_priority(row):
        score = 0
        # 1. 정답률 60% 미만 취약 단어 최우선
        if row["attempts"] >= 1 and row["accuracy"] < 60.0:
            score += 50

        # 2. 인지 응답 시간 8초 초과 지연 단어 복습 가중치
        if row["attempts"] >= 1 and row["avg_response_sec"] > 8.0:
            score += 25

        # 3. 사용자 이해도(1~5점) 반영: 낮을수록 자주 출제, 높을수록 출제 빈도 대폭 감소
        und = row.get("last_understanding", 3)
        if und == 1:
            score += 35
        elif und == 2:
            score += 20
        elif und == 4:
            score -= 20
        elif und == 5:
            score -= 40

        # 4. 복습 주기 도래 여부
        if row["last_date"]:
            last_dt = datetime.strptime(str(row["last_date"]), "%Y-%m-%d").date()
            days_passed = (today - last_dt).days
            if days_passed in review_cycles:
                score += 30
            elif days_passed > 30:
                score += 20
        else:
            score += 40

        return score

    df = analyzed_df.copy()
    df = df.sample(frac=1).reset_index(drop=True)
    df["priority"] = df.apply(calc_priority, axis=1)
    df = df.sort_values(by=["priority"], ascending=False, kind="mergesort")

    selected_words = []
    used_time = 0.0

    for _, row in df.iterrows():
        est_time = 0.5 if (row["attempts"] == 0 and row["last_date"] == "") else max(row["avg_minutes"], 0.3)
        if used_time + est_time <= available_minutes:
            selected_words.append(row)
            used_time += est_time

    return selected_words, round(used_time, 1)