# Evidence: photos and FCC screenshots

> **Public repository note.** The FCC images listed below (`img/fcc_*.png`, and the `FCC*.png` originals) are **not included** in the public repository (the antenna-drawing and radiation-pattern slides carry a "GoPro Confidential" footer; the SAR page carries a test-lab copyright notice). They are in the FCC filing for FCC ID CNF-CPSS1. The author's own photos and the model pictures are included.

Copies of every image the user supplied (originals are in `gopro case measurements/`, untouched) are in `docs/img/` with descriptive names. This table says what each shows, what was taken from it, and where it belongs in the final report.

## The user's photos of the housing

| File | Shows | Used for | Report section |
|---|---|---|---|
| `img/case_photo_front_width_caliper_82p1mm.jpg` | Front view of the housing with a caliper reading 82.1 mm | Housing width, hence the 5.15 mm side margin; lens bezel and latch layout | 3 (the housing) |
| `img/case_photo_height_caliper_63p5mm.jpg` | Housing rotated, caliper reading 63.5 mm | Housing height without the mount fingers | 3 |
| `img/case_photo_right_side_vertical_ruler.jpg` | The antenna and button wall (+x face), camera upside down, caliper ruler along the height | Camera and latch positions along the height; button position; free area | 3, 8 |
| `img/case_photo_right_side_depth_ruler.jpg` | Same wall, ruler along the depth | Housing depth (45.3 mm), gasket band, bezel, button depth | 3, 8 |
| `img/model_overlay_on_right_side_photo.png` | The model's outlines drawn on photo 3 (rotated, camera top up, lens left) | **Check** that the model matches the real housing | 3, 6 |
| `img/model_case_v2_views.png` | Face view and two cross-sections of the model | Model description | 6 |

## Pool test photos and snapshots (2026-11-20)

Files in `img/builds/`, originals in `archive/field_test_originals/`. Details in [FIELD_TEST_2026-11-20.md](FIELD_TEST_2026-11-20.md).

| File | Shows |
|---|---|
| `img/builds/v3_bare_camera_pole_side_view.jpg`, `v3_bare_camera_pole_above_pool.jpg`, `v3_bare_camera_pole_pool_surface.jpg` | Bare camera on the pole, coupler duct-taped to its right wall, cable up to the surface |
| `img/builds/v3_bare_camera_front_lens.jpg` | Front view, live image on the camera screen |
| `img/builds/v3_bare_camera_coupler_closeup_a.jpg`, `..._b.jpg` | Holder, red cap, putty seal at the cable exit, under PTFE and duct tape |
| `img/builds/v3_stream_snapshot_1.png`, `v3_stream_snapshot_2.png` | Frames from the live preview received underwater by the Windows viewer |

## FCC filing screenshots (FCC ID CNF-CPSS1)

| File | Shows | Key data | Report section |
|---|---|---|---|
| `img/fcc_sar_antenna_location_back_view.png` | SAR report picture 11.1, antenna location, back view | Antenna 2.1 mm from the right edge, 7.3 mm below the top, 30.8 mm above the bottom, 68.3 mm from the left; labelled "Right" side | 2 (the camera), and the orientation argument in `CASE_MODEL_V2.md` |
| `img/fcc_antenna_drawing_page1.png` | GoPro antenna drawing, sheet 1 (slide notes: CPSS1 uses the same Wi-Fi antenna as CPBL1, CPKG1 and CPST1) | Stamped sheet metal, 0.30 mm; 11.98 x 13.00 mm; 0.13 mm adhesive; 1.2 mm hole; contact area 3.00 x 2.69 mm | 2 |
| `img/fcc_antenna_drawing_page2.png` | Sheet 2: second view and 3D renderings | Shape (notch and tab), the plate's orientation | 2 |
| `img/fcc_radiation_vertical_planes.png` | Radiation patterns, XZ and YZ planes (2.4 and 5 GHz) | Roughly omnidirectional at 2.4 GHz in air; axes of the antenna frame | 2, 6 (sanity check for the simulated near field) |
| `img/fcc_radiation_horizontal_plane.png` | Radiation pattern, XY plane | Same | 2 |
| `img/fcc_teardown_internal_photos.png` | Opened camera with the antenna circled, and every part laid out beside a mm ruler | Antenna stands on the main PCB beside the side-button board near the wall; part sizes; PCB and shield sizes | 2 (antenna position), 6 (what the PEC block stands in for) |

## Notes

- **The slides (drawing, patterns) carry a "GoPro Confidential" footer.** They came from an FCC filing, but check that before the finished report is shared outside the project (the SAR picture and the teardown photos do not carry that footer).
- The assistant could not fetch the FCC pages itself (access refused), so the user supplied these images.
- Dimensions read off the FCC teardown ruler photo have not been used numerically (perspective); the SAR report and the antenna drawing are the dimensioned sources.
