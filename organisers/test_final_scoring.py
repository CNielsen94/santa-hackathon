import json

from organisers import final_scoring as fs

HEADER = "id,is_fake,name,workshops,transcription,wishes,fake_score\n"


def _key(tmp_path):
    rows = [
        {"id": "letter-a", "is_fake": 0, "name": "Emma", "transcription": "I want a bike",
         "wishes": [{"written": "a bike", "workshop": "outdoor"}], "workshops": ["outdoor"]},
        {"id": "letter-b", "is_fake": 1, "name": "Grinch", "transcription": "Give me the sleigh",
         "wishes": [], "workshops": []},
    ]
    path = tmp_path / "key.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows))
    return path


def test_run_team_calls_run_py_with_absolute_paths(tmp_path):
    code = tmp_path / "team"
    code.mkdir()
    (code / "run.py").write_text(
        "import argparse, os\n"
        "ap = argparse.ArgumentParser(); ap.add_argument('--images'); ap.add_argument('--out')\n"
        "a = ap.parse_args()\n"
        "assert os.path.isabs(a.images) and os.path.isabs(a.out)\n"
        "ids = sorted(f.rsplit('_', 1)[0] for f in os.listdir(a.images))\n"
        "open(a.out, 'w').write('id,is_fake,name,workshops,transcription,wishes\\n' + "
        "''.join(i + ',0,,,,\\n' for i in ids))\n")
    images = tmp_path / "images"
    images.mkdir()
    (images / "letter-a_0.jpg").write_bytes(b"jpg")
    out = tmp_path / "results" / "team.csv"
    code_rc, _ = fs.run_team(str(code), str(images), str(out), timeout=60)
    assert code_rc == 0
    assert out.read_text().splitlines()[1].startswith("letter-a,0")


def test_run_team_reports_a_timeout(tmp_path):
    code = tmp_path / "slow"
    code.mkdir()
    (code / "run.py").write_text("import time; time.sleep(30)\n")
    rc, _ = fs.run_team(str(code), str(tmp_path), str(tmp_path / "o.csv"), timeout=1)
    assert rc == "timeout"


def test_board_ranks_teams_by_christmas_score(tmp_path):
    key = _key(tmp_path)
    res = tmp_path / "results"
    res.mkdir()
    (res / "rudolph.csv").write_text(HEADER + "letter-a,0,Emma,outdoor,I want a bike,a bike=>outdoor,0.1\n"
                                     "letter-b,1,Grinch,,Give me the sleigh,,0.9\n")
    (res / "dasher.csv").write_text(HEADER + "letter-a,0,Emma,outdoor,I want a bike,a bike=>outdoor,0.1\n")
    board = fs.board(str(key), str(res))
    assert [team for team, _ in board] == ["rudolph", "dasher"]
    assert board[0][1]["christmas_score"] == 100.0
    assert board[1][1]["christmas_score"] < 0      # the missed fake costs 2, more than the wish earned
    md = fs.board_markdown(board)
    assert md.index("rudolph") < md.index("dasher")
