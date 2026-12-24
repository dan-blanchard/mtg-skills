# That player, and that permanent: whose life a second instruction moves

A line that names a player once and says "that player" after it had a word ("a player the parse names with no side")
where nobody said whose life moves. Four readings, all in `life.py`; the shared read of an instruction's player
(`reads.instruction_player`) stays as it was, for the lanes read it.

- **The player made to sacrifice gains.** "Target player sacrifices a creature of their choice, then gains life equal to
  that creature's toughness" (Devour Flesh): an edict is aimed at an opponent, so the gain is theirs (CR 701.21a,
  608.2c). A gain after any other instruction that targets a player keeps the word.
- **The player a bearer hits.** Combat damage to a player by the creature an Equipment or an Aura is on, or by a creature
  that has the trigger from another permanent, is damage to an opponent, as the card's own already was (CR 506.2: Ninja's
  Blades, Quietus Spike, Scytheclaw, Sword of War and Peace).
- **"That player" in a spell.** Phase types it as the player of an event; a spell has none, so it is the player the spell
  targets (Structural Collapse, Hit).
- **That permanent is no player.** "2 damage to target creature or planeswalker. If this spell was bargained, instead it
  deals 3 damage to that permanent" (Torch the Tower): no life link at all. Only where the instruction named last deals
  damage or only targets, and names permanents alone.

| card | hand (limited) | code | before |
|---|---|---|---|
| Devour Flesh | .7827 casts x .95 x 2.48 toughness = 1.844, gained by them | -1.843 theirs | a word |
| Ninja's Blades | .8056 x .95 x 3.008 = 2.302, lost by them | 2.302 | a word |
| Haunt the Network | .675 x .95 x (2 Thopters + .989) = 1.916 | 1.915 (phase's own reading since v0.148.0) | 1.915 |
| Torch the Tower | none | none | a word |

### BEFORE ANYTHING READS THIS NUMBER

- Devour Flesh is HIGH: the player picks the creature, often a small one, and the mean toughness is that of any creature.
- Ninja's Blades reads one hit a copy, as its loot does (LOW), and a nonland card discarded, as Blast of Genius (HIGH).
- Quietus Spike halves YOUR mean life total: nobody counted theirs.
- Kept with the word: Lolth's emblem, Hidetsugu's Second Rite, Grievous Wound, and "each other opponent" (Hydra Omnivore).
