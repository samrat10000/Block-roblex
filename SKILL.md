---
name: studio-2-block
description: Build male block avatars with printed clothing and interchangeable silhouette accessories using the included Python generator.
---
# Studio 2 | Block characters

## Reproduce the reviewed cast
Extract the kit into a new folder. The bundled GLBs are the reference outputs. For exact copies use those files. To regenerate in a working copy, run Python 3.11+ with NumPy and Pillow 10.1+ installed. From the extracted root run python cast.py then python check.py. Serve with python -m http.server 8000 -d dist and visit http://localhost:8000. Three.js and its addons are bundled under dist/LICENSE. Font availability and library versions can change rasterized labels.

## Read a reference
1. Identify the defining silhouette in a small monochrome view. Record head outline, shoulder span, cuffs, hem, footwear, and the longest prop.
2. Map fabric folds, letterforms, grime, pocket openings, quilting and hems onto base faces. Use geometry where the outer contour changes or a part moves independently. In the skater images this means goggles, mask, hat or hood, scarf drapes and fringe, snowboard, edge and bindings.
3. Separate evidence from interpretation. For an unseen back use quiet fabric without invented branding. Keep original art and markings. Capture the actual clothing palette from lit midtones. Reserve highlights for lens and metal.
4. Preserve the same parent positions across outfits. Facing +Z with +Y up, Root sits between feet. Torso center is (0,3,0), size 2 by 2 by 1. Head connects at torso-local (0,1,0). Arm_L and Arm_R pivot around torso-local (±1.522,.924,0). Leg_L and Leg_R pivot around root-local (±.511,2,0). L means screen left in front view. Each shoulder and hip drives one rigid block. Scarf follows Torso. Snowboard is independent under Root.

## Extend
Read REFERENCE.md for the ten looks. details.py holds the accessory recipes and surface art. Use python cast.py Frost-White to rebuild one look. Keep build.py for shapes, textures, material definitions and binary packing. In cast.py copy the closest palette tuple using a new numeric index and filename. Add one branch in street for the distinguishing headpiece. For a new garment add the print in textile and select that material for the correct faces. Preserve the named pivot nodes. Register the matching filename and short description in studio.js. Add the new filename to check.py. Use the existing random seeds for consistent wear. Avoid rescaling the body to fit a hat.

## Review
Inspect both sides and back. Confirm that the visor clears the mask, deck artwork reads upright, the snowboard has two bindings and no wheels or trucks, no scarf fringe floats away and cuffs stay aligned during Stride and Salute. Inspect at phone size and close range. Check that a color change updates the actual GLB download. Report any remaining clipping. The walk and pose examples use node rotations in studio.js. For Roblox Studio, create and validate the required rig in Roblox separately before promising gameplay compatibility.


## Winter collection
Read REVIEW.md before changing Frost. Keep frost.py alongside cast.py. Run python -B cast.py Frost-Black Frost-White then python -B package.py. Check both carries during walk and after leaving deck view. Keep two bindings, no wheels. The visor highlight and carry motion in dist/studio.js are viewer effects.

## Veil
Build Veil separately with python -B veil.py and run python -B package.py. Use dist/references/Veil.webp for the three-quarter view. Preserve the crossed chain on screen left, single long scarf panel on screen right and hidden face. The rear pleat and pockets are inferred. The same rigid pivots support existing poses. Keep Palm_L, Palm_R, Heart and Brow on their owning parts. The GLB uses indexed geometry. The visual powers run in dist/veil-fx.js. They need a separate implementation for Roblox Studio. Verify that switching powers and characters clears lights, restores the root position and keeps the floor seal flat.

## Fight actions

For new actions, read [ACTIONS.md](dist/ACTIONS.md) and extend dist/actions.js. The initial catalog has 70 individual actions and 30 sequences.

All 10 characters share the rigid movement library in dist/combat.js. Use the Fight selector, leave Loop enabled for repeated inspection and choose quarter speed for contact checks. Dragging the timeline samples the body and impact trails at that timestamp. Veil's ambient energy has its own clock, paused with playback. Frost's board is stowed during action preview. Motion is viewer-side, independent of GLB mesh data.

Start new moves from guard. Author a distinct load, fast extension, short impact hold and a slower return. Record hit time with limb index 0 or 1 for arms, 2 or 3 for legs or 4 for a floor impact. Use ascending seconds and radians. Key full turns continuously when chaining. Avoid adding a duplicate key inside the automatic 84 ms contact hold. Run node test-combat.mjs from this folder and python -B package.py. Visually inspect the lead foot and scarf from the side.

Reference for timing and pose design: https://github.com/flossbud/sakurai-game-design/blob/main/episodes/transcripts/036-breaking-down-attack-animations.md

### Checking combat motion

Run `node test-combat.mjs` after changing rig pivots or clips. It checks every model in the reference manifest at 60 samples per second for finite transforms, waist alignment and cleanup. In the viewer pause Meteor smash at 1.15 and 1.28 seconds. Check the waist seam, fist clearance, contact shadows and debris from the side. Check a spinning kick in slow motion, then return to a neutral pose. Keep effects deterministic when scrubbing. The viewer computes motion and effects at runtime, so exporting a GLB alone does not transfer them.
