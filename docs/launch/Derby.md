# Derby • First turn on the rink

[Launch library](README.md) / [Download the console](../../Derby/Console.html) / [Install](Installation.md)

![Derby takes the lead while FoxyBot waits for the answer](art/06-your-turn.jpg)

**Goal** — See how a weight shift and a wheel command make different parts of the same dance. The one-metre skating android has 28 controls, 28 routines, eight wheels and two legs. This is a simulated movement study.

## Play a phrase

1. Open Derby's own file. Select **Body** and drag until both boots and their front and rear axles are visible. Pick **Manual → Sticks → Two-step**. Watch the alternating knee lift. The longer menu calls this **Rink two-step**.
2. Select **Slalom**. Count the changes of direction. With **Maneuvers**, search `toe-jam` and tap **Toe jam**. A new button replaces the active phrase. Return to **Neutral** on the Sticks tab.
3. Open **Axes**. Raise **Left knee lift** a small amount, add **Left skate yaw**, then center each value. Compare with the right side. Explicit foot controls take precedence over automatic cruise stride.
4. Choose **Rear**. Turn on **Axle override** and change **Left front axle** only. Compare the monitor with the other three truck commands. **Center all axes** before returning to assisted stride. Use **Stop** to surrender control.

**Why this works** — Stride and knee shape the pose. A truck slider changes a wheel command. Combining them lets an animator separate a pose problem from a rolling problem. The software does not validate a self-balancing gait.

## Check the model

| View | What to look for | Why |
| --- | --- | --- |
| [Sheet](../../Derby/design/Character.jpg) | Two cyan eyes, orange crown stripe and two antennas | Match costume art to the correct hero. |
| [Rear](../../Derby/design/Rear.jpg) | Two trucks on each boot and two wheels on each truck | Catch reversed or hidden axles before rigging. |
| [GPU bay](../../Derby/design/Compute.jpg) | Vertical 323 × 140 × 56 mm reserve | Sketch cable access before selecting a card variant. |
| [Actual phone layout](../../Derby/design/Mobile.jpg) | Two pads, gain and action strip | Compare the installed UI with the story drawings. |

If a skate does not respond, check Manual, Axle override and any remaining leg sliders. With a runaway pattern use Stop. Use the [28 routine previews](Motions.md#derby), [axis map](Axes.md#derby) and [workshop sequence](Assembly.md#derby) for the next exercise.
