# Research notes

Small experiments in model evaluation, computer vision and software reliability. Each folder includes the measurements behind the result and a way to check them.

| Study | What I found |
| --- | --- |
| [Support routing](support-routing/) | Qwen made the same mistake in all four variants of 71 support cases. In 50 of them the policy required a human. |
| [Support routing II](support-routing/greeting-rule/) | I told Qwen to ignore greetings. It changed six decisions on messages without a greeting. |
| [Vue SSR and review costs](vue-review/) | An error handler logged a failed request while the page rendered an empty placeholder. |
| [Littora](littora/) | Removing single-pixel detections raised F1 by 0.0041. The interval across scenes included zero. |
| [Dice from audio](dice-audio/) | Two correct totals in six trials. Shuffling the guesses matched that score 96 times out of 720. |
| [Video search](video-search/) | A wider narration window moved two published benchmarks in opposite directions. |

### Run the checks

With Python 3.12 in a virtual environment, run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python check.py
```

The checks replay saved predictions and recalculate tables in a temporary directory. Live runs and data sources are documented in each study.
