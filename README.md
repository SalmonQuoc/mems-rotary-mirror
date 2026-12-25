# A mirror that stands up on a chip and turns 180°

[![3D model of the device: a mirror stands on a toothed wheel and reflects a light beam](media/hero.jpg)](https://salmonquoc.github.io/mems-rotary-mirror/)

This repository holds the complete design of a small electrically driven mirror for the MUMPs process, a standard way to build moving parts out of thin silicon films. The mirror measures 120 × 220 µm. It is made flat on the chip, raised once to 90°, and then turned by 180° in steps of 2° by 14 thermal actuators.

**[Open the 3D model](https://salmonquoc.github.io/mems-rotary-mirror/)** · **[Read the report (4 pages)](docs/report.pdf)** · **[See the layout](layout/)**

The device is designed, calculated and simulated. **It has not been fabricated.**

<p align="center"><img src="media/mirror.gif" width="400" alt="The mirror is raised, its braces fold up, and the wheel turns it"></p>

## Result

| Requirement | Result | Met? |
|---|---|---|
| Mirror perpendicular to the chip within 1° | 0.63° expected error; 99.8 % of one million simulated mirrors are within 1° | Yes, except in the worst case of 1.44° |
| 180° in steps of 2° or less | 90 steps of 2° | Yes |
| More than 100 steps per second | 150 steps/s, so 180° takes 0.60 s (highest calculated rate: 181 steps/s) | Yes |
| Made in the MUMPs process | 8 masks, no extra layer; 27 design rules checked in L-Edit with 0 errors | Yes, but see [open points](#what-is-still-open) |

The drive needs 52 mW on average while the wheel turns and no power at rest.

## How it works

<p align="center"><img src="media/device.jpg" width="760" alt="Labelled 3D model of the whole device"></p>

**1. The mirror is made flat and raised once.** The process can only build flat layers. After the release, a probe lifts the mirror, and two side braces fold up and lock it at 90°. The hinges are pins 2 µm wide under small bridges.

![Four pictures: flat, mirror lifted, braces folding up, locked at 90°](media/raising.jpg)

**2. Heat moves the parts.** Each actuator has a thin arm and a wide arm that carry the same current. The thin arm gets hotter, grows longer and bends the pair sideways. Ten actuators push together. Each one needs 3.17 mA at 2.60 V, and its hottest point reaches 262 °C in the model.

<p align="center"><img src="media/heat.jpg" width="620" alt="Temperature of the ten drive actuators"></p>

**3. Two pawls turn the wheel tooth by tooth.** The wheel has 180 teeth per turn, so one tooth is 2°. One step has six moves and takes 6.7 ms. At least one pawl always holds the wheel. The same moves in another order turn it backward.

<p align="center"><img src="media/one_step.jpg" width="720" alt="The six moves of one step, seen from above"></p>

**4. Three polysilicon layers are enough.** The process has 21 steps and eight masks. At the end, hydrofluoric acid removes the oxide between the layers and frees the moving parts.

<p align="center"><img src="media/layers.jpg" width="620" alt="The layers of the chip, pulled apart"></p>

The full explanation is in [docs/design_choices.pdf](docs/design_choices.pdf) and [docs/process_flow.pdf](docs/process_flow.pdf).

## How it was checked

- **Layout:** L-Edit finds 0 errors in 27 rules. A script also checks that only the wheel, the mirror and the braces come free, that the wheel turns without touching anything, and that the pawls fit in all 90 positions ([report](layout/check_report.txt)).
- **Actuator:** a finite-element model and a beam model in MATLAB agree: 4.35 and 4.41 µm of movement at 3.5 mA ([matlab/](matlab/)).
- **Motion:** a simulation of four steps forward and four steps back returns to 0° without a lost step.
- **Angle:** one million mirrors with random play in the hinges and braces.
- **Numbers:** `scripts/check_numbers.py` calculates the main numbers of the documents again.

## What is still open

- **The stroke is the weakest number.** The model gives 4.4 µm at 3.5 mA, but Comtois and Bright measured 16 µm on an actuator of the same size [1]. The design therefore scales the model by 3.63. This factor is a fit, not an explanation, so the stroke must be measured first.
- **In the worst case the mirror leans by 1.44°**, if all gaps add up in one direction.
- **The thin tether of the drive has little margin if the wheel is stuck.** In a 3D model it bends up at 17 to 51 µN, and the drive gives at most 16 µN. A normal step needs about 3 µN.
- **The teeth are etched through two layers at once.** The design handbook describes this, but the foundry does not guarantee it.
- **Not calculated:** sticking after the release, and the reflectivity and flatness of the mirror. The light beam and the bright mirror in the pictures are only illustration.

## Ideas for the next version

**1. Long beams that stay straight.** Longer devices need longer beams. After the release, a long thin film can bend up, because it is under compressive stress. A beam of one film with two fixed ends can be about 300 µm long (film stress 20 MPa, 3D model). Two changes make it longer:

- **One flexible end:** one end hangs on a thin cross-beam and can move, so the stress relaxes. The limit rises to 990 µm.
- **Two films and one long lock:** a second film above the first one is joined to it along the whole length, so both work as one I-beam. With both changes the limit is 1770 µm.

Sandia National Laboratories built springs of two joined films in 1997. They were about 20 times stiffer against bending up and no longer stuck to the chip (source E27 in [docs/references.md](docs/references.md)).

<p align="center"><img src="figures/two_layer_beam.png" width="720" alt="Separate locks and one long lock, the refined beam from above and in section, and the longest beam for seven designs"></p>

**2. A drive that pulls.** On the way forward, the drive pushes the wheel through a long thin tether. A thin beam buckles when it is pushed, but not when it is pulled. The way back already pulls, so the next version should use this order for the main turn ([figure](figures/tether_push_pull.png)). This needs no change of the layout.

Both are calculations and have not been tested on a chip. Details are in sections B34 and B35 of [docs/design_choices.pdf](docs/design_choices.pdf).

## Folders

| Path | Content |
|---|---|
| [`index.html`](index.html) | The 3D model, one file that also works offline. Two looks to choose from: realistic and classic ([open in the classic look](https://salmonquoc.github.io/mems-rotary-mirror/?look=classic)) |
| [`docs/`](docs/) | [Report](docs/report.pdf), [calculations with all equations](docs/calculations.pdf), [design choices](docs/design_choices.pdf), [process flow](docs/process_flow.pdf), [material properties](docs/material_properties.pdf), [sources](docs/references.md) |
| [`layout/`](layout/) | Layout as GDSII and L-Edit file, with the results of the rule checks |
| [`matlab/`](matlab/) | Simulation of temperature, bending, motion and angle, with the results |
| [`scripts/`](scripts/) | Python scripts for the layout, the checks, the 3D model and the figures |
| [`figures/`](figures/) | 27 figures, drawn from the layout and the calculations |
| [`media/`](media/) | Pictures on this page |

## Rebuild everything

The layout, the checks, the 3D model and the figures come from the scripts. You need Python 3.12 or newer.

```
pip install -r requirements.txt
python rebuild.py
```

This takes one to two minutes. The design values are in `scripts/design_numbers.py`. The MATLAB results and the L-Edit file are stored in the repository, because they need these two programs.

## Sources

The drive follows the thermal stepper motor of Comtois and Bright [1]. The hinges and the assembly follow Pister *et al.* [2]. This design adds a wheel with 180 teeth, two braces that hold the mirror on the moving wheel, and an error budget for the mirror angle.

1. J. H. Comtois and V. M. Bright, "Surface micromachined polysilicon thermal actuator arrays and applications," in *Proc. Solid-State Sensor and Actuator Workshop*, Hilton Head, SC, 1996, pp. 174–177.
2. K. S. J. Pister, M. W. Judy, S. R. Burgett, and R. S. Fearing, "Microfabricated hinges," *Sens. Actuators A*, vol. 33, no. 3, pp. 249–256, 1992.

All sources with their tags: [docs/references.md](docs/references.md). The 3D page uses [three.js](https://threejs.org/) (MIT licence).

## Author

Huu Quoc Anh Nguyen, undergraduate exchange student from the University of Science and Technology of Hanoi (USTH), Vietnam, at the Department of Engineering and System Science, National Tsing Hua University (NTHU), Taiwan, fall 2026. Interested in semiconductor process engineering.

This was the final project of ESS5850 Micro System Design (Prof. Fan-Gang Tseng). I did the design, the calculations, the simulation, the layout, the slides and the report. A teammate gave the talk in class.

**AI use.** The calculations, the documents, the scripts and the 3D page were made with AI help (Claude, by Anthropic). I chose the concept and steered the design. The AI wrote most of the code.

**Found an error?** Please open an issue and name the file and the source you compared with.

**How to cite.** H. Q. A. Nguyen, "A mirror that stands up on a chip and turns 180°: design of a stepping rotary mirror in MUMPs," National Tsing Hua University, Dec. 2026. [Online]. Available: https://github.com/SalmonQuoc/mems-rotary-mirror

## Licence

[BSD 3-Clause](LICENSE).
