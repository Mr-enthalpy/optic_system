"""Hardware-free checks for the 450 nm recheck wrapper."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "experiments" / "udc_hdr_psf"
sys.path.insert(0, str(SCRIPTS))
import drive_b1 as b1  # noqa: E402
import drive_recheck as recheck  # noqa: E402


def _args(tmp_path, block="S1"):
    return SimpleNamespace(
        python=sys.executable,
        driver=SCRIPTS / "drive_b1.py",
        repo=tmp_path,
        adb=tmp_path / "adb.exe",
        output=tmp_path / "session",
        block=block,
        psf_window=400,
        expected_app_version="0.3",
        min_host_free_gb=20.0,
        assume_ceiling_dn=1023.0,
        serial="serial",
        camera_id=None,
        tilt_poll_s=20.0,
    )


def test_passthrough_ladder_is_the_b1_ladder():
    # The anchor is only comparable with B1's if it is the same broadband ladder.
    assert recheck.PASSTHRU_TIERS_US == b1.PASSTHRU_TIERS_US


def test_each_block_repeats_450_and_keeps_a_control():
    for block in ("S1", "S2"):
        roles = [suffix for suffix, _, _ in recheck.BLOCKS[block]]
        bands = [band for _, band, _ in recheck.BLOCKS[block]]
        assert bands.count(450) == 2, "the same-angle floor needs two 450 nm brackets"
        assert 550 in bands, "550 nm is the positive control"
        assert None in bands, "the pass-through anchor is missing"
        assert roles[-1] == "passthru", "the anchor is captured after the brackets"
    assert recheck.block_bands("S1") == [450, 550]


def test_driver_command_names_the_single_bracket(tmp_path):
    command = recheck.driver_command(_args(tmp_path), "S1_450nm_a", 450, 2000)
    joined = " ".join(command)
    assert "--one-bracket S1_450nm_a" in joined
    assert "--one-band 450" in joined
    assert "--one-start-us 2000" in joined
    assert f"--ladder-tiers {recheck.LADDER_TIERS[450]}" in joined
    assert "--phone-retention keep" in joined
    assert "--one-passthrough" not in command


def test_driver_command_uses_the_passthrough_mode(tmp_path):
    command = recheck.driver_command(_args(tmp_path), "S1_passthru", None, None)
    joined = " ".join(command)
    assert "--one-passthrough S1_passthru" in joined
    assert "--one-bracket" not in command
    assert "--bands 450,550" in joined


def test_window_widens_the_b2_record(tmp_path):
    # B2 recorded a 176 px window, which stops at r=88 and never saw the halo.
    command = recheck.driver_command(_args(tmp_path), "S1_550nm", 550, 784)
    assert "--psf-window 400" in " ".join(command)


def test_unknown_band_is_refused(tmp_path):
    try:
        recheck.driver_command(_args(tmp_path), "S1_700nm", 700, 500)
    except ValueError as exc:
        assert "700" in str(exc)
    else:
        raise AssertionError("a band with no ladder must not be captured")


def test_plan_is_written_once_and_accepted_by_the_second_block(tmp_path):
    # The plan describes both blocks, so the second block runs against the plan
    # the first one wrote.  Only the wall-clock stamp differs between calls.
    path = tmp_path / "RECHECK_PLAN.json"
    first = recheck.plan_payload(_args(tmp_path, "S1"))
    assert recheck.ensure_plan(path, first) == "written"
    written = path.read_text(encoding="utf-8")

    later = dict(first, created_utc=first["created_utc"] + " (later)")
    assert recheck.ensure_plan(path, later) == "matched"
    assert path.read_text(encoding="utf-8") == written, "the plan was rewritten"


def test_plan_mismatch_is_refused(tmp_path):
    path = tmp_path / "RECHECK_PLAN.json"
    recheck.ensure_plan(path, recheck.plan_payload(_args(tmp_path, "S1")))
    other = _args(tmp_path, "S2")
    other.psf_window = 176
    try:
        recheck.ensure_plan(path, recheck.plan_payload(other))
    except SystemExit as exc:
        assert "psf_window" in str(exc)
    else:
        raise AssertionError("a different plan must not be accepted")
