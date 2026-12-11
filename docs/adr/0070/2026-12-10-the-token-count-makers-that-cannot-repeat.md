## Amendment, 2026-12-10: the token count, slice 4: a token maker that cannot repeat does not repeat

The token count (`impact.bodies`) reads no count-once reason and has no one-use cap (the
owner's rulings "the token count keeps today's reading for unrated triggers", 2026-12-08, and
"the token count has no one-use cap", 2026-12-09): a repeating maker is never held to one use
because its event is unrated, because the card has a limit nobody reads, or because it
carries a condition. This slice fixes another kind of error, which the removed cap had been
hiding: a token link marked repeating whose use, by the rules or by the card's own text, can
happen only once. It moves only such links. Anything that merely probably happens once stays
as it is and is listed below.

Outputs in `~/mtg/tuner-work/cause-graph/impact/token-value-4/`: the measurement before the
build (`measure.py` on a scratch copy of main 9427eee1, `measure-main.log`,
`measure-main.json.gz`), the scans (`scan_events.py`, `scan-events-base.json`;
`scan_desc.py`, `desc-unlock-faceup.txt`; `others.py`, `others-main.txt`; `part3.py`,
`part3.txt`), the shares the hand values use (`shares.py`), card texts from `kit/card.sh`
(`texts-part1.txt`, `texts-part2a.txt`, `texts-part2b.txt`), rules from `rules-lookup` on the
2026-06-19 rules file (`rules.txt`), the kit's dumps and verdicts per commit.

Hand values on the Commander board use the share of seen copies cast (`impact.cast_by`): a
creature of mana value 2 0.91892, 3 0.90128, 4 0.88311, 5 0.85985, 6 0.82641, 7 or more
0.82480; another permanent of 4 0.83404, 5 0.83370, 7 or more 0.78460; an instant or sorcery
of 4 0.84163; a one-shot at the first upkeep after each copy arrives (arrival, reach and
stay) 0.5476 for a six-mana creature and 0.6689 for a two-mana enchantment; a land's share of
copies played 0.8905; and the one condition value 0.70.

### Part 1: a use that removes its own card does not repeat (77df010a)

The removal links already read it; the token links did not. In `deaths.death_links` an
ability that removes its own card (`reads.removes_its_card` not `None`) makes each of its
links go off once where the removal is always (`False`), where the link is itself
conditional, where the link takes the card itself, or where its instruction happens only with
the removal (`reads.once_with_its_removal`); and a link of an instruction that happens only as
its controller gives up the card itself on resolution goes off once (`terms.ends_its_card_at`,
the one read the removal, card-draw and mana links make). That inline rule is now one shared
function, `deaths.goes_once_with_its_card(tree, unit, node, *, tied)`, read by `death_links`
(`tied` = the link is conditional or takes the card itself: the same expression as before, so
no removal link moves) and by `bodies.body_links` (`tied` = the body link's own `conditional`).
`reads.unit_repeats` already held an ability whose every use removes its card to one use
(`removes_its_card` `False`); what it did not reach is a removal it reads as conditional: an
intervening "if" (CR 603.4: "When the trigger event occurs, the ability checks whether the
stated condition is true. The ability triggers only if it is") puts the removal and the
tokens under one condition, so every use that makes the tokens ends the card. Card draw reads
`once_with_its_removal` and `ends_its_card_at` but not the link's own condition; it is left as
it is (no card-draw number moves in this slice).

Every repeatable body link on the bulk whose ability removes its card (`scan-events-base.json`:
five) was read by hand:

| Card (text, `kit/card.sh`) | Before (Commander) | After | Hand value |
|---|---|---|---|
| Thopter Assembly ("At the beginning of your upkeep, if you control no Thopters other than this creature, return this creature to its owner's hand and create five 1/1 colorless Thopter artifact creature tokens with flying") | 4.899 | 1.917 | 5 x 0.70 x 0.5476 (limited 1.091, Brawl 1.777) |
| Marit Lage's Slumber ("At the beginning of your upkeep, if you control ten or more snow permanents, sacrifice Marit Lage's Slumber. If you do, create Marit Lage") | 2.196 | 0.468 | 0.70 x 0.6689 (limited 0.436, Brawl 0.447) |
| Dark Depths ("When Dark Depths has no ice counters on it, sacrifice it. If you do, create Marit Lage") | 1.493 | 0.623 | 0.70 x 0.8905 (limited 0.557, Brawl 0.611) |
| Stensia Uprising ("create a 1/1 red Human creature token. Then if you control exactly thirteen permanents, you may sacrifice this enchantment") | 3.408 | 3.408 | repeats: the token on every use, the removal on some |
| Tellah, Great Sage ("create a 1/1 colorless Hero creature token. (...) If eight or more mana was spent to cast that spell, sacrifice Tellah") | 1.206 | 1.206 | repeats, as Stensia Uprising |

CR 701.21a ("To sacrifice a permanent, its controller moves it from the battlefield directly
to its owner's graveyard"); a card returned to its owner's hand and cast again is a new object
(CR 400.7: "An object that moves from one zone to another becomes a new object with no memory
of, or relation to, its previous existence"), counted as another cast is. The two Marit Lage
cards now read under the one token their text can make. The condition value stays on each
(the owner's ONE-VALUE); Dark Depths' thirty mana of counters is a timing this slice does not read (the
backlog).

Proof: `verdict-77df010a.txt` against main's baseline: "NUMBERS: 35454 cards, 744534 cells;
cards moved per value: bodies 3 ['Dark Depths', "Marit Lage's Slumber", 'Thopter Assembly']";
link facts: body on 3 cards; lanes 0; the scan 39 rows, none not ok. The measurement before
the build (`measure-main.log`, P1) moved the same three cards to the same values.

### Part 2: a trigger the rules let fire once a copy (adbd2bbe)

What the other numbers read for the same triggers today (`others.py`, `others-main.txt`): their
links carry `repeatable` from `reads.unit_repeats`, which reads all these triggers as
repeating, and each carries the count-once word of an unrated event ("the event cast_spell",
"the event turnfaceup", "the event unlockdoor", "the event cycled", "the event discarded",
"the event hauntedcreaturedies"), so the removal, mana and card-draw numbers count them once
by that word, the one count-once reason the owner ruled the token count must not read. The
only fact of once-ness one of them reads is card draw's `reads.is_self_cast_trigger` ("When you
cast this spell": a draw link of it does not repeat, `draws._tree_links`). The removal links'
`own_moment` (`deaths.event_facts`) times these triggers (the card's own cast, its turning face
up, cycling), but it is a fact of WHEN, not of how often: it also marks heroic ("Whenever you
cast a spell that targets ~") and "Whenever this creature mutates", which repeat (CR 702.140d:
"An ability that triggers whenever a creature mutates triggers when a spell merges with a
creature as a result of a resolving mutating creature spell"), and not a door unlocked.

So one shared read, `reads.triggers_once_an_object(unit)`, beside `is_self_cast_trigger` and
over it, found by structure (the trigger's event and watched object as the trees type them):

- **its own cast** (`is_self_cast_trigger`: a cast event watching `SelfRef`). CR 601.2i:
  "Once the steps described in 601.2a–h are completed, (...) the spell becomes cast. Any
  abilities that trigger when a spell is cast or put onto the stack trigger at this time."
- **its being turned face up** (`turnfaceup` watching `SelfRef`). CR 702.37e: "Any time you
  have priority, you may turn a face-down permanent you control with a morph ability face up";
  702.168d, the same for disguise. CR 708.8: "Any abilities relating to the permanent entering
  the battlefield don't trigger (...) because the permanent has already entered the
  battlefield."
- **its own door unlocked** (`unlockdoor`; phase's `UnlockDoor` mode names no watched object:
  all 30 such triggers on the bulk are "When you unlock this door", `desc-unlock-faceup.txt`).
  CR 709.5e: "A player who controls a permanent that has one or more locked halves may pay the
  mana cost of a locked half (...) to give that permanent the appropriate unlocked
  designation"; 709.5d: the cast half is given it "as it enters the battlefield"; 709.5h: such
  abilities "trigger when that permanent is given the appropriate unlocked designation".
- **its cycling** (`cycled` watching `SelfRef`). CR 702.29a: "'Cycling [cost]' means '[Cost],
  Discard this card: Draw a card.'"
- **its discard** (`discarded` watching `SelfRef`). CR 701.9a: "To discard a card, move it from
  its owner's hand to that player's graveyard."
- **the creature it haunts dying** (`hauntedcreaturedies` watching `SelfRef`). CR 702.55b: the
  card haunts "the creature targeted by that ability"; 702.55a: haunt exiles it "haunting
  target creature" as the card is put into a graveyard.

Each can come again only by another card's effect, as a blink makes an enters trigger go off
again: a door locked again (CR 709.5g: "Some spells and abilities instruct a player to 'lock'
half of a permanent"), a card turned face down again, a card back in a hand (a new object, CR
400.7). `unit_repeats` reads the same principle for a face's own transform ("once, where that
face has no way to turn over again") and becoming monstrous. Not read: a trigger that also
watches other objects ("Whenever this creature or another creature you control is turned face
up" — Printlifter Ooze; 26 turned-face-up triggers on the bulk watch other permanents), mutate,
heroic.

`unit_repeats` itself is NOT changed: it is read by every link family and by the lanes
(`card_reads.makes_tokens_repeatedly`, the polymorph fodder page and the limited closer read,
`reads.paid_on_resolution`), so changing it would move the lanes and the other families' link
facts; only the token links read the new fact (`bodies.body_links`: `unit_repeats(...) and not
triggers_once_an_object(unit)`). A question for the coordinator below.

The movers (`measure-main.log`, P2 to P4; the dump equals them), 28 cards on the bulk, 26 legal
somewhere, every one down, each now a one-shot at the share of seen copies cast (its enters
trigger's reading), the count taken as one where it is X or counted:

| Card | Kind | Before (Commander) | After | Hand value |
|---|---|---|---|---|
| Metrognome ("When a spell or ability an opponent controls causes you to discard this card, create four 1/1 ... Gnome") | discard | 6.815 | 3.336 | 4 x 0.83404 |
| Thelonite Hermit ("When this creature is turned face up, create four 1/1 green Saproling") | face up | 5.156 | 3.532 | 4 x 0.88311 |
| Spiked Corridor // Torture Pit ("When you unlock this door, create three 1/1 red Devil") | door | 4.007 | 2.354 | 3 x 0.78460 (the Room's mana value 8) |
| Spawn-Gang Commander ("When you cast this spell, create three 0/1 ... Eldrazi Spawn") | cast | 3.617 | 2.580 | 3 x 0.85985 |
| Ponyback Brigade ("When this creature enters or is turned face up, create three 1/1 red Goblin") | face up | 3.339 | 2.479 | 3 x 0.82641 |
| Blight Herder ("When you cast this spell, you may put two cards your opponents own from exile into their owners' graveyards. If you do, create three 1/1 ... Eldrazi Scion") | cast | 3.617 | 2.580 | 3 x 0.85985 |
| Dog Walker ("When this creature is turned face up, create two tapped 1/1 white Dog") | face up | 2.844 | 1.838 | 2 x 0.91892 |
| Writhing Chrysalis ("When you cast this spell, create two 0/1 ... Eldrazi Spawn") | cast | 2.578 | 1.766 | 2 x 0.88311 |
| It of the Horrid Swarm ("When you cast this spell, create two 1/1 green Insect") | cast | 2.131 | 1.650 | 2 x 0.82480 |
| Grand Entryway // Elegant Rotunda ("When you unlock this door, create a 1/1 white Glimmer") | door | 1.610 | 0.834 | 1 x 0.83370 (mana value 5) |
| Seize the Soul ("When the creature this card haunts dies, (...) Create a 1/1 white Spirit") | haunt | 1.609 | 0.842 | its own Spirit as it resolves, 1 x 0.84163 |
| Abby, Merciless Soldier; Eldrazi Repurposer ("When you cast this spell (...) create") | cast | 1.361 | 0.901 | 1 x 0.90128 |
| Mirror Room // Fractured Realm; Unholy Annex // Ritual Chamber ("When you unlock this door, create") | door | 1.336 | 0.785 | 1 x 0.78460 |
| Valor's Flagship ("When you cycle this card, create X 1/1 ... Pilot") | cycling | 1.336 | 0.785 | 1 x 0.78460 |
| Warbreak Trumpeter ("When this creature is turned face up, create X 1/1 red Goblin") | face up | 1.484 | 0.938 | 1 x 0.93840 (a one-drop creature) |
| Gadget Technician ("When this creature enters or is turned face up, create a 1/1 ... Thopter") | face up | 1.289 | 0.883 | 1 x 0.88311 |
| Bant Sojourners ("When you cycle this card and when this creature dies, you may create a 1/1") | cycling | 1.289 | 0.883 | 1 x 0.88311 |
| Ajani's Last Stand ("When a spell or ability an opponent controls causes you to discard this card, if you control a Plains, create a 4/4") | discard | 1.193 | 0.834 | its dies trigger's once, 1 x 0.83404 (the discard 0.70 x 0.83404) |
| Decree of Justice ("When you cycle this card, you may pay {X}. If you do, create X 1/1") | cycling | 1.126 | 0.842 | its own spell's Angels, X as one, 1 x 0.84163 |
| Prossh, Skyraider of Kher ("When you cast this spell, create X 0/1 red Kobold") | cast | 1.113 | 0.826 | 1 x 0.82641 |
| Desolation Twin ("When you cast this spell, create a 10/10 colorless Eldrazi") | cast | 1.065 | 0.825 | 1 x 0.82480 |
| Drownyard Lurker; Warped Tusker ("When you cast or cycle ~, create a 0/1 ... Eldrazi Spawn") | cast, cycling | 1.065 | 0.825 | 1 x 0.82480 |
| Vile Redeemer ("When you cast this spell, you may pay {C}. If you do, create ... for each nontoken creature that died") | cast | 0.953 | 0.631 | 0.70 x 0.90128 |
| Emrakul and Chatterfang, Jeskai Baller | cast | 15.979, 1.361 | 12.372, 0.901 | legal nowhere |

Belfry Spirit's haunt unit no longer repeats but the card does not move (its "enters or the
creature it haunts dies" unit, below, is the better link).

### What is not in this slice (no change; for the coordinator)

From `part3.py` (`part3.txt`) and the scans, every reading on Commander:

1. **A card that transforms away after some uses** (its trigger repeats until the card turns
   over, so the text caps a stint): Wedding Announcement ("Then if this enchantment has three or
   more invitation counters on it, transform it": at most three Humans) 1.140; Edgar Markov's
   Coffin ("Then if there are three or more bloodline counters on it, remove those counters and
   transform it": three Vampires a stint) 1.695; Kuja, Genome Sorcerer ("Then if you control four
   or more Wizards, transform Kuja": Kuja is a Wizard, so at most three) 2.578. None reads above
   what its text allows. The shared read the mana number uses for an ability that transforms the card is
   `mana._transforms_itself` (its links do not repeat; a mana-local read); the removal and
   card-draw numbers count these once by their count-once words. Docent of Perfection is no
   such card (Final Iteration makes the same Wizard).
2. **A Saga's chapter**: `unit_repeats` already reads each chapter once, so no Saga over-reads; but `bodies` reads no chapter (the backlog), so a later
   chapter is counted at the arrival, not in the games that reach it (`impact.at_chapter`, read
   by the removal and card-draw numbers): Oath of the Grey Host's chapter III 2.502, Summon:
   Knights of Round's II to IV 2.474, Rite of Belzenlok 1.668: 49 later chapters that make tokens,
   on 38 cards.
3. **Two once events in one trigger**: Belfry Spirit ("When this creature enters or the creature
   it haunts dies, create two 1/1 black Bat"; at most four Bats a copy) reads 2.411 as a repeating
   maker at a stated rate; neither once (1.720) nor every turn is its reading.
4. **A Room read at its card's mana value**: every number reads a Room's arrival at both doors'
   mana value together (Spiked Corridor 8, Mirror Room 10) while its cast door costs one half's;
   the shared arrival's reading, not the token count's.
5. **The lanes read the same triggers as repeating**: `card_reads.makes_tokens_repeatedly` (the
   polymorph fodder page, the limited closer read) over `reads.unit_repeats` says 33 of the 34 cards whose body links moved (part 1's three included; Mirror Room is
the exception), eight movers among them also being a limited closer's `creature_engine`
(Ajani's Last Stand, Decree of Justice, Grand Entryway, Metrognome, Seize the Soul, Spiked
Corridor, Unholy Annex, Valor's Flagship) make tokens
   repeatedly. Moving `triggers_once_an_object` into `unit_repeats` would fix them and every
   family's link fact at once, and move the lanes: a slice of its own.

### Proofs

Files in `~/mtg/tuner-work/cause-graph/impact/token-value-4/`; main's baseline
`kit/baselines/3393a5117b1cedc30ea7e65872ebb0b2f71f4a2f/` (9427eee1).

1. Measured before the build (`measure.py` on a scratch copy of main, `measure-main.log`): P1
   (part 1) 3 cards; P2 to P4 (part 2) 28 cards; none up.
2. Part 1, `verdict-77df010a.txt` (above).
3. Part 2, the last code commit adbd2bbe, the full dump. Against main
   (`verdict-adbd2bbe-vs-main.txt`): "VERDICT: TUNER-READ VALUES MOVED (scoring run needed):
   bodies on 31 cards; need pages (Commander board): 121 in order, 121 in values, 0 needs on one
   side only; need pages (Historic Brawl board): 69 in order, 69 in values, 0 needs on one side
   only"; no other number (the removal number either side, mana, cards gained, the removal and
   wipe rows) on any card; link facts on 34 cards, every one a body link (the 31 movers, and
   Belfry Spirit, Shark Typhoon and Stir the Sands, whose own-event links no longer repeat
   while a better link reads the card); lanes 0; the scan 39 rows, none not ok. Against part 1
   (`verdict-adbd2bbe-vs-77df010a.txt`): bodies on 28 cards. Every mover's three values equal
   the measurement before the build (0 differing). The commit message of adbd2bbe says 25
   cards (23 legal somewhere); the count is 28 (26).
4. The need pages against main (`topn-commander-vs-main.txt`, `topn-brawl-vs-main.txt`).
   Commander: 92 of 505 needs change their top 10 and top 25 (creatures that die 52, are
   sacrificed 27, leave 11, are exploited 2). Top 10: Metrognome leaves (92 pages); Symbiotic
   Wurm (63), Possessed Portal (23), Liliana, Dreadhorde General (5) and Koloth, Tribble Hunter
   (1) enter. Top 25: Thelonite Hermit and Metrognome (92) and Thopter Assembly (87) leave;
   Tegwyll's Scouring (63), Deep Forest Hermit and Feed the Pack (52), Thrumming Hivepool,
   Spawnbed Protector and Deranged Hermit (23), The Eternal Wanderer and Killer Service (11),
   Chandra, Flamecaller and Feroz, Ulgrotha's Warden (5), Skittering Invasion and Faramir,
   Steward of Gondor (1) enter. Historic Brawl: 36 of 344 needs change their top 10, 69 their
   top 25; top 10: Spawn-Gang Commander leaves (36), Ajani, Nacatl Pariah (35) and Kozilek's
   Unsealing (1) enter; top 25: Spawn-Gang Commander (69), Dog Walker (50) and Ponyback Brigade
   (15) leave; Liliana, Death's Majesty and Stensia Uprising (35), Support Skyforge (14), Braids,
   Arisen Nightmare and Release the Dogs (13), Urabrask's Forge (10), Hanweir Militia Captain
   (7), Liliana, Dreadhorde General (2), Lagomos, Hand of Hatred, L'Rell, Fierce Visionary and
   Legion Warboss (1) enter. Every card that leaves is a mover; none that enters is.
5. The token top 40s against main (`top40-vs-main.txt`): Commander's loses Blight Herder,
   Metrognome, Spawn-Gang Commander, Spiked Corridor // Torture Pit and Thopter Assembly (Alien
   Invasion, Breeding Pit, Concord with the Kami, Deranged Hermit and Helm of the Host enter);
   Brawl's loses Dog Walker, Ponyback Brigade and Spawn-Gang Commander (Devils' Playground, Mass
   Production and Myr Battlesphere enter).
6. ruff, the format check and `uvx ty check src/` after each commit; CI's checks on adbd2bbe
   (`ci-adbd2bbe.txt`: every suite green, mtg-utils 14,760 passed); the standing checks
   (`standing-checks-adbd2bbe.txt`: "STANDING CHECKS (adbd2bbe): PASS", a/b 40 PASS, c PASS).
7. One process overlapped another builder's dump: the first `build-card-snapshot` of part 1
   (47 s) ran while that dump's need pages ran. Every later heavy step waited for it.

### For the coordinator

1. **`unit_repeats` and the lanes.** The once-a-copy triggers are read by the token links only;
   `reads.unit_repeats`, which every link family and the lanes read, still calls them
   repeating, so `makes_tokens_repeatedly` (the polymorph fodder page, the limited closer read)
   counts Desolation Twin, Thelonite Hermit and the rest as repeating token makers. The
   recommendation: a slice that moves `triggers_once_an_object` into `unit_repeats` (the
   other numbers do not move by it, as their count-once word already counts these once; their
   link facts and the lanes do), measured first.
2. **Card draw's removal rule.** Card draw reads `reads.once_with_its_removal` and
   `terms.ends_its_card_at` but not `deaths.goes_once_with_its_card`'s conditional link; a
   conditional draw of an ability that removes its card under the same condition repeats there
   (none checked in this slice; its count-once word likely holds such a link once).
3. Part 3's list above, no change: the transform caps, the Saga chapters' timing, Belfry
   Spirit's two once events, a Room's mana value.

### What the review left (2026-12-10)

The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-token-value-4.md`) judged
the slice's one line, kind by kind, from its own lookups (CR 601.2i, 702.37e, 702.168d,
708.8, 709.5d/e/g/h, 702.29a, 701.9a, 702.55a/b, 400.7, 903.8): the haunted creature dying
can never happen twice; the card's own cast, turning face up, a door unlocked, cycling and
its own discard can recur only through another card's effect or as a new object (CR 400.7);
none recurs by the card's own text or ordinary play, so all 31 movers are uses that cannot
happen twice and none is a "probably once". It worked the movers by hand before reading
the builder's (all equal), found the removal, card-draw and mana facts identical on the
whole bulk (the shared `goes_once_with_its_card` is an exact refactor), and each of two
mutations failing named tests. Two corrections to the text, made above. Left for the
backlog, none blocking: Dark Depths' timing and its tie to BODY L48; Metrognome's discard
trigger read at the share of copies cast with no condition; a commander's recasts (CR
903.8) are counted by no number (Prossh, Skyraider of Kher; Abby, Merciless Soldier): a
limit of the whole model. The same code was rebased onto the meld slice (main 30df13b3,
whose pool holds seven cards fewer) and dumped again: the token count on the same 31 cards
and nothing else.
