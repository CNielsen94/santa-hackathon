"""Split the letters into a part to build your pipeline with and a part to test it on.

    python split_train.py --dev 300

reads letters/letters.jsonl and writes split/build.jsonl (letters to learn from) and split/dev.jsonl
(letters to score on). It also copies the photos of the dev letters into split/dev_photos/, so you
can run your code on that folder. The split is stratified: every language, and fake and genuine
letters, get the same share in dev as in all the letters. The same --seed always gives the same split.
"""
import argparse
import json
import random
import shutil
from collections import defaultdict
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", default=["letters/letters.jsonl"],
                    help="answer files to split (default: letters/letters.jsonl)")
    ap.add_argument("--dev", type=int, default=300, help="how many letters to keep aside for scoring")
    ap.add_argument("--out", default="split", help="folder to write build.jsonl and dev.jsonl to")
    ap.add_argument("--seed", default="santa")
    ap.add_argument("--no-photos", action="store_true", help="don't copy the dev photos into <out>/dev_photos")
    a = ap.parse_args()

    rows, photo = [], {}
    for name in a.files:
        if not Path(name).exists():
            ap.error(f"{name} not found. Unzip letters.zip into a folder called letters, next to this script")
        for line in Path(name).read_text(encoding="utf-8-sig").splitlines():
            if line.strip():
                row = json.loads(line)
                rows.append(row)
                # the photos sit next to each answer file, in images/
                photo[row["id"]] = Path(name).parent / "images" / row.get("image", row["id"] + "_0.jpg")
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

    if not a.no_photos:
        folder = out / "dev_photos"
        if folder.exists():
            shutil.rmtree(folder)   # an earlier split's photos would not match dev.jsonl
        folder.mkdir()
        copied = 0
        for r in dev:
            if photo[r["id"]].exists():
                shutil.copy2(photo[r["id"]], folder / photo[r["id"]].name)
                copied += 1
        print(f"{copied} dev photos copied to {folder}" + ("" if copied == len(dev) else
              f" ({len(dev) - copied} not found: unzip the photos next to their answer files, in images/)"))


if __name__ == "__main__":
    main()
