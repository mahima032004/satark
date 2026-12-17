# Contributing to Satark

Thank you for helping make phone calls safer.

- **Found a bug or a scam script Satark misses?** Open an issue: https://github.com/mahima032004/satark/issues
- **Suggestions or questions?** Email Mahima Yadav: mahimayadav6627@gmail.com
- **Adding scam patterns:** edit `web/data/lexicon.json` (each pattern has a reason in Hindi and English), then replay the demo calls to make sure the genuine ones stay calm.
- **Adding training examples:** add lines to `data/extra_utterances.csv` (`text,label`, 1 = scam, 0 = genuine) and run `python scripts/build_dataset.py`.
- Please never commit real people's call recordings or phone numbers.
