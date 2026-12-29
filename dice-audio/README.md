# Six rolls, two matching totals

I transcribed [six published trials](https://www.balloonconan.com/blog/gpt-6-3-astra-dice-sound-test) from Balloon Conan’s simulated dice audio test. The model guessed 2, 4, 5 four times. It matched two totals and zero triples, even when order was ignored.

I held the rolls fixed and permuted the six guesses, including repeated values. Of 720 indexed assignments, 96 matched at least two totals. That gives 13.3% under an exchangeable pairing assumption. Six trials tell us little about performance on new recordings.

Run `python permutation.py` with the standard library. The [input](rolls.csv) contains the reported outcomes and guesses. I did not run a second audio test.
