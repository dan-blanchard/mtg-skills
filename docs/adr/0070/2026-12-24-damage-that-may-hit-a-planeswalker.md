# Damage that may hit a planeswalker or a battle

(The battle half is gone since the amendment "damage to a battle, and a word beside a figure": damage to a battle takes nothing from its
controller. What stands of it below is what was built first.)

"3 damage to target creature or planeswalker" had a word for its second half: nobody recorded loyalty. It now reads what a
spell that destroys a planeswalker reads, times the share of the played planeswalkers whose printed loyalty is the damage or
less (CR 120.3c, 704.5i); a battle by its defense (CR 120.3h, 704.5v). `noncreature_impact._small_enough`, on
`data/loyalty_in_decks.json`. STATED.

- It is an ALTERNATIVE to the creature the same damage kills, never added to it (`_beside_a_kill`); a count of its own only
  where the damage can hit no creature (Jeskai Charm), or hits each creature and each planeswalker. "Any target" is one permanent: the best of its kinds.
- The size: the printed number; your greatest power that turn for a creature that deals damage equal to its power; a count
  on the turn of use. An X its player pays, and "that much" of what nobody counts, keep the word.

| card | hand (limited) | code | before |
|---|---|---|---|
| Strangle (3) | .0096 of copies seen x .2324 = .0022 | .0022 | a word |
| Volcanic Spite (3) | .0103 x .2324 = .0024 | .0024 | a word |
| Fanged Flames (4) | .0096 x .701 = .0067 | .0068 | a word |
| Nahiri's Warcrafting (5) | a battle .0104 (its planeswalker .0084 is less) | .0104 | a word |
| Bite Down | by turn, your greatest power about 3: .0025 | .0025 | a word |

### BEFORE ANYTHING READS THIS NUMBER

- Printed loyalty, not what is left of it: HIGH for one whose first ability went up, LOW for one that went down or was attacked.
- A SIEGE OF THEIRS AT 0 DEFENSE IS NO LOSS TO THEM: it is exiled and its controller may cast its back for free (CR 310.12b).
  So the part is left out.
- A bite reads the mean greatest power, not its spread, and no pump before it (LOW: Hunter's Mark's +1 would make .0029 .0065);
  a turn with no creature of yours is not read (HIGH).
- An "instead" arm that says "it" (a kicked Burst Lightning: 23 cards) has no planeswalker link of its own: only the plain
  arm is read (LOW; in the backlog).
