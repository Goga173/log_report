import argparse
import json
from collections import defaultdict
from tabulate import tabulate
from datetime import datetime


# -------------------------------
# Аргументы командной строки
# -------------------------------
def parse_args():
    parser = argparse.ArgumentParser(
        description="Process log files and generate reports"
    )
    parser.add_argument(
        "--file", action="append", required=True, help="Path to log file(s)"
    )
    parser.add_argument(
        "--report", choices=["average"], required=True, help="Type of report"
    )
    parser.add_argument("--date", help="Filter logs by date (YYYY-MM-DD)")
    return parser.parse_args()


# -------------------------------
# Загрузка логов
# -------------------------------
def load_logs(files, date_filter=None):
    data = defaultdict(list)
    raw_logs = []
    for file in files:
        try:
            with open(file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        log = json.loads(line)
                    except json.JSONDecodeError:
                        print(f"Warning: Skipping invalid JSON in {file}")
                        continue
                    log_date = log.get("@timestamp", "")[:10]
                    if date_filter and log_date != date_filter:
                        continue
                    url = log.get("url")
                    response_time = log.get("response_time")
                    if url and isinstance(response_time, (int, float)):
                        data[url].append(response_time)
                        raw_logs.append(log)
        except (OSError, IOError) as e:
            print(f"Error reading {file}: {e}")
    return data, raw_logs


# -------------------------------
# Генерация отчётов
# -------------------------------
def generate_average_report(data, raw_logs=None):
    final_report = []
    for url, times in data.items():
        avg = sum(times) / len(times) if times else 0
        final_report.append(
            {"handler": url, "total": len(times), "avg_response_time": round(avg, 3)}
        )
    return final_report


# Здесь можно добавлять новые отчёты
# def generate_user_agent_report(data, raw_logs):
#     pass


# -------------------------------
# Печать отчёта
# -------------------------------
def print_report(report):
    table = tabulate(report, headers="keys", tablefmt="github", floatfmt=".1f")
    print(table)


# -------------------------------
# Основная логика
# -------------------------------
def main():
    args = parse_args()
    data, raw_logs = load_logs(args.file, args.date)

    # Словарь отчётов — можно легко добавлять новые
    REPORTS = {
        "average": generate_average_report,
        # "user_agent": generate_user_agent_report
    }

    report_func = REPORTS.get(args.report)
    if report_func:
        report = report_func(data, raw_logs)
        print_report(report)
    else:
        print(f"Report type {args.report} is not implemented.")


if __name__ == "__main__":
    main()
