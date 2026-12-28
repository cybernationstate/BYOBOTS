# FoxyBot • Nine tails, one wave

[Launch library](README.md) / [Download the console](../../FoxyBot/Console.html) / [Install](Installation.md)

![The red panda arrives on four paws and fans its tails](art/05-release.jpg)

**Goal** — Make one tail move without confusing it with an entire fan sweep. FoxyBot is the copper-and-cream red panda with 32 axes and 65 menu choices. The Shiba in the invitation story is a visiting character.

## Read the pose from behind

1. Pick **Manual → Rear**. Count four tail bases on either side of the central one. In **Sticks** play **Fan wave**. In the complete menu that shortcut is **Bamboo wave**, ID `fan-wave`.
2. Open **Maneuvers** and search `fan-bloom`. Tap **Nine-tail bloom**. Compare the spreading action with the traveling wave. End the pattern before trying a single root.
3. In **Axes**, center all values. Enable **Pose lock** so travel does not drive the automatic leg cycle. Move **Tail 5 trim** a little and return it to zero. Its zero-based index is 27. Try **Fan sweep** and **Fan lift** separately to move the whole fan.
4. Compare one front hip, thigh and knee with the rear leg on that side. Release Pose lock, center all axes and try **Trot** from Sticks. Return to **Body** and press **Stop**.

**Why this works** — The common fan carries all nine plumes. Root trims layer individual expression on top. The rear view makes a mirrored tail index obvious. The first trim is at the viewer's left when looking from behind.

## Check the model

| View | Check | Benefit |
| --- | --- | --- |
| [Character](../../FoxyBot/design/Character.jpg) | Four short legs, cream ear rims, dark markings and a rust crest | Prevent extra limbs or a canine silhouette in production. |
| [Rear fan](../../FoxyBot/design/Rear.jpg) | Central fifth root, 19° between neighboring neutral roots | Identify offsets, duplicate tails and interference. |
| [GPU bay](../../FoxyBot/design/Compute.jpg) | Horizontal compute envelope | Reserve lead and service space before any housing prototype. |
| [Phone](../../FoxyBot/design/Mobile.jpg) | Body, Rear and stick controls | Match the actual menu to the rehearsal. |

If all plumes move while testing one, return the common sweep and lift to zero. If walking resumes during a pose, cancel the active routine and confirm Pose lock. The [motion list](Motions.md#foxybot) includes two pairs of duplicate poses retained for menu compatibility. See [axis map](Axes.md#foxybot) and [assembly](Assembly.md#foxybot).
