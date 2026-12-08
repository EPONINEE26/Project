from collections import Counter
from datetime import timedelta

from sklearn.linear_model import LinearRegression


def estimate_record_count(days, today):
    # 지난 7일의 날짜별 입력 건수 집계
    counts = Counter(days)
    if len(counts) < 3:
        return None

    # 날짜를 0~6으로 바꿔 입력 건수의 추세 학습
    inputs = []
    results = []
    for index in range(7):
        day = today - timedelta(days=7-index)
        inputs.append([index])
        results.append(counts[day.isoformat()])

    model = LinearRegression()
    model.fit(inputs, results)
    # 7은 학습 다음 날. 음수 건수는 0으로 표시
    return max(0, round(model.predict([[7]])[0]))
