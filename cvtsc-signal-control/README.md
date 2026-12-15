# Traffic signal control with connected vehicles

This repository includes the SUMO network, controllers, training scripts, run records and analysis code for ELEN E6885. Use the bundled data to reproduce the published results. To run new experiments, follow [Train the controllers](#train-the-controllers-or-reanalyze-individual-json-records) in a separate checkout. Retraining can produce different values.

## Start from a clean checkout

```bash
git clone https://github.com/pyyyy04/ELEN6885-final-project.git
cd ELEN6885-final-project/cvtsc-signal-control
```

Run the commands below from this directory. The offline checks need only Python 3.10–3.12. Use Python 3.12 and Bash for the full simulation and analysis environment.

## Verify every table and statistical comparison

The three checks below run offline with the Python standard library. They read the bundled archive and CSV files. The last two refresh the summary and test CSVs.

```bash
python3 verify_records.py
python3 verify_tables.py
python3 verify_tests.py
```

- `run_records.zip` contains 320 JSON files under `results/` and 60 separate exploratory runs under `results_oversat550/`. Both directories retain the original filenames. The exploratory runs used 550 vehicles/hour per approach. The main high-demand setting used 475.
- `verify_records.py` recomputes six run averages from each set of ten test episodes, checks all 320 rows of `all_runs.csv` and all 600 plotted checkpoints in `curves.csv`, and prints the A2C and exploratory results discussed in Section 5. Use `python3 verify_records.py --export rebuilt` to generate both input CSVs in a new directory from the archive alone.
- `all_runs.csv` holds 320 runs across 49 settings. The study includes 210 main DQN runs, 35 A2C runs, 15 baseline evaluations and 60 supplementary self-iteration runs. Each row averages ten test traffic seeds (1000–1009).
- `verify_tables.py` checks the run counts and seed IDs, prints Tables 1, 2, 3, S1 and S2, and writes 343 summaries to `table_results.csv`. Waiting and travel times exclude pre-entry delay. Vehicles awaiting entry equal scheduled vehicles minus those that entered the network. Throughput counts completed trips.
- `verify_tests.py` writes 42 comparisons to `test_results.csv`. Each difference in seconds is the method mean minus the reference mean. The primary test is a two-sided Welch test. The sensitivity analysis pairs methods by training seed. Each analysis applies Holm correction separately to the two families using unrounded P-values.

| Family | Tests | Minimum adjusted P, Welch | Minimum adjusted P, paired |
| --- | ---: | ---: | ---: |
| Asymmetric DQN vs. CV-only DQN | 18 | 0.423410 | 0.243985 |
| Self-iteration vs. both DQN comparators | 24 | 0.937754 | 0.552848 |

The original analysis rounded two raw P-values to 0.024 before correction, giving 0.432. Using full precision gives 0.423410. The inference is unchanged.

## Regenerate figures and LaTeX tables

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install pandas==3.1.2 matplotlib==3.11.2 reportlab==4.4.9
python make_figs.py
```

This rebuilds both PDF figures, the table bodies and `summary_by_method.csv` in `figs/`. It also refreshes `test_results.csv`. To keep the supplied Figure 1 PDF, run `python make_figs.py --keep-figure-1` instead. That option only requires pandas and ReportLab.

| Report item | Generated file in `figs/` |
| --- | --- |
| Figure 1 · Performance by penetration rate | `fig_wait_vs_pen.pdf` |
| Figure 2 · Learning curves | `fig_curves.pdf` |
| Table 1 · Waiting time | `table_main.tex` |
| Table 2 · Travel time | `table_travel.tex` |
| Table 3 · High-demand entry and completion counts | `table_high.tex` |
| Table S1 · Completed trips | `table_thr.tex` |
| Table S2 · Vehicles awaiting entry | `table_notins.tex` |

`curves.csv` contains 60 training trajectories evaluated every 20 episodes on separate seeds (2000–2002). The plotted bands show one sample standard deviation on each side of the mean across ten training seeds. To regenerate only Figure 2, run `python plot_curves.py`. This standalone command writes `fig_curves.pdf` in the current directory.

For an optional SciPy cross-check, install SciPy and run `python test_iter.py` followed by `python extra_stats.py`. This recomputes the supplementary Welch tests and the Holm results in `figs/holm_tests.csv`. The paired results remain in `test_results.csv`.

## Matched failure cases

Run `python3 case_analysis.py` to regenerate [case_analysis.csv](case_analysis.csv). Each row covers a high-demand traffic seed. A reversal means that a fully observed DQN has shorter waiting time, longer travel time and fewer completions than Max-Pressure on the same seed. Seed 1004 is the only high-demand scenario where all ten trained policies show this combination. The policies and reference baseline recur across comparisons.

## Train the controllers or reanalyze individual JSON records

**SUMO setup.** The network in `net/one.net.xml` has one lane per approach. The environment in `simenv.py` advances by five seconds when a phase holds and eight seconds when a switch adds yellow. Demand is 250, 400 or 475 vehicles/hour per approach. For a given demand level and seed, scheduled arrivals and turns stay fixed across methods and penetration rates. The controller can still affect when vehicles enter a congested lane.

**Baselines.** Fixed-time control alternates 30-second green phases. Max-Pressure adds the two normalized lane counts on each axis, including moving vehicles. It selects north–south if the two float32 sums are equal. Equal integer counts can produce slightly different sums after normalization. See `baselines.py` for both rules and `agents.py` for the learned controllers.

Activate the Python 3.12 environment above and install the full dependencies with `python -m pip install -r requirements.txt`. The launcher validates existing JSON files and skips completed jobs. A GitHub checkout already includes all 320 results. To train from scratch, work in a separate copy and move its existing `results/` directory outside that copy first. Keep `run_records.zip` and the original CSVs for comparison. The launcher stops on worker failure and verifies the full design before replacing the CSVs.

```bash
bash run_all.sh 4
python verify_tables.py
python make_figs.py --results results
```

`run_all.sh` calls `make_jobs.py`, `run_experiment.py` and `aggregate.py`. Training may yield small numerical differences across simulator and library versions.

**Run one matched comparison.** At medium demand and 30% CV penetration, both controllers observe only connected vehicles during evaluation. The first command trains an asymmetric DQN for 200 episodes. The second evaluates Max-Pressure without training. Use a fresh `paired/` directory to keep these runs separate from the full study.

```bash
python run_experiment.py --method dqn_asym --pen 0.3 --demand med --seed 0 --episodes 200 --out paired
python run_experiment.py --method mp_cv --pen 0.3 --demand med --seed 0 --out paired
```

The runner checks the method, demand, penetration, seed and episode count before starting SUMO. Use `python run_experiment.py --help` for the supported values. Compare `per_test_seed` in the two JSON files. Rows correspond to the same traffic seeds (1000–1009) in order. This example uses one DQN training seed. The report averages over ten.

To rerun the original aggregation workflow without training, use a fresh working copy and the following commands. The first command unpacks the archive, preserving the two groups. Aggregation reads only `results/` and overwrites `all_runs.csv`. The `--results` option refreshes `curves.csv` using the same records.

```bash
python -m zipfile -e run_records.zip .
python aggregate.py
python make_figs.py --results results
python verify_records.py
python verify_tables.py
```

For the exploratory 550 setting, use the saved records in `results_oversat550/`. In those records `high` refers to the earlier demand profile. Keep this group separate when reproducing the main analysis.

## Check the controller behavior

These checks require the full simulation environment. They read `run_records.zip` and leave the archived runs, result tables and original 30-second fixed-time baseline unchanged.

```bash
export SUMO_HOME=$(python -c 'import sumo; print(sumo.SUMO_HOME)')
python check_pressure.py
python check_a2c_policy.py --retrain
```

- **Max-Pressure (Section 6).** Compare the published rule with integer counts under three demand levels, four observation settings and ten traffic seeds. The original rule matched all six archived metrics in all 120 episodes. In 145 of 8,070 ties by vehicle count where both actions were allowed, the original rule chose east–west. With exact integer comparisons, 45 episodes changed on at least one measure. At high demand with all vehicles observed, mean travel time changed from 118.7 to 120.5 seconds and throughput from 865.2 to 861.2 trips.
- **CV-only A2C (Appendix C).** At medium demand and 10% penetration, all 50 archived tests matched alternating five-second greens on all six outcomes. Omit `--retrain` to perform just this comparison. The flag also trains one policy for 200 episodes with seed 0 and logs its requests before the timing constraints apply. In the reference environment this policy requested a switch at 2,250 of 2,250 free decisions. We excluded the ten initial forced holds. The archive has no historical action logs, so only the new policy supports a direct statement about decisions.

## Rebuild the report and interactive results

After regenerating the figures and tables, run these commands from `cvtsc-signal-control/`. The first command refreshes the data for the Results and Training views. The second builds the [eight-page report](../paper_source/main_inl.pdf) with Tectonic. The first build may need internet access for TeX packages.

```bash
python3 ../docs/export_results.py
bash ../build_report.sh
```

The [viewer guide](../docs/README.md) covers local playback, regenerating the 33 SUMO replays and rebuilding the animated preview. The replays illustrate one matched traffic scenario. The report and results charts summarize archived runs.

## Independent training diagnostics

Figure S1 shows the nine runs at learning rate 0.001. Table S3 gives the full DQN sweep. Run `python diagnostics.py` to print its means and sample standard deviations.

The main archive records greedy evaluations and training returns at checkpoints. It does not contain per-episode losses or policy entropies. For that reason we ran a separate diagnostic experiment with SUMO 1.29.0 and Python 3.12 on Apple silicon. The package versions in [requirements.txt](requirements.txt) describe the replication environment. The original training environment was not fully pinned.

- All runs use medium demand, 10% CVs and 200 episodes. Both DQN variants use learning rates 0.0005, 0.001 and 0.002 and training seeds 0, 1 and 2. CV-only A2C uses 0.001 and the same seeds. All 21 runs use the original traffic schedules and held-out seeds.
- [diagnostic_traces.csv](diagnostic_traces.csv) records 4,200 episode returns, losses and entropies, with checkpoint waits at episode 1 and every 20 episodes. DQN losses are blank during replay warm-up. The DQN loss averages the 45 minibatch objectives per update. The asymmetric objective includes both teacher TD and student regression terms. A2C records its full-batch objective. Compare trends within each method because the loss definitions differ.
- DQN behavior entropy uses the two action probabilities 1 − ε/2 and ε/2. It follows the prescribed exploration schedule. A2C reports the mean categorical entropy of the actor over visited states. Neither curve alone demonstrates convergence.
- [diagnostic_tests.csv](diagnostic_tests.csv) records 210 greedy test episodes. The summary averages ten test seeds within each run, then reports the mean and sample SD over the three training seeds. These checks explore sensitivity. No learning rate was selected using test scores.

```bash
python diagnostics.py
python plot_diagnostics.py
# Optional new training, written into a separate, previously nonexistent directory
python diagnostics.py --train --workers 3 --folder new_diagnostics
python plot_diagnostics.py --folder new_diagnostics
```

A from-scratch run can differ from the original even with matching seeds. In a spot check, the high-demand Max-Pressure and medium-demand fixed-time controllers reproduced every test value. The medium-demand asymmetric DQN at 10% penetration, seed 0 and learning rate 0.001 averaged 13.96 seconds of waiting in the fresh run and 15.04 in the archive. To recover the reported numbers exactly, use the archived observations. The replication data are kept out of the main tests.
