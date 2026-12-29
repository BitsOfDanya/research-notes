# Littora · Minimum detection size

I filtered connected components within each patch using eight-neighbour connectivity. A two-pixel cutoff removed 1,290 components, including five labelled positive pixels. Unlabelled pixels count toward component size and stay out of the precision and recall denominators.

| Minimum size | True positives | False positives | False negatives | F1 |
| --- | ---: | ---: | ---: | ---: |
| 1 pixel | 290 | 57 | 9 | 0.8978 |
| 2 pixels | 285 | 48 | 14 | 0.9019 |

I selected the cutoff on validation data. On the test set, the paired 95% bootstrap interval for the F1 difference was −0.0096 to +0.0184. I resampled all 13 scenes with replacement 10,000 times, keeping the two cutoffs paired.

`python bootstrap.py` recomputes the interval from [scene totals](scenes.csv) and checks [all five thresholds](area.csv). The scene numbers are local indices.

The full mask audit uses [Littora at 94283c0](https://github.com/BitsOfDanya/Littora/tree/94283c0) with locally generated prediction archives and reports. With those files available, run `python verify.py /path/to/Littora` and `python area_study.py /path/to/Littora`. Only aggregate counts are included here.
