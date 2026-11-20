# Case model v2: the measured housing (session 2, 2026-11-11)

Status: **built and checked against the photos; not yet simulated.** Code: `openems/build_case_v2.py` (model), `openems/render_case_v2.py` (pictures), parameters in `config.CASE2`. Campaign 1 used a guessed housing (`build_model.py`) and is unchanged.

**Note 2026-11-20:** this model describes the camera *inside its housing*. In the first pool test the housing gave no connection and the bare camera worked, so the bare-camera geometry (patch directly on the camera wall) is not modelled yet. See [FIELD_TEST_2026-11-20.md](FIELD_TEST_2026-11-20.md).

Pictures: [model views](img/model_case_v2_views.png), [overlay on the right-side photo](img/model_overlay_on_right_side_photo.png).

## 1. Orientation: which side is "right"? (important)

All of the following describe **the same physical wall**, and the model calls it the **+x face**:

- the SAR report's "Right" side (picture 11.1 labels the antenna's side "Right", drawn on the **left** of a back view);
- the side that is on the viewer's **right** when looking at the camera from the **lens end**;
- the camera's **left** side when held by the photographer (the person behind it, looking forward);
- the side with the **button** in the user's photos 3 and 4.

How this was checked: in a back view the viewer's left is the photographer's left; a viewer at the lens end sees that same side on their right, which is what a "front-referenced" left/right label means. In photos 3 and 4 the camera is upside down (mount fingers at the top of the image, black latch at the bottom, lens at the right); rotated 180 degrees (camera top up) the lens is on the left, which is how the face on a viewer's right appears when seen from outside. So the button and the antenna are on the same wall.

Camera frame used by the model (mm): **x** to the right as seen from the lens end (the +x face is the antenna and button wall); **y** up, with the camera **top** face at y = 0 (negative values go down toward the mount); **z** toward the lens, with the camera **front** face at z = 0 (negative values go toward the rear).

## 2. Calibrations from the photos

| Photo | What is measured | Scale and reference | Result |
|---|---|---|---|
| Photo 2 (`...055`, caliper 63.5 mm) | Housing height, flange to latch end, mount fingers excluded | Digital readout | **63.5 mm** |
| Photo 3 (`...056`, vertical ruler) | Same, from the ruler | 9.1 px/mm; zero at the housing's flange edge, latch end at 63.7 mm | Confirms **63.5 mm**; camera body inside spans 5.5 to 56.6 mm (51 mm, matches 50.8) |
| Photo 4 (`...057`, depth ruler) | Housing depth, rear to front of the lens bezel | 9.78 px/mm; zero at the bezel front | **45.3 mm** |
| Photo 1 (`...054`, caliper 82.1 mm) | Housing width | Digital readout; the front plane is magnified about 10 percent by parallax (the housing front sits about 42 mm closer to the phone than the ruler) | **82.1 mm** |

The four photos were taken with a phone, so apparent sizes at different depths differ. Values taken from photos are good to about **plus or minus 1 mm**; the caliper readouts are the anchors.

Derived: with the camera at 71.8 x 50.8 x 33.6 mm, the housing adds **(82.1 - 71.8) / 2 = 5.15 mm on each side** (wall plus air gap), 5.5 mm below the camera (toward the mount) and about 7.2 mm above it (the black latch). In depth: the camera sits 33.6 mm deep, 5.7 mm of rear door behind it and a 5.9 mm bezel in front (5.7 + 33.6 + 5.9 = 45.2).

## 3. Model parameters (`config.CASE2`)

| Item | Value | Source | Confidence |
|---|---|---|---|
| Camera body | 71.8 x 50.8 x 33.6 mm, 1.6 mm plastic shell, PEC block (x to -5, y to -5, z -29.5 to -4.5) as the electronics | spec; shell and block assumed | body high; shell and block low |
| Housing outside face, +x side | 5.15 mm from the camera wall: 2.5 mm clear polycarbonate plus 2.65 mm air gap | width 82.1 mm | **sum medium; split unknown** |
| Housing, bottom side | 5.5 mm below the camera | photo 3 | medium (outside the cropped model) |
| Housing depth | rear z = -39.3, clear front plane z = +2.5, bezel to z = +5.9 | photo 4 | medium |
| Latch (black) | 7.2 mm above the camera top, z -39.3 to -6.9, spans the width (outer x extent to be confirmed) | photo 3 | medium for height and length; width low |
| Lens bezel | black frame, z +2.5 to +5.9, y -42.4 to +1.5, overhanging the +x side by about 3 mm | photos 1 and 4 | low (overhang uncertain); far from the patch |
| **Button frame** | clear boss 15 x 14 mm, **centre 18.4 mm behind the camera front and 30.2 mm below the camera top**, protruding 3.5 mm; black cap 10.5 x 8 mm | photos 3 and 4; user: "3 to 4 mm" | position +-2 mm; consistent with the user's 25 mm (clear case top) and about 30 mm (latch end): section 6 |
| **Antenna plate** | flat plate 12 (depth) x 12.7 (height) mm, 0.3 mm sheet, at x = -2.1 mm, **7.3 to 20.0 mm below the camera top** | FCC drawing (11.98 x 13.00 mm), SAR report | height high; **depth unknown** |
| Plate feed | port from the PEC block to the plate, low on the plate, 1.5 mm from its rear end | FCC drawing (contact area at one corner) | low |
| Materials | polycarbonate 2.9 / tan d 0.01 for housing, latch, bezel, button frame and camera shell; water 78 / 0.13; FR4 4.3 / 0.02; cling film 2.3 | brief | assumptions |
| Patch board | patch L x 20 mm, short edge flush with the board edge, board 21 mm along the depth, 3 mm feed line from the top edge, no holes | build constraints | by design |
| Cropped model | x from -28, y from -42, full depth | for speed | fine: the far parts are in lossy water |

## 4. The antenna space and where the patch can go

- **Antenna plate (camera side).** Occupies x about -2.1 mm (just inside the camera wall), y from -20.0 to -7.3 mm, 12 mm in depth. **Depth centre unknown**: the plate is mounted on the PCB (teardown photo in the FCC filing for FCC ID CNF-CPSS1; not included in this repository, see `EVIDENCE.md`) and the PEC block limits it to a centre between -23.5 and -10.5 mm. The model uses -17 and the campaign scans three values.
- **Projected footprint on the housing face.** The plate is 7.3 to 20.0 mm below the camera top, which is 12.5 to 25.2 mm below the housing's top outer edge (top margin 5.15 mm).
- **Button frame.** Top edge at y = -23.2 mm, **3.2 mm below the plate's lower edge** (plate bottom at y = -20.0). So there is a clear band between the plate's projection and the button.
- **Free flat window for the board.** On the +x face between the rear gasket band and the front shoulder: z from about -26 to -8 mm (18 mm wide) and, above the button frame, y from -23.2 up to the housing's top edge (+5.15 mm), about 28 mm tall. From the photos this window is smooth clear polycarbonate (ribs seen in the photo are camera features seen through the case; not verified by touch).
- **Default patch placement (as drawn).** Patch 13 x 20 mm centred 12 mm below the camera top (the plate's centre is 13.65 mm down, so the patch sits 1.65 mm above it), patch bottom at y = -22.0 mm (1.2 mm above the button frame), board 21 x 26 mm, SMA end at the top edge. In z the patch is centred on the plate's depth (unknown), so the position along the depth is the main thing to scan.

## 5. What is still wrong or unknown in the model

1. **Plate depth** (z), and the feed corner.
2. **The split between housing wall and air gap** on the +x side (only the 5.15 mm sum is known). Affects the dielectric between the plate and the patch.
3. **Housing front and rear walls, the shoulder near the bezel, fillets and radii** are approximated by boxes.
4. ~~Button vertical position~~: resolved (section 6).
5. **Latch width and the bezel overhang.**
6. The camera internals are a single PEC block; the real PCB, battery, metal bracket and the side-button PCB beside the antenna (visible in the FCC teardown) are not modelled. They can shift the resonance and the coupling.
7. Material properties of the housing (clear polycarbonate vs possibly other plastics).

## 6. Button position: resolved (2026-11-11)

The user first said the button is "about 25 mm from the top of the cam". The photos give the button frame's centre about 30 mm below the camera top and its **top edge** at y = -23.2 mm. The user then clarified that the 25 mm was measured **from the top of the see-through case**, and that adding the black latch gives about 30 mm. This agrees with the model: the latch's outer end is at y = +7.2 mm, so the latch end to the frame's top edge is 7.2 + 23.2 = **30.4 mm**, and the clear case's top edge (about 2 mm lower) to the frame's top edge is about **25 mm**. The overlay on photo 3 also shows the modelled frame sitting on the real button. No change to the model. (If those two numbers were to the button's centre instead of its top edge, say so: the photo overlay would then be off by about 7 mm, which it is not.)

## 7. Reproduce

```
C:\sim\venv313\Scripts\python.exe openems\build_case_v2.py plate_zc=-17        # builds, prints cell count (about 600-660k)
C:\sim\venv313\Scripts\python.exe openems\render_case_v2.py                    # plots\case_v2_views.png and plots\case_v2_photo_overlay.png
C:\sim\venv313\Scripts\python.exe openems\run_case.py case=2 L=13 plate_zc=-17 # one solver case (about 5 minutes expected; not yet timed)
```
