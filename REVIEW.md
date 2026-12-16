# Studio 2 · Character review

Compare each GLB with the matching image in [the reference index](dist/references.json). Use the gallery to open originals. Judge the silhouette at phone size before zooming into the fabrics. Preserve the straight-sided block bodies and the same pivots across characters.

## Frost

Black carries the board across the back. Check the diagonal above the left shoulder and both attachment pads from behind. The dark trapper has a raised, irregular pile above a curved lens. The white wrist stripe must wrap the sleeve. Check the charcoal jacket against the darker gloves and faded denim in a dark scene.

White carries the board next to the right arm. The deck has branching ink and two bindings. Check the gap between the lens and cowl, the diagonal strap behind the drapes, the long fringe, and the short hip chain. Maintain visible separation between hood, scarf and jacket in bright light.

The viewer adds moving lens highlights and computes the board transform during walk and pose changes. The files retain a neutral rigid hierarchy. For a reel, rig the board to the torso or glove, add a grip and test extreme angles. Simulate the hanging cloth separately. Check the hip chain against the raised thigh. Use material-specific roughness and normal maps before filming extreme close-ups. The current weave and wear use color textures.

## Remaining cast · next art pass

These are review targets. Only the Frost exports changed in this pass.

| Look | Next refinement | Check |
| --- | --- | --- |
| Vale | Vary antler taper and add knit compression beneath each base. Separate fringe into broad locks. | Read the branches over the hair against a bright sky. |
| Nico | Deepen the headphone cushions and add a recessed tie knot and watch bevel. | Check the raised arm against the earpiece. |
| Rio | Layer blond locks around the cap band and localize wear at denim hems. | Make the red bill legible in profile. |
| Ash | Introduce irregular gloss across puffer seams and deepen the hood opening. | Keep the cap bill visible in shadow. |
| Jett | Break up the collar edge and show the bag strap load at the shoulder. | Check the bag during stride. |
| Rune | Vary the cloak thickness and concentrate folds at the collar fastening. | Check both sleeves through the full swing. |
| Orbit | Separate ceramic, rubber and pink metal finishes. Recess the faceplate. | Preserve the halo gap from above. |
| Hollow | Add weathering in skull cavities and overlap the wrap edges. | Test the trailing strip against the horns and arm. |

## Delivery checks

Run python -B package.py after rebuilding. It checks all ten GLBs and verifies the ten source images against the recorded hashes. Visual contact and fabric motion still need human review. Keep the original references separate from renders.
