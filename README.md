![Santa's post office at night](assets/banner.jpg)

# Letters to Santa: the hackathon

Santa's mail room is drowning in handwritten letters, and every one has been photographed. Build a
pipeline (a program) that, for each photo:

1. **reads** the letter (it can be in any of 18 languages),
2. **finds the name** it is signed with,
3. **decides whether the letter is fake**,
4. **sends every wish** in a genuine letter to the right workshop.

**[Watch the kickoff presentation](https://cnielsen94.github.io/santa-hackathon-deck/)** (sound on),
then follow [Getting Started](https://github.com/CNielsen94/santa-hackathon/wiki/Getting-Started).
Everything else is in the [wiki](https://github.com/CNielsen94/santa-hackathon/wiki).

The hackathon is over: **[watch the results show](https://cnielsen94.github.io/santa-hackathon-deck/reveal/)** (sound on).

While you work: the [AI Sloppy Christmas playlist](https://suno.com/playlist/30e32589-774c-4e5f-9d29-32d8243e7fab).
Listen closely.

## What you hand in

**Your code, not your results.** On the final day you hand in either a folder with `run.py` and
`requirements.txt`, or a Colab notebook that runs from top to bottom. The organisers run it on 150
secret letters, and your code writes its answers to a CSV file. You never send that file yourself.
Details: [Handing In](https://github.com/CNielsen94/santa-hackathon/wiki/Handing-In).

## How you are ranked

On one number, the **Christmas score**: your points divided by the most points possible, times 100.

| what happens | points |
|---|---|
| a wish in a genuine letter reaches the right workshop | +1 |
| a wish in a genuine letter is missed or goes to the wrong workshop | 0 |
| a genuine letter is marked as fake | −1 for each of its wishes |
| a fake letter is marked as fake | +1 |
| a fake letter is not marked as fake | −2 |

## Data

Download `letters.zip` (1.5 GB) from the
[release page](https://github.com/CNielsen94/santa-hackathon/releases/tag/v1.1) and unzip it into a
folder called `letters` inside this folder. It holds 3,439 photos of letters, genuine and fake, with
their answers.

All of it is yours to build with. You are ranked only on the 150 secret letters, which only the
organisers have.

## Testing yourself

Three scripts let you measure your own pipeline before the final day:
`split_train.py` sets some letters aside, `check_submission.py` checks the CSV your code wrote, and
`score.py` scores it. See [Scoring](https://github.com/CNielsen94/santa-hackathon/wiki/Scoring).

## A baseline to start from

[`baseline.ipynb`](baseline.ipynb) is a small pipeline that works from start to finish on a free
Colab GPU, with two open models as they were released. It scores 63.2 on the secret letters. Use it
as a starting point, or as an example of a notebook you can hand in.

## Rules

Your pipeline must run by itself on a GPU. It may not call paid services or online model APIs: every
model it uses is an open one that it downloads and runs there.

Apart from that, anything goes: any language, library or open model, and any AI assistant to help
you write the code.

## How the letters were made

Every letter is synthetic. Language models wrote the texts, playing children (and a few impostors),
and [synthetic-handwriting](https://github.com/CNielsen94/synthetic-handwriting) rendered them as
phone photos of handwritten pages.
