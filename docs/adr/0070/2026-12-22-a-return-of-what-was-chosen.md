## Amendment, 2026-12-22: a return of what was chosen, and one card under a bound

The small families' open lines, third part, pieces F and H of their work list. Readings of
figures that exist; nothing was counted from the play data. The hand figures came before the
code (`impact/small-families-3/handH.py`, `handP.py`; Run Away Together's are Unsubstantiate's).

### The readings

- **A return of what was just chosen** (scored). "Choose two target creatures controlled by
  different players. Return those creatures to their owners' hands." (Run Away Together): phase
  writes a `TargetOnly` and then a `Bounce` of a `TrackedSet`, and no leave link was built. The set
  is now what the instruction just before the return chose (`deaths._just_chosen`): targets its
  player declares (CR 601.2c), ONE a side where the rule over them says each has a different
  controller. It reads as Unsubstantiate reads at the same cost: .722 opposing creatures on limited, .549 on
  Brawl, .624 on Commander, and one of yours (.789, .600, .682). With one opponent the part of yours is
  no alternative: your creature always goes back with theirs, and both targets are needed to cast it
  (CR 601.2c). Summon: Valefor's "each opponent chooses a creature" is each opponent's own pick, theirs
  and no target; the greatest among a player's own creatures is one of theirs whenever they have a
  creature, so the link carries `each_player` and no narrowing (.730, .512, 1.268). The removal job
  reads a move each player picks as an answer, named giver or not. A
  choice every player makes (Planar Overlay) and one with an instruction between (Barrin's Spite)
  stay unread. Both cards leave the ledger row that kept their `bounce_tempo`; Run Away Together
  now commits a crime too (CR 700.13: it targets a creature an opponent controls). Both cards enter
  the removal row on limited and Brawl; Commander is decided on the stack, where a bounce's away
  share stands under this slice (the figures as built: .624 and 1.268).
- **Row S3.1, one card under what the supply holds** (quick pass, EITHER). A put from a graveyard asked in
  a way the supply has no cell for reads what it has: a bound by the card's own power at the power
  printed on it (CR 208.1; Fiendish Panda, Alesha), "non-Bear" as every creature card, a bound beside
  a count above one as ONE card (Raise the Past, Dewdrop Cure, Leonardo's Technique), a noncreature,
  nonland permanent card as that supply (Astelli Reclaimer: events, no body).
- **A bound is read on later uses too.** `_repeating` read every return at another moment than its
  card's arrival with its bound DROPPED (Cavalier of Night, The Mountain-king's Return, Phoenix
  Down, Surgical Suite's back room): each use now finds a card under the bound, and the cap is held to the
  share of graveyards that have one.

### The hand figures

| card | limited, cards / points | Brawl |
|---|---|---|
| Fiendish Panda (dies) | .259 / 2.158 | .155 / 1.280 |
| Raise the Past | .476 / 3.645 | .321 / 2.517 |
| Dewdrop Cure | .487 / 3.794 | .359 / 2.865 |
| Leonardo's Technique | .577 / 4.964 | .391 / 3.445 |
| Astelli Reclaimer | .103 / none | .056 / none |
| Zombify, Unsummon (must not move) | .629 / 6.130; .723 | .427 / 4.237; .579 |

### The registry

No new family. The table gains row S3.1; `EnterLink` gains `own_bound`.

### The census

<CENSUS>

### BEFORE ANYTHING READS THIS NUMBER

- HIGH: Astelli Reclaimer by the noncreature cards dearer than the mana spent, and by its warp; a
  repeating return's cap (the share of graveyards that hold a cheap card stands above the cheap
  cards' own share: Alesha); "non-" a creature type a deck is built on; Run Away Together's part of
  yours reads as if you chose to aim at your own, though with one opponent it comes with theirs.
- LOW: the second and later cards of a wide return (Raise the Past, Dewdrop Cure); the counters
  Fiendish Panda and Alesha have grown by; Run Away Together on Commander, where both
  creatures may be opponents'; Summon: Valefor, whose opponents may not give up their least.
- A spacecraft's combat damage return (U.S.S. Reliant) is read before its station is paid: HIGH, the
  use machinery's own.
- NOTHING: a bound by the life gained this turn (Moseo), one under a completed dungeon (Barrowin of
  Clan Undurr: her venture enters one room, and nobody counts a dungeon completed).
- A bounce's own worth (it comes back) is the slice `bounce-away`'s: these figures fall with it.

### Merged (DATE)
