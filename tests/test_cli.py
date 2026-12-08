from grounded_check.cli import main


def test_missing_files(capsys, tmp_path):
    code = main(["--reference", str(tmp_path / "missing.txt"), "--answer", str(tmp_path / "answer.txt")])
    captured = capsys.readouterr()
    assert code == 2
    assert "file not found" in captured.err
