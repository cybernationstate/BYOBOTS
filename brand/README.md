# BYOBOTS™ · Build Your Own Bots

![BYOBOTS wordmark](BYOBOTS.svg)

Use **BYOBOTS** as one uppercase word and **Build Your Own Bots** as its expansion. Derby, FoxyBot and Riff-Deck keep their product names. BotCoin and BotChain identify the wallet currency and test network.

[BYOBOTS.svg](BYOBOTS.svg) is the primary signature. Its visor echoes the eyes and orange stripe on the Cyber Nation State, Incorporated crest. Keep the full signature on the repository landing page. In compact controls, use the shorter mark beside the product identity. Retain the maker’s crest and character markings on the models.

| Surface | Accent | Reference |
| --- | --- | --- |
| Project and Derby | Cyan `#42EBF6` | [Derby](../Derby/design/Mobile.jpg) |
| FoxyBot | Amber `#FFB671` | [FoxyBot](../FoxyBot/design/Mobile.jpg) |
| Riff-Deck | Violet `#C697FF` | [Riff-Deck](../Riff-Deck/docs/phone.png) |

The controls use a dark background and reserve red for Stop. Keep the symbol, eyes and letters together. The compact SVG inherits the console color through `currentColor`. Each product contains its own copy so its console builds offline.

After editing the master, run `python3 brand/sync.py` from the repository root. Rebuild each console with `python3 <product>/scripts/pack.py` using the dependencies in its build guide. Run `python3 brand/sync.py --check` and `python3 .github/scripts/check_brand.py` before publishing.
