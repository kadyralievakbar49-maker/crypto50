#!/usr/bin/env python3
"""Сгенерировать одиночный output/index.html без запуска сервера."""
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "crypto50.settings")

import django  # noqa: E402

django.setup()

from crypto50.views import render_standalone, render_report_standalone  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "output", "index.html")


def main():
    html = render_standalone()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    report_html = render_report_standalone()
    report_out = os.path.join(os.path.dirname(OUT), "report.html")
    with open(report_out, "w", encoding="utf-8") as f:
        f.write(report_html)
    print(f"Готово -> {OUT} ({len(html)} байт); отчёты -> {report_out} ({len(report_html)} байт)")


if __name__ == "__main__":
    main()
