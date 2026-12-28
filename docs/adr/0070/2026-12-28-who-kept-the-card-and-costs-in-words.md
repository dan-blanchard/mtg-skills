# Who kept the card, costs in words, and six more patterns

**2026-12-28.** The most played limited cards whose lines phase parks or cuts short. Eight patterns of our own parser change fifteen faces of the
pool. Two of them (Hollow Marauder,
Wumpus Aberration) were thought to need a slot of ours and did not: phase's types hold the form, though no line of its parser writes it.

**Phase has the form.** "Up to two" of the cards just milled keeps its two (Silvan Rally and four more; `multi_target`, chosen as the
instruction is done). "If a player is dealt damage this way" asks in the form of Play with Fire's (Sonic Shrieker). "Choose up to four"
of two modes that may come again is four (CR 700.2d; Moment of Reckoning): phase holds the most to as many as there are modes. "Target
opponent may put a creature card from their hand onto the battlefield" (Wumpus Aberration) is a player chosen first and a card picked by that
player. "For each of those opponents who didn't discard a card with mana value 4 or greater" (Hollow Marauder) is asked of each of them by
what they owned: they all discard at once, so "was such a card discarded this way" would be answered for all by one.

**Slots of ours**, each with its text for phase on `docs/plans/phase-upstream-issues/our-own-slots.md`: a ward or a warp cost that is no mana
alone (Titania, Rugged Rumbler; Axebane Ferox; Timeline Culler), exhaust abilities activated again and the count of those activated this turn
(Elvish Refueler), and the colored part of what an ability costs less (Kami of Jealous Thirst, Flying Drone; CR 118.7c). The ledger row
`keyword_dropped_paylife` goes with the first: Timeline Culler's life is in its tree.

**A put by a chosen opponent is theirs.** `cheat_into_play` and `permanent_etb` read such a put as yours; they ask now who was told to do it
(CR 110.2a). No other card's signal moves by it.

**Three rules that are read and not written.** Elvish Vatkeeper's "it", Outpace Oblivion's "who doesn't have max speed" and Raffine's Guidance's
cast from the graveyard are read right, and each changes one card by writing over a form phase typed. The closed list of
`test_oracle_write_over.py` lets no such line stand, and this slice does not widen it. Outpace Oblivion lacks its witnesses too: no two other cards
that we read show its form in that field.

### BEFORE ANYTHING READS THESE NUMBERS

1. A ward the player may pay in one of two ways has no figure: the row for a ward paid otherwise would read it as ward {3}, and the cheaper of the
   two is never more than {2} here. It ends unsized with a word of its own. Elvish Refueler's line ends unsized too.
2. "If a player is dealt damage this way" is read by what the same line leaves: damage at ONE target (CR 115.4) that kills a creature hits no
   player, so the condition holds on one less the share of its uses that kill one, turn by turn (`impact.left_for_a_player`, a gate for every
   family), never at the general .7. Sonic Shrieker's discard is .25 cards on limited, not .55, Play with Fire's scry .04, not .13. An "at most":
   a use that kills nothing may still have been aimed at a creature (HIGH).
3. What an ability costs less counts its generic part alone (LOW).
4. Moment of Reckoning is read at four choices, not two: about 1.1 creature cards back on limited, by what a graveyard holds on the turns a
   seven-mana card is cast. Each family shows its own best, so its destroying and its returning are never both had in full.
