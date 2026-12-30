"""Scene navigation shared by the live and cached editions."""

import json


highlights = {
    295: "To thine own self be true",
    383: "Something is rotten",
    692: "Words, words, words",
    957: "To be, or not to be",
    987: "Get thee to a nunnery",
    1350: "A rat?",
    1984: "Alas, poor Yorick",
    2292: "The rest is silence",
}


def scene_index(path):
    cues, speech, _, chapters = json.loads(path.read_text(encoding="utf-8"))
    lines = [[k - 6, highlights[j]] for k, j, _ in speech if j in highlights]
    return dict(
        fps=39375000 / 655171,
        frames=cues[-1]["start"] + cues[-1]["hold"],
        chapters=chapters,
        highlights=lines,
        first=speech[0][0],
    )
