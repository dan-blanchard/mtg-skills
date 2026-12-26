# Max speed is counted, and a kill spell had its target (2026-12-26)

**Max speed.** "Max speed" asks whether your speed is 4 (CR 702.178a, 702.179e). It was read as three own
turns with a loss of the opponent's after THIS card came, each turn by itself (`turn_counts`): about half of what
the logs show or less. Three things were missing: another engine out first, the turn of the last rise itself, and that a
deck that dealt damage last turn deals it again. It is counted now: over Aetherdrift's logged limited games, the
share of own turns at speed 4 beside a copy, by the own turn the copy came and the own turn that asks, as that
turn begins and as it ends (`data/max_speed.json`; how: `docs/dev/methods/max-speed-by-turn.md`). The table
is apart for a creature still out, a creature gone, a land and any other permanent, because they differ: a
deck whose creature died is behind. `gates._at_max_speed` reads it for every family, and the line says which
moment it asks (`gates._finds_your_speed`):

- an upkeep, a draw step, an attack: as the turn begins (for the speed rises by the damage of that very combat);
- an end step, an ability its player uses, a cast, an arrival: as the turn ends;
- a static that holds in both players' turns: between the two;
- an ability used from the graveyard: beside copies that are gone, as the turn ends.

A sealed set nobody logged, Brawl and Commander read the same table, stated there (row `R2E.speed.j2`; on
limited the row is no error any more). Hand figure, before, after, on limited's board: Leonin Surveyor .31 cards a
seen copy, .11, .31; Walking Sarcophagus .82 points, .24, .72; Gas Guzzler under .53 cards, .14, .43; Aether
Syphon 1.15 cards milled to 2.54. The five Surveyors stand a little above their logged uses (.22 a copy, all
five together): the speed is right (.65 of the copies gone, .58 to .71 counted), but only .67 of the players who
could use one did.

### BEFORE ANYTHING READS THIS NUMBER

The table was counted by its builder alone. Its method was checked on a logged trigger (Risen Necroregent's end step: .81 of
the turns the count puts at speed 4, .010 of the others) and on two halves of the games (.01 to .03 apart). Whoever reviews
derives a cell of it again from the replay files, with a program of their own, before the merge.

### The other points

**A kill spell's own casts had what they were cast at.** A spell with no legal target cannot be cast (CR 601.2c).
Where the board reads a removal spell's own counted casts (`own_casts`), its number took the chance of an attacker, a blocker, a
flier or a big creature off them a second time: Ride Down took .16 of a creature with .609 casts.
`own_casts.had_its_target` says of a link whether each of those casts had its target, `impact` marks it
(`DeathLink.cast_at`), and `impact.had_its_object` answers for it as it does for a counted line: what is left is
whether the spell takes that creature (.915 of a removal's casts, times the share its damage is enough for).

| card | casts | hand | before | after |
|---|---|---|---|---|
| Ride Down | .609 | .55 | .16 | .56 |
| Fowl Strike | .262 | .24 | .11 | .24 |
| Kill Shot | .586 | .54 | .41 | .54 |
| Helicarrier Strike | .721 | .60 | .46 | .60 |
| Focus Fire | .750 | .69 | .52 | .69 |
| Razor Rings | .740 | .66 | .50 | .66 |
| Smite the Monstrous | .558 | .51 | .44 | .51 |
| Osseous Exhale | .716 | .65 | .49 | .65 |
| You Cannot Pass! | .496 | .45 | .15 | .45 |

Forty-two spells move on limited, none above its casts. The same holds of a spell that takes no creature ("destroy target
artifact": Skycrash .19 to .49 of .486). NOT where the casts do not say it: a mode of several, creatures beside other kinds of target
(Broken Wings stays .275 fliers, .205 artifacts and .174 enchantments of .665 casts), "any target", "up to
one", the second of two targets, a target chosen after the cast ("when you do", CR 603.12), a card of
several objects whose casts are shared out, and what a spell would take of your OWN.

**A look that splits two piles is its casting's.** Faerie Snoop looks at two cards as it is turned face up, one to the hand and one
to the graveyard. `mill._piles` handed that link out with no option of a choice, so the line counted on the
face-up casts too: .87 cards milled for .43 logged uses, .43 now. Every family's links were asked of every
card with a choice: no other leaves the option out. (The wants, supplies and waits, `wants.py` and `waits.py`,
have no place for one: no number adds them.)

**What a line is paid with is no purchase** (`prices.bought_by_its_count`) has its test: Bound by Moonsilver
and Embereth Veteran.
