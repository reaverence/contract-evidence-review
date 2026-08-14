from pathlib import Path

from tools.code_map import inspect_file, render_markdown


def test_code_map_detects_roles_calls_and_annotations(tmp_path: Path) -> None:
    source = tmp_path / "sample.py"
    source.write_text(
        '''"""[MODULE] [SERVICE]"""\n\n'''
        '''def review(request: str) -> str:\n'''
        '''    """[FUNCTION] [SERVICE]"""\n'''
        '''    return validate(request)\n\n'''
        '''def validate(value: str) -> str:\n'''
        '''    return value\n''',
        encoding="utf-8",
    )

    module = inspect_file(source, tmp_path)
    report = render_markdown(tmp_path, [module])

    review = next(symbol for symbol in module.symbols if symbol.name == "review")
    assert module.tags == ["MODULE", "SERVICE"]
    assert review.tags == ["FUNCTION", "SERVICE"]
    assert review.argument_annotations == 1
    assert review.has_return_annotation is True
    assert review.calls == ["validate"]
    assert "review" in report
    assert "calls detected: validate" in report


def test_code_map_reports_parse_errors_without_executing_source(tmp_path: Path) -> None:
    source = tmp_path / "broken.py"
    source.write_text("def broken(:\n    raise RuntimeError('must not run')\n", encoding="utf-8")

    module = inspect_file(source, tmp_path)

    assert module.parse_error is not None
    assert "RuntimeError" not in module.parse_error
