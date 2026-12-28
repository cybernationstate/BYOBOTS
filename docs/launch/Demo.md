# From last frame to live controls

[Launch library](README.md) / Interactive direction / [Shoot board 06](Storyboard.md#06-room-for-one-more)

![The three platforms in the final shot](art/06-your-turn.jpg)

**Future web build.** The current products already have three separate working [offline consoles](Installation.md). The integrated party, HTML player, seamless cut and optional immersive room are the task for the next session. A poster should never be able to send a command to a physical robot.

## Keep the hand in the same place

1. Author the final 48 frames against the live web camera. Export its vertical field of view, transform, lens shift, exposure, viewport and projected platform centers at frame 5759. Use consistent card order. The left cyan disc belongs to Derby, the amber center to FoxyBot, and the violet right to Riff-Deck. Keep the lower band clear for HTML labels.
2. Start on an accessible HTML poster with **Play with sound**, **Skip to simulators**, **Captions** and **Reduced motion**. A real gesture starts media and unlocks sound. Provide a muted start. Do not force fullscreen, camera, microphone, location, wallet, Bluetooth, network access or XR.
3. Preload a small versioned manifest, low-detail geometry and one controller during playback. Keep an accessible 2D chooser available immediately. Cache only approved public files. A network miss never blocks the skip button. Do not include wallet files, radio directories, private pairing fragments, neural weights, or unreleased crowd assets in the landing pages.
4. Between 92 and 96 s prepare the WebGL view behind the video. Render one complete frame before revealing it. At the last displayed frame freeze the same pose and crossfade for 12 display frames if motion is allowed. If initialization is late keep a local still with **Retry** and three working simulator links. Cut once, even when seeking, replaying or skipping. Focus the first accessible choice on user-requested skip and announce “Choose a simulator” on natural end.
5. A real selection replaces the viewer's paper plane with a live action and matching goal. The simulation starts still, in Manual after explicit entry. Keep Stop and Back visible. Back returns to the same highlighted platform and resets the previous instance. Replay destroys active sessions before seeking to frame zero.

## Three trials and a shared desk

| Portal | First task | What the visitor learns | Pass condition for this build |
| --- | --- | --- | --- |
| Derby | Choose Two-step. Switch to Rear and use Slalom. Try one knee in Axes after Neutral. | Rhythm comes from individual leg and truck controls. | Log a pattern start, one user axis and a stopped frame. Judge the input, never a person's ability to dance. |
| FoxyBot | Switch to Rear, play Fan wave, then enable Pose lock and adjust Tail 5 trim. | The nine tails have a carrier and separate pivots. | Highlight the central root at index 27, show the trim returning to zero. Count four paws in the silhouette. |
| Riff-Deck | At rest issue a local test ticket and load its saved image. In Manual select Hover over mat, confirm the simulated area and open the bottom hatch once. Then land. | See how a simulated claim, position and clearance interact. | Show only the 50 g packet. A second use must fail. Offer an animated hint when the ticket expires. |
| Listening desk | Two temporary simulated receivers repeat the paper-plane message and show the receipt. | Explain the radio-first route and the effect of a missing receipt. | Use fixtures, with a persistent simulation label. No keys, account, real message or financial transaction. Link to the Linux setup guide outside the trial. |

Each trial takes as long as the visitor needs. Give a keyboard-only route, full text for sound cues and a sampled walkthrough for reduced motion. Make completion feedback available as text. Do not infer physical readiness from a passing trial.

## Controller handoff for the implementer

- Reuse the matching product's `web/core.wasm`, `web/console.js`, `web/scene.js` and `assets/axes.json`. Start with separate isolated product pages or a same-origin sandbox with message types restricted to ready, progress, stop and return. Reuse the product's actual bindings. Keep the three game states independent. Do not replace controller behavior with a scrubbed video.
- For the hosted build serve exact MIME types, including `application/wasm`. Try [streaming instantiation](https://developer.mozilla.org/en-US/docs/WebAssembly/Reference/JavaScript_interface/instantiateStreaming_static) with an array-buffer fallback and a visible failure message. For an offline preview retain each already packed `Console.html`. Browser security policies may prevent fetched modules from a local file URL.
- Drive deterministic simulation ticks from a bounded accumulator. Render from interpolated snapshots, independently of video frame delivery. Read clip rates from the deck rather than assuming 60 Hz. Clamp normalized inputs to [−1,1]. Reject non-finite values and wrong product axis counts. A 400 ms control timeout is a last line of defense. On blur, visibility loss, pointer cancellation, XR exit or navigation, request Stop immediately, clear input and discard elapsed background time. Require deliberate re-entry.
- Keep pointer hit regions in normalized viewport coordinates with letterboxing removed. Aim for 48 CSS px controls, visible focus, readable contrast, captions with speaker names and a motion-free path. Never signal device state by color alone. In portrait, stack three real buttons beneath a smaller crop. Do not crop a selectable platform without an equivalent button.
- Optional [WebXR](https://developer.mozilla.org/en-US/docs/Web/API/WebXR_Device_API) runs only after a support check and **Enter VR** gesture over HTTPS. Use a stationary seat by the rail, a 1 m reference cube and controller or gaze selection with confirmation. Keep the horizon level. Offer snap turns, seated height, teleport and an immediate exit. Do not move the viewer with the drone. If permission is denied, keep all three touch trials available.

## Performance and failover contract

| Case | Required behavior |
| --- | --- |
| Desktop, phone and tablet | Check 16:9, 4:3 and 390 × 844. Aim for 60 fps desktop, 30 fps mobile, native headset refresh. Reduce particles, reflective passes and texture sizes before dropping controls. Record p95 frame time and the tested device. |
| Web delivery | Start with a sub-500 KiB poster and an initial UI under 2 MiB excluding video. Load one product on demand. Serve a captioned H.264/AAC MP4 with range support and optionally a second approved format. Keep the downloadable self-contained consoles independent. |
| Match cut | Overlay the final film frame and the first live frame at 50% opacity. Platform centers must lie within 2% of viewport width. No extra audio tail, white flash, focus trap or double button activation. |
| Interruptions | Try skip at 0, 52 and 95.9 s, scrub backward, background the tab, deny audio, fail a module load, remove the network and lose a WebGL context. Recovery always reaches a named choice or a retry control. |
| Completion | Exercise each goal twice and two switches between products. Confirm stale inputs, claim tickets and previous action labels never transfer. Capture the browser console, frame timings, screen-reader order and a clean-network audit. |

Deliver source, pinned tools, local server instructions, approved media and captions, offline fallback, asset rights record and device results with the future build. The repository's existing [offline applications](../../README.md#run-offline) remain the immediate hands-on option.
