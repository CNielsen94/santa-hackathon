import csv
import json
import os

import pytest

import score
from organisers import handout

try:   # the reference pipeline is kept out of git (see .gitignore); its tests run only where it exists
    from organisers import poc
except ImportError:   # poc.py is git-ignored, or synthetic-handwriting is not installed
    poc = None
needs_poc = pytest.mark.skipif(poc is None, reason="organisers/poc.py or synthetic-handwriting missing")
from organisers.workshops import CATEGORY_TO_WORKSHOP, WORKSHOPS


def test_every_gift_category_has_a_workshop():
    gen = pytest.importorskip("synthetic_handwriting.examples.santa")   # the generator's gift list
    with open(os.path.join(os.path.dirname(gen.__file__), "data", "gifts.csv"), encoding="utf-8") as fh:
        cats = {r["category"] for r in csv.DictReader(fh)}
    assert cats == set(CATEGORY_TO_WORKSHOP)
    assert set(CATEGORY_TO_WORKSHOP.values()) == set(WORKSHOPS)


def _render(tmp_path, ids):
    (tmp_path / "labels").mkdir()
    (tmp_path / "images").mkdir()
    for i, lang in ids:
        for v in (0, 1):
            (tmp_path / "labels" / f"{i}_{v}.json").write_text(json.dumps(
                {"id": i, "variant": v, "image": f"images/{i}_{v}.jpg", "language": lang, "transcription": f"text {i}"}))
            (tmp_path / "images" / f"{i}_{v}.jpg").write_bytes(b"jpg")


def test_handout_keeps_answers_for_train_only_and_hides_the_kind(tmp_path):
    ids = [(f"letter-{n}", "en") for n in range(10)]
    (tmp_path / "render").mkdir()
    _render(tmp_path / "render", ids)
    letters, keys = [], []
    for n, (i, _) in enumerate(ids):
        fake = n % 3 == 0
        letters.append({"id": i, "writer": {"name": f"N{n}"}, "wishes_written": ["a bike", "a dog"]})
        prof = {"wishes": [{"category": "ride_ons"}, {"category": "pets"}]}
        keys.append({"id": i, "kind": "grinch" if fake else "real", "generation": {"profile": prof}})
    (tmp_path / "letters.jsonl").write_text("\n".join(map(json.dumps, letters)))
    (tmp_path / "key.jsonl").write_text("\n".join(map(json.dumps, keys)))
    out = tmp_path / "handout"
    assert handout.build(str(tmp_path / "letters.jsonl"), str(tmp_path / "key.jsonl"), str(tmp_path / "render"),
                         str(out), 4, "s") == (4, 6)
    train = [json.loads(l) for l in (out / "students/train/train.jsonl").read_text().splitlines()]
    test_key = [json.loads(l) for l in (out / "private/test_key.jsonl").read_text().splitlines()]
    assert len(list((out / "students/test/images").iterdir())) == 6        # one variant per letter
    assert not (out / "students/test").joinpath("test.jsonl").exists()
    for r in train:
        assert "kind" not in r and "is_fake" not in r
        assert r["workshops"] == ["animals", "outdoor"]                     # genuine letters only
    assert sum(r["is_fake"] for r in test_key) == 4                         # every fake lands in the test set
    for r in test_key:
        assert "kind" not in r
        assert r["workshops"] == ([] if r["is_fake"] else ["animals", "outdoor"])
    assert {r["id"] for r in train}.isdisjoint(r["id"] for r in test_key)


KEY = [
    {"id": "a", "is_fake": 0, "name": "Emma", "transcription": "Dear Santa, a bike and a doll",
     "wishes": [{"written": "a bike", "workshop": "outdoor"}, {"written": "a doll", "workshop": "toy_shop"}],
     "workshops": ["outdoor", "toy_shop"]},
    {"id": "b", "is_fake": 1, "name": "Grinch", "transcription": "Give me the sleigh", "wishes": [], "workshops": []},
]
HEADER = "id,is_fake,name,workshops,transcription,wishes,fake_score\n"


def _score(tmp_path, body, key=KEY):
    sub = tmp_path / "s.csv"
    sub.write_text(HEADER + body, encoding="utf-8")
    return score.score(key, score.load_submission(str(sub)))


def test_perfect_submission_scores_100(tmp_path):
    s = _score(tmp_path, "a,0,Emma,outdoor;toy_shop,\"Dear Santa, a bike and a doll\",bike=>outdoor;doll=>toy_shop,0.1\n"
                         "b,1,Grinch,,Give me the sleigh,,0.9\n")
    assert s["christmas_score"] == 100 and s["reading_cer"] == 0 and s["fake_auc"] == 1.0
    assert s["wish_recall"] == 1 and s["wish_precision"] == 1 and s["routing_accuracy"] == 1
    assert s["real_letters_fully_right"] == 1 and s["name_accuracy"] == 1


def test_missing_letters_count_as_wrong_and_a_missed_fake_costs_two(tmp_path):
    s = _score(tmp_path, "a,0,emma,,,bike=>outdoor;doll=>toy_shop,\n")
    # best = 2 wishes + 1 fake = 3; points = 2 delivered - 2 for the missed fake = 0
    assert s["christmas_score"] == 0 and s["name_accuracy"] == 0.5
    assert s["fake_recall"] == 0 and s["fake_auc"] is None


def test_flagging_a_real_letter_costs_each_of_its_wishes(tmp_path):
    s = _score(tmp_path, "a,1,Emma,,,,\nb,1,Grinch,,,,\n")
    assert s["christmas_score"] == 100 * (-2 + 1) / 3


def test_routing_is_measured_on_found_wishes_only(tmp_path):
    s = _score(tmp_path, "a,0,Emma,,,bike=>toy_shop;pony=>animals,\nb,1,,,,,\n")
    assert s["wish_recall"] == 0.5 and s["wish_precision"] == 0.5 and s["routing_accuracy"] == 0.0


def test_one_wish_sent_to_every_workshop_earns_once(tmp_path):
    spam = ";".join(f"bike=>{w}" for w in ("outdoor", "toy_shop", "animals"))
    s = _score(tmp_path, f"a,0,Emma,,,{spam},\nb,1,,,,,\n")
    assert s["routing_accuracy"] == 1.0 and s["wish_recall"] == 0.5     # the doll was never found
    assert s["christmas_score"] == 100 * 2 / 3                           # bike delivered once, fake caught


@needs_poc
def test_guess_name_finds_the_signature():
    assert poc.guess_name("Dear Santa,\nI want a bike.\nLove,\nEmma") == "Emma"
    assert poc.guess_name("Dear Santa,\nthanks\nfrom Noah!") == "Noah"
    assert poc.guess_name("Dear Santa\nplease a dog\nMia") == "Mia"


@needs_poc
def test_anomaly_flags_a_letter_unlike_any_genuine_one(tmp_path):
    gifts = ["a bike", "a doll", "a puppy", "a drum", "a robot", "a scooter", "paints", "a book"]
    train = [{"id": f"t{i}", "transcription": f"Dear Santa, I have been good this year. Please can I have "
              f"{gifts[i % 8]} and {gifts[(i + 3) % 8]}. Love, Kid{i}", "workshops": ["toy_shop"] if i % 2 else ["outdoor"]}
             for i in range(40)]
    reads = [{"id": "r1", "transcription": train[5]["transcription"].replace("Kid5", "Mia"), "name": "Mia",
              "wishes": [], "suspicious": False},
             {"id": "r2", "transcription": "To the fat man in red: hand over the sleigh schedule and reindeer "
              "routes or the presents get it. Mortgage paperwork attached.", "name": "G", "wishes": [], "suspicious": False}]
    for name, rows in (("train.jsonl", train), ("calib.jsonl", [{**t, "name": "", "wishes": [], "suspicious": False}
                                                               for t in train[:20]]), ("reads.jsonl", reads)):
        (tmp_path / name).write_text("\n".join(json.dumps(r) for r in rows))
    poc.predict(str(tmp_path / "train.jsonl"), str(tmp_path / "calib.jsonl"), str(tmp_path / "reads.jsonl"),
                str(tmp_path / "sub.csv"), "anomaly", "classifier")
    rows = {r["id"]: r for r in csv.DictReader(open(tmp_path / "sub.csv"))}
    assert rows["r1"]["is_fake"] == "0" and rows["r1"]["workshops"]
    assert rows["r2"]["is_fake"] == "1" and rows["r2"]["workshops"] == ""
