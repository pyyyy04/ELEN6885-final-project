# How Much Traffic Must a Signal Controller Observe?

**Connected-Vehicle Penetration and Asymmetric Training in Deep RL**<br>
Nuo Shi · Zhenjie Zhu · Pengyu Lai<br>
Columbia University · ELEN E6885 Introduction to Reinforcement Learning · Fall 2026

[**Project report**](paper_source/main_inl.pdf) · [Reproduction guide](cvtsc-signal-control/README.md) · [DQN retraining check](cvtsc-signal-control/README.md#check-dqn-retraining) · [LaTeX source](paper_source/) · [Replay data](docs/README.md)

[![Open Signal Lab. At high demand, Max-Pressure on the left and Full DQN on the right control the same simulated intersection.](docs/preview.gif)](https://pyyyy04.github.io/ELEN6885-final-project/#replay)

<table>
<tr>
<td align="center" width="33%"><a href="https://pyyyy04.github.io/ELEN6885-final-project/#replay"><strong>🚦 Interactive Simulation ↗</strong></a><br>Replay 30 minutes of traffic with two controllers.</td>
<td align="center" width="34%"><a href="https://pyyyy04.github.io/ELEN6885-final-project/#results"><strong>📊 Experiment Results ↗</strong></a><br>Compare delays and throughput across 49 settings.</td>
<td align="center" width="33%"><a href="https://pyyyy04.github.io/ELEN6885-final-project/#training"><strong>📈 Training Curves ↗</strong></a><br>Track learning over 200 episodes and 10 training seeds.</td>
</tr>
</table>

**Try it in [Signal Lab](https://pyyyy04.github.io/ELEN6885-final-project/#replay).** Switch the right panel to **CV-only DQN** and raise the connected-vehicle (CV) share from 10% to 50%. This controller sees only the mint cars. With the default pair, the CV setting changes only the colors because both controllers see all vehicles.

The preview shows a single high-demand SUMO replay with matching arrivals and turns (traffic seed 1004, retrained DQN seed 0). The charts and tables below use the original experiments.

Interactive visualization by Pengyu Lai with [OpenAI Codex](https://github.com/codex).

## What changes when the signal sees fewer vehicles?

We trained a signal controller at a four-way intersection using only connected vehicles as its traffic input. We also tested whether a teacher that could see every vehicle could help a student with limited visibility. The student (Asymmetric DQN) and CV-only DQN both observe only connected vehicles at deployment.

[![Mean wait falls as CV share increases. Relative to Max-Pressure, Full DQN travel time falls by 2.1% at low demand and 12.4% at medium demand, then rises by 10.8% at high demand. Open the interactive results.](https://pyyyy04.github.io/ELEN6885-final-project/demand.svg)](https://pyyyy04.github.io/ELEN6885-final-project/#results)

- **Visibility mattered.** At medium demand, mean wait for CV-only DQN fell from **16.1 s** at 10% CVs to **10.4 s** at 50%. Full DQN averaged **10.0 s**.
- **The teacher gave no consistent advantage.** None of the 18 primary comparisons between Asymmetric DQN and CV-only DQN remained significant after Holm correction.
- **Shorter waits could hide longer trips.** At high demand, Full DQN averaged **18.3 s** of waiting versus **28.7 s** for Max-Pressure. Trips took **131.5 s** versus **118.7 s**, and **27.6** versus **7.2** vehicles were still waiting to enter at episode end.

## Compare traffic demand

Expand a row to see nine controller settings. Each controller uses the same ten test seeds. DQN values also average over ten training seeds. A dash means the controller does not depend on the CV share.

<details>
<summary><strong>Low demand</strong> · 250 vehicles per hour per approach</summary>

| Controller | CV share | Wait (s) | Travel (s) | Completed | Pending |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Max-Pressure | — | 5.1 | 56.7 | 484.6 | 0.0 |
| Full DQN | — | 3.3 | 55.5 | 484.7 | 0.0 |
| Fixed-time | — | 11.3 | 64.7 | 482.9 | 0.0 |
| CV-only DQN | 10% | 5.6 | 59.9 | 481.9 | 0.0 |
| CV-only DQN | 30% | 4.4 | 57.4 | 484.0 | 0.0 |
| CV-only DQN | 50% | 4.1 | 56.8 | 483.8 | 0.0 |
| Asymmetric DQN | 10% | 5.4 | 59.4 | 482.9 | 0.0 |
| Asymmetric DQN | 30% | 5.2 | 58.2 | 483.8 | 0.0 |
| Asymmetric DQN | 50% | 4.1 | 56.6 | 484.1 | 0.0 |

</details>

<details>
<summary><strong>Medium demand</strong> · 400 vehicles per hour per approach</summary>

| Controller | CV share | Wait (s) | Travel (s) | Completed | Pending |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Max-Pressure | — | 16.1 | 80.4 | 768.2 | 0.1 |
| Full DQN | — | 10.0 | 70.5 | 771.0 | 0.1 |
| Fixed-time | — | 36.6 | 103.9 | 744.6 | 4.4 |
| CV-only DQN | 10% | 16.1 | 87.2 | 753.9 | 2.9 |
| CV-only DQN | 30% | 11.9 | 76.3 | 768.9 | 0.0 |
| CV-only DQN | 50% | 10.4 | 71.0 | 771.8 | 0.1 |
| Asymmetric DQN | 10% | 14.1 | 88.0 | 758.2 | 0.3 |
| Asymmetric DQN | 30% | 12.4 | 76.8 | 768.5 | 0.1 |
| Asymmetric DQN | 50% | 12.9 | 77.8 | 766.5 | 1.2 |

</details>

<details>
<summary><strong>High demand</strong> · 475 vehicles per hour per approach</summary>

| Controller | CV share | Wait (s) | Travel (s) | Completed | Pending |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Max-Pressure | — | 28.7 | 118.7 | 865.2 | 7.2 |
| Full DQN | — | 18.3 | 131.5 | 837.8 | 27.6 |
| Fixed-time | — | 63.7 | 148.4 | 843.9 | 21.4 |
| CV-only DQN | 10% | 22.0 | 137.9 | 803.0 | 53.9 |
| CV-only DQN | 30% | 20.3 | 135.2 | 830.2 | 30.7 |
| CV-only DQN | 50% | 19.4 | 129.2 | 832.0 | 31.2 |
| Asymmetric DQN | 10% | 21.3 | 165.2 | 794.9 | 46.2 |
| Asymmetric DQN | 30% | 19.3 | 145.2 | 816.6 | 37.6 |
| Asymmetric DQN | 50% | 19.5 | 146.4 | 819.5 | 33.4 |

</details>

**Wait** counts time stopped on incoming lanes. **Travel** runs from network entry to arrival or episode end. Both include unfinished trips and exclude delays before entry. **Completed** counts finished trips and **Pending** counts vehicles still waiting to enter. Counts are per episode. All means are rounded to one decimal place.

[Explore the results](https://pyyyy04.github.io/ELEN6885-final-project/#results) · [View the results table](cvtsc-signal-control/table_results.csv) · [Read the statistical tests](cvtsc-signal-control/test_results.csv)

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

The full study compares Double DQN, actor–critic variants, fixed-time control and Max-Pressure. The [run archive](cvtsc-signal-control/run_records.zip) contains all 320 runs used in the main and supplementary analyses, plus 60 exploratory runs kept separate. Each JSON file includes ten test episodes. The [reproduction guide](cvtsc-signal-control/README.md) explains how to regenerate the figures, tables and statistics or retrain the controllers.

## Independent checks

The [scenario analysis](cvtsc-signal-control/case_analysis.csv) compares each of the ten Full DQN policies with Max-Pressure on matched demand. At high demand, the DQN had shorter waits, longer trips and fewer completions in 67 of 100 model–scenario pairs. The same ten policies are reused across scenarios, so these counts are descriptive.

The [training curves](cvtsc-signal-control/figs/training_diagnostics.pdf) show returns, loss and action entropy for nine runs from a separate 21-run study. Figure S1 and Table S3 in the report show the curves and the effect of learning rate. The [reproduction guide](cvtsc-signal-control/README.md#check-the-controller-behavior) includes two further checks.

- All 50 archived CV-only A2C tests at medium demand and 10% penetration matched an alternating five-second green rule on six measures. A retrained policy requested a switch at each of 2,250 unconstrained decisions. The original models' actions were not recorded.
- Breaking ties with integer vehicle counts changed 45 of 120 Max-Pressure test outcomes. At high demand, both implementations still completed more trips with shorter mean travel time than Full DQN. The main tables retain the published floating-point rule.

## Rebuild the paper

Run `bash build_report.sh` from the project root with Tectonic installed. The script copies the five generated table bodies and three figures from `cvtsc-signal-control/figs/` into a temporary build directory and builds one combined PDF at `paper_source/main_inl.pdf`. The first build may need internet access to obtain TeX packages.

The [paper_source](paper_source/) directory is also self-contained for LaTeX editing. Compile `main_inl.tex` to build the entire report. Pages 1–5 contain the main text. Page 6 combines references and individual contributions. Page 7 contains the training settings, evaluation protocol and Tables S1 and S2. Page 8 presents the training diagnostics, learning-rate comparison and A2C policy check.
