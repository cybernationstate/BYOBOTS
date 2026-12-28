# BYOBOTS™ · Build Your Own Bots

**Cyber Nation State, Incorporated**

Audio, video and simulation development guide for Astra · Revision 1.1

> **For the launch party, use [The Invitation](launch/README.md).** Its 96-second [shot list](launch/Storyboard.md), [AI sound direction](launch/Sound.md) and [live handoff](launch/Demo.md) govern that cut. The 60-second workbench film below is a separate concept.

## 01  Production brief

**Astra assignment** • Build a browser pitch that opens as a photorealistic film and ends with the viewer in control of the same scene. Give teachers, families and event producers a hands-on trial without installing an app.

![Rooftop concept art with Derby, FoxyBot and Riff-Deck](https://raw.githubusercontent.com/cybernationstate/BYOBOTS/main/images/BYOBOTS-Party.jpg)

*Use the rooftop artwork for color and character. Rebuild the scene in 3D, with the aircraft in a separate demonstration area.*

| Decision | Production requirement |
| --- | --- |
| Opening | One 60-second film, 3,600 frames at exactly 60 fps. Start at a real-looking workbench at dusk. Finish looking at the same puzzle. |
| Three trials | Derby teaches a multiplication fact. FoxyBot responds to a gesture. Riff-Deck runs a music cue and a simulated prize exercise. |
| Production | Use desktop Blender, Unreal Engine, MetaHumans and C++20. Compose original vocals, music, ambience and effects with available OpenAI audio tools and native DSP. |
| Delivery | One self-contained HTML with embedded WebAssembly, video and 3D assets. Offer a smaller streaming entry page, keyboard, touch and optional immersive WebXR. |
| Exit test | From a fresh browser, watch or skip, complete all three trials, reset and replay. Verify the transition in a flat browser and VR on a physical headset. |

**Scope** • This is a production specification for an interactive concept. Label the experience “Simulation” from first play. Keep every command local to the virtual scene. Make no claims of hardware performance, deployment or airworthiness.

**Planning defaults** • Use English narration, 120 BPM, a 16:9 frame and a one-minute opening. Record any approved change in the build settings and regenerate shot, sample and test counts.

## 02  Identity and product direction

**Brand** • Open on a small Cyber Nation maker’s mark etched into the tabletop. Let the camera discover BYOBOTS on the equipment case. Use “BYOBOTS™ · Build Your Own Bots” in the accessible title and credits. End with “Try the robots” and an optional link to the public project.

| Console identity | Silhouette to preserve | What the visitor should discover |
| --- | --- | --- |
| Derby · cyan `#42EBF6` | 1,000 mm biped, cyan eyes, orange crown stripe, two arms and integrated quad skates with eight wheels | A wrong answer changes the lesson. The learner can try again. |
| FoxyBot · amber `#FFB671` | Red panda face, four articulated legs, four paws, nine ringed tails and a copper Cyber Nation crest | A paw meets the visitor’s hand, then the red panda shifts its weight back. |
| Riff-Deck · violet `#C697FF` | Amp Cruiser cabinet, eight distinct rotors, paired 12-inch bays, 6 × 9 speakers, super tweeters and underside hatch | A visitor can cue the beat, inspect the speaker and view a virtual delivery from below. |

### Visual language

Use Space Grotesk for headings, system text for controls, the console background `#080F18` and light text `#F2F6FD`. Match the accent tokens in `Derby/scripts/pack.py`. Use a text label and a shape alongside each color. Keep the artwork free of added slogans.

Carry the optimistic neon party into real materials. Warm lanterns reveal skin and brushed metal. Cyan and violet practical lights reflect in the plaza. Place the dance floor beyond the enclosed demonstration pad. Preserve all eight rotor silhouettes in the establishing view.

### Ownership and claims

Use the [BYOBOTS wordmark](https://github.com/cybernationstate/BYOBOTS/blob/main/brand/BYOBOTS.svg) and the maker’s crest in the product sheets. Use the rooftop rink for Derby and the bamboo forests of the eastern Himalayas and southwestern China for FoxyBot’s background. Keep all nine tails distinct from the legs in every pose. Keep personal avatars, wallet graphics, third-party endorsements and unrelated logos out of the pitch.

Treat the BYOBOTS simulators as the behavior reference. The shared 3D plaza, lifelike visitors, physical interactions and immersive controls are new work. Show an honest “Concept simulation” label in the film, the live interface and any cutdowns.

## 03  Film and narration

**Direction** • Use one place and one object to connect all three demonstrations. Start close enough to see fine scratches in a translucent cube. When the viewer takes control, the cube is within reach again. The story must still read with sound muted.

| Time / frames | Picture and physical action | Voice and sound cue |
| --- | --- | --- |
| 0–6 s / 0–359 | A 65 mm close-up follows a cube tipping onto its flat face. It settles on the branded table. Derby’s reflection comes into focus. | Start with air, a soft impact and a motor waking up. “What could you teach with one little cube?” |
| 6–20 s / 360–1199 | Cut to 35 mm. Derby presents six rows of seven illuminated cells. A learner chooses 40, sees the final two cells pulse and tries 42. Derby finishes with a short two-step on both skates. | “Six rows. Seven lights in each. Derby gives you another look, and another try.” Let the last two taps answer in stereo. |
| 20–34 s / 1200–2039 | Follow the learner’s hand into a 50 mm two-shot. FoxyBot fans its nine tails, plants three paws, lifts the fourth, meets an open palm and settles. | “Hold out your hand. Watch FoxyBot shift, balance, and meet you halfway.” Drop the drums for the paw contact. |
| 34–50 s / 2040–2999 | A violet reflection leads to a wide shot of Riff-Deck on an empty pad. Show a local ticket check, then hover, speaker motion and one soft packet falling through the bottom onto a mat. | “Across the plaza, Riff-Deck brings the beat. One checked ticket. One surprise on the mat.” Pan from the woofer to the landing sound. |
| 50–56 s / 3000–3359 | Cut forward to the aircraft parked, with still rotors. Show the party from the bench. Return to Derby and the cube in one slow move. | “Three robots. Which one will you try first?” Leave the final beat clear of dialogue. |
| 56–60 s / 3360–3599 | Ease to a stop by 58 s. Lock the camera, focus, exposure and foreground. Derby looks toward the cube. The last two seconds establish the live starting pose. | Let the music settle into the interactive groove. Keep the room tone and pulse continuous across the join. |

**Editorial rules** • Frame ranges are inclusive. Time intervals exclude the end. Use a visible cut to compress landing time. Record dialogue against picture, confirm product pronunciations with the brand owner and supply timed captions for speech and meaningful sounds.

**First proof** • Before rendering the full sequence, deliver the last two seconds plus five seconds of live interaction. Show the cube responding to the first input. Correct any jump in scale, lighting, focus, sound or control before approving the other shots.

## 04  Desktop production workflow

**Workstation check** • Use authorized full desktop control to operate Blender and Unreal Editor, inspect viewports and review playblasts. Record actual application, plug-in, compiler, GPU, driver and audio tool versions. Check render memory with one hero frame. Keep work isolated. If a tool is missing, identify the blocked shot and continue the portable work. Never report a preview as a final render.

### 1  Establish a reproducible scene

Start from a clean commit on the `main` branch of [BYOBOTS](https://github.com/cybernationstate/BYOBOTS). Record the full commit ID before producing the first shot. Run `python3 restore.py` and `python3 restore.py --check` in a clean checkout. Compare each restored model with its product guide, mechanical files and console. Record the revision, hashes, units, axes, rest pose, pivots and permitted ranges in a scene manifest.

Tessellate STEP with a CAD-capable tool or use verified meshes. In Blender, separate rigid links, name joints, fix normals and UVs, and author simplified collision hulls. Check dimensions against CAD at three landmarks per product. Export a full-detail rig and lower-detail GLB variants with baked textures and a separate collider file.

### 2  Direct people and light

In Unreal, use original fictional MetaHumans assembled for cinematics. Animate breathing, eyelines, fingers, foot pressure and facial response to events. Solve hand contact against the moving gripper or paw. Check hair, cloth and skin intersections from both cameras. Keep all people and robots fully three-dimensional.

Use physically based surfaces with measured scale, directional reflections, soft contact shadows and credible lens exposure. Compare path-traced reference frames with the production renderer. Choose quality after testing hair, moving rotors, emissive lights, temporal noise and render cost. Log compromises.

### 3  Render from C++

Build the shared C++20 simulation and audio libraries with CMake. Build an Unreal Editor module with UnrealBuildTool. Drive Sequencer and Movie Render Queue from C++ through `UMoviePipelineQueueSubsystem`. Load the shot list, bind actors by stable ID, process completion and error events, and verify contiguous frame numbers.

Cache the C++ physics trajectory once. Sample it at shutter times for both renderers. Render warm-up outside frame zero. Parallelize independent scanlines in custom CPU passes. Use a 180-degree shutter opening at frame start, stratified spatial and temporal samples and a linear RGBA32F staging buffer. Check the exported ramp and skin tones through one documented Rec. 709 transform.

**Web assets** • Bake appropriate lighting and background motion. Use cleared, optimized skinned characters in the browser. Keep MetaHuman source and other restricted production assets out of the public build. Compare a 1 m reference and asymmetric landmarks across Blender, Unreal and WebGL.

## 05  Physics and measurable behavior

**Model boundary** • The BYOBOTS kernel provides commands and reference motion. Add one C++ rigid-body solver for contacts, inertia and forces. Let its solved transforms drive meshes, cameras and event audio. Never integrate the same pose again in Unreal or JavaScript.

### World and time

Use SI units with right, forward and up as +X, +Y and +Z. Convert CAD millimetres once. Send positions to Unreal as `100 × (y, x, z)` in centimetres and to the web scene as `(x, z, -y)` in metres. Convert rotations by basis conjugation. Test the controller’s positive yaw turning right. Recompute triangle winding on reflected bases.

Use a fixed 120 Hz step, two steps per film frame and 800 audio samples per step. Integrate linear and angular momentum with gravity `g = 9.80665 m/s²`. Apply bounded joint drives, Coulomb friction and restitution. At each step solve `m a = ΣF` and `I α = Στ − ω × (I ω)` in consistent frames. Apply contact impulses to velocities, update positions and normalize orientation quaternions. Use swept collisions for fast objects. Interpolate poses for presentation. Never step the simulation for each camera sample.

| Object | Solver requirements | Test fixture |
| --- | --- | --- |
| Derby | Use the 34 mm wheel radius. Model skate contact, traction, steering, braking and load transfer. Limit tangential force to friction coefficient × normal force. Constrain the grasp until release. | On a level surface, command equal wheel speeds. Over a 1 m run, require less than 10 mm lateral error. Brake, then check for settling. |
| FoxyBot | Model link masses, nine tail pivots, inertia, joint stops and paw contacts. Use inverse kinematics for targets and torque limits for tracking. Shift weight before lifting a paw. | For the slow paw pose, project the center of mass inside the three-foot support triangle. Limit planted-foot drift to 10 mm over one second. |
| Riff-Deck | Apply eight lift forces at the modeled hubs plus reaction torques, drag and motor lag. Read `assets/mass.csv`, `mechanical/rotors.json` and `assets/lift.csv`. Bound interpolation to tabulated inputs. | In a level, still-air fixture, 94.81 kg requires about 929.77 N total vertical force. Require a residual below 1% of weight and near-zero net moment. This is an estimate. |
| Packet | Model the sliding shutter and 50 g, 104 × 88 × 36 mm packet. After support clears, inherit the release velocity and solve contacts, gravity and drag. | With drag off and zero initial speed, 0.70 m of actual free fall takes about 0.378 s. Require agreement within two ticks. Measure from loss of support. |

**Evidence** • Record each mass, inertia tensor, contact coefficient and joint limit as measured, derived or assumed. Reconcile the 4,048.61 mm Riff-Deck span along the reference axes with the wider swept envelope at arbitrary yaw. Check collisions against all eight swept discs. Do not infer packet travel from aircraft telemetry alone.

## 06  Original audio and synchronization

**Creative brief** • Make one original 120 BPM, 4/4 piece in 30 bars. Introduce a soft mallet phrase for the puzzle, answer it with a wordless vocal for the paw and bring back its rhythm in the bass for the party. Reuse the last downbeat pattern in an eight-bar interactive loop. Keep narration close, warm and unhurried.

### Audio production

Discover the OpenAI audio tools actually exposed to the production session and verify each supported role, permission, cost and input format. Use the available OpenAI Sound tools first. Check the current voice catalog and speech workflow separately from music and ambiences. Cast an approved catalog voice for the script. Generate separate original instrumental, nonverbal sung texture, ambience and effects where supported. Check singing independently from speech.

Keep each original WAV, matching continuation data if supplied, source rate, model or tool ID and job receipt private. Recover pending work before submitting again. If a required role is unavailable, mark it blocked and use a clearly labeled timing track for review. Use original voices. Do not clone people, assume hidden models, silently switch providers or use MANIFEST.

### Native C++20 mix

Use a provider-neutral adapter and offline mock. Mix interleaved stereo float64 at 96 kHz. Band-limit oscillators, smooth gains, preallocate buffers and seed independent noise streams. In the audio callback, avoid locks, allocation and file access. Preserve native-rate originals.

| Layer | Drive it from the shared event timeline |
| --- | --- |
| World | Separate crowd murmur, air and room reflections. Use position, attenuation and occlusion for each emitter. Keep narration centered. |
| Mechanics | Map wheel speed and motor load to servo sound. Map contact impulse to impact level. Use simulated rotor speed for blade-pass sound and low-frequency energy for constrained speaker excursion. |
| Join | Export isolated voice, music, vocal, ambience and effects aligned to frame zero. Carry the same tempo and ambience into a 16 s loop. Crossfade aligned stems without doubling the master. |

### Clock and master

For frame `f`, samples `n = 0…1599` use `s = 1600f + n` and `t = s / 96000.0`. Use 64-bit indices. The master has 5,760,000 samples per channel. Drive light and audio cues from the same timestamps. Keep audio aligned to the frame timeline even when a shot is re-rendered. Use a band-limited converter for device rates.

Target -16 LUFS integrated for the narrated mix and -14 LUFS for music alone, within 1 LU. Limit decoded output to -1 dBTP or lower. Dither once with TPDF for 24-bit PCM. Retain float stems. Measure loudness and true peak, then listen for intelligibility, clicks, mono cancellation and loop seams.

## 07  Browser application and control

**Architecture** • Ship the film as encoded media. Run the interactive scene locally with WebGL 2, Web Audio and C++ compiled to WASM. Use JavaScript for media, accessibility, device input and XR sessions. Keep all rendering assets, the motion kernel and the physics solver available without a remote inference service.

### Reuse the BYOBOTS controls

Use `src/core.hpp`, `src/browser.cpp`, `web/core.wasm`, `assets/axes.json` and `assets/deck.json` in each product. Follow `scripts/wasm.sh` for the freestanding control build. Compile the new C++ simulation library for both native playback and WebAssembly. Pin the compiler and physics dependency and document their licenses. Export versioned state, event, input and reset functions with explicit buffer lengths.

| Profile | Inputs | Menu | Examples to test |
| --- | --- | --- | --- |
| 0 · Derby | 28 | 28 | wave, reach, spin, rink-step, slalom, toe-jam |
| 1 · FoxyBot | 32 | 65 | stand, paw, bow, trot, fan-wave, fan-bloom |
| 2 · Riff-Deck | 16 | 13 | hover, sweep, mat-hover, land |

The existing wrapper owns a single bot. Instantiate one module per product with `env.sin`, `env.cos` and `env.atan2`. Call `reset(profile)` on creation. Keep inactive products stopped. Treat world placement as a separate parent transform so each station can use its own origin.

### Input contract

Offer Stop, Manual and Patrol. Begin stopped. Map these to `arm(0)`, `arm(1)` and `arm(2)`. Require Manual before Patrol. In Manual, supply the full axis vector through `input(i, value)`, range -1 to +1. Refresh `beat()` every 100 ms during valid control. Call `step(1.0/120.0)` each tick and read `value(i)`. Indices 0–5 are the reference pose, 6 the mode, 10 onward the outputs and 42 onward the drive channels.

Populate the menu from the correct profile. Sample the stored frames at their own fps using elapsed simulation ticks. Cancel the pattern immediately on manual input. Zero every axis on release. Call `arm(0)` on invalid vectors, stale input, pause, focus loss or controller loss. Clear the wrapper’s input buffer on each mode change.

**Test** • In the absence of a heartbeat the core must be stopped after 49 ticks at 120 Hz. Also check elapsed wall time before resuming a suspended tab. Interrupt a maneuver, switch stations and confirm no old inputs carry over. Disable pairing, hardware, radio and remote command paths in this pitch.

**Comparison** • Feed identical timestamped inputs and seeds to native and WASM builds. Compare mode and event order exactly. For a 10 s reference run, target differences below 1 mm and 0.1 degree in the BYOBOTS reference pose. Report solver drift separately.

## 08  The handoff and virtual reality

**Continuity target** • The visitor’s first action should feel like reaching into the last shot. Keep an accessible Start control on the opening frame. On activation, unlock audio and play inline with captions available. If autoplay is blocked, preserve the poster and offer Play. Always expose Skip to demo.

| State | Entry and exit requirements |
| --- | --- |
| Prepare | Load the poster and film first. While it plays, verify assets, instantiate WASM, decode the loop and warm the first scene offscreen. Let film playback continue independently of shader compilation. |
| Match | Export `handoff.json` from the final shot. Include version, scene hash, tick, camera position and quaternion, vertical FOV, aspect, focus, exposure, object transforms, velocities, joint states, contact state, seed and loop phase. |
| Transfer | Match film frame 3599 to a pre-rendered live frame. For the stationary end pose, validate the boundary at tick 7200. Use `requestVideoFrameCallback` media time when available, with a `currentTime` fallback. Schedule the loop against the Web Audio clock and verify decoded encoder padding. Keep the video visible until a live frame has drawn. Swap layers once and unlock input. |
| Explore | Highlight the cube and reveal three station choices. Continue the same musical bar. A skip loads the same snapshot and aligned music entry. A replay stops inputs and audio sources, clears session state and returns to the film. |
| Recover | If assets are late, hold the matched still with progress and Retry. If video fails, offer the demo directly. If WASM or graphics fail, keep a playable film and explain the limitation. Never show an unresponsive simulation. |

**Measure the join** • At 1920 × 1080 compare the four tabletop corners, Derby’s eye centers and cube corners. Require at most 3 px reprojection error per point, less than 5% mean luminance change on fixed midtone patches, no blank frame and no audible double beat. Check normal play, early skip, late skip and seek.

### Enter and exit XR

Offer Enter VR from a supported secure context after `isSessionSupported('immersive-vr')`. Request the session directly from the user gesture. Use floor-relative space when available and support seated recentering. Render stereo from the tracked headset pose. Keep the viewer’s head independent of the film camera.

Provide controller rays, select, grip, teleport, 30-degree snap turns, a reachable Stop and a return to the plaza. Show FPV on a monitor in VR. Offer mouse, keyboard and touch equivalents. Use arrows to move, Enter to select, Space to stop, and large labeled controls on touchscreens. On denial, disconnection or session end, stop commands and resume the same station in flat mode.

## 09  Three playable demonstrations

**Common controls** • Give each station a guided task, a free exploration mode, a labeled manual panel, a maneuver library, inspection, Stop and Reset. A visible result must follow every action. Make the same tasks reachable from a touchscreen, keyboard or headset without requiring a camera or microphone.

### Derby  /  Build the answer

Select the cube to reveal six rows of seven cells. Use `Derby/assets/math.wasm` and `exercise(118)`. Read the low byte, next byte and third byte as 6, 7 and 42. A choice of 40 leaves two cells pulsing. Choosing 42 completes the pattern and triggers `rink-step`. Allow a retry without losing the arrangement.

In free mode, let visitors steer, reach, grip a virtual block and release it on the table. Show wheel and gripper state beside the rig. Check all 121 operand pairs from 2 through 12 and verify that the guided answer is calculated from the module.

### FoxyBot  /  Meet a paw

Choose Stand, then Paw. Keep three paws planted and lift only the fourth. Animate a center-of-mass shift, lift and wait for a target. In desktop mode, activate a hand target. In XR, position a controller proxy within the reach volume. A contact event triggers a soft tap, a short tail wag and a return to stance.

Withdraw the target and check that FoxyBot lowers its paw without stretching or snapping. Offer Trot on a short marked route. Display support contacts and joint limits on request. Never use the headset camera to recognize a real visitor.

### Riff-Deck  /  Cue the party

Let visitors solo the instrumental, switch to the on-board camera and inspect all eight rotors. Keep the virtual pad empty. With the craft stopped on the ground, issue and verify a synthetic local QR ticket. Offer a built-in example so camera capture and personal data are unnecessary.

Enter Manual and select `mat-hover`. After the pattern, enforce the guards in `web/field.js` against both the reference and solved poses. Hold within 0.30 m of the origin, altitude 0.40–1.00 m, absolute pitch and roll at most 0.04 rad and neutral non-camera inputs within 0.001 for at least 850 ms. Require a clear mat, an unspent matching ticket less than five minutes old and explicit confirmation.

Allow exactly one bottom release while hovering. Follow the 155 mm shutter travel, packet and impact from a side or underside camera. Block stale, duplicate and mismatched tickets, drift and occupied zones. Stop clears pending release. Show the result, land and reset. Never log a scannable code.

**Completion** • After any trial, offer the other two stations and Replay film. Keep completion flags in session memory. Remove them on full reset.

## 10  Build and delivery

**Order of work** • Complete one end-to-end prototype first. Test a low-resolution end shot, one real WASM action and audio continuity. Next complete all three trials with simple geometry. Approve lighting and physics, render the full film, then measure the integrated build on target devices.

### Package targets

| Artifact | Contents and constraints |
| --- | --- |
| `BYOBOTS.html` | Portable, standalone edition. Embed local CSS, scripts, WASM, scene data, fonts, captions and 1080p60 video. Decode embedded bytes to typed arrays and Blob URLs. Play offline with no fetch, CDN or runtime installation. Target 100 MiB or less, including encoding overhead. |
| `web/index.html` | Hosted HTTPS edition with versioned assets, progressive MP4, byte-range support and correct MIME types including `application/wasm`. Stream WASM with a buffered fallback. Prioritize poster, film and first interactive station. Load the other meshes on demand. |
| `film/` | Deliver a 3840 × 2160, 60 fps master in FFV1 with PCM or a ProRes 4444 MOV with PCM. Supply an H.264 MP4 with AAC, fast start and WebVTT captions. Check actual decoded frame and sample alignment after codec delay. |
| `audio/` | Preserve the stereo 24-bit WAV master, aligned float stems, loop, cue sheet and measured report. Store restricted source takes separately. Export only cleared assets for the public build. |
| `source.zip` | Deliver editable C++20, CMake, Unreal module and build files, permitted Blender scenes, export scripts, web source, pinned dependencies, licenses, mock provider and tests. List how to reacquire restricted assets. Never include credentials, private voice data or machine-specific paths. |

### Performance targets

Profile one documented configuration per device class. Target 60 fps on desktop, 30 fps on mobile and the selected headset’s native refresh. At 72 Hz budget 13.89 ms per frame, at 90 Hz 11.11 ms. Test a 60-second run per station and record p95 frame time, dropped frames, memory and load time. Report failures separately.

Reduce shadows, particles, texture size, crowd detail and resolution in that order. Preserve the simulation timestep, readable labels and comfortable stereo rendering. Stop catch-up after eight steps per display frame, pause safely on sustained backlog and resynchronize on explicit resume.

**Handoff package** • Include a short operator guide, supported devices, startup steps, controls, recovery, exact build and test commands and known limitations. Test extracted copies in clean directories. Record Windows x64 and macOS ARM64 independently, with untested targets clearly labeled.

## 11  Acceptance and publication

**Release rule** • Publish a demonstration only after the relevant checks pass. Track the status of each item as pass, fail, blocked or untested. Record sanitized evidence and the tested build identifier. These boxes describe future work.

- [ ] **Brand and story.** Confirm spelling, maker’s mark, eight rotors and all three character silhouettes. A muted viewing still communicates each use. Verify captions and audio description or an equivalent descriptive transcript.
- [ ] **Motion.** Match 28 / 32 / 16 input counts and 28 / 65 / 13 menu counts. Replay every menu entry, interrupt each with Stop and reject stale input. Compare native and WASM trajectories on the same fixture.
- [ ] **Physics.** Check wheel slip, three-paw support, static hover, hatch clearance, packet timing and collision recovery. Inspect slow-motion footage for sliding, clipping, floating parts and sudden pose changes.
- [ ] **Audio and video.** Verify 3,600 frames, 5,760,000 master samples per channel, true peak, timing and caption sync. Check for corrupt frames, nonfinite samples and unintended silence. Listen on headphones and speakers.
- [ ] **Web.** Test a downloaded offline copy with networking disabled, a cold HTTPS load and a throttled load. Exercise Chrome, Firefox, Safari and a mobile browser. Confirm keyboard focus, reduced motion, mute, replay, reset and skip.
- [ ] **VR.** Test on a physical headset. Confirm stereo scale, controller reach, seated use, comfort turning, denied permissions and session exit. An emulator alone cannot establish headset readiness.
- [ ] **Privacy.** Use fictional characters and synthetic examples. Exclude personal identifiers, faces of real individuals, voice references, contact details, tracking, account records, raw tickets, station records, keys and private URLs. Review visible text, frames, metadata, archives and network logs before any public release.

### Reference shelf

**Project files** • Start at the BYOBOTS root. Compare `Derby/scripts/pack.py`, each product’s `docs/Maneuvers.csv`, `Derby/assets/math.wat`, `Riff-Deck/web/field.js`, `Riff-Deck/verification/hover.json` and `Riff-Deck/verification/hatch.json`. Keep the Riff-Deck R3 airframe estimates separate from measurements.

**Build evidence** • Save the test configuration, commands, seeds, dependency versions, asset checksums and any deviations in a sanitized QA report. Provide before-and-after frames for the transition and an input replay for each station.

**Desktop** • [Blender glTF export](https://docs.blender.org/manual/en/latest/addons/scene_gltf2.html) · [MetaHuman assembly](https://dev.epicgames.com/documentation/en-us/metahuman/assembly) · [Unreal render queue C++](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/Plugins/MovieRenderPipelineEditor/UMoviePipelineQueueSubsystem) · [Path tracing](https://dev.epicgames.com/documentation/en-us/unreal-engine/path-tracer-in-unreal-engine) · [Loudness and true peak](https://www.itu.int/rec/R-REC-BS.1770)

**Browser** • [Autoplay](https://developer.mozilla.org/en-US/docs/Web/Media/Guides/Autoplay) · [Video frame callbacks](https://developer.mozilla.org/en-US/docs/Web/API/HTMLVideoElement/requestVideoFrameCallback) · [WASM streaming](https://developer.mozilla.org/en-US/docs/WebAssembly/Reference/JavaScript_interface/instantiateStreaming_static) · [XR sessions](https://developer.mozilla.org/en-US/docs/Web/API/XRSystem/requestSession) · [XR permissions](https://developer.mozilla.org/en-US/docs/Web/API/WebXR_Device_API/Permissions_and_security)
