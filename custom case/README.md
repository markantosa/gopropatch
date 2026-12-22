# Case for the patch mount (v6, untested)

`gopro_patch_case.stl` = the found sleeve (`gopro_protection_case.stl`) modified to carry your printed `patch mount.stl` on the right wall. Regenerate: `python build_patch_case.py` (numpy, trimesh, manifold3d).

## Fitting order
1. Print the case standing on its open back (z = 0 down). Print the mount as before.
2. Slide the mount (with board + PTFE tape, cable attached) into the rails **from above**, tray end first, cap and cable last. The cap sits in the notch in the sleeve's top-right corner; the cable leaves straight up.
3. Slide the camera into the sleeve from the back. The camera's right wall and its rounded corner (the curved side of the mount) close against the mount and squeeze it against the outer lips.

## What was done
- Notch: the sleeve's right wall, top wall tail and corner are removed over the mount's width (18.4 mm) so the cap and tray can sit where they do on the bare camera.
- Boss: one smooth, rounded block on the sleeve's right wall (outer face 7.4 mm proud of the wall, flush with the sleeve top, flush with the back plane). The mount slides into a pocket in it from the top. A solid 2 mm outer plate closes the pocket's outside and takes the camera's squeeze; 2.4 mm side walls keep it from moving sideways; a 2.5 mm floor stops it. Convex edges are filleted (1.6 / 2.2 mm) and a 2 mm concave fillet blends the boss into the sleeve wall. A fill block, cut against the sleeve's real outline, closes the void outside the sleeve's rounded corner between the corner and the boss. The pocket stays open toward the camera, so the board faces the camera wall through it.
- Printing on the back: the boss is a vertical wall from the bed; only the underside of the front side wall over the open pocket (about 8.7 mm bridge) needs support.
- Mount position: camera top at mount x = -9 (end of the curve), camera wall at mount z = 1.1, so the board top edge is 5 mm above the camera top, as your mount sets it. Along the camera depth the mount is centred on the sleeve's button window (z = 13.5 mm, mount spans z 4.6..22.4). The bottom stop sits outside the wall plane, so it does not reach into the button window.
- The mount's y direction maps to -z of the case (a proper rotation, not a mirror). The rails are symmetric, so a left/right swap of the mount's cable window would also fit.

## Checks run (from the mount STL's own profile)
mount vs case 0 mm3; slide-in path from 45 mm above 0 mm3; added material vs camera corner 0 mm3.

## Not verified
- The camera corner shape is taken from the mount's curve; the real Hero13 corner was not scanned.
- The pocket holds the mount outward and sideways only; before the camera is in, the mount can be pressed inward (the camera blocks it afterwards). Add a drop of putty if needed.
- Sleeve's 2 mm right wall under the tray is removed; the sleeve's rigidity around the notch is untested.
- Fit clearance 0.25 mm; tune `CLR` in the script after a test print.
