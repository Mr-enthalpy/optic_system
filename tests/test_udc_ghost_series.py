import sys

import pytest

from experiments.udc_hdr_psf import drive_ghost_series as driver


def test_manual_stages_resume_and_exposure_matching(tmp_path, monkeypatch):
    session = tmp_path / "session"

    def invoke(*args):
        monkeypatch.setattr(sys, "argv", ["driver", *map(str, args)])
        driver.main()

    def stage(name, confirmation):
        invoke("run", name, "--output", session, "--adb", "unused", "--confirm", confirmation)

    invoke("plan", "--mono-us", "100,400", "--white-us", "25,100", "--freeze", session)
    calls = []
    def fake_capture(args, root, label, source, tiers, frames):
        assert frames == 6
        calls.append((label, tiers))
        ns = {str(t): t * 1000 for t in tiers}
        if label == "A_450" and len(calls) == 3:
            ns["100"] += 1
        return {"exposure_ns": ns}

    monkeypatch.setattr(driver, "capture", fake_capture)
    with pytest.raises(SystemExit):
        stage("A", "plate-out-A")
    with pytest.raises(SystemExit):
        stage("dark_start", "plate-out-A")
    assert not calls
    stage("dark_start", "plate-in-A")
    assert calls == [("dark_start", [25, 100, 400])]
    with pytest.raises(RuntimeError, match="opening dark"):
        stage("A", "plate-out-A")
    for name in driver.STAGES[1:]:
        stage(name, driver.CONFIRM[name])
    assert [label for label, _ in calls].count("A_550_start") == 1
    assert [label for label, _ in calls].count("A_450") == 2
    assert calls[-1] == ("dark_end", [25, 100, 400])
    assert driver.load_json(session/"progress.json")["stages"] == list(driver.STAGES)
