# Lessons from the Everest reel

## Sam's feedback on premium v1

- He loved the cut overall ("crazy cool").
- **The first 2–3 seconds don't work.** The intro was a 0.5 s close-up cut, then a shot from above,
  then more quick cuts. That isn't the b-roll he wanted. He crops the first 2 s and starts the
  reel where Frost Black sees Frost White and "8,849 M / MOUNT EVEREST" appears.
- Next time: open on one strong, readable shot that holds long enough to land (2 s or more),
  not a string of half-second cuts. If there's an intro, it should build into the title shot,
  not jump around before it. Show the opening as a moving preview before the full render.

## Characters standing on the ground

- Never place a rider by eye or by moving the camera. Measure the real surface: ray-cast down onto
  the terrain mesh under the board's nose, middle and tail, fit the slope, and set the rider so the
  board base sits on the snow (we used 2–3 cm into the snow so it reads as standing).
  See `plant()`, `seat()` and `surf_z()` in `reel.py`.
- The analytic height function and the rendered mesh differ by up to ~0.6 m; always test against
  the mesh you actually render.
- Check every standing or stopped moment in a low close-up before the final goes out
  (`probe_gap.py`, `cu_board.py`). Sam spotted a floating board and a sunk board in one frame.
- Riders leaned 18–34° on the summit slope. Small flat stance pads in the terrain (`PADS` in
  `terrain.py`) fixed it to about 7°. Make pads directional so they don't raise a shelf that hides
  the riders from a low camera.

## Natural movement (no "AI snaps")

- Log poses every frame and search for jumps (`snapfind.py`). We found arm twist flipping
  90–170° in one frame, carve roll jumping ±48°, and takeoff turns snapping 35°.
- Fixes: a twist-stable arm frame, roll from a smoothed, averaged curvature (tanh, not clamp),
  and eased blends between stand, air and ride phases.

## Cameras and effects

- Cameras near terrain must clear lips and ridges; place them relative to the lead rider and
  keep them above the highest point between camera and rider.
- Snow spray can hide the action. Keep stop sprays light and switch the source off before the stop.
- Props like prayer-flag strings must be checked in every shot they appear in; one string crossed
  the riders' faces in the high-five and had to go.
- Title text over snow needs a dark soft shadow and a thin border to read.

## Working rules

- Check poses and joins (arms, shoulders, boards) in close-ups before sending any render.
- Keep deliveries around 25 MB so they download in the app.
- No GitHub push without Sam's yes.

## Known issues left for a v2

- A grey striped band shows on the far cliff in the Base Camp shots (seam between terrain meshes).
- The summit reads as a flat plateau in the final wide shot.
