"""Final-day scoring: run each team's code on the hidden scoring set, then rank the teams.

Organisers only. The scoring set (out/scoring150/) is never shown to the students.

    # set up a team's environment once (uv venv in the team folder + their requirements.txt)
    python -m organisers.final_scoring prepare --code teams/rudolph

    # run it: python run.py --images <photos> --out <csv>, inside the team folder
    python -m organisers.final_scoring run --code teams/rudolph \\
        --images out/scoring150/handout/students/test/images --out out/scoring150/results/rudolph.csv

    # a team that handed in a notebook: run it on Colab with the scoring photos, save its CSV
    # as out/scoring150/results/<team>.csv yourself, then:

    python -m organisers.final_scoring board \\
        --key out/scoring150/handout/private/test_key.jsonl --results out/scoring150/results

Each results/<team>.csv is scored with the same score.py the students have; a letter missing
from a team's file counts as read wrong. API keys a team's code needs come from this shell's
environment. The team's code runs with your user's permissions: read it before you run it.
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import time

import score as scorer   # the score.py at the repository root, the one the students have


def prepare(code_dir):
    """A uv venv inside the team folder, with their requirements.txt if they sent one."""
    subprocess.run(["uv", "venv", os.path.join(code_dir, ".venv")], check=True)
    req = os.path.join(code_dir, "requirements.txt")
    if os.path.exists(req):
        subprocess.run(["uv", "pip", "install", "--python", os.path.join(code_dir, ".venv", "bin", "python"),
                        "-r", req], check=True)


def run_team(code_dir, images_dir, out_csv, timeout):
    """Run `python run.py --images <abs> --out <abs>` in the team folder.
    Returns (exit code, or "timeout"; seconds taken)."""
    venv_python = os.path.join(code_dir, ".venv", "bin", "python")
    python = venv_python if os.path.exists(venv_python) else sys.executable
    out_csv = os.path.abspath(out_csv)
    os.makedirs(os.path.dirname(out_csv), exist_ok=True)
    start = time.time()
    try:
        done = subprocess.run([python, "run.py", "--images", os.path.abspath(images_dir), "--out", out_csv],
                              cwd=code_dir, timeout=timeout)
        rc = done.returncode
    except subprocess.TimeoutExpired:
        rc = "timeout"
    return rc, time.time() - start


def board(key_path, results_dir):
    """[(team, scores)] for every results/<team>.csv, best Christmas score first."""
    with open(key_path, encoding="utf-8") as fh:
        key_rows = [json.loads(line) for line in fh if line.strip()]
    ranked = []
    for path in sorted(glob.glob(os.path.join(results_dir, "*.csv"))):
        team = os.path.splitext(os.path.basename(path))[0]
        ranked.append((team, scorer.score(key_rows, scorer.load_submission(path))))
    ranked.sort(key=lambda ts: ts[1]["christmas_score"], reverse=True)
    return ranked


def board_markdown(ranked):
    lines = ["| rank | team | Christmas score | CER | names | wishes found | routing | fakes caught | genuine flagged |",
             "|---|---|---|---|---|---|---|---|---|"]
    for n, (team, s) in enumerate(ranked, start=1):
        lines.append(f"| {n} | {team} | **{s['christmas_score']:.1f}** | {s['reading_cer']:.3f} | "
                     f"{s['name_accuracy']:.0%} | {s['wish_recall']:.0%} | {s['routing_accuracy']:.0%} | "
                     f"{s['fake_recall']:.0%} | {s['false_alarm_rate']:.0%} |")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--code", required=True)
    r = sub.add_parser("run")
    r.add_argument("--code", required=True)
    r.add_argument("--images", required=True)
    r.add_argument("--out", required=True)
    r.add_argument("--timeout", type=int, default=3 * 3600)
    b = sub.add_parser("board")
    b.add_argument("--key", required=True)
    b.add_argument("--results", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "prepare":
        prepare(a.code)
    elif a.cmd == "run":
        rc, secs = run_team(a.code, a.images, a.out, a.timeout)
        print(f"{a.code}: exit {rc} after {secs / 60:.1f} min -> {a.out}")
        return 0 if rc == 0 else 1
    else:
        print(board_markdown(board(a.key, a.results)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
