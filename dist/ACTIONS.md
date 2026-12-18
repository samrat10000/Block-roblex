# Studio 2 | Building action 101 and beyond

Give Claude or another coding assistant this file with the repository or the extracted Source Kit. The viewer loads the catalog at startup. Adding moves requires no new model files, dropdown edits or hard-coded count changes.

## Paste into Claude

> Read SKILL.md, dist/ACTIONS.md and dist/actions.js. Add five original individual actions and one named sequence using the existing expand function. Preserve the current catalog, controls and rigid proportions. First describe each silhouette, anticipation, contact and recovery. Vary travel, support leg, timing and attack direction. Use one new named pose if the library cannot express the idea. Avoid duplicates, speed-only variants and mirror-only variants. Run the full tests and package check below. Inspect every new action on Veil and Frost in the browser. Report names, durations, files changed, test results, any clipping and which shots you actually watched.

## First change

In `dist/actions.js`, insert the following inside `expand`, immediately before the first `chain('Fast hands'` call. This example is outside the shipped catalog.

```js
group='Counters'
add('Glass pivot','18:slip 16:coil:x-.32 13:cross!0:x-.28 23:-chamber 14:-push!3 24:-land 32:end')
```

The fighter slips off center, loads the left hand, punches at 0.47 s and kicks at 0.84 s. The guard returns at 1.40 s. With that action defined, add this line below it for a second catalog entry.

```js
chain('Glass storm','Glass pivot','Skywalk','Hurricane drop')
```

Names are case-sensitive. Define each source before its sequence. A chain plays whole actions, including returns to guard. Use one continuous score to transition directly from strike to strike.

## Read and write beats

Each space separates a beat. `13:cross!0:x-.28` means take 13 hundredths of a second from the preceding beat to reach the cross, mark left-hand contact and place the root at lateral offset -0.28. Durations are relative. Every pose starts from its own defaults. Finish with a timed `end` to return to guard.

| Syntax | Meaning |
| --- | --- |
| `coil`, `tuck`, `wind` | Prepare a change of direction |
| `-pose` | Mirror the pose before overrides. Choose the matching contact ID yourself |
| `!0`, `!1` | Left hand, right hand |
| `!2`, `!3` | Left foot, right foot |
| `!01`, `!23` | Simultaneous hands or feet |
| `slam!4` | Floor burst at the calibrated slam position. Use brace for recovery |
| `z y x` | Forward, lift and lateral position in model units |
| `t p` | Torso twist and forward lean in radians |
| `l r a b` | Left and right arm, then left and right leg pitch. Negative swings forward |
| `q w s` | Heading, torso bank and arm spread in radians |

For a new pose, add a named numeric array to `poses` in this order.

```js
// z, y, t, p, l, r, a, b, q, w, s, x
sidestance:[.1,0,.32,.14,-1.1,-.92,-.19,.22,.28,-.12,.22,-.34],
```

Borrow the timing of a nearby action, then change its mechanics. A punch needs a readable load and a shorter drive. Contact holds for 84 ms if the next beat is more than 110 ms away. Leave room to recover. For a turn, use wind, wing, back, turn and lash in order. Crossing 5.8 radians in a single heading offset carries a full revolution into later keys. Mirror the whole turn consistently. A power pose works on all models. Veil's Superpower menu supplies separate visual effects.

## Checks before handoff

From the repository root with Node, Python and Pillow available, run each command separately.

```sh
node test-combat.mjs
python -B package.py
python -m http.server 8242 --bind 127.0.0.1 --directory dist
```

Open [the local viewer](http://127.0.0.1:8242/). The test checks distinct names and frame data, contact markers, increasing times, waist attachment, finite transforms and cleanup across the reference manifest. These checks cannot judge weight or mesh collisions.

1. Play at full speed, then scrub at quarter speed from the front and side. Check foot drift, hand clearance, headwear and landing shadows.
2. Check the loop seam and transitions into and out of the move. Compare Veil with and without power. Try both Frost coats and verify the board returns after No action.
3. Confirm the new category count and arrow navigation. Rebuild the kit after any edits. Record the observed limitations with the handoff.

## File map

- `dist/actions.js` defines poses, scores and named chains.
- `dist/combat.js` samples keyframes, moves pivots and renders impacts. Keep the first 13 entries in order because the original sequences use indices.
- `dist/studio.js` manages categories, playback, camera and character changes.
- `test-combat.mjs` exercises the rig at 60 samples per second.
- `package.py` rebuilds the downloadable kit. Viewer motion is JavaScript. A GLB alone contains no copy of these actions.
