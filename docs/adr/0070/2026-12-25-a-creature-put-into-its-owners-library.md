## Amendment, 2026-12-25: a creature put into its owner's library

"Put target creature on top of its owner's library" (Griptide) read one whole removal, as a kill
does. The creature is drawn and cast again, and its owner draws it in place of a new card. Both are
read now, together (the coordinator's G780): the removal number counts the share of the creature's
remaining turns that it is away, and the card number's opponents' side counts the draw, below zero.

THE PLACE is the typed tree's (`reads.library_place`, `DeathLink.place`): a position from the top,
the bottom, the owner's choice of two, or shuffled in where the instruction names none (CR 701.24a).
Phase types every one of them, "second from the top or on the bottom" too (`PutOnTopOrBottom`'s
`top_position`). No line is read by its words.

AWAY (`impact.kept_away`, `_away_until_drawn_again`): the formula of the amendment "a creature
returned to its owner's hand", with the place's own rows of `data/bounce_away.json`, by the turn it
left. A spell reads the row of its own speed where the count holds 2,000 creatures of each
(`impact.library_row`); a library shuffled by an ability has a row apart from a spell's.

THE DRAW (`draw_impact.theirs_not_drawn`, in "theirs: cards gained"): once a creature really put there
(the removal's own events, before the share above), as often as its owner was counted to draw it again on one
of their next three own turns, less the same after a kill (another copy), for the share that are no tokens
(CR 111.8). OVER EVERY CREATURE PUT THERE (G784 (1)): a turn the game did not give them is a card not drawn.
By the turn band of the cast (`impact.drawn_again`, `impact/mend-tuck-away/drawn.py`, 26 sets): from the top
.911, .862, .748 (to turn 4, 5 to 7, 8 on; .839 together), second .790, .662, .457 (.606), third .647, .573, .415,
fourth .439, .349, .217, at the owner's choice .495, .502, .431 (.476), second or bottom .503, .459, .349. The
reviewer's own count over ten sets stood first (.870 top, .637 second, .507 choice, .032 after a kill) and is
met. None for the bottom, none for a shuffled library, none for a return to hand. The readout prints it for a
card with no draw line of its own (`families.without_a_line`).

COUNTED, no result read (`impact/tuck-away/count/`, 26 sets; the first count mended and every curve
derived again blind, `impact/recount-tuck/`):

| where it went | cards | creatures | tokens | away, left on turns to 4, 5 to 7, 8 on | drawn again, net, over all |
|---|---|---|---|---|---|
| the top | 4 | 16,620 | .07 | .36 .49 .55 (sorcery .32 .45 .50, instant .47 .58 .62) | .84 |
| second | 2 | 117,645 | .22 | .69 .75 .80 | .61 |
| third | 1 | 4,291 | .08 | .76 .76 .80 | .52 |
| fourth | 1 | 9,850 | .10 | .80 .88 .89 | .32 |
| top or bottom, its owner's choice | 16 | 417,971 | .07 | .66 .68 .71 (sorcery .58 .66 .69, instant .67 .68 .71) | .48 |
| second or bottom, its owner's choice | 4 | 161,705 | .09 | .74 .78 .80 | .44 |
| the bottom | 2 | 23,537 | .01 | 1.00 at each | none |
| shuffled in, by a spell | 3 | 5,032 | .05 | .90 .92 .95 | none |
| shuffled in, by an ability | 4 | 32,644 | .04 | .94 .95 .94 | none |

THIN, one card behind the row, and said beside the figure: the third (Riptide Gearhulk), the fourth
(Lost to Legend), the sorceries of "top or bottom" (Jailbreak Scheme), the instants of "second or
bottom" (Lost Days). ON BRAWL AND COMMANDER every row is carried; the turns of casting, the
creature's stay and the length of the game are the board's own.

A SPELL WITH A PRICE FOR EACH PLACE (Ice Magic) is read on the way that removes most with the time away left
out of the choice, as the removal's label is (G784 (2)): its four-mana mode, on top or on the bottom, on limited
and Brawl; on Commander the eight-mana shuffle still leads by .002 (.565 against .563), because that board's cast
share of seven mana and more (.645) stands above four's (.615).

A PLACE NOBODY COUNTED keeps the whole reading, marked stated, and costs no draw: Unexpectedly Absent
(beneath the top X). Arashin Sovereign's place is its controller's choice, not its owner's.

A PERMANENT THAT IS NO CREATURE (Plow Under, Primal Command, and the other target of Temporal Spring or Run
Out of Town) is away for the same share over its own stay (`noncreature_impact.in_a_library`) and costs the same
draw. STATED, chosen on purpose for its kind (G782): the place decides the wait for the draw that brings it back,
whatever the card (a draw takes the top card, CR 121.1), counted on creatures; what follows the draw differs (a
land is played without mana), so HIGH for a land; where the owner chooses, the count holds a choice made for
creatures. A place nobody counted reads whole and says HIGH, on both sides of the kinds.

By hand before the code (`impact/tuck-away/hand.md`), limited, creatures removed a copy seen and the
draw: Anchor to the Aether .725 to .327, -.566; Isolation at Orthanc .684 to .526, -.327; Trickster's
Stratagem .684 to .540, -.267; Run Out of Town .684 to .472, -.301; Watery Grasp .642 to .602, none;
Rona's Vortex .455 to .454, none (its hand half as before, its kicked half on the bottom). Griptide on
Commander .563 to .325, -.433.

The draws are those over every creature put there (G784 (1)); the removals are as they stood by hand.

THE ROLES STAY. The removal row's label (`labels.removes_for_a_row`) reads a library move whole
(`impact`'s `tucks_whole`): Griptide's share of a kill falls under Commander's half, but it costs its
owner the draw besides, so it is the removal it was. Over the whole pool no card gains or loses the
label or the interaction answer on any board. The removals a game a deck expects
(`roles.removals_a_game`) do move: 64 cards on Brawl, 70 on Commander.

### BEFORE ANYTHING READS THIS NUMBER

- HIGH, by the creature's worth: where the owner chooses, they send a cheap creature to the bottom more
  often than a dear one (away .743 against .573 of its turns, left on turns 5 to 7), and the number
  counts creatures, not their worth.
- HIGH: the creature's enters ability happens again.
- EITHER WAY: a return to hand is not split by the spell's speed, as a move to the top is (a later
  count).
- LOW: Plow Under and its kind take two lands and are counted as one, in the draw as in the removal.
- NOT READ: the scry or surveil its owner uses to be rid of the card; the draw of a fetched or
  shuffled library after the top was set; a second creature on top of the first.
- A noncreature permanent returned to HAND is still counted whole: HIGH (`backlog.md`).
- PARSER: Endless Detour and Tolarian Contempt are misread in phase's own tree, so no link on their
  side says what they put away.
