import json
import os
import tempfile
import sys
import pytest
from main import load_logs, generate_average_report, print_report, main


# -------------------------------
# Вспомогательная функция
# -------------------------------
def make_temp_log(lines):
    """Создаёт временный файл с логами и возвращает путь"""
    fd, path = tempfile.mkstemp(suffix=".log")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


# -------------------------------
# Unit-тесты load_logs
# -------------------------------
def test_load_logs_basic():
    logs = [
        json.dumps(
            {"@timestamp": "2025-08-20T10:00:00", "url": "/home", "response_time": 100}
        ),
        json.dumps(
            {"@timestamp": "2025-08-20T11:00:00", "url": "/about", "response_time": 200}
        ),
    ]
    path = make_temp_log(logs)
    data, raw_logs = load_logs([path])
    os.remove(path)

    assert "/home" in data
    assert "/about" in data
    assert data["/home"][0] == 100
    assert data["/about"][0] == 200
    assert len(raw_logs) == 2


def test_load_logs_with_invalid_lines():
    logs = [
        "не json строка",
        json.dumps(
            {"@timestamp": "2025-08-21T12:00:00", "url": "/home", "response_time": 150}
        ),
    ]
    path = make_temp_log(logs)
    data, raw_logs = load_logs([path])
    os.remove(path)

    assert "/home" in data
    assert len(data) == 1
    assert data["/home"][0] == 150
    assert len(raw_logs) == 1


def test_load_logs_with_date_filter():
    logs = [
        json.dumps(
            {"@timestamp": "2025-08-20T10:00:00", "url": "/home", "response_time": 100}
        ),
        json.dumps(
            {"@timestamp": "2025-08-21T11:00:00", "url": "/home", "response_time": 200}
        ),
    ]
    path = make_temp_log(logs)
    data, raw_logs = load_logs([path], date_filter="2025-08-21")
    os.remove(path)

    assert "/home" in data
    assert data["/home"] == [200]
    assert len(raw_logs) == 1


# -------------------------------
# Unit-тест generate_average_report
# -------------------------------
def test_generate_average_report():
    data = {
        "/home": [100, 200, 300],
        "/about": [50],
    }
    report = generate_average_report(data)

    home_report = next(r for r in report if r["handler"] == "/home")
    about_report = next(r for r in report if r["handler"] == "/about")

    assert home_report["total"] == 3
    assert home_report["avg_response_time"] == 200.0
    assert about_report["total"] == 1
    assert about_report["avg_response_time"] == 50.0


# -------------------------------
# Unit-тест print_report (через capsys)
# -------------------------------
def test_print_report(capsys):
    report = [
        {"handler": "/home", "total": 3, "avg_response_time": 200.0},
        {"handler": "/about", "total": 1, "avg_response_time": 50.0},
    ]
    print_report(report)
    captured = capsys.readouterr()
    assert "/home" in captured.out
    assert "/about" in captured.out
    assert "200.0" in captured.out
    assert "50.0" in captured.out


# -------------------------------
# Интеграционный тест main через sys.argv
# -------------------------------
def test_main_integration(capsys):
    logs = [
        json.dumps(
            {"@timestamp": "2025-08-20T10:00:00", "url": "/home", "response_time": 100}
        ),
        json.dumps(
            {"@timestamp": "2025-08-21T11:00:00", "url": "/about", "response_time": 200}
        ),
    ]
    path = make_temp_log(logs)

    # имитируем запуск скрипта с аргументами
    sys.argv = [
        "main.py",
        "--file",
        path,
        "--report",
        "average",
        "--date",
        "2025-08-20",
    ]
    main()
    captured = capsys.readouterr()

    assert "/home" in captured.out
    assert "100" in captured.out
    assert "/about" not in captured.out  # фильтр по дате отбрасывает

    os.remove(path)
