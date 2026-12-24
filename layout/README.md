# Layout of the rotary mirror

Top cell `TOP_ROTARY_MIRROR`, 1.13 × 1.20 mm, grid 0.25 µm. The rule check in L-Edit 16.3 gives **0 errors for 27 MUMPs rules**.

| File | Content |
|---|---|
| `rotary_mirror_MUMPs.gds` | Layout as GDSII file, for KLayout, L-Edit and other programs |
| `rotary_mirror_MUMPs.tdb` | The same layout for L-Edit, with layer names, colours and design rules |
| `ledit_check.txt`, `ledit_view.png` | Result of the L-Edit check and the picture saved by L-Edit |
| `check_report.txt` | Result of `scripts/check_layout.py`: rules, anchors, movement, hinges |

The source tags are explained in [docs/references.md](../docs/references.md). E2 is the MUMPs design handbook.

![Layout in L-Edit](ledit_view.png)

## Layers

| Mask (Lec 8-1 p. 6) | Name in the file | GDS |
|---|---|---|
| Poly Zero | POLY0 | 13 |
| Dimple | DIMPLE | 50 |
| First Oxide (anchor of Poly1) | ANCHOR1 | 43 |
| First Poly | POLY1 | 45 |
| Hole 1 (release holes in Poly1) | HOLE1 | 0 |
| Thin Oxide (Poly2 to Poly1) | VIA | 47 |
| Thick Oxide (Poly2 to Poly0) | ANCHOR2 | 52 |
| Second Poly | POLY2 | 49 |
| Hole 2 (release holes in Poly2) | HOLE2 | 1 |
| Metal | METAL | 51 |

Hole 1 and Hole 2 are combined with the First Poly and Second Poly masks, so the ten layers make eight masks. Layer 100 (LABELS) holds only the names of the pads. It is not a mask.

## Cells

| Cell | Content |
|---|---|
| WHEEL, HUB | Toothed wheel with hinge staples and islands; fixed hub |
| MIRROR, BRACE | Mirror drawn flat; one brace, used twice (mirrored) |
| THERMAL_ACTUATOR | One actuator with its anchors, used 14 times |
| DRIVE_ROW, PUSHER_ROW, BRAKE_ROW | Actuators with supply bars and pads |
| PAWLS | Drive and brake pawl, tethers, moving bars |
| GROUND | Poly0 plate under the wheel, the mirror and the braces, with its pad |

## What was checked

**In L-Edit** (`ledit_check.txt`)
- Smallest width and space of all ten layers (E2 Table 2.3) and the rules B, E, G, J, K, M and N for overlaps and gaps (E2 Tables 2.4 to 2.6): 0 errors.
- The first run found one real error: the gap between the wheel and the hub anchor was 2.8 instead of 3.0 µm, because the circles were rounded to the grid. It is fixed.
- L-Edit counts 12 corners below 90° and many edges that are not at 0, 45 or 90°. The handbook allows such shapes (E2 p. 13).

**With the script** (`check_report.txt`)
- The same width and space rules, plus the rules A, H, L and T: no violations.
- Only the wheel, the mirror and the two braces are free after the release. All other parts are anchored.
- The wheel turns from −90° to +90° without touching a fixed part, and the pawls mesh in all 90 steps.
- Each hinge pin turns from 0° to 90° without touching its staple, and no Poly2 lies above a plate that swings up.

**Not checked**
- Lifting the mirror and snapping the braces was only checked on paper.
- Rules C, D, I, O, P and Q of E2. The teeth, the hinge staples and the wheel edge break some of them on purpose.
- The recommended 3 µm width and space (Lec 8-1 p. 7) is not met by the hinge pins, tethers, flexures, hot arms, actuator gaps, tooth tips and the brace slot (2.0 to 2.5 µm).

## Details of the drawing

- **Staple hinges** follow E1 Fig. 2, but both feet stand on parts of the wheel ([figure](../figures/hinge_staple.png)).
- **Mirror opening:** 12 × 12 µm near the top edge, for the probe tip.
- **Brace lock:** a spring finger with a barb on each side of the mirror snaps behind the brace. Without it, nothing would stop the brace from falling back.
- **Flexures:** each actuator joins the moving bar through a 30 × 2 µm beam. A direct joint would block most of the stroke.
- **Stacked teeth:** Poly1 is a continuous sheet under the teeth and pawls. The Second Poly mask cuts both layers (E2 p. 34). The foundry does not guarantee this process.
- **Pawls** are drawn 3 µm away from the tips of the teeth. One back-bend of about 6.5 µm brings them into the teeth.

## Rebuild

`python rebuild.py --quick` in the main folder writes the GDS file and the check report. The .tdb file is made by the macro `scripts/make_tdb.cpp` in L-Edit:

```
ledit64.exe -s -n -d "<this repository>" -U "<this repository>\scripts\make_tdb.cpp"
```

Close L-Edit afterwards, because the .tdb file is complete only then.
