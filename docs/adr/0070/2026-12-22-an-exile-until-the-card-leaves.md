## Amendment, 2026-12-22: an exile until the card leaves

"Exile target creature an opponent controls until this creature leaves the battlefield" (CR
610.3) read one whole removal, on Banisher Priest as on Swords to Plowshares. The creature
comes back when the priest dies. The removal number now counts such an exile for the share of
the creature's remaining turns that it stays away (`impact.kept_away`), as an Aura's lock
takes the share of the turns its Aura stays and a Saga that returns what it exiled takes the
chapters between (the coordinator's G594 (B)).

COUNTED, no result read (`impact/exile-until/PLAN.md`, `count.py`, `write_inputs.py`;
`data/exile_until.json`): 951,703 casts in 25 sets, each the user's only cast of a turn, attack
or not (a flash cast read off the board counts where no other cast is listed), after which one
opposing creature was gone with no death filed. Of those creatures, while the game ran:

| exiled by | cards | casts | still away one, two, three, five rounds on | there at the game's end |
|---|---|---|---|---|
| a creature | 11 | 136,322 | .71 .60 .52 .41 | .51 |
| an Aura on your creature | 3 | 30,673 | .70 .55 .44 .29 | .52 |
| a Vehicle | 2 | 21,807 | .80 .69 .61 .49 | .65 |
| an artifact | 6 | 79,489 | .94 .91 .88 .84 | .87 |
| an Aura on a land | 4 | 59,566 | .96 .94 .92 .90 | .92 |
| an enchantment | 23 | 623,846 | .95 .93 .91 .89 | .91 |

The last column is the share of hosts still there at the end. A token exiled never comes back
(CR 111.8) and counts as away: 9% of what creatures exile, 3% of what enchantments do. The mana
value adds nothing: creatures of 2 to 6 mana read .64 to .72 with no order, enchantments .93 to
.96. The known answer first: a plain kill spell removes .914 a cast on every single cast (the
README's own-rule figure is .912), the enchantments .904 at the cast, the creatures .872.

THE READING. Over the rounds the creature would have stayed (`Board.survives_creature`, while the
game runs), the counted share still away; the mean over the turns the card is cast. A creature
that returned was also counted: 1 less its real turns back over the turns it would have had is
.680 for creatures and .939 for enchantments where the reading gives .675 and .943 (nontokens).
This agreement is for creatures and enchantments only (see the Aura on a creature below).
ON BRAWL AND COMMANDER the count is carried and moved by the board's own stay of a creature over
limited's: a creature that exiles stays longer on Brawl, less long on Commander; an
enchantment's stay is limited's on all three. The registry's link row says `carried` there.

A host that gives the card back to its owner's HAND (Fear of Abduction) reads its kind's share,
QUICK PASS (row `EX.1`, `data/quick_pass.json`; direction LOW). The link's fact
(`DeathLink.handed_back`) is true once the linked return to the hand is read
(`removal-leftovers`); until then the card reads one whole removal.

By hand (limited / Brawl / Commander, creatures removed a copy seen): Banisher Priest .766 to
.529 / .598 to .437 / .627 to .412; Oblivion Ring .737 to .698 / .615 to .581; Stasis Snare the
same; Dimensional Exile .759 to .722 / .716 to .679; Sheltered by Ghosts .759 to .491 / .716 to
.484. Swords to Plowshares, Murder and Man-o'-War do not move. An exile whose permanent never
left would read one whole removal.

WHO READS IT: the removal row and its floor in events (`labels.creature_removals`,
`removes_for_a_row`, `roles.removals_a_game`), the readout and the registry's link rows. An event
("a creature leaves the battlefield") is counted whole, and so is your own side.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: the creature comes back with its enters ability again; a host that ends itself (Static
  Prison .835, read at .95; Parallax Wave); the opponent's Auras and counters lost are not added.
- HIGH: an Aura on a creature: by the creature's real turns back it keeps about .03 less again
  (the reviewer's second count: Sheltered by Ghosts .465, Faith Unbroken .406 on limited).
- HIGH: a Saga that exiles until it leaves is sacrificed after its last chapter: Trial of a Time
  Lord reads .95 a chapter, by hand .42 to .74. The same for Summon: Ixion, Battle at the
  Helvault and Vault 13: Dweller's Journey (none is played).
- HIGH: Palace Jailer (until an opponent becomes the monarch) still reads one whole removal.
- LOW: Hostage Taker, whose controller may cast the exiled card and keep it. Gelatinous Cube:
  its Dissolve puts the exiled card into its owner's graveyard for good.
- LOW: a card given back to its owner's hand (row `EX.1`): the second cast's turn and mana.
- EITHER WAY: the board's average creature stands for the one exiled; a Vehicle rests on two cards.
- NOT READ: the noncreature permanents such a card exiles are still counted whole.

### Merged (DATE)

<CENSUS>
