# What your own sweep takes of yours, three lines counted anew, and an Adventure's halves

Limited alone: every number here is read on a board that reads the cards' own counts.

- **A sweep of both sides' creatures takes of yours what its casts were logged to take** (`own_counts.swept_yours`, laid on by
  `impact.per_use`). It was read over the average board, but a player casts it when their own side has little to lose. 76 cards with 500
  casts or more read their own count (`yours_lost`), Massacre Girl hers of 148, said to be thin: No Witnesses 1.16 to .66 creatures a
  copy, Fire Magic 1.16 to .34, Splatter Technique .94 to .25, Vicious Rivalry 1.26 to .43. A card without one reads the share its kind
  kept of our reading (`meta.sweep_yours`): .53 where every creature is taken (Blasphemous Act 1.25 to .67), .37 where the card names some
  alone, .32 for one of its modes, .47 where it is sized by an X or a count, .41 for 2 damage, .45 for -2/-2. The kind is read from the
  link (`_sweep_kind`), never from a list of names.
- **A sweep that comes with its card's cast takes its kind's share even where nobody times it** (a card of two faces, an X nobody reads:
  Orcus, Prince of Undeath 1.60 to .75). A door is unlocked as its half is cast (CR 709.5d, 709.5h): Restricted Office .36 to .14.
- **Three kinds of sweep keep the average board.** One that does not come with its card's cast (Karn's Sylex, Thousand Winds) says HIGH:
  nobody counted it. One told by a combat (Fight to the Death) says HIGH too. One that sweeps a single player's side loses you nothing
  unless aimed at yourself, and says so as before. (What only shares its one target's name, Bile Blight, is read as it was.) What a sweep
  takes of THEIRS was counted by its turn before, and moves on no card.
- **The count is of a cast, and asked once.** What a counted spell does to every creature beside its sweep takes nothing more of yours
  (Glistening Deluge's additional -2/-2); a Saga's losses are by uses of its first chapter (The Elder Dragon War, read ahead, CR 702.155b; Summon:
  Leviathan 1.24 a cast, 1.10 a use). A
  creature that leaves play before the card's own sweep (Temporal Firestorm) is not in the count, so what it keeps is bounded by the
  average board (`save_impact._out_of_its_sweep`).
- **An opponent who may give something up instead takes the damage as often as they were seen to** (`taken_as_life`, read by
  `rare_conditions.their_answer`). Zoyowa Lava-Tongue: 3 life on .47 of the triggers, 1.61 to 1.08 life a copy; and a permanent is given
  on .285 of them (`given_as_permanent`, laid in `impact._chance`), not on every one: a creature .198 to .057.
- **Dyadrine's Robot and card come on .38 of the attacks**, for the general share of offers taken: .70 to .38 cards.
- **Ayara, Widow of the Realm turns over.** Her ability is logged under an id of its own, and the printed line's id is another card's: .001
  uses a copy, .195 now, .164 of the copies turned.
- **A Flare is paid with the creature as often as it was** (`given_up` in `ways_given.json`): Malice .56 of its casts, Denial .51, Fortitude
  .60, Duplication .50 (thin), Cultivation .11. Before, only the casts on turns short of the mana counted: Malice .11 to .41 creatures.
- **The two halves of an Adventure or an Omen stand at their own casts** (`casts_half`, read by `own_casts.halves`). A card's first casts
  from the hand were shared out as its two kinds are cast; the log has an id for each half. 89 cards: the Adventures, the five lands with
  one (the land is played, never cast: CR 305.1, 716.3; Ishgard's spell half .27 to .125 a copy) and the 13 Omens, each at its own share and
  not its kind's (CR 721.3d). A permanent with flash is counted by what arrived, since the cast lists lose the opponent's turn (Horned
  Loch-Whale .826 as the spell, not .916; Whirlwing Stormbrood .42, not .75). Burn Together .494 of the first casts, Pest Problem .80,
  Meager Meal .94.
- **An Adventure's permanent follows its spell on the card's own share** (`half_followed`, CR 716.3d, 500 copies cast as the spell),
  read by `impact.after_its_spell`; else its kind's row. Pest Problem's creature .78 of the time. An Omen's is not written: see below.
- **The modes of a "choose one or both" share the cards one cast brought back** (`own_counts._its_part`): Decoy Ploy 1.60 a cast, .65 to .80.

### BEFORE ANYTHING READS THESE NUMBERS

1. A kind's share is carried from the counted cards of the kind to the few without a count. Damage of 3 and more and -1/-1 have too few
   counted cards for a share; every card of those kinds has its own count.
2. What a sweep takes is your creatures gone by the turn's end, less an ordinary turn's losses. A creature returned to the hand is still
   read at the share of a lost one that a return has (Crush of Tentacles).
3. Decoy Ploy's count holds the cards that arrived, and the general share of uses delivered (.95) is still taken of it: LOW by a twentieth.
4. Ayara's turns are the shape of her logged uses, brought to the recount's level a copy seen.
5. A split card (CR 709.3a) is not touched. An Omen's creature after its spell keeps the reading it had: the one-sighting games the
   shares are counted on drop the games where the shuffled card was seen again, so .003 to .017 is an artefact; in games whose deck holds
   one copy it is .02 to .25. The same filter leaves the Omens' spell shares LOW by .03 to .08.
6. The end of a turned werewolf's night is in its own row (`back_faces.json`): the share standing turned over, not every coming.
