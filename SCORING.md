# Scoring

How teams are ranked, and how to measure your own pipeline with the scripts in this folder, is on
the wiki: **[Scoring](https://github.com/CNielsen94/santa-hackathon/wiki/Scoring)**.

The four commands, for quick reference (on Mac and Linux, write `python3` instead of `python`):

```
python split_train.py --dev 300
python run.py --images split/dev_photos --out dev_output.csv
python check_submission.py dev_output.csv --key split/dev.jsonl
python score.py --key split/dev.jsonl --submission dev_output.csv --only-submitted
```
