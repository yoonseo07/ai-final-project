# -*- coding: utf-8 -*-
"""기록 CSV 를 읽어 분류별로 묶어 보는 프로그램.

실행
    python3 main.py

주의
    이 코드는 어딘가 고장나 있습니다. 어디가 왜 고장났는지 찾는 것이
    13주차의 첫 번째 일입니다. 고치기 전에 「명세」부터 복원하세요.
"""
import csv
import argparse

import config


def 읽기(경로):
    """CSV 파일을 읽어 사전 목록으로 돌려준다."""
    행들 = []
    try:
        with open(경로, encoding="utf-8") as f:
            for 행 in csv.DictReader(f):
                행들.append(행)
    except (OSError, UnicodeError, csv.Error) as 오류:
        raise ValueError(f"CSV 파일을 읽을 수 없습니다: {경로}") from 오류
    return 행들


def 정제(행들, 설정):
    """쓸 수 없는 행을 걸러 내고 (날짜, 분류, 수치) 목록으로 바꾼다."""
    남김 = []
    버림 = {"수치가 비어 있음": 0, "숫자가 아님": 0, "범위 밖": 0}

    for 행 in 행들:
        분류 = 행[설정["분류열"]]
        원값 = 행[설정["수치열"]]

        if 원값 is None or 원값.strip() == "":
            버림["수치가 비어 있음"] += 1
            continue

        try:
            값 = int(원값)
        except ValueError:
            버림["숫자가 아님"] += 1
            continue

        if 값 < 0 or 값 > 설정["최댓값"]:
            버림["범위 밖"] += 1
            continue

        남김.append((행[설정["날짜열"]], 분류, 값))

    return 남김, 버림


def 분류별_집계(남김):
    """한 번의 반복으로 분류별 합계, 건수, 최댓값을 계산한다."""
    합계, 건수, 최대 = {}, {}, {}
    for 날짜, 분류, 값 in 남김:
        합계[분류] = 합계.get(분류, 0) + 값
        건수[분류] = 건수.get(분류, 0) + 1
        최대[분류] = max(최대.get(분류, 값), 값)
    return 합계, 건수, 최대


def 분석하고_출력하기(남김, 설정):
    """분류별 합계 · 건수 · 최댓값과 전체 평균을 화면에 찍는다."""
    단위 = 설정["단위"]
    합계, 건수, 최대 = 분류별_집계(남김)

    print()
    print("[분류별 합계]")
    for 분류 in sorted(합계, key=lambda k: -합계[k]):
        print("  %-12s %10s %s" % (분류, format(합계[분류], ","), 단위))

    print()
    print("[분류별 건수]")
    for 분류 in sorted(건수, key=lambda k: -건수[k]):
        print("  %-12s %10s 건" % (분류, format(건수[분류], ",")))

    print()
    print("[분류별 최댓값]")
    for 분류 in sorted(최대, key=lambda k: -최대[k]):
        print("  %-12s %10s %s" % (분류, format(최대[분류], ","), 단위))

    print()
    if 남김:
        print("전체 평균: %.1f %s" % (sum(합계.values()) / len(남김), 단위))
    else:
        print("전체 평균: 분석할 행이 없습니다")



def 결과_저장(남김, 설정, 경로="분류별_결과.csv"):
    """분류별 합계, 건수, 최댓값을 엑셀에서도 읽기 쉬운 CSV로 저장한다."""
    합계, 건수, 최대 = 분류별_집계(남김)
    with open(경로, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["분류", f"합계({설정['단위']})", "건수", f"최댓값({설정['단위']})"])
        for 분류 in sorted(합계, key=lambda k: -합계[k]):
            writer.writerow([분류, 합계[분류], 건수[분류], 최대[분류]])
    print(f"CSV 저장 완료: {경로}")


def 그래프_저장(남김, 설정, 경로="분류별_그래프.png"):
    """분류별 합계를 막대그래프로 저장한다. 한글 폰트가 없으면 영문을 사용한다."""
    if not 남김:
        print("그래프를 만들 데이터가 없습니다.")
        return
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        from matplotlib import font_manager
    except ImportError:
        print("그래프 기능을 사용하려면 python -m pip install matplotlib 을 실행하세요.")
        return
    합계, _, _ = 분류별_집계(남김)
    분류들 = sorted(합계, key=lambda k: -합계[k])
    설치폰트 = {f.name for f in font_manager.fontManager.ttflist}
    한글폰트 = next((f for f in ("Malgun Gothic", "AppleGothic", "Noto Sans CJK KR", "NanumGothic") if f in 설치폰트), None)
    if 한글폰트:
        제목, 축, 이름 = "분류별 소비 합계", "금액 (원)", 분류들
    else:
        영문 = {"기타": "Other", "쇼핑": "Shopping", "구독": "Subscription", "여가": "Leisure", "교육": "Education"}
        제목, 축 = "Spending by category", "Amount (KRW)"
        이름 = [영문.get(k, f"Category {i+1}") for i, k in enumerate(분류들)]
    with plt.rc_context({"font.family": 한글폰트} if 한글폰트 else {}):
        fig, ax = plt.subplots(figsize=(8, 5))
        bars = ax.bar(이름, [합계[k] for k in 분류들])
        ax.set_title(제목)
        ax.set_ylabel(축)
        ax.bar_label(bars, labels=[f"{합계[k]:,}" for k in 분류들], padding=3)
        ax.margins(y=0.15)
        ax.ticklabel_format(style="plain", axis="y")
        fig.tight_layout()
        fig.savefig(경로, dpi=150)
        plt.close(fig)
    print(f"그래프 저장 완료: {경로}")


def main(csv_저장=False, 그래프=False):
    설정 = config.설정()
    print("=== %s 분석 ===" % 설정["이름"])

    try:
        행들 = 읽기(설정["파일"])
    except ValueError as 오류:
        print(f"오류: {오류}")
        return
    print("읽은 행 수: %d" % len(행들))

    남김, 버림 = 정제(행들, 설정)
    print("분석할 행 수: %d" % len(남김))
    print("버린 행 수: %d  (%s)" % (
        sum(버림.values()),
        " · ".join("%s %d" % (k, v) for k, v in 버림.items())))

    분석하고_출력하기(남김, 설정)
    if csv_저장:
        결과_저장(남김, 설정)
    if 그래프:
        그래프_저장(남김, 설정)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="소비기록 분석")
    parser.add_argument("--export", action="store_true", help="분류별 결과 CSV 저장")
    parser.add_argument("--chart", action="store_true", help="분류별 그래프 PNG 저장")
    args = parser.parse_args()
    main(csv_저장=args.export, 그래프=args.chart)
