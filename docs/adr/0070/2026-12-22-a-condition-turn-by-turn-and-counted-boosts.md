# A condition turn by turn, and counted boosts (batch B8c)

### Merged (DATE)

Census against `601af58fc` (`slice-kit census`, the played pool): only `boosts` moves, 91 cards on each board (limited, Brawl, Commander); 63 cells gain a
figure on each, none is lost.

1. ONE WALK BY TURN (`boost_impact.weighed`; ruling G479 (c)): a boost under a condition a file answers takes, on each own turn, that turn's chance, never the average chance times the
   average worth. Sylvan Advocate 0.842 to 2.135 on limited, 0.672 to 1.838 on Brawl; a condition is never worth more than the
   same boost always held. The cap holds only where the
   always-held figure is above 0: below it the rent's step is at fault (the slice `own-turns` floors it; G487), so Heartlash Cinder stays 0.218 on Brawl.
   Outside both pools the cap also takes Scute Mob from 4.812 to 4.539 on limited, which is its work.
2. A COUNT'S LEVELS take the same walk: each number at its share of each turn, at the band step of that number (`boost_impact.by_level`), in a one-turn boost an ability delivers too.
3. NEW COUNTS (`BoostLink.counts`): a kind of permanent of yours (`yours:`, `yours:others:`), from `kinds_held.json`'s one to four or more; the creature cards in your graveyard as your turn
   starts (`buried:Creature`, `graveyard_supply.json`); a creature or an artifact counts itself where its text does not say "other". Lands are read at their
   counted spread on limited. Domain and converge read two at least, the average deck's stated two.
4. A fixed part beside the count ("+X/+1") and a multiple ("+2/+2 for each") are read.

### BEFORE ANYTHING READS THIS NUMBER

- LOW: an Aura reads its count on the turn it is cast; a count past four is four, past five creature cards five; creature cards milled by the same trigger are not seen; domain at two.
- NOTHING: a shrink by a count, Foods, Gates, Shrines and named cards, every other graveyard count, cards in hand, counters, attackers, a creature's own power, mana spent.
