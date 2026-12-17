## Trackpy-RS 0.1.1

This alpha release adds motion predictors, custom distances and adaptive search for crowded regions. It also fixes frame validation and includes exact-radius matches.

```sh
python -m pip install --upgrade trackpy-rs==0.1.1
```

**Migrating numbered streams** · By default each array supplied to `link_iter` or `link_many` counts as one observation, matching Trackpy 0.7. To keep the old behavior, pass `gap_policy="frames"`. Tables and direct step calls still count skipped numbers. Fractional times now raise an error.

- [Try prediction, periodic distances and local adaptive search](https://yonidavidson.github.io/trackpy-rs/guide.html#motion)
- [Compare results on 450 independently annotated microscopy frames](https://yonidavidson.github.io/trackpy-rs/#labels)
- [Review timing samples, accuracy and limitations](https://github.com/yonidavidson/trackpy-rs/blob/v0.1.1/validation/REPORT.md)
- [Inspect the tested distributions](https://github.com/yonidavidson/trackpy-rs/actions/runs/50012230371)

The independent, AI-assisted port covers particle linking. Keep your existing detector and check track IDs on representative data, especially where motion is fast or tracks cross.
