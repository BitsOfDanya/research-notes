# When speech comes before the action

[Miech et al., Table 2(c)](https://arxiv.org/pdf/1912.06430#page=6) varied the number of candidate narrations per training clip. I extracted two columns from that ablation.

| Metric | 3 candidates | 5 candidates | Change |
| --- | ---: | ---: | ---: |
| YouCook2 Recall@10 | 33.6 | 35.0 | +1.4 pp |
| CrossTask average recall | 37.3 | 34.2 | −3.1 pp |

Run `python window.py` to check the differences from [the transcribed values](window.csv). The tasks use different metrics. Averaging the two changes would hide the tradeoff.

## Playback test design

A cook says “add the garlic” at 00:12. The garlic reaches the pan at 00:18. I would test starting at the spoken cue, at 00:16 and at the visible action. Count immediate rewinds and check whether viewers saw the entire step. Include clips where garlic is mentioned but never appears, as in the alignment problem studied by [Han et al.](https://arxiv.org/abs/2204.02968).

For long videos, I would score the programme category separately from individual events. A studio discussion can contain a five-second replay. For the [single-camera tennis demo](https://openai.com/index/introducing-gpt-6-3-astra/), compare bounce timing on the same frames with and without audio. These are proposed tests. The table above is the published result.
