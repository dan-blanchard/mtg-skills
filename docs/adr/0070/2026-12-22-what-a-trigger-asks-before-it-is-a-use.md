## What a trigger asks before it is a use (2026-12-22; the slice trigger-rates-2; rulings G541, G547, G549, G567, G578)

**The arrival-turn uses, by class** (`ability_boost_impact.arrival_class_of`, `_arrival_cell`;
`data/ability_boost_rates.json` `arrival.<row>.able` / `idle`, `arrival_pools`; written by
`impact/arrival-split/inputs.py`). A row's one rate pooled cards that could not use their ability the turn
they came with cards that could. By the tree: `waits` (its own attack or {T}, no haste, CR 302.6) reads no
arrival use, as does an ability the card does not have as it comes (a Class's level, CR 717.2a; a counter's:
`boost_impact.NOT_AS_IT_COMES`; a level bought the same turn is unread, low); `idle` (a pump of its own body on a body that cannot attack as it comes) counts its uses' mana
and no worth; `able` is all others. A thin cell of an activated row reads the activated rows of its class; a
thin cell of an attack row reads its kind of attack, a plain "whenever you attack" (.625, four cards, thin)
apart from an attacker narrowed by a state (enchanted, equipped; .266, two cards, thin). A use and a firing
per arrival, on the arrival turn. Exalted and "attacks alone" read the plain attack's pool although attacking
alone is rarer: high.

**A price on a trigger** (`BoostLink.price`, `boosts.price_of`; CR 118.12, 603.12): the logs hold such a
trigger's id paid or not. A discard reads the share of firings on which it was paid (`price_paid.card`,
.8165: one card, an upper end, thin), the worth, the uses and what is given up by the one share. The share is an
ATTACK trigger's alone: Furyblade Vampire's step (a card for +3/+0) is another act, and its cards given up already
carry a stated share taken. A mana, tapping, permanent or life price reads nothing, with its word; where what it
buys then has no number, what it gives up is nothing too (`paid._uncounted`). Energy keeps its own reading.

**A return with a price** (`arriving_bodies._share_row`, `data/returns.json`): a return trigger's id is logged
on turns with no return, so no count of ids says how often a card came back. A priced return trigger reads the
kind `trigger_paid` (.6357, a trigger's wait of 2): the five priced cards' own ids, logged paid or not, over the
model's chances, their plain mean (.236 to .913). An UPPER END, stated, high: no plain count of returns paid for
exists. An activated return's .838 is above what four of the five cards' logs can hold (G578). A free one reads the
two free cards' own ratio held at 1, stated, high; that row is also read by cards whose event is rare (Silversmote
Ghoul, Darklight Phoenix, Yidaro): high.

**What it moves** (played pool, against the seventh stack so far): removal (what a sacrifice outlet gives up),
card draw (Furyblade Vampire's cards given up, open), boosts and their mana, the priced returns (down: Persistent
Marshstalker .251 to .203, Forsaken Miner .264 to .213) and the free ones (up), Hunter's Talent (.591 to .510).
Open with their price's word: Furyblade Vampire's card draw and boost; what Swashbuckler Extraordinaire,
Provisions Merchant and Comet Crawler give up. Two played cards lose a figure to their price: Civil Servant
(limited: a tapped Citizen) and Lisette, Dean of the Root (mana). Furyblade Vampire is then read in part.
Limited's READ goes from 92.5% to 92.4%,
PRICED 78.4% to 78.3%, OWED 1.8% both.

**Not repriced:** a priced trigger that puts counters; the permanents a priced sacrifice trigger gives up in
the removal figures; the cards Inti, Seneschal of the Sun discards and exiles to play; and the priced triggers that are no one-turn
boost, still read at the ability's own rate (backlog).

### BEFORE ANYTHING READS THESE NUMBERS

Both attack pools are thin (the plain one four cards, the largest .57
of its arrivals; the narrowed one two); the discard share is one card's and an upper end; a priced return's share is an
upper end; a free return's ratio is held at 1 and reads high.

## Merged (2026-12-22)

- The merge gate on `77d687022` (on main `e72db804a`) passed: VERDICT: TUNER-READ VALUES MOVED (scoring run needed): bodies on 1 cards; events on 3 cards; theirs on 5 cards; yours on 21 cards; lanes on 14 cards; need pages (Commander board): 365 in order, 368 in values, 0 needs on one side only; need pages (Historic Brawl board): 204 in order, 208 in values, 0 needs on one side only.
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: bodies 1, events 3, gained 42, theirs 5, yours 21
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 17706; body 2, boost 11015, death 7, draw 8093, labels (link facts under a label only) 1, leave 43, protection 2; loose or errored: 0
  - LINK VALUES: cards differing 79; body 1, draw 50, removal 28; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 1699; arrivals 36 cards, 252 cells (changed word 15, moved 35); boosts 796 cards, 2770 cells (changed status 1, changed word 70, lost a figure 21, moved 731); card draw 50 cards, 129 cells (changed status 2, changed word 6, gained a figure 39, lost a figure 1, moved 3); effect events 740 cards, 2130 cells (changed word 60, gained a figure 684, moved 3); life 21 cards, 60 cells (changed word 18, gained a figure 2, lost a figure 16, moved 2); mill 3 cards, 6 cells (changed word 1, gained a figure 2); protection 10 cards, 30 cells (changed word 2, gained a figure 8, moved 1); removal 105 cards, 312 cells (changed word 36, gained a figure 3, lost a figure 34, moved 56); second cast 9 cards, 33 cells (gained a figure 8, moved 1); tokens 1 cards, 3 cells (gained a figure 1); cards whose readout raised: base 0, head 0 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 14 ["Chandra, Flame's Fury", 'Daxos the Returned', 'Emrakul, the World Anew', 'Monstrous War-Leech', 'Rise and Shine', 'Shaile, Dean of Radiance // Embrose, Dean of Shadow', 'Shatterskull Charger', 'Simian Sling', 'Smoldering Stagecoach', "Tormentor's Helm", 'Unstable Experiment', 'Urborg Lhurgoyf', 'Ursine Monstrosity', 'Venerable Warsinger']; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 504 needs; needs on one side only 0; pages changed in order 365; per-card values changed 368; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 343 needs; needs on one side only 0; pages changed in order 204; per-card values changed 208; commanders' need lists differ False
  - source stamp: equal (cc7b4e3c22c5)
- CI's checks (run the way CI sees the machine): 9 suites done, 25060 tests passed (21582, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 67.9% (7,567), the land drop 0.4% (39), partly 28.1% (3,132), unread 3.6% (403), other 0.0% (1)
  - READ (nonland): 71.6% of play (7,606 of 11,142 cards)
  - PRICED (nonland): 58.9% of play (5,965 of 11,142 cards)
  - OWED (nonland): 0.4% of play (91 of 11,142 cards)
  - READ (lands): 86.0% of play (514 of 726 cards)
  - PRICED (lands): 81.5% of play (458 of 726 cards)
  - OWED (lands): 0.0% of play (0 of 726 cards)
  - limited: READ (nonland): 90.3% of play (5,416 of 6,832 cards)
  - limited: PRICED (nonland): 75.5% of play (4,269 of 6,832 cards)
  - limited: OWED (nonland): 0.8% of play (60 of 6,832 cards)
  - limited: READ (lands): 89.6% of play (306 of 394 cards)
  - limited: PRICED (lands): 84.2% of play (284 of 394 cards)
  - limited: OWED (lands): 0.0% of play (0 of 394 cards)
  - nonland: 398 cards changed class (3.57% of play weight); covered +10 (0.01%), -388 (3.56%)
  - lands: 19 cards changed class (1.94% of play weight); covered +0 (0.00%), -19 (1.94%)
- The slice is SCORED: its scoring run (`precon-score`) is reported beside this section.
