# Directing the launch film

[Launch library](README.md) / Production / **Invitation by radio**

![The first signal and three very different receivers](art/01-wave.jpg)

A guest sets down a second cup before we know who it is for. At the end the camera takes the empty place. The guest is the person holding the phone. **That is the first moment of the demo.** Build the arrival around that small act of welcome.

## Job card

The six [storyboard sheets](Storyboard.md) cut together as 24 four-second shots. The [edit list](data/shots.csv) is the timing authority. The 96-second length, English dialogue and 120 BPM are creative defaults for this cut. Use this direction in place of the earlier film concept in [Astra](../Astra.md) wherever their timing, cast or sound sources differ.

| Department | Contract |
| --- | --- |
| Camera | 3840 × 2160 at **60/1** progressive. 36 mm sensor width, focal lengths in mm. 180° shutter. Keep faces, product badges and landing contact inside 90% action safe. Recompose the vertical cut shot by shot. |
| Editorial | Zero-based, half-open intervals. Final frames 000000–005759. Eight beats per panel. Supply 24-frame handles each side, including animated pre-roll. Trim handles and warm-up from the master. |
| Image | Linear OpenEXR half-float beauty, unclipped emission, depth in documented units, object IDs, motion vectors and a clean plate. Match the show color config in both applications with a gray card and chart. Apply the approved Rec.709 display transform once. |
| Sound | Original AI-generated performances, music, crowds, environments and effects. [Stem plan and exact cues](Sound.md). 96 kHz stereo, 9,216,000 sample frames, 24-bit WAV. |
| Audience | Utopian cyberpunk manga in motion. Real 3D silhouettes, convincing contact, readable reactions, celebratory color. Supply captions, low-motion entry and an immediate skip. |
| Delivery | Archive a high-quality mezzanine, decoded review movie, image sequences, stems, project sources, manifest and QA results on the production machine. The web build has a [separate handoff contract](Demo.md). |

No film, score, engine project, new playable landing page or live show is supplied with these boards. Keep all scene work on the future production machine. Use licensed assets and record any community character or likeness clearance before promotional distribution.

## 01 • Art and layout

Use the [cast register](Cast.md) for silhouettes. Treat individual boards as performance drawings. The ground character turnarounds control anatomy, the STEP assemblies control neutral dimensions, and the radio badge comes from the [brand master](../../brand/). Keep the two crest colorways. Typeset **BYOBOTS™** and **Build Your Own Bots** in post. Never trace invented letters from a concept panel.

Block a roof around the court, a rail, an accessible level approach, a performance apron and a blue lantern. In the master scene put the floor at z=0 and the origin between the landing marks. Looking from the rail toward the stage, put Derby at screen left, FoxyBot at right and the far entrance behind them. Place the host beside the court and the flight path in empty space. Draw a floor exclusion mask around the full rotor envelope and both catches. Cull every background agent from that mask, including reflections and crowd shadows. It is a digital set.

Keep each origin readable. Use honey light and segmented machinery for Genesis Prime, cherry-pink reflections for the blossom line, lavender glass for the guardian, a red lacquer bridge for the crew and cool submerged daylight for the whale pair. The same two cyan arcs and two listening taps carry across the cuts. Finish with ink outlines that thin with distance and a restrained halftone in shadow. Examine the dots at phone resolution for flicker.

## 02 • Blender asset build

1. Create linked collections for sets, performers, collision proxies, camera, tracking court, paper, FX and light. Work in metres. Convert STEP using a CAD tool that preserves names, export tessellated meshes and retain the neutral assembly plus conversion report. Recheck Derby at 1.000 m and the Riff-Deck neutral span at 4.01735 m after import. Never scale a mesh to a concept sheet.
2. Put pivots on the actual centers. Keep Derby's two trucks per skate separate, FoxyBot's four leg chains and nine tail bases separate, and Riff-Deck's eight hubs, two onboard camera axes, speaker cones, shutter and carriage separate. Name controls by product and joint. Use visual fur cards clear of hinges. Match the [mechanical checks](Assembly.md).
3. Block silhouettes in side and front cameras. Test a full stride, a bow, a tail wave, a skate turn and a shutter sweep before surfacing. Compare left and right in rear view. Correct wheel slip with contact constraints. Give the tails overlapping secondary motion and collision capsules. Keep the hero's visor and the jester's mic readable in profile.
4. Test one articulated asset round trip as a skeletal FBX and one baked deforming effect as Alembic or USD. Import into a blank Unreal map, verify axes with a right-handed marker and the same 1 m ruler. Unreal uses centimetres in this build. Convert scale exactly once. Check which constraints require baking, normals, root motion, UVs, timing and material slots. Recreate shaders in the target renderer. Freeze naming and tool versions only after the round trip passes.
5. Cache cloth, hair proxies, contact and paper on the master clock with pre-roll. Save the cache seed, cache hash, frame offset and collision settings. Render a shadow/contact pass without bloom. Full shots use animated 3D scenes. The boards guide posing and framing.

## 03 • Unreal, MetaHumans and MetaCrowd

Use a Windows x64 production workstation as the initial target. A practical starting budget is 16 CPU cores, 64 GB RAM, 24 GB VRAM, a fast scratch NVMe volume and a second backup destination. This is a planning allowance. Benchmark a worst-case 120-frame crop before reserving the render farm. Measure disk usage per frame including AOVs, multiply by frame count with handles, and reserve a second cache generation. Record actual OS, GPU driver, DCC, plug-in, compiler and color-config versions.

- Create a C++ project with Sequencer, Movie Render Queue, Niagara and the MetaHuman components supported by the pinned engine. Make a 60 fps master with 24,000 ticks/s, one subsequence per shot, a camera-cut track and named markers matching the CSV. Keep global time independent of render speed. Save an empty-court fallback level.
- Cast three featured adult MetaHumans by the rail. One keeps the place, one hears the craft first, one starts the applause. Animate them individually with gaze targets, hand holds, distinct facial curves and a performance pass against the approved voices. Retain permits for any captured likeness. Keep the named fantasy characters as their own rigs.
- Use **MetaCrowd** as the scene department name. For Epic's experimental [MetaHuman Crowds](https://dev.epicgames.com/documentation/metahuman/metahuman-crowds-in-unreal-engine?lang=en-US) path, build the collection, generate optimized instances, configure the Mass entity and constrain the spawner to the spectator mask. Near row uses individual actors, midground uses varied crowd instances and the horizon uses low-detail animated meshes. If the selected engine cannot reproduce the crowd, bake approved background motion onto instanced rigs before rendering.
- Give sections independent loops and a seeded 3–20 frame reaction offset. At shot 12 eyes turn before bodies. At 15 the near row leans back. At 18 the hands hang motionless. At 23 the back row initiates the cheer, then the first mate turns toward the lens. Test for repeated silhouettes, sliding shoes, intersecting hands, LOD pops and people crossing the court in every camera.
- Cache Niagara confetti separately from the opaque pass. Place near, mid and far strips with different area-to-mass ratios. Use local downwash, gravity, drag and floor collisions. Stop recycling paper at the handoff. Retain a graphics-free print for localization.

## 04 • Movement that reads as weight

The launch is fiction. The real design study has a **140 × 118 mm** throat for a **104 × 88 × 36 mm, 50 g simulated packet**. A metre-tall performer cannot traverse that opening. Shot 17 uses the true 155 mm shutter travel. In shot 18, a luminous stage portal grows outside and below the model. Composite a separate full-scale performer pass through that portal. Do not enlarge production CAD, depict a real aerial drop over guests, or derive payload capacity from this shot.

| Check | Animation procedure | Review evidence |
| --- | --- | --- |
| Motion | Time in seconds, length in m, mass in kg. Use gravity 9.81 m/s² down. Integrate rigid bodies at a fixed 240 Hz starting rate. Repeat at 480 Hz. | Compare key contact heights and contact times at both rates. Tighten solver steps for tunneling, changed contact order or a shift exceeding one output frame. |
| Descent | Give each performer an independent retimed pass. For a fictional 1.20 m unassisted descent from rest, t = √(2h/g) ≈ 0.495 s, about 30 frames at 60 fps. v ≈ 4.85 m/s. Show a visible light field decelerating the rig before it reaches the mat. | Do not stretch a 30-frame fall into an eight-second constant-speed drift. Use overlap cuts and separate handles. Flag the field as fictional. This calculation gives no safe drop rating. |
| Touchdown | Set inward speed at the end of the field to 0.8 m/s. For the final 0.08 m pose compression, constant net deceleration of 4 m/s² gives a 0.20 s ease to rest. Blend the endpoints and preserve the contact timing. | Review the twelve-frame compression in side view. Front and rear wheels stay in contact through roll-out. All four paws settle before the full fan. |
| Wheels | Roll each contacting wheel at angular speed v/r with r=0.034 m. At 0.82 m/s this is about 24.12 rad/s, or 3.84 turns/s. Track the inside and outside skate separately. | Add a temporary rim dot. Forward rolling must advance one circumference per revolution on a straight. Release the constraint on a lifted skate. |
| Flight | Follow a smooth three-dimensional curve in an empty lane. Use tangent velocity, tilt into acceleration and ease back to level before the hatch insert. Balance apparent weight, inertia and downwash. | Show eight distinct hub centers even when blades blur. Review a rotor-only pass and maintain tail and audience clearance. The shot has no flight-control output. |
| Cone and paper | Extract a smoothed 35–95 Hz envelope from the original close music stem. Use it for bounded cone deformation, and a separate slower curve for edge light. Scatter flutter with air-relative quadratic drag. | Check mesh stops at maximum excursion. Offset audience responses by distance. Avoid screen-wide flashes or gain-driven camera shake. |

## 05 • Finishing and approvals

Use [Blender's rigid-body world and cache](https://docs.blender.org/manual/en/latest/physics/rigid_body/world.html) for layout tests and [Unreal cinematic settings](https://dev.epicgames.com/documentation/en-us/unreal-engine/cinematic-rendering-image-quality-settings-in-unreal-engine) for final shots. Start with 32 warm-up frames, extend for moving hair, particles and history effects. Compare one and eight temporal samples on every fast move. Hold the selected quality preset stable. Inspect the first delivered frame of every cut and both sides of the portal composite.

The offline C++ export uses a preallocated linear RGBA32F working frame, disjoint scanline writes and a deterministic clock. Preserve exposure and alpha in intermediate images. Review 1:1 and phone-size silently, then with the complete sound mix. Restore every intentional black frame in the edit list. Reject any stray black frames, missing badges, wrong limb counts, unlicensed elements, subtitle clipping, jump in the final camera, or an audible loop seam. Owners sign off layout, character motion, effects, sound, accessibility and the independent web handoff in [Records](Records.md).
