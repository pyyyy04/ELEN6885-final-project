# How Much Traffic Must a Signal Controller Observe?

**Connected-Vehicle Penetration and Asymmetric Training in Deep RL**

Nuo Shi · Zhenjie Zhu · Pengyu Lai

Interactive visualization by Pengyu Lai with [OpenAI Codex](https://github.com/codex)

Columbia University · ELEN E6885 Introduction to Reinforcement Learning · Fall 2026

**[Launch the interactive demo ↗](https://pyyyy04.github.io/ELEN6885-final-project/)** · [Project report](paper_source/main_inl.pdf) · [Reproduction guide](cvtsc-signal-control/README.md) · [LaTeX source](paper_source/)

[![Synchronized SUMO replay of two controllers responding to the same traffic at a four-way intersection](docs/preview.gif)](https://pyyyy04.github.io/ELEN6885-final-project/)

Choose two controllers, adjust traffic demand and the share of connected vehicles, and scrub through 30 minutes of matched SUMO traffic. The replay uses new simulations. The results and training charts use the archived experiments from the paper. [Data sources and replay instructions](docs/README.md)

## Research questions

At a simulated four-way intersection, how much performance does a signal controller lose when it observes only connected vehicles? Can a fully informed teacher help a student that sees only connected vehicles at deployment?

We compare fully observed and CV-only Double DQN, teacher–student training, actor–critic variants, fixed-time control and Max-Pressure in SUMO. The experiment varies the fraction of connected vehicles and the traffic demand while keeping scheduled arrivals and turns matched across methods.

## Findings

- At medium demand, raising the connected-vehicle share from 10% to 50% reduced mean waiting time for the CV-only DQN from 16.1 to 10.4 seconds. The fully observed DQN averaged 10.0 seconds.
- The teacher gave no consistent improvement in final performance. None of the 18 main comparisons remained significant after Holm correction.
- At high demand, the fully observed DQN recorded shorter waits than Max-Pressure but completed fewer trips. On average, 27.6 vehicles were still waiting to enter under DQN, compared with 7.2 under Max-Pressure. Waiting time excludes this delay.

## Verify the results offline

These commands use only Python 3.10–3.12 and its standard library. Run them from the project root.

```bash
cd cvtsc-signal-control
python3 verify_records.py
python3 verify_tables.py
python3 verify_tests.py
python3 case_analysis.py
python3 diagnostics.py
```

The [run archive](cvtsc-signal-control/run_records.zip) contains all 320 runs used in the main and supplementary analyses, plus 60 exploratory runs kept separate. Each JSON file includes ten test episodes. The [reproduction guide](cvtsc-signal-control/README.md) explains how to regenerate the figures, tables and statistics or retrain the controllers.

## Independent checks

The [scenario analysis](cvtsc-signal-control/case_analysis.csv) compares each DQN policy with Max-Pressure on matched demand. At high demand, the DQN had shorter waits, longer trips and fewer completions in 67 of 100 model–scenario pairs. The same ten policies are reused across scenarios, so these counts are descriptive.

The [training diagnostics](cvtsc-signal-control/figs/training_diagnostics.pdf) show episode returns, objective values and action entropy from a separate set of 21 runs. This check uses three training seeds at medium demand and 10% CV penetration. The original 320 runs and all 42 comparisons remain unchanged. See the [reproduction guide](cvtsc-signal-control/README.md) for the learning-rate grid, test data and known variation on retraining.

## Rebuild the paper

Run `bash build_report.sh` from the project root with Tectonic installed. The script copies the five table bodies and two figures from `cvtsc-signal-control/figs/` into a temporary build directory and builds one combined PDF at `paper_source/main_inl.pdf`. The first build may need internet access to obtain TeX packages.

The [paper_source](paper_source/) directory is also self-contained for LaTeX editing. Compile `main_inl.tex` to build the entire report. Pages 1–5 contain the main text. Page 6 combines references and individual contributions. Page 7 contains the training settings, evaluation protocol and Tables S1 and S2.
