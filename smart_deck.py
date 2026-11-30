from datetime import datetime

def create_smart_deck(analyzed_df, available_minutes=10.0):
    """정답률 + 문항별 개별 인지 응답 시간(평균 대비 지연) + 이해도 + 망각곡선을 반영한 맞춤형 덱"""
    today = datetime.now().date()
    review_cycles = [1, 3, 7, 30]

    # 응시 기록이 있는 단어들의 '사용자 전체 평균 인지 시간(초)' 계산 (기록이 없으면 기본 6.0초)
    tested_df = analyzed_df[analyzed_df["attempts"] >= 1]
    if not tested_df.empty and tested_df["avg_response_sec"].mean() > 0:
        user_avg_sec = float(tested_df["avg_response_sec"].mean())
    else:
        user_avg_sec = 6.0

    def calc_priority(row):
        score = 0
        # 1. 정답률 60% 미만 취약 단어 최우선
        if row["attempts"] >= 1 and row["accuracy"] < 60.0:
            score += 50

        # 2. 문항별 평균 인지 응답 시간이 '사용자 전체 평균 시간'보다 오래 걸린 단어 우선 노출
        if row["attempts"] >= 1 and row["avg_response_sec"] > user_avg_sec:
            # 평균보다 얼마나 더 오래 걸렸는지에 따라 가중치 차등 부여 (최대 +40점)
            delay_ratio = (row["avg_response_sec"] - user_avg_sec) / max(user_avg_sec, 1.0)
            score += min(int(20 + delay_ratio * 20), 40)

        # 3. 사용자 이해도(1~5점) 반영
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