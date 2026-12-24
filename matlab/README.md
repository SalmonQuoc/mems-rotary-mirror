# Simulation in MATLAB

`run_all.m` runs the four simulations and writes the logs, tables and figures to `results/`. It needs MATLAB with the Partial Differential Equation Toolbox (`sim1`) and the Statistics and Machine Learning Toolbox (`sim4`).

| Script | Question | Method | Main result |
|---|---|---|---|
| `sim1_actuator_fem.m` | How hot does one actuator get, and how far does it bend? | Finite elements in two dimensions, compared with a beam model | At 3.5 mA: 336 and 335 °C, 4.35 and 4.41 µm |
| `sim2_design_sweeps.m` | Which dimensions matter most? | Beam model, one input changed at a time | Current, arm length and hot-arm width |
| `sim3_motion.m` | Does the wheel make correct steps in both directions? | Six phases per step; heating and cooling of each actuator group over time; contact between teeth and pawls | Correct from 6.5 to 10.5 µm stroke and at all tested rates up to 600 steps/s |
| `sim4_tilt_life.m` | How far from 90° does the mirror stand? How long does the hub last? | One million random cases; Archard wear model | 99.8 % within 1°; worst case 1.44° |

`params.m` holds the dimensions and the material data with their sources. `arm_temperature.m` and `frame_actuator.m` are the heat model and the beam model.

**Two limits to know**
- **Stroke:** the models give 4.4 µm at 3.5 mA, but a published actuator of the same size moved 16 µm (E16 p. 174). `sim2` and `sim3` therefore multiply the thermal strain by 3.63. This factor is a fit, not an explanation.
- **Motion:** `sim3` has no mass, air drag or friction. The step rate of the design (150 steps/s, limit 181) comes from the cooling time of the actuators, not from this simulation.

The source tags are explained in [docs/references.md](../docs/references.md).
