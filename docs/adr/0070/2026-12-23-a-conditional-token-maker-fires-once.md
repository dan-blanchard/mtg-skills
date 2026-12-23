## Amendment (2026-12-23): a conditional token maker fires once, in the count too

The owner's decision 220 ("Yes, one firing"), slice `token-count-once`. It ends his ruling of 2026-12-09 ("Condition
value, no one-use cap") for the token count, `impact.bodies`, which the tuner reads.

- **A repeating maker under a condition no file counts goes off ONCE**, at the one condition value, never above its
  repeating reading: Griffin Aerie ("if you gained 3 or more life this turn") 2.18 to .58 Griffins a seen copy. The
  points of its tokens' bodies already read it so (row `TK.4`). ONE test decides for both,
  `token_counts.once_if_uncounted`, asked in one place, `impact.body_worth`, which the count and the points go through
  (`held` false asks for the repeating reading itself). "No file counts it" is `token_counts.holds` answering `None`
  for a link that is `gated` or another player's to decide.
- **A timing word is no condition** (his ruling of 2026-12-04 on activation restrictions, "one on timing is none").
  `BodyLink.gated` says whether a line carries a condition that is neither a timing word nor a price; `conditional`
  is unchanged and other readers use it. The timing words are `terms.TIMING_RESTRICTIONS` (your turn, an opponent's
  turn, the named player's turn, the current phase, the first combat and first end step, which that set already holds,
  and the untap step) and `UnlessYourTurn`; day and night are not among them. Oni-Cult Anvil, Hela, Troi, Zurzoth and
  March of the World Ooze (and Alela, Suki) keep the reading they had before the slice.
- **A price beside a condition is a condition; a price alone is not.** Liliana's Devotee, Death-Priest of Myrkul,
  Tivash, Fathom Fleet Captain and Inalla read one firing (the Devotee .59 on limited, what Compy Swarm reads under the
  same condition with nothing to pay). Inalla's condition is where it is ("in the command zone or on the
  battlefield"), which a game rarely fails: LOW for that card. The points of all five stay unread, the price being
  uncounted.
- **A discard this turn is counted** (`data/event_rates.json`, row `discarded`): Mysterio's Mirage ("if you
  discarded") .17 Illusions on limited, The Raven Man ("if a player discarded", at each end step) .29 Birds, the
  opponent's turns read at your own turns' share by symmetry (stated).
- **The second of an event in a turn is a condition too** ("whenever you draw your second card each turn": CR 603.2,
  an ability triggers whenever a game event matches its trigger event; here the second draw of a turn alone does). The
  link did not say so, and BOTH the count and the points read such a maker at one turn in two. `BodyLink.later_event` names the row
  of `data/event_rates.json` that counts it (`boosts.later_event_row`, the boosts' own read of the same triggers), and
  the maker goes off at that COUNTED share of turns, your turn's and the opponent's added: Emrakul's Messenger 1.39 to
  .39 Spawns, 11.2 to 2.7 points. A file counts it, so decision 220's one firing is not its reading. Where the card
  draws you a card itself, an average deck's second draw does not answer (the own-supply rule): one firing.
  "Whenever a player casts their second spell during their turn" (The Council of Four) reads your second spell on your
  turns and an opponent's on theirs, both at the row's own-turn share.
  The FIRST of an event in a turn is no condition: it keeps the reading of its event.
- **One opened line closes**: Mischievous Mystic's, which had opened its sister Improbable Alliance too ("tokens on
  an Nth event of a turn", opened by `open-tenth`). Emrakul's Messenger's stays, narrowed to its mana: its tokens and
  their bodies stand, the mana of those tokens does not.
- **Five lines are opened** (their condition is carried by no link, so they repeated as if free): Summoner's Sending
  ("If you do"), Uchuulon ("If you do"), Currency Converter ("If it's a nonland card"), Fisher's Talent ("if you
  revealed it this way") and Churning Reservoir ("Activate only if"). The maker's line alone; its tokens and their
  bodies are out, every other family stands. The word: "tokens made under a condition the link does not carry".
- **An "instead"** compares its two arms on the same uses. The points held the plain arm alone to one firing, so the
  better arm's gain read too high on seven cards (Skeletal Swarming 16.7 to 13.5 points; Throne of Empires, an eighth
  with an "instead", does not move on limited or Brawl and rises on Commander, 17.17 to 17.25); the count did not.
- **What does not move**: a maker with no condition (Goblin Rabblemaster), one whose condition a file counts (Crested
  Sunmare), a one-shot, a timing word alone, an arm of an exclusive choice the number weighs (Charismatic Conqueror, .97
  to .61, and My Followers Ascend, .82 to .56, do move: an arm whose sister has no counted link, or where the token is
  the "instead", is not weighed), and a maker whose trigger asks a price alone. A price is a payment of mana, life,
  energy or an optional sacrifice or discard; a maker that asks another doing first ("remove a counter", "collect
  evidence", "exile from your graveyard", "sacrifice a non-Demon creature. If you do") reads it as a condition.

**Who moves** (`slice-kit census`, the base `046a117cf` against this slice, played cards only; output
`impact/token-count-once/finish/census.txt`): the token count of 104 cards on limited, 106 on Brawl and 112 on
Commander; the points of their bodies of 38, 37 and 38. One line leaves SILENT, Currency Converter's, which is opened
now. Against the slice's first form, five cards stop moving, all under a timing word alone (Alela, Cunning Conqueror,
March of the World Ooze, Oni-Cult Anvil, Suki, Courageous Rescuer, Zurzoth), and Death-Priest of Myrkul, Fathom Fleet
Captain, Inalla and Liliana's Devotee (a price beside a condition) and three of the opened lines start.

### BEFORE ANYTHING READS THIS NUMBER

1. LOW in a deck built to meet the condition (Griffin Aerie among life gain, Ophiomancer, whose Snakes keep dying):
   fit's to lift. LOW too for the second draw or the second spell in a deck of cantrips.
2. LOW IN ANY DECK, and the large movers: a state that stays once reached (monarch, max speed, station, a Class's
   level: Gourmand's Talent 1.05 to .62, Stormchaser's Talent 1.05 to .88, your commander
   out: Faramir, Steward of Gondor 3.18 to 1.17, Siege-Gang Lieutenant 2.70 to 1.10, D-7 Battle Cruiser 2.18 to .58,
   Loyal Apprentice, Risen Necroregent).
3. LOW IN ANY DECK too: a fresh chance at each firing (a land on top, a nonland discarded: Bonehoard Dracosaur, Old
   Rutstein, Great Gilded Boat, Bard's Company).
   LOW for The Raven Man, whose own ability makes them discard, and for Aether Refinery, whose price stands in an
   activated ability and is taken for a condition (.58 to .39).
4. HIGH: one firing at seven in ten for a condition an average deck seldom meets (Resplendent Angel's five life).
5. EITHER: the second draw on your own turn only (the file counts no other: LOW), the turn the card arrives counted
   whole (HIGH); an opponent's second spell or discard read as yours, by symmetry, and as one opponent's on Commander
   (LOW).
6. HIGH: the maker whose trigger asks a price alone (61 links) still repeats in the count.
7. The mana family's `made` (information) counts ONE SURE FIRING of a Spawn maker's trigger (Emrakul's Messenger .871
   mana, the share of seen copies cast), not the counted share (.386 tokens): HIGH, and the line stays open for it.
8. NOTHING: Brawl and Commander carry limited's counted second draw, second spell and discard.
