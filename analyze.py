import pandas as pd

def analyze_performance(words_df, logs_df):
    """단어별 누적 정답률, 평균 인지 응답 시간(초), 기억 정착 단계, 최근 메모 및 이해도 분석"""
    if logs_df.empty:
        df = words_df.copy()
        df["attempts"] = 0
        df["accuracy"] = 0.0
        df["avg_minutes"] = 0.5
        df["avg_response_sec"] = 0.0
        df["last_date"] = ""
        df["last_memo"] = ""
        df["last_understanding"] = 3
        df["memory_stage"] = "미학습 (New)"
        return df, 0.0

    # 1. 메모, 최근 학습일, 최근 이해도 추출
    meta_stats = logs_df.groupby("word").agg(
        avg_minutes=("minutes", "mean"),
        last_date=("date", "max"),
        last_memo=("memo", lambda x: [m for m in x if m][-1] if [m for m in x if m] else ""),
        last_understanding=("understanding", "last")
    ).reset_index()

    # 2. 실제 퀴즈 기록 기반 정답률 & 인지 응답 속도(초) 집계
    quiz_only = logs_df.dropna(subset=["quiz_result"]).copy()
    if not quiz_only.empty:
        quiz_only["quiz_result"] = quiz_only["quiz_result"].astype(float)
        quiz_only["response_sec"] = pd.to_numeric(quiz_only["response_sec"], errors="coerce").fillna(5.0)
        quiz_stats = quiz_only.groupby("word").agg(
            attempts=("quiz_result", "count"),
            correct=("quiz_result", "sum"),
            avg_response_sec=("response_sec", "mean")
        ).reset_index()
        quiz_stats["accuracy"] = (quiz_stats["correct"] / quiz_stats["attempts"] * 100).round(1)
        quiz_stats["avg_response_sec"] = quiz_stats["avg_response_sec"].round(1)
        my_total_accuracy = round(quiz_only["quiz_result"].mean() * 100, 1)
    else:
        quiz_stats = pd.DataFrame(columns=["word", "attempts", "correct", "accuracy", "avg_response_sec"])
        my_total_accuracy = 0.0

    analyzed_df = pd.merge(words_df, meta_stats, on="word", how="left")
    analyzed_df = pd.merge(
        analyzed_df,
        quiz_stats[["word", "attempts", "accuracy", "avg_response_sec"]],
        on="word",
        how="left"
    )

    analyzed_df["attempts"] = analyzed_df["attempts"].fillna(0).astype(int)
    analyzed_df["accuracy"] = analyzed_df["accuracy"].fillna(0.0)
    analyzed_df["avg_minutes"] = analyzed_df["avg_minutes"].fillna(0.5).round(2)
    analyzed_df["avg_response_sec"] = analyzed_df["avg_response_sec"].fillna(0.0)
    analyzed_df["last_date"] = analyzed_df["last_date"].fillna("")
    analyzed_df["last_memo"] = analyzed_df["last_memo"].fillna("")
    analyzed_df["last_understanding"] = analyzed_df["last_understanding"].fillna(3).astype(int)

    # 3. 장기 기억 정착 단계 분류
    def classify_memory(row):
        if row["attempts"] == 0:
            return "미학습 (New)"
        if row["accuracy"] < 60.0:
            return "취약 단어 (60% 미만)"
        if row["attempts"] >= 3 and row["accuracy"] >= 80.0 and row["avg_response_sec"] <= 7.0:
            return "장기 기억 정착 (Mastered)"
        return "단기 기억 단계 (Learning)"

    analyzed_df["memory_stage"] = analyzed_df.apply(classify_memory, axis=1)

    return analyzed_df, my_total_accuracy