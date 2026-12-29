# When a failed render resolves

I tested Vue 3.5.43, 3.5.44 and 3.5.48 in separate Node processes. [54 runs](experiment/matrix.csv) cover three modes, three component paths and two error handlers per release. The [27 default-handler rows](experiment/results.csv) are a subset.

On 3.5.48 a global handler logged the failed setup, but the outer catch never ran. Two of the [16 fallback checks](experiment/fallback.csv) produced an empty placeholder. Handling the failure inside the component kept the fallback visible and a valid zero price intact.

## Replay the render tests

Run from `experiment/` with Node and npm. I used Node 25.9.0.

```sh
for v in 3.5.43 3.5.44 3.5.48; do
  npm ci --prefix "$v" --ignore-scripts --no-audit --no-fund || exit 1
done
node matrix.cjs | diff -u matrix.csv -
for mode in production development; do
  NODE_ENV=$mode node --test guard.cjs
  NODE_ENV=$mode node fallback.cjs
done
```

## What review costs

I recalculated the estimates from [MergeReady-Bench](https://arxiv.org/abs/2612.02506), tables 1–3 and sections 4–6. Multiplying the rounded rates by 900 attempts gives $181.50 for patch generation and $801 for judging. The paper's agent runs and my local Vue tests are separate experiments.

From this directory, `python analysis.py` recalculates [cost scenarios](data/scenarios.csv). Run `python research.py` for the [retry estimates](data/retries.csv) and render checks. The retry calculation assumes a perfect stopping rule. The [audit table](data/audit.csv) uses hypothetical error counts.
