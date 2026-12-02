"""Split a rendered blind set into what the students get and what stays private.

    python -m organisers.handout \\
        --letters out/santa_final/letters.jsonl --key out/santa_final/answer_key.jsonl \\
        --render out/santa_final/render --out out/santa_final/handout --train 500

    handout/students/train/   images + train.jsonl / train.csv with every answer
    handout/students/test/    images only
    handout/students/         workshops.json, README.md
    handout/private/          test_key.jsonl, the answers for the test images

Only the first render variant of each letter is used. The training sample holds
real letters only, so fake detection has to work like fraud detection: learn
what genuine mail looks like and flag what deviates. The private key says
whether a test letter is fake, never which kind of fake.
"""
import argparse
import csv
import json
import os
import random
import shutil

from .workshops import CATEGORY_TO_WORKSHOP, WORKSHOPS


def load_labels(render_dir):
    """The label files a synthetic-handwriting render writes, one per image."""
    labels = []
    ldir = os.path.join(render_dir, "labels")
    for f in sorted(os.listdir(ldir)):
        if f.endswith(".json"):
            with open(os.path.join(ldir, f), encoding="utf-8") as fh:
                labels.append(json.load(fh))
    return labels

README = """# Letters to Santa

Santa's mail room is drowning. Every photo in this folder is a handwritten
letter. Build a pipeline that, for each photo:

1. reads the letter (it may be in any of 18 languages),
2. finds the writer's name as signed,
3. decides whether the letter is fake,
4. sends every wish in a real letter to the right workshop (workshops.json).
   Fake letters go to no workshop.

Not all of Santa's mail comes from children. We don't know how much of it is
fake, or what the fakes look like: nobody has caught one yet. What we do have
is a sample of letters the elves have checked by hand and know to be genuine.

## Files

- `train/images/` and `train/train.jsonl` (also `train/train.csv`): {n_train}
  verified genuine letters with every answer: the transcription of what is
  visible on the page, the name, and each wish as written with its workshop.
- `test/images/`: {n_test} letters with no answers. Your score comes from these.
- `workshops.json`: the workshops and what each one makes.

## What to hand in

One CSV with a row per test image:

    id,is_fake,name,workshops
    letter-0a1b2c3d4e5f,0,Emma,toy_shop;electronics
    letter-6a7b8c9d0e1f,1,,

`id` is the image file name without `_0.jpg`. `workshops` is a `;`-separated
list (empty for fakes). An optional `transcription` column is scored too.
"""


def truth_rows(letters_path, key_path, render_dir):
    with open(letters_path, encoding="utf-8") as fh:
        letters = {r["id"]: r for r in map(json.loads, fh)}
    with open(key_path, encoding="utf-8") as fh:
        keys = {k["id"]: k for k in map(json.loads, fh)}
    rows = []
    for label in load_labels(render_dir):
        if str(label["variant"]) != "0":
            continue
        rec, key = letters[label["id"]], keys[label["id"]]
        fake = key["kind"] != "real"
        written = rec.get("wishes_written") or []
        if fake:
            wishes = [{"written": w, "workshop": None} for w in written]
        else:
            cats = [w["category"] for w in key["generation"]["profile"]["wishes"]]
            wishes = [{"written": w, "workshop": CATEGORY_TO_WORKSHOP[c]} for w, c in zip(written, cats)]
        rows.append({
            "id": label["id"], "image": os.path.basename(label["image"]), "language": label["language"],
            "is_fake": int(fake), "name": rec["writer"]["name"], "transcription": label["transcription"],
            "wishes": wishes, "workshops": sorted({w["workshop"] for w in wishes if w["workshop"]}),
        })
    return sorted(rows, key=lambda r: r["id"])


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def without_flag(row):
    """Training rows are all genuine: no is_fake column to hint that fakes exist in a set ratio."""
    return {k: v for k, v in row.items() if k != "is_fake"}


def write_csv(path, rows):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "image", "language", "name", "workshops", "wishes", "transcription"])
        for r in rows:
            w.writerow([r["id"], r["image"], r["language"], r["name"], ";".join(r["workshops"]),
                        ";".join(f'{x["written"]}=>{x["workshop"]}' for x in r["wishes"]), r["transcription"]])


def copy_images(rows, render_dir, dest):
    os.makedirs(dest, exist_ok=True)
    for r in rows:
        shutil.copy2(os.path.join(render_dir, "images", r["image"]), os.path.join(dest, r["image"]))


def build(letters, key, render, out, n_train, seed):
    rows = truth_rows(letters, key, render)
    rng = random.Random(seed)
    rng.shuffle(rows)
    picked = {r["id"] for r in [r for r in rows if not r["is_fake"]][:n_train]}   # genuine letters only
    train = sorted((r for r in rows if r["id"] in picked), key=lambda r: r["id"])
    test = sorted((r for r in rows if r["id"] not in picked), key=lambda r: r["id"])
    students, private = os.path.join(out, "students"), os.path.join(out, "private")
    os.makedirs(os.path.join(students, "train"), exist_ok=True)
    os.makedirs(private, exist_ok=True)
    copy_images(train, render, os.path.join(students, "train", "images"))
    copy_images(test, render, os.path.join(students, "test", "images"))
    write_jsonl(os.path.join(students, "train", "train.jsonl"), [without_flag(r) for r in train])
    write_csv(os.path.join(students, "train", "train.csv"), train)
    write_jsonl(os.path.join(private, "test_key.jsonl"), test)
    with open(os.path.join(students, "workshops.json"), "w", encoding="utf-8") as fh:
        json.dump({w: d for w, (d, _) in WORKSHOPS.items()}, fh, indent=2)
    with open(os.path.join(students, "README.md"), "w", encoding="utf-8") as fh:
        fh.write(README.format(n_train=len(train), n_test=len(test)))
    return len(train), len(test)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--letters", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--render", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--train", type=int, default=500)
    ap.add_argument("--seed", default="handout")
    a = ap.parse_args(argv)
    n_train, n_test = build(a.letters, a.key, a.render, a.out, a.train, a.seed)
    print(f"train {n_train} letters, test {n_test} letters -> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
