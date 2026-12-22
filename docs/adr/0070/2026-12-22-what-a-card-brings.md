## Amendment, 2026-12-22: what a card brings: its first bearer, a token's own text

An Equipment that makes the creature it is first attached to, and a token that changes a
creature by its own text (an Equipment token, a Role, a Mutagen), get a boost figure. Quick
pass, rows B4.1 to B4.4 of `data/quick_pass.json`; nothing the tuner reads moves.

### The owner's decisions it builds
29, 30 and 32 (band differences, a keyword's printed figure, a fresh average creature), 74 and
75 (quick readings, marked), 146 (the road to 90% on limited), G434.

### The facts (`BoostLink`)
| fact | what the tree says | rule |
|---|---|---|
| `first_bearer` | the printed size of the creature the same ability makes before it attaches the card: a 0/0 Germ, a 1/1 Hero, a 2/2 Rebel, an Army's N counters, a face-down 2/2 | CR 702.92a, 702.182a, 702.163a, 701.47a, 708.2a |
| `token`, its `power` / `toughness` / `keywords` | an Equipment token's one static on phase's `Token` node; a Role's or a Mutagen's by its row of `data/rule_tokens.json` | CR 111.10j to r, 111.10v |
| `token_equip`, `token_attached` | an Equipment token's equip cost; whether its maker attaches it | CR 301.5 |

`token_unread` stays true on every token's link: it is no static of the card's, so the
protection grants and every other reader of the card's own statics leave it as before.

### The readings
- B4.1: the Equipment's rents over its turns out: while its first bearer stays (the two
  stays independent), the better of the printed size's band step and your average
  creature's; then your average creature, as every Equipment. No first equip is asked.
  A first creature you must pay for (Elven Bow, Valkyrie's Sword) is not counted: a plain
  Equipment with its first equip asked, marked B4.1 and low (ruling G452).
- B4.2: the same from the maker's use, over a token's stay; on the maker itself while it stays
  where the token is attached to it (U.S.Agent, John Walker).
- B4.3: an Aura's stock from the maker's use, on the creature it is attached to.
- B4.4: one +1/+1 counter a turn after the token is made, times the measured share of Clues
  cracked (0.70, carried).

### The census
`slice-kit census`, played pool, `559d34ca4` against the head: `boosts` alone moves, 69
cards. 106220 cells compared, 485 differ.

| board | cells | differ | cards | gained | lost | status changed | word changed |
|---|---|---|---|---|---|---|---|
| limited | 4999 | 162 | 69 | 103 | 0 | 1 | 112 |
| brawl | 4998 | 161 | 69 | 102 | 0 | 1 | 111 |
| commander | 4999 | 162 | 69 | 103 | 0 | 1 | 112 |

### Left out
A Cursed Role (a creature made smaller), a Young Hero Role (an attack trigger that grows), a
Virtuous Role and Cranial Ram (counts no board carries), an X of Mutagens, a die that decides
the attach (Goblin Morningstar), bestow, Cryptic Coat (no equip), a Role put on "it": the
backlog.

### BEFORE ANYTHING READS THIS NUMBER
- A maker that repeats a Role is read as reaching a fresh creature each time (decision 32); a
  second Role on the same creature puts the first in the graveyard (CR 303.7a): Spellbook
  Vendor reads high.
- The creature brought is counted by the token number or the made bodies: never add a body here.
- A Clue's cracked share is carried to a Mutagen, which costs less and is sorcery speed; a
  Mutagen's {1} is charged nowhere and shown nowhere.
- B4.1 can read above the same Equipment with its first equip paid (White Mage's Staff,
  Kyoshi Battle Fan: its creature is there for sure, as G444 means). Where the printed step
  is small, most of the figure is a creature the Equipment would have to move to, and that
  equip is never asked: the mana beside is too small.
- A token's stay on limited is the class average, longer than a cheap Equipment card's, so
  Blacksmith's Talent's Sword reads above Short Sword, the same +1/+1 for the same mana (on
  Brawl the two agree). The shared token rule, not this one's.
- The share of arrivals that pay for a paid first creature is not counted (low).

## Merged (2026-12-22)

- The merge gate on `22613223d` (on main `9b18b1d38`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 10935; boost 10935; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1992; bodies made (no token) 258 cards, 504 cells (changed word 162, gained a figure 141); boosts 1120 cards, 2235 cells (changed status 2, changed word 359, gained a figure 125, lost a figure 3, moved 748); cost changes 214 cards, 900 cells (changed word 134, gained a figure 150); creature body 528 cards, 1565 cells (changed status 11, changed word 457, gained a figure 492, moved 13); flash ambush 1 cards, 6 cells (moved 1); locks 134 cards, 375 cells (changed word 9, gained a figure 125); protection 11 cards, 129 cells (changed word 11, gained a figure 11); second cast 5 cards, 14 cells (changed word 1, gained a figure 3, moved 2); taps 30 cards, 78 cells (changed word 30, gained a figure 26); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (7224d256f0a6)
- CI's checks (run the way CI sees the machine): 9 suites done, 23567 tests passed (20089, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 60.5% (6,742), the land drop 0.3% (33), partly 34.3% (3,826), unread 4.9% (541), other 0.0% (0)
  - nonland, play-weighted: covered 65.0%, the land drop 1.8%, partly 29.1%, unread 4.0%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.4% (504), partly 25.9% (188), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.6%, partly 11.0%, unread 2.1%, other 0.0%
  - nonland: 346 cards changed class (2.05% of play weight); covered +281 (1.53%), -0 (0.00%)
  - lands: 1 cards changed class (0.38% of play weight); covered +1 (0.38%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Gated as one stack of four batches (B1, B2, B3 and the first half of B4) with this week's tool fixes: the figures above are the stack's. A separate check compared every figure of the played pool with the batch it came from: the stack is the sum of its batches, no figure otherwise.
