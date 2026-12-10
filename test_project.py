"""소비기록 프로젝트 회귀 테스트 (표준 질문 번호 순서)."""
import csv

import pytest

import config
import main

설정 = config.DOMAINS["소비기록"]


def 행(금액, 분류="쇼핑"):
    return {"날짜": "2026-03-02", "분류": 분류, "금액": 금액}


def test_01_정상_데이터(tmp_path, capsys):
    경로 = tmp_path / "정상.csv"
    with 경로.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["날짜", "분류", "금액"])
        writer.writeheader()
        writer.writerows([행("1000"), 행("3000")])
    남김, 버림 = main.정제(main.읽기(경로), 설정)
    assert 남김 == [("2026-03-02", "쇼핑", 1000), ("2026-03-02", "쇼핑", 3000)]
    assert sum(버림.values()) == 0
    main.분석하고_출력하기(남김, 설정)
    출력 = capsys.readouterr().out
    assert "4,000 원" in 출력
    assert "2 건" in 출력
    assert "3,000 원" in 출력
    assert "전체 평균: 2000.0 원" in 출력


def test_02_빈_금액():
    남김, 버림 = main.정제([행(""), 행("  "), 행(None)], 설정)
    assert 남김 == []
    assert 버림["수치가 비어 있음"] == 3
    assert sum(버림.values()) == 3


def test_03_경계값():
    남김, 버림 = main.정제([행("0"), 행("500000"), 행("500001")], 설정)
    assert [값 for 날짜, 분류, 값 in 남김] == [0, 500000]
    assert 버림["범위 밖"] == 1


def test_04_없는_파일(tmp_path, monkeypatch, capsys):
    경로 = tmp_path / "없는파일.csv"
    with pytest.raises(ValueError, match="CSV 파일을 읽을 수 없습니다"):
        main.읽기(경로)
    monkeypatch.setattr(config, "설정", lambda: dict(설정, 파일=str(경로)))
    main.main()
    출력 = capsys.readouterr().out
    assert "오류:" in 출력
    assert "읽은 행 수" not in 출력


def test_05_숫자_아님과_음수(capsys):
    남김, 버림 = main.정제([행("문자"), 행("-1")], 설정)
    assert 남김 == []
    assert 버림["숫자가 아님"] == 1
    assert 버림["범위 밖"] == 1
    main.분석하고_출력하기(남김, 설정)
    assert "전체 평균: 분석할 행이 없습니다" in capsys.readouterr().out
