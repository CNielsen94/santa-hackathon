"""Split the letters with answers into a part to build your pipeline with and a part to test it on.

    python split_train.py train/train.jsonl test/test.jsonl known_fakes/known_fakes.jsonl --dev 300

writes split/build.jsonl (letters to learn from) and split/dev.jsonl (letters to score on).
The split is stratified: every language, and fake and genuine letters, get the same share in dev
as in all the letters you give it. The same --seed always gives the same split.
"""
import argparse
import json
import random
from collections import defaultdict
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+", help="one or more answer files (.jsonl)")
    ap.add_argument("--dev", type=int, default=300, help="how many letters to keep aside for scoring")
    ap.add_argument("--out", default="split", help="folder to write build.jsonl and dev.jsonl to")
    ap.add_argument("--seed", default="santa")
    a = ap.parse_args()

    rows = []
    for name in a.files:
        for line in Path(name).read_text(encoding="utf-8-sig").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    if not 0 < a.dev < len(rows):
        ap.error(f"--dev must be between 1 and {len(rows) - 1}")

    # group by (fake or not, language); take the same share from every group
    groups = defaultdict(list)
    for r in rows:
        groups[(int(r.get("is_fake", 0)), r.get("language", ""))].append(r)
    rng = random.Random(a.seed)
    keys = sorted(groups)
    exact = {k: len(groups[k]) * a.dev / len(rows) for k in keys}
    take = {k: int(exact[k]) for k in keys}
    # rounding down leaves dev a few letters short: give them to the groups that lost the most
    for k in sorted(keys, key=lambda k: exact[k] - take[k], reverse=True)[:a.dev - sum(take.values())]:
        take[k] += 1
    dev, build = [], []
    for k in keys:
        group = groups[k]
        rng.shuffle(group)
        dev += group[:take[k]]
        build += group[take[k]:]

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, part in (("build.jsonl", build), ("dev.jsonl", dev)):
        with open(out / name, "w", encoding="utf-8") as fh:
            for r in part:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    fakes = sum(int(r.get("is_fake", 0)) for r in dev)
    print(f"{len(build)} letters in {out / 'build.jsonl'}, {len(dev)} in {out / 'dev.jsonl'} "
          f"({fakes} of them fake)")


if __name__ == "__main__":
    main()
