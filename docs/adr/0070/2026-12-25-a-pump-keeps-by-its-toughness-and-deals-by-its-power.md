# A pump keeps by its toughness and deals by its power (2026-12-25)

The trick run counted what a one-turn pump kills, keeps and deals, by the size of the pump and
the group of its keywords. A row pools pumps that do different things: Boulder Rush (+2/+0) read
.20 of your creatures kept, from cards that mostly give toughness; +0/+3 and hexproof dealt .35
life; Jump Scare (+2/+2 and flying) dealt what +4/+4 and trample did.

**What was measured.** Nothing new was looked at: the run's own sums a card
(`~/mtg/tuner-work/cause-graph/impact/trick-measure/run/out`) were grouped again, by a plan written
before a figure was seen (`impact/judged-boosts/PLAN.md`) and by the script that writes the file
(`impact/boost-number-b4/trick_inputs.py`; `data/trick_inputs.json`, `rows.*.split`). In the rows
R1, R1|3-4, R2 and its three groups: your creatures kept by the toughness given (none, one, two and
more); what is killed and dealt by the power given (one, two and more), and in the groups of evasion
and of strike by keyword and power (one to four and more). Each cell holds its members, its casts and
two errors (the chance of the count; the cards between them). The cells weighed by their casts give
each row back to the last digit. A cell under 1,000 single casts is not read.

A copy seen: a plain pump of no toughness keeps -.08 (Boulder Rush alone, 1,231 casts), of one .13, of
two and more .22; first strike with no toughness .31. +2/+2 and flying deals .36, and trample .86,
+4/+4 and trample 1.89; first strike .08 to .31, double strike 1.49.

**What reads it** (`links/trick_impact.py`: `Given`, `_events`).

- A creature is kept by the toughness given. All combat damage is dealt at once (CR 510.2): +2/+0
  keeps nobody, and the more daring attack loses one now and then.
- A pump of no power deals and kills nothing (CR 510.1a) but what its keyword brings.
- What it deals goes by its power, and beside evasion or strike by its keyword too. Two creatures that
  each get their own ("+3/+0 ... +0/+3") are read apart, the mean of the two.
- Where no cell was counted, the next one named stands in and says which way it errs: PG.1 a keyword
  with no toughness reads the count of pumps of ALL your creatures, LOW; PG.2 the nearest power
  counted gave more, HIGH; PG.3 it gave less, LOW. An X, a count or a doubling reads its row's top
  cell for toughness and every power for damage.
- **A keyword for one creature beside a pump that is read without it** (PG.4, `_keyword_beside`):
  "creatures you control get +2/+0. If the gift was promised, target creature gains first strike";
  "gains double strike ... also gains trample". It added nothing and said nothing, on the casts that
  pay for it too. It adds what was counted of that keyword at the pump's size less a plain pump of
  that size, on the way to cast that pays.
- **An Equipment whose creature gets its boost by a trigger or an ability** pays its equips as one with
  a static boost does (`boost_impact.equip_mana`; Hand of Vecna 1.12 mana, Umezawa's Jitte 1.22): it
  has to be on a creature for either (CR 301.5c, 702.6a).

**What moved.** On limited 166 of 7,226 cards, on Brawl 165, all in the boost numbers: 159 by the split, three by a
keyword beside a pump (Valley Rally, Team Tactics, How to Start a Riot), four Equipments. Jump Scare's
life .85 to .36, Bestow Greatness's to 1.89, Quick Draw's .44 to .13, Uncaged Fury's to 1.49; Fake Your
Own Death keeps .20 to -.08, Giant Growth .20 to .22.

## Before anything reads this number

- **A known answer missed.** Giant Growth and the plain +2/+2 pumps were to move by less than their
  row's error. Damage and kills do not move; the creatures kept rise by .022 (error .022) and .032
  (error .026, both between cards). The rows held pumps of one toughness or none, which pulled them down.
- The no-toughness cell is one card. PG.1's stand-in, -.13, lies under it: LOW for a keyword that
  carries a creature past its blockers.
- A sorcery's pump still reads the instants' rows (B6.1), HIGH, and a cantrip's row R3 is not split.
- **A lasting size is still power PLUS toughness** (Captain America's Shield, +0/+8). Tried and left:
  every table that knows the two apart says toughness is worth no less than power. On own turn 6, on
  your average creature, +0/+8 is worth 3.0 points by the bands as now, 5.5 by the curve, 2.3 by the
  counter's own `step`; +2/+2 is worth 2.3, 2.5 and 1.1. The curve would raise what was found too
  high, and its file says a boost never reads it. The boosts' move to `step` is a slice of its own.
