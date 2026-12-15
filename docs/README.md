# Signal Lab

[Open the bilingual viewer](https://pyyyy04.github.io/ELEN6885-final-project/) · [Replay](https://pyyyy04.github.io/ELEN6885-final-project/#replay) · [Results](https://pyyyy04.github.io/ELEN6885-final-project/#results) · [Training](https://pyyyy04.github.io/ELEN6885-final-project/#training)

## Explore one intersection

The viewer opens at 27:30, during a high-demand period with more traffic moving east–west. Compare Max-Pressure and Full DQN. Look at completed trips and vehicles waiting to enter as well as waiting time. A vehicle stuck outside the network can add to the backlog without increasing measured waiting time.

Select either controller's name to change it. To test limited visibility, select CV-only or Asymmetric DQN and change the connected-vehicle (CV) share. These policies observe only the mint vehicles. Full DQN and Max-Pressure observe all vehicles, so changing the share affects only their vehicle colors. Fixed-time follows a schedule.

Use the timeline to seek, the circular arrow to restart, and the plus and minus buttons to zoom both views. Space toggles playback and the left and right arrows move five seconds when no control has focus. The two traces show stopped vehicles by controller.

## Where the data come from

| View | Input | Interpretation |
| --- | --- | --- |
| Replay | 33 compressed SUMO traces | One matched traffic scenario at three demand levels, with six baseline runs and 27 newly trained policies. |
| Results | 320 archived runs over 49 settings | Each run averages ten test seeds. The two families of comparisons contain 18 and 24 tests. |
| Training | 60 archived trajectories | Each point averages ten training seeds at a given checkpoint. The band spans one sample standard deviation on either side of the mean. |

The replay uses traffic seed 1004 throughout. The DQNs were trained for 200 episodes with training seed 0. The archive contains aggregate metrics and test outcomes but no historical model weights or vehicle trajectories. Replays are new examples and can differ from the published means. The additional 100% CV-only and asymmetric policies are confined to Replay. The 100% full-observation references remain distinct.

The canvas shows the central portion of the intersection. Vehicle positions and signal phases come from SUMO at one-second intervals. Positions are interpolated for playback. Buildings, landscaping, vehicle styling and lights are illustrative. Counts cover the entire road network. Wait and travel average over vehicles that have entered, with ongoing trips counted up to the current instant. Neither metric includes delays before entry. Stopped counts halted vehicles on the four approaching lanes. Pending counts due vehicles still waiting to enter. Replay ends at exactly 1,800 seconds, while the evaluator finishes the last decision and can run a few seconds longer.

## Interpreting the replay

We chose seed 1004 to illustrate a high-demand case in which Full DQN reduces recorded waiting time but increases travel time relative to Max-Pressure. The GIF shows one such run. Both controllers observe every vehicle. The 30% CV share determines which vehicles are highlighted in mint. Use Results to compare the averages across seeds.

The signal shown during the interval from second n to n + 1 comes from the end of that SUMO step. Counters show the last completed second. Interpolation can make vehicles appear to overlap between samples.

An additional check of all 33 replays with SUMO options `--collision.check-junctions true --collision.action warn` flagged two junction collisions. Both occurred under medium demand with Asymmetric DQN, at 25:53 for 10% CVs (v671 and v669) and at 10:21 for 30% CVs (v227 and v226). The warning-only check preserved the original trajectories and metrics. The default GIF pair had no such warnings. This check covers the replay runs only. The study evaluates traffic flow and delay and makes no safety claim.

## Run locally

From the repository root, start a static web server and open [localhost](http://127.0.0.1:8000/). Use a modern browser with gzip DecompressionStream support. Viewing requires no SUMO installation or third-party web services.

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory docs
```

## Rebuild the data

Use a separate working copy to keep the supplied data intact. The first command only needs the Python standard library. The other commands use the simulator and trainer from the [project code](../cvtsc-signal-control/README.md) and can take several minutes. Run these from the repository root with a Python 3.12 virtual environment active.

```bash
python docs/export_results.py
python -m pip install -r cvtsc-signal-control/requirements.txt
export SUMO_HOME=$(python -c 'import sumo; print(sumo.SUMO_HOME)')
python docs/export_replays.py --workers 4
```

The format is documented in [export_replays.py](export_replays.py). Each .bin file contains gzip-compressed JSON. The exporter compares the six baseline runs with their archived terminal metrics. To rebuild the optional animated preview, use Node.js 24 with @napi-rs/canvas and sharp available and run `node docs/preview.cjs`. The GIF condenses 13.8 simulation seconds into eight seconds.
