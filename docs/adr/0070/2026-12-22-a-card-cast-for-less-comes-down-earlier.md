## Amendment, 2026-12-22: a card cast for less comes down earlier

Slice W-B of the ways to cast (the owner's decision 167; the coordinator's G442 (3), G465, G472,
G475). A card whose own cost a count cuts was read at its printed mana value. On each own turn it is
now a card of the mana it asks for THAT turn, cast as often as a card of that mana value is then.

### The rule (`links/ways.py`)
`h(t) = sum of P(k | t) x max(h_(p - k)(t), h_p(t))`, `h_m(t)` the chance that a copy of mana value
`m` not cast yet is cast on `t` (the board's arrival rows). One way a card, so nothing is split: every
family is read on a board whose arrival is the card's own (`AsCast`), set once by `as_cast` in the
registry's row and readout, in `impact.impact`, `impact.bodies`, `cost_impact.mana_saved`,
`learned.learned_lines` and `plan_value`'s own copy. The flash ambush and trick numbers scale limited's
events by the card's casts over its printed ones.

A second cast's tricks scale by the second cast's own casts, on limited as on Brawl: it comes later
and less often. That moves 24 flashback and rebound cards with no cut of their own down on limited
(Bulk Up's creatures kept .2014 to .1709).

| what counts | rule | what it pays |
|---|---|---|
| convoke: your creatures | CR 702.51a | generic, and a coloured mana by a creature of its colour: no floor |
| delve: your graveyard's cards | CR 702.66a | generic alone |
| improvise: your nonland artifacts | CR 702.126a | generic alone |
| affinity for artifacts, for creatures | CR 702.41a | generic alone (CR 118.7a) |
| a printed "costs {1} less for each ..." a board counts | CR 118.7a | generic alone |

Limited's counts are `data/ways_to_cast.json`'s. On Brawl and Commander: creatures the board's own
spread, artifacts its own mean with limited's spread, graveyards limited's by own turn, all carried.

### Nothing counted twice
- the deck's curve cap (`costs.cast_costs`) is the DECK's score, read by no number here (Treasure Cruise);
- the mana saved (`cost_impact.own_cut`): only on the casts whose printed mana was there, `L(p, t)`
  over the chance of the mana asked (Tolarian Terror 1.006 to 0.649 mana);
- a sweep's own cast turn no longer takes the creatures off (Blasphemous Act, asked at 9);
- a board already read is returned as it is, so the registry's removal figure is `impact`'s own.

### The registry
Kind N8e, "read on its earlier casts": no longer OWED. Every line but a counterspell's is read on them. Emerge, affinity for another kind and a sum
(Ghalta) stay N8, OWED "the earlier cast".

### Left out
Emerge, evoke, blitz (W-D); kicker and kin (W-C); affinity for a subtype (Polliwallop's Frogs), a cut
with no board count: backlog.

### BEFORE ANYTHING READS THIS NUMBER
- HIGH: creatures tapped and graveyard cards spent are free here; a card of 7 or more reads rows such
  cards fill themselves (the design's check, (4)); a count known by its mean alone under a cap (Drag to
  the Underworld's devotion, 2.67 on turn 6, reads the full {2} off every time; The Great Henge);
  convoke's tapped creatures are not hit by Calamity of Cinders ("each untapped creature"), so its loss
  on your side is high.
- LOW: the token and artifact creatures of an average Brawl deck (its noncreature artifacts alone);
  graveyards on Brawl and Commander (limited's); a deck built for the cut is fit, not strength; a
  counterspell (Metallic Rebuke, Artistic Refusal) does not move on limited (that number reads no
  arrival) and stays unsized elsewhere as a cost-feature card; X paid by delve or convoke (Empty the
  Pits does not move); domain counted as the colours of the card's identity (Leyline Binding 1,
  Yavimaya Sojourner 1); the opponents' creatures are those at the end of your last turn (Blasphemous
  Act 0.594 casts, 0.602 with this turn's).
- NOTHING: a cut held for a condition, on the back face, or by a count no board carries.
- The rule itself is STATED, not measured: a figure read on the card's own arrival is no better than
  stated ("unrecorded" stays).

### Merged (DATE)
Census of every card against `0af690c6d` (`slice-kit census --all`), values that differ (cells /
cards), limited, Brawl, Commander: removal 181/53, 163/53, 163/53; creature body 140/134 on each;
boosts 54/29, 54/29, 56/30; card draw 42/42 on each; cost changes 299/250 on each (words alone
besides the saving); arrivals 8/6 on each; life 16/14 on each; protection 36/9, 40/9, 40/9; second
cast 65/25, 1/1, 1/1; flash ambush 9/5 on each; effect events 7/7 on each; mana 10/5 on each; mill
3/3 on each; counterspells 4/4 on limited alone (status); taps 9/5 on Brawl and Commander. No
number is gained or lost.
