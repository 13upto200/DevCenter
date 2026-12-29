# -*- coding: utf-8 -*-
"""
Tests für erweiterte AST-Code-Analyse und CLI --json Steuerung in DevCenter.
Prüft Erkennung von:
- Assert mit Tupel-Literal (AssertTuple)
- Vergleich mit None via == / != (ComparisonToNone)
- Vergleich mit booleschen Literalen (ComparisonToBool)
- Literal-Identitätsvergleich via is / is not (LiteralIdentityComparison)
- Doppelte Methoden in Klassen (DuplicateMethod)
- Doppelte Funktionen im Modul-Scope (DuplicateFunction)
- Unerreichbaren Code nach Terminal-Statements (UnreachableCode)
- Raise von Literalen statt Exceptions (RaiseNotAnException)
- Strukturierte CLI-Ausgabe via --json für --check und --analyze
"""

import json
import os
import subprocess
import sys
from pathlib import Path
import pytest

from core.cli import run_cli
from modules.analyzer.method_analyzer import MethodAnalyzer


@pytest.fixture
def analyzer():
    return MethodAnalyzer()


def test_assert_tuple_detection(analyzer):
    """Prüft Erkennung von 'assert (cond, msg)' als AssertTuple-Warnung."""
    code = (
        "def check_value(x):\n"
        "    assert (x > 0, 'Wert muss positiv sein')\n"
        "    return x\n"
    )
    result = analyzer.analyze_code(code)
    warn_types = [w["type"] for w in result.warnings]
    assert "AssertTuple" in warn_types
    match = next(w for w in result.warnings if w["type"] == "AssertTuple")
    assert "Assert mit Tupel-Literal ist immer wahr" in match["message"]
    assert match["line"] == 2


def test_comparison_to_none_detection(analyzer):
    """Prüft Erkennung von == None und != None."""
    code = (
        "def is_empty(val):\n"
        "    if val == None:\n"
        "        return True\n"
        "    if None != val:\n"
        "        return False\n"
        "    return False\n"
    )
    result = analyzer.analyze_code(code)
    none_warnings = [w for w in result.warnings if w["type"] == "ComparisonToNone"]
    assert len(none_warnings) == 2
    assert all("Vergleich mit None sollte 'is None'" in w["message"] for w in none_warnings)


def test_comparison_to_bool_detection(analyzer):
    """Prüft Erkennung von == True und == False."""
    code = (
        "def check_flag(flag):\n"
        "    if flag == True:\n"
        "        return 1\n"
        "    elif flag == False:\n"
        "        return 0\n"
        "    return -1\n"
    )
    result = analyzer.analyze_code(code)
    bool_warnings = [w for w in result.warnings if w["type"] == "ComparisonToBool"]
    assert len(bool_warnings) == 2
    assert all("Vergleich mit booleschem Literal" in w["message"] for w in bool_warnings)


def test_literal_identity_comparison(analyzer):
    """Prüft Erkennung von 'is' / 'is not' mit Zahlen oder Strings."""
    code = (
        "def test_identity(x):\n"
        "    if x is 42:\n"
        "        return 'zahl'\n"
        "    if x is not 'secret':\n"
        "        return 'text'\n"
        "    return 'none'\n"
    )
    result = analyzer.analyze_code(code)
    lit_warnings = [w for w in result.warnings if w["type"] == "LiteralIdentityComparison"]
    assert len(lit_warnings) == 2
    assert all("Identitätsvergleich ('is'/'is not') mit Literal" in w["message"] for w in lit_warnings)


def test_duplicate_method_in_class(analyzer):
    """Prüft Erkennung doppelter Methodennamen in derselben Klasse."""
    code = (
        "class Service:\n"
        "    def process(self):\n"
        "        return 1\n"
        "    def helper(self):\n"
        "        return 2\n"
        "    def process(self):\n"
        "        return 3\n"
    )
    result = analyzer.analyze_code(code)
    dup_warnings = [w for w in result.warnings if w["type"] == "DuplicateMethod"]
    assert len(dup_warnings) == 1
    match = dup_warnings[0]
    assert match["line"] == 6
    assert "Doppelte Methode 'process' in Klasse 'Service'" in match["message"]
    assert "überschreibt Definition in Zeile 2" in match["message"]


def test_duplicate_function_in_module(analyzer):
    """Prüft Erkennung doppelter Funktionsnamen im Top-Level Modul-Scope."""
    code = (
        "def calculate():\n"
        "    return 10\n"
        "\n"
        "def calculate():\n"
        "    return 20\n"
    )
    result = analyzer.analyze_code(code)
    dup_warnings = [w for w in result.warnings if w["type"] == "DuplicateFunction"]
    assert len(dup_warnings) == 1
    match = dup_warnings[0]
    assert match["line"] == 4
    assert "Doppelte Funktion 'calculate' im Modul-Scope" in match["message"]
    assert "überschreibt Definition in Zeile 1" in match["message"]


def test_unreachable_code_detection(analyzer):
    """Prüft Erkennung nicht erreichbaren Codes nach return, raise, break, continue."""
    code = (
        "def early_exit(x):\n"
        "    if x > 0:\n"
        "        return x\n"
        "        print('tot nach return')\n"
        "    else:\n"
        "        raise ValueError('bad')\n"
        "        cleanup()\n"
        "    return 0\n"
    )
    result = analyzer.analyze_code(code)
    unreachable = [w for w in result.warnings if w["type"] == "UnreachableCode"]
    assert len(unreachable) == 2
    assert "Nicht erreichbarer Code nach 'return'" in unreachable[0]["message"]
    assert unreachable[0]["line"] == 4
    assert "Nicht erreichbarer Code nach 'raise'" in unreachable[1]["message"]
    assert unreachable[1]["line"] == 7


def test_raise_not_an_exception(analyzer):
    """Prüft Erkennung von 'raise \"string\"' statt einer Exception."""
    code = (
        "def bad_raise():\n"
        "    raise 'ein Fehler ist aufgetreten'\n"
    )
    result = analyzer.analyze_code(code)
    raise_warnings = [w for w in result.warnings if w["type"] == "RaiseNotAnException"]
    assert len(raise_warnings) == 1
    assert "Raise mit Literal (str) anstelle einer Exception-Klasse" in raise_warnings[0]["message"]
    assert raise_warnings[0]["line"] == 2


def test_clean_pythonic_code_has_no_quality_warnings(analyzer):
    """Prüft, dass idiomatisch sauberer Python-Code keine Fehlalarme auslöst."""
    code = (
        "class SafeService:\n"
        "    def run(self, val=None) -> bool:\n"
        "        if val is None:\n"
        "            return False\n"
        "        assert val > 0, 'Wert muss positiv sein'\n"
        "        return True\n"
    )
    result = analyzer.analyze_code(code)
    assert len(result.errors) == 0
    assert len(result.warnings) == 0


def test_cli_check_json_output(capsys):
    """Prüft --check --json auf strukturiertes JSON und Exit 0."""
    code = run_cli(["--check", "--json"])
    assert code == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["status"] == "ok"
    assert payload["version"] == "1.0.3"
    assert payload["all_passed"] is True
    assert isinstance(payload["checks"], list)
    assert len(payload["checks"]) >= 5


def test_cli_analyze_json_output(tmp_path, capsys):
    """Prüft --analyze <file> --json auf direkte strukturierte JSON-Ausgabe."""
    sample_file = tmp_path / "target_sample.py"
    sample_file.write_text(
        "def compute(x):\n"
        "    if x == None:\n"
        "        return 0\n"
        "    return x * 2\n",
        encoding="utf-8",
    )
    code = run_cli(["--analyze", str(sample_file), "--json"])
    assert code == 0
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert data["files_analyzed"] == 1
    assert data["total_issues"] == 1
    assert len(data["files"]) == 1
    file_info = data["files"][0]
    assert len(file_info["warnings"]) == 1
    assert file_info["warnings"][0]["type"] == "ComparisonToNone"


@pytest.mark.parametrize("code", [
    "class A:\n    @property\n    def x(self): return 1\n    @x.setter\n    def x(self, v): pass\n",
    "@overload\ndef f(a: int): ...\n@overload\ndef f(a: str): ...\ndef f(a): return a\n",
    "@g.register\ndef _(a: int): return a\n@g.register\ndef _(a: str): return a\n",
    "def f():\n    return\n    yield\n",
    "def f(a, b):\n    return None < a == b\n",
    "def f(a, b):\n    return 1 < a is b\n",
])
def test_intentional_constructs_are_not_reported(analyzer, code):
    assert analyzer.analyze_code(code).warnings == []


@pytest.mark.parametrize("command", ["--check", "--analyze"])
def test_json_mode_keeps_stdout_pure_even_with_debug_log(tmp_path, capsys, command):
    argv = [command] if command == "--check" else [command, str(tmp_path)]
    run_cli(argv + ["--json", "--debug"])
    json.loads(capsys.readouterr().out)


def _types(analyzer, code):
    return [w["type"] for w in analyzer.analyze_code(code).warnings]


@pytest.mark.parametrize("code", [
    "class A:\n    @property\n    def x(self): return 1\n    @x.setter\n    def x(self, v): pass\n    @x.setter\n    def x(self, v): pass\n",
    "class A:\n    def f(self): pass\n    @other.setter\n    def f(self, v): pass\n",
])
def test_duplicate_accessors_are_reported(analyzer, code):
    assert _types(analyzer, code) == ["DuplicateMethod"]


@pytest.mark.parametrize("code", [
    "def f():\n    yield 1\n    return\n    yield 2\n",
    "def f(items):\n    for i in items:\n        yield i\n        continue\n        yield\n",
    "def f(x):\n    return x\n    yield x\n",
    "def f(items):\n    for i in items:\n        return\n        yield i\n",
])
def test_dead_yield_in_real_generator_is_reported(analyzer, code):
    assert _types(analyzer, code) == ["UnreachableCode"]


@pytest.mark.parametrize("code, expected", [
    ("class A:\n    @deco\n    def f(self): pass\n    def f(self): pass\n", "DuplicateMethod"),
    ("class A:\n    def f(self): pass\n    @deco\n    def f(self): pass\n", "DuplicateMethod"),
    ("class A:\n    @property\n    def x(self): return 1\n    @property\n    def x(self): return 2\n", "DuplicateMethod"),
    ("class A:\n    @property\n    def x(self): return 1\n    def x(self): return 2\n", "DuplicateMethod"),
    ("@overload\ndef f(a: int): ...\ndef f(a): return a\ndef f(a): return a\n", "DuplicateFunction"),
    ("def f():\n    return\n    print(1)\n", "UnreachableCode"),
    ("x = a == None\n", "ComparisonToNone"),
    ("x = a < b == None\n", "ComparisonToNone"),
    ("x = a < b is 1\n", "LiteralIdentityComparison"),
])
def test_real_findings_stay_reported(analyzer, code, expected):
    assert _types(analyzer, code) == [expected]


@pytest.mark.parametrize("flags", [["--analyze", "FILE", "--json"], ["--analyze", "FILE"], ["--check", "--json"]])
def test_redirected_output_without_utf8_environment(tmp_path, flags):
    """Umgeleitete Ausgabe unter cp1252 darf weder abbrechen noch Nicht-ASCII ins JSON schreiben."""
    sample = tmp_path / "sample.py"
    sample.write_text("# TODO prüfen \u2192 später\n", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONIOENCODING", "PYTHONUTF8")}
    if sys.platform != "win32":
        env["PYTHONIOENCODING"] = "cp1252"
    src = Path(__file__).resolve().parents[1] / "src"
    boot = "import sys; sys.path.insert(0, sys.argv.pop(1)); from core.cli import run_cli; sys.exit(run_cli())"
    argv = [str(sample) if f == "FILE" else f for f in flags]
    proc = subprocess.run([sys.executable, "-c", boot, str(src), *argv], capture_output=True, env=env, timeout=120)
    assert proc.returncode == 0, proc.stderr.decode("cp1252", "replace")[-800:]
    if "--json" in flags:
        json.loads(proc.stdout.decode("ascii"))
    else:
        assert b"TODO" in proc.stdout
