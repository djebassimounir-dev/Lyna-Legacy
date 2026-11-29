import json, pytest
import frozenkit as fk


def test_freeze_verify_detects_change(tmp_path):
    f = tmp_path / "script.py"; f.write_text("print(1)")
    rec = tmp_path / "rec.json"
    fk.freeze([str(f)], {"a": 1}, out=str(rec))
    fk.verify(str(rec))                              # unchanged: OK
    f.write_text("print(2)")                         # modified after the freeze
    with pytest.raises(fk.FrozenProtocolError):
        fk.verify(str(rec))


def test_verify_detects_missing_file(tmp_path):
    f = tmp_path / "s.py"; f.write_text("x")
    rec = tmp_path / "r.json"; fk.freeze([str(f)], out=str(rec)); f.unlink()
    with pytest.raises(fk.FrozenProtocolError):
        fk.verify(str(rec))


def test_run_once_refuses_second_run_and_logs_force(tmp_path):
    f = tmp_path / "s.py"; f.write_text("x"); rec = tmp_path / "r.json"; fk.freeze([str(f)], out=str(rec))
    out = tmp_path / "res"
    assert fk.run_once(str(rec), str(out), lambda: 42) == 42
    with pytest.raises(fk.FrozenProtocolError):
        fk.run_once(str(rec), str(out), lambda: 43)
    assert fk.run_once(str(rec), str(out), lambda: 44, force=True) == 44
    lines = (out / "journal.jsonl").read_text().strip().splitlines()
    assert [json.loads(l)["forced"] for l in lines] == [False, True]


def test_run_once_refuses_if_file_changed(tmp_path):
    f = tmp_path / "s.py"; f.write_text("x"); rec = tmp_path / "r.json"; fk.freeze([str(f)], out=str(rec))
    f.write_text("y")
    with pytest.raises(fk.FrozenProtocolError):
        fk.run_once(str(rec), str(tmp_path / "res"), lambda: 1)
