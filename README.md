# Studio 2 | Roblox Block

Start with the original images in dist/references and their matching models in dist. Each record in dist/references.json includes the supplied filename, model stem, construction notes, SHA-256 and known external URL. The user supplied ten images and one Pinterest URL. Other image sources are recorded as uploads. The reference artwork belongs to its respective creators.

## Continue the project

1. After cloning, run `python -m pip install Pillow` and `python package.py` from the repository root to populate the Source kit download. The models and references are included directly. Serve the project with `python -m http.server 8000 -d dist` and open http://localhost:8000. Open References to compare originals and builds. Click View model to inspect the exact outfit. Use the GLB button for the selected character.
2. Read SKILL.md and REFERENCE.md before changing the generator. Frost is the priority. It has two winter outfits and two wheel-free snowboards. The other eight male characters each have one outfit. Sam wants deliberate, individual surface details applied directly to rigid blocks, with separate accessories where they alter the silhouette.
3. Work from a copy. Run `python -m pip install numpy pillow` with Python 3.11 or newer. Use `python cast.py Frost-Black Frost-White` to rebuild the rider only. Without arguments it rebuilds every asset. Review both outfits, close-ups, back view, and shoulder clearance. Run `python package.py` to check files and rebuild the downloadable archive. Keep the generated ZIP out of source control if the host has upload limits.
4. Further work includes refining reference fidelity, attaching the board for a carry or ride animation, testing clothing clearances and building a native Roblox rig. The current motion is a rigid node preview in studio.js. The GLBs contain meshes, pivots and textures. This is a standalone project, independent from the earlier SAM Studio.

The viewer uses the included Three.js modules under dist/LICENSE. The procedural source and textures are local. A network connection is only needed for the original Pinterest page or installing dependencies.

