# Browser Agent Regression Studio

The Studio is the local visual surface for the v1 evidence contract. It presents the committed
calibration, runs the same deterministic matrix in memory, and uses the CLI's scoring path.

```bash
python -m pip install -e .
python -m playwright install chromium
browser-agent-regression studio
```

The interface opens at `http://127.0.0.1:7870/`. Use `--no-open` when you want to select the browser
yourself, or `--port 0` to let the operating system choose a free loopback port.

The AlvenX wordmark button returns to the actual document top and does nothing
when already there. Home navigation revision `2026-09-04.1` preserves the URL,
browser history, controls, and results. Keyboard activation is supported;
reduced-motion preferences select instant scrolling.

The initial view reduces `docs/evidence/v1.0.0-calibration.json` into four reviewable signals:

- clean reference/candidate parity;
- popup-overlay success-rate delta;
- first failed checkpoint;
- checkpoint agreement across repetitions.

The checkpoint chart uses readable step names such as **Email accepted** and
**Shipping selected**. Hover a step name to inspect its full checkpoint ID;
the caption and task details retain the exact first-failure ID. On narrow
screens, each driver label occupies its own row above the three checkpoints.

**Run local demo** executes the same public, synthetic `demo` matrix in memory: one repetition,
three tasks, two drivers, and two variants (12 attempts). Use the CLI `demo --output ...` command
when you want a durable new report.

The listener rejects non-loopback hosts. Responses set a same-origin content security policy, the
bundled Instrument Sans font and AlvenX masters are served locally, and the method panel explains
how deterministic calibration relates to model-backed experiments.

Open the [manual demo](https://alvenx.com/demos/browser-agent-regression/run/) to use the
original Notifications, Checkout, and Catalog controls and see live checkpoint results.
The [static fixture sources][manual-fixtures] were added after `v1.1.3`.

[manual-fixtures]: https://github.com/AlbertXXuu/BrowserAgentRegression/tree/3a22ca2c2abd8866d871b6331041dedb93e5bc95/examples/manual-fixtures
