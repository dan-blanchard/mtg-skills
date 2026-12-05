## Amendment, 2026-12-05: either/or outcomes: each arm its own link, and a random mode

The design's slices S2 and S3 (`~/mtg/tuner-work/cause-graph/drafts/design-b9-outcomes.md`,
section 5), after the shared fact and the shared weighing (the amendment "either/or outcomes:
the shared fact and the shared weighing"). Proofs and scripts:
`~/mtg/tuner-work/cause-graph/impact/outcomes-s2-s3/` (one folder a dump, the kit's verdict
of each commit against the one before it, `item1/` the measurement).

**The rule.** An "instead" is a replacement effect (CR 614.1a: "Effects that use the word
"instead" are replacement effects"); the event it replaces never happens (CR 614.6: "If an
event is replaced, it never happens. A modified event occurs instead"). So each arm of an
exclusive outcome is a link of its own, with its own number and condition. The removal and
mana numbers still take the better link of an ability until each kind's slice weighs its
arms (S4 to S8). A mode chosen at random is the one kind S3 weighs, in the removal number:
each mode at its share (one of N, `outcomes.arm_chance`), the modes added, never the best of
them (the owner's ruling R13 of 2026-12-02).

### 1. The measurement, before anything was built

S2 alone, emulated in memory on main 46f3fac5 (`item1/` scripts `s2patch.py`, `measure.py`,
`ceil.py`; the table `item1/table-item1.txt`), over every card the bulk holds (35,454), on
the three boards, against the value the rulings give once its kind is weighed (R13 by
`outcomes.combine`, a taken arm at the condition value; G57 for the one repeating upgrade,
Raka Sanctuary). 15 cards move:

- kind (i), toward the ruled value without passing it (or at it): 14. The five largest, on
  Commander (main to S2, ruled): Far Wanderings mana 3.851 to 8.086 (9.242), Grow from the
  Ashes and Primal Growth 4.707 to 6.590 (8.003), Embermouth Sentinel 5.373 to 3.761 (3.761),
  Ruin in Their Wake 4.151 to 2.906 (2.906). The others: Stoic Farmer (mana, at its ruled
  value), Raka Sanctuary (G57, at it), Lightning Dart, Ray of Enfeeblement, Tragic Slip,
  Tragic Banshee, Festering Newt, Olivia's Midnight Ambush, Tragic Trajectory (removal, each
  up, the ruled value still 0.09 to 0.18 above S2).
- kind (ii), further than main or below an upgrade's plain form: none.
- held, the ruled value not plainly covered: 1, Archdruid's Charm (below).

Rows: Raka Sanctuary enters the removal row on limited and Brawl (its ruled value enters it on
Commander too).

### 2. S2, each arm its own link (d779262a)

- `deaths._restates`: an "it" that restates an earlier link (the same way, `_way`) is dropped
  only where the two sit in no different arms of one group (`outcomes.other_arm`); one in the
  other arm keeps its link, its number and its condition. Its side is the side of the link it
  restates, the same way. Of the bulk's restated "it"s, 49 now keep their link; 5 still go,
  each in the same arm or in none (Lethal Exploit's "It gets an additional -1/-1"; Grisly
  Sigil's and Rhystic Lightning's "otherwise" and "if they do", which the record holds no
  outcome for); none differs from what it restates only by its side (`item2/dedup-census.json`).
- `mana._search_links`: one player's search in another arm than that player's searches before
  it is a link of its own with its own count (Grow from the Ashes' kicked two lands);
  `mana._deciding_put`: a search takes its outcomes, and that arm's condition, from the put
  that decides where its land goes (the first put of the searched card onto the battlefield
  up to the next search) where `outcomes.decides` says so: the put in outcomes and the search
  in none, or the put in another arm of a group the search sits in (Embermouth Sentinel).
  Card draw's `_deciding_put_branch` reads the same test (no card-draw link moved);
  `reads.puts_searched_card` is the shared read of such a put (`iter_search_landings`'s).
- Held by structure: a deciding put whose condition asks what was revealed (the record's
  `random_or_revealed`: "Put it onto the battlefield tapped if it's a land card" — Archdruid's
  Charm, whose searcher picks the card) gives its arm but not its condition
  (`mana._decided_facts`), so the number keeps main's reading (3.851 on Commander, against S2's
  2.695): whether a condition on a card its own searcher picked is a condition or a free choice
  is no ruling yet. Released by the slice that weighs "otherwise" (S5), once that is ruled.
- Links (every card, every link built; `links-d779262a-vs-main.txt`): leave 13,623 to
  13,672, death 6,999 to 7,044, mana 3,943 to 3,947, card draw and bodies unchanged. With a
  `branch`, by innermost kind: death "instead" 140 to 184, flip 11 to 12; leave "instead" 232
  to 280, flip 19 to 20; mana "instead" 39 to 43, "otherwise" 6 to 9, die 15 to 16.
- Movers, exactly item 1's 14 (kind (i), shipped), on limited / Brawl / Commander: see the
  table; tested in `test_links_each_arm.py` around literal values worked from the card.

### 3. S2's side and shape fixes, one commit each, each read from the card first

Four are phase's misparses, each a `misparsed_shapes` row keyed on structure with its
`retirement_canary` test; one is ours, the shared read `reads.exclusive_arms`. The whole-bulk
change of each is its kit verdict against the commit before (`verdict-<sha>-vs-<sha>.txt`).

- **A bite's "instead" (ee301d21).** Chocobo Kick ("If this spell was kicked, the creature
  you control deals twice that much damage instead"): phase types the kicked damage on
  `ParentTarget` with no damage source, read as the spell's damage to your own creature. The
  row writes the replaced bite's target and source on it. One card; your creatures it removes
  0.548 / 0.569 / 0.607 to 0 (limited / Brawl / Commander), theirs unchanged.
- **"This creature deals N damage to itself" in a coin flip's outcome (f1f57f38).** Goblin
  Kaboomist, Goblin Bangchuckers: phase types the targeted form (`ParentTarget`,
  `damage_source: Target`) in an ability that targets nothing before the flip, so the "it"
  read as another object's creature. The row writes phase's own form of a card damaging
  itself (`SelfRef`, Psionic Entity's). The card now dies to its lost flip, counted once:
  your creatures Kaboomist 0.470 / 0.587 / 0.377 to 1.063 / 1.275 / 1.018, Bangchuckers
  0.248 / 0.354 / 0.292 to 0.705 / 0.974 / 0.899; theirs unchanged; no row.
- **A coin flip's two outcomes on their own targets (bb381483).** Mogg Assassin declares two
  targets ("You choose target creature an opponent controls, and that opponent chooses target
  creature") and phase types both outcomes as one `Destroy` on `ParentTarget`. The row writes
  the win on `ParentTargetSlot` 0 and the loss on slot 1; the shared anaphora walk
  (`boosts._written_effects`) now reads a coin flip's outcomes, so the slot resolves (no other
  card moved). The loss destroys any creature, yours among them: your creatures 0 to 0.363 /
  0.461 / 0.438; theirs unchanged; no row. Left: who picks the lost flip's creature (the
  opponent, phase's `target_chooser`) is not read on your side's number.
- **A keyword "if" typed as an "instead" (84c5c5c8).** Burn the Impure ("If that creature has
  infect, Burn the Impure deals 3 damage to that creature's controller"), Compleat Devotion
  ("If that creature has toxic, draw a card"): phase's `TargetHasKeywordInstead` swaps the
  instruction it hangs on, though neither text says "instead". The row writes phase's
  `TargetMatchesFilter` over the keyword where the gated instruction is another effect, or
  names another object, than the one it hangs on (Hexgold Slash, Porcelain Zealot and Cut
  Propulsion, true "instead"s, are left). Two cards; branch facts only, no number.
- **An "instead" that replaces the head of its own `else_ability` (227ddca9).** The
  Wilds ("If they do, you create a Food token. You create two Food tokens instead if …"):
  phase hangs the "instead" on the sacrifice before it, and the record filed the sacrifice in
  one arm. Ours: `reads.exclusive_arms` already read Lukka, Wayward Bonder's "If a creature
  card was discarded this way, draw two cards instead" as replacing its `else_ability`
  (`_asks_this_way`); `_replaces_its_else` reads the same where the "instead"'s instruction is
  of another kind than the one it hangs on and its `else_ability` begins with one of its own
  kind. Five cards: The Wilds, Entish Restoration (the land sacrificed), Vengeance Mission
  (the quest counter), Infernal Tutor (the reveal), From Father to Son (the search) leave
  the arm they were filed in. No number moves; the link facts of Entish Restoration (its land sacrifice) and The Wilds change. (f97f2995 narrows the Mogg Assassin row's types for `ty`, no record changes.)

### 4. S3, a mode chosen at random (e76849ab)

- The removal number reads a link's `branch` of kind `random` at its share by the shared
  weighing: `impact._chance` multiplies `outcomes.arm_chance` (one of N, the record's share)
  where it divided by `DeathLink.random_modes`, so every reading of a use (the rows', the
  ceiling's) sees it as before; `impact._random_modes_added` combines the links of each ability
  (`sum_key`) that sit in such modes with `outcomes.combine`, `together` the best of links that
  resolve together, and the new hook `reads_its_share` (a removal link's worth already carries
  its share), so the modes are added, each at its share, never the best of them. Every other
  kind keeps the best link of the ability until its own slice. `DeathLink.random_modes` and
  `legacy.random_modes` retire (DEATH_DERIVED loses the fact); the card-draw, mana and token
  links' `random_modes`, a use fact no number reads, stays.
- Movers: Rankle, Master of Pranksters (legal nowhere), your creatures 0.040 / 0.051 / 0.062
  to 0.119 / 0.154 / 0.185: its three modes each make every player a Prankster token, each a
  third of the time, now added. No row moves.
- Typhoid Mary, Fractured ("choose one at random. If you discarded a card this turn, you
  choose one instead") is left as it is (mana 0.620 / 0.889 / 0.765): phase drops the "you
  choose one instead" and keeps only `selection: Random`, with no node for it; its one trace
  is phase's parse warning (`SwallowedClause`, `Replacement_Instead`), which the tree and the
  record never read. A record fix is more than the record's one read, and reading the random
  mode at a third alone (0.255 on Commander) would put the card further from its ruled value
  (0.70 x the best mode + 0.30 x a third, 0.612) than main's 0.765. So the mana number reads
  no `random` branch yet: it is the only mana link of that kind on the bulk.

### 5. Tests the review of the groundwork asked for (e9967bb7)

`test_links_outcomes.py`: Pir's Whim's friend's land and foe's sacrifice, two `labels` of one
group; Gilded Drake's sacrifice of itself, the `taken` arm of its "if you don't".

### The whole of it against main

The kit's whole dump of 5a93e12f (the simplify pass, behaviour-neutral: its numbers, link
facts and lanes equal e76849ab's byte for byte; the docs commit after it carries the same
source) against main's baseline (`verdict-final-vs-main.txt`): numbers move on exactly the
cards above (mana 6, theirs 6, yours 11: the S2 movers, Chocobo Kick, Goblin Kaboomist and
Bangchuckers, Mogg Assassin, Rankle); the removal row gains Raka Sanctuary on limited and
Brawl, the wipe row nothing; lanes 0 changed; the table scan 58 rows, all ok on both sides.
Link facts: every death link loses `random_modes` (9,852 cards differ for that alone; set
aside, the facts equal S3's parent, `item4-facts-strip.txt`); leave links 13,623 to 13,673,
death 6,999 to 7,045, mana 3,943 to 3,947. Need pages: 278 of 505 Commander pages and 168 of
344 Historic Brawl pages change some value or order further down, none in its top 10 or top 25
(`topn-commander.txt`, `topn-brawl.txt`). Timing (the kit's own steps, run beside the lanes):
the numbers over the bulk 83 s on main, 86 s here; the links' build 43 s and 44 s.

### Held at main's reading, and what is left

- Archdruid's Charm (mana): the deciding put's condition on the card its searcher picked;
  released with S5 ("otherwise") once a ruling says whether it is a condition or a free
  choice.
- Typhoid Mary, Fractured (mana): the random mode, until the record reads phase's dropped
  "you choose one instead" (the design's Q6).
- Arms with no link of their own after S2 (`item2/incomplete-after-s2.txt`), which the
  weighing slices must not take for complete: removal "instead" arms phase types on another
  object or as no creature (Arrow Storm's 5 damage on `TriggeringSource`, Twinstrike's
  destroy, Lightning Surge, Urza's Rage, Shower of Coals, Sundering Stroke, Gideon's Triumph,
  Mythos of Snapdax and of Illuna, Scorching Lava, Whirlpool Whelm, Hazel of the Rootbloom,
  Yidaro): not the restated "it" S2 fixes, each its own shape (S8); mana puts from the hand
  ("instead you may put a creature or land card" — Composer of Spring, Court of Bounty: no
  land link for the taken arm; S8); Druid of the Emerald Grove's search takes its first die
  row's put (10—19, one land) and its 20+ row (both lands) has no link (S4); Grisly Sigil's
  "Otherwise" and Rhystic Lightning's "If they do" hold no outcome in the record, so their
  restated "it" is still one link.
- Embermouth Sentinel's and From Father to Son's shape (an "instead" put after a search,
  phase hanging it on the search) is read by the deciding put for mana and by the shared
  read for the second; phase's engine swaps the search itself, its misparse, not ours.
