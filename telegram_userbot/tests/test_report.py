"""Sinov hisoboti skripti uchun testlar.

Skript ham kod — shuning uchun uning hisoblash qismi alohida tekshiriladi:
marker bo'yicha sanash, fayl bo'yicha guruhlash va turni aniqlash.
"""

from __future__ import annotations

from xml.etree import ElementTree

from scripts.test_report import by_file, count_tests, kind_of


def test_kind_of_marks_integration_files():
    assert kind_of("tests/test_integration.py") == "integratsiya"
    assert kind_of("tests/test_api.py") == "birlik"


def test_by_file_groups_testcases_by_module():
    suite = ElementTree.fromstring(
        "<testsuite>"
        '<testcase classname="tests.test_api" name="a"/>'
        '<testcase classname="tests.test_api" name="b"/>'
        '<testcase classname="tests.test_integration" name="c"/>'
        "</testsuite>"
    )

    assert by_file(suite) == {
        "tests/test_api.py": 2,
        "tests/test_integration.py": 1,
    }


def test_count_tests_separates_markers():
    assert count_tests("integration") >= 6
    assert count_tests("unit") >= 120