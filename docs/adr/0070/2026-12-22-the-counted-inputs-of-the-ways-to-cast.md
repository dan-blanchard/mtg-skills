# The counted inputs of the ways to cast (slice ways-inputs, W-A)

A card can be cast in more than one way (a cost reduction, convoke or delve, a kicker or
offspring). This slice counts what a later slice needs to price those ways, and nothing
more: **no number, registry row or readout reads the file, and no figure moves.**

`data/ways_to_cast.json` (read by `links/ways_inputs.py`, which only opens it) is written by
a saved script outside the repo from 17Lands limited replays of every set but STX. COUNTS
ONLY: no game result is read. Each table's unit and population are in its `meta.tables`:

- by own turn: lands in play, your creatures, your artifacts (with and without artifact
  lands), your graveyard's cards (and its instants and sorceries), and per set the share with
  an artifact, enchantment or token (bargain);
- `off_colour`: per card with a kicker of another colour, the turns with its own lands that
  also have the extra lands AND the kicker's colour, counted jointly;
- `use_rate`: of the casts on which an extra mana cost could be paid (lands in play), the
  share that paid it, instants and sorceries by own turn (creatures as a control);
- `left_over`: the lands not spent on the turn's other casts, for casts of cards with no
  extra cost.

Two readings for whoever takes it up:

- **On instants and sorceries the lands rule reads high.** A cheap spell is mostly cast with
  what is left, so the bigger way is paid about half as often as its mana is in play (about a
  quarter on turn 4, about six in ten by turn 10). On kicked creatures the share is far higher,
  and over all casts the rule alone is already a little low there, so creatures get no factor.
- **A card listed twice in one turn is as many casts as copies left the hand** (G491): the listed
  count, or the hand before plus drawn and tutored, less discarded, less the hand after, whichever
  is smaller, and never below one. Of the doubled listings one copy left in 54.1% (one cast written
  twice, or a recast from the graveyard), two in 40.4% (two real casts) and none in 5.6%; of single
  listings two copies left in 0.0%. It holds in every table of the casts and for the instants and
  sorceries the graveyard takes.
- **A delved or convoked spell's `mana spent` is its PRINTED mana.** A Treasure Cruise on five
  lands shows 7.8 mana spent. No table here can say what such a cast really paid: a later check of
  convoke or delve uses casts and turns, never mana spent.

### BEFORE ANYTHING READS THIS NUMBER

It is no number yet. Read HIGH: `use_rate` on turns 1 to 3 takes turn 4's figure (no cell there
holds 2,000 casts); a turn's mana spent can hold another mana sink, which counts as a paid way (a
Clue's cost beside a cheap spell, most in MKM). Read LOW: `left_over` for a spell cast with mana
another card made. Read NOTHING: an `off_colour` turn with under 2,000 turns behind it (written 0);
Brawl and Commander (not counted).
