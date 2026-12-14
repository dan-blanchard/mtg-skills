## Amendment, 2026-12-14: "each player keeps N, the rest go": the kept count and the chooser's side

The re-census of the board-wipe family
(`~/mtg/tuner-work/cause-graph/drafts/recensus-wipe-label.md`, section 2 item (iii), slices
6 and 7 of section 4) found sweeps that spare some creatures with links that miss how many
are kept, or read a side the text does not give. Two fixes of one kind, each its own commit:
B, the chooser's side (commit 4483e9eb), and A, the kept count (commit 40a21d35). Every card's
text below is from `uv run proof-kit card`; nothing was decided on an odd offer.

### The rules (`rules-lookup`, the rules file of 2026-06-19)

- 701.21a: "To sacrifice a permanent, its controller moves it from the battlefield directly to
  its owner's graveyard. A player can't sacrifice something that isn't a permanent, or
  something that's a permanent they don't control."
- 701.8a: "To destroy a permanent, move it from the battlefield to its owner's graveyard."
- 608.2d: "If an effect of a spell or ability offers any choices other than choices already
  made as part of casting the spell, activating the ability, or otherwise putting the spell
  or ability on the stack, the player announces these while applying the effect."
- 115.10a: "Just because an object or player is being affected by a spell or ability doesn't
  make that object or player a target of that spell or ability. Unless that object or player
  is identified by the word "target" in the text of that spell or ability, or the rule for
  that keyword ability, it's not a target."
- 101.4: "If multiple players would make choices and/or take actions at the same time, the
  active player (...) makes any choices required, then the next player in turn order (...)
  makes any choices required, followed by the remaining nonactive players in turn order. Then
  the actions happen simultaneously."
- 700.8: "A player's party consists of up to one Cleric creature that player controls, up to
  one Rogue creature they control, up to one Warrior creature they control, and up to one
  Wizard creature they control." 700.8c: "A player has a full party if there are four
  creatures in that player's party." 700.8d: "One card, Stick Together, instructs players to
  choose a party from among creatures they control. To do so, for each of the creature types
  listed in rule 700.8, each player chooses up to one creature they control of that type."

### B: the chooser's side (commit 4483e9eb)

- Archfiend of Depravity: "At the beginning of each opponent's end step, that player chooses
  up to two creatures they control, then sacrifices the rest." Liliana, Dreadhorde General's
  [−9]: "Each opponent chooses a permanent they control of each permanent type and sacrifices
  the rest." Ajani, Nacatl Avenger's [−4]: "Each opponent chooses an artifact, a creature, an
  enchantment, and a planeswalker from among the nonland permanents they control, then
  sacrifices the rest." (Ajani's ruling: "starting with the next opponent in turn order, each
  opponent in turn order chooses permanents they control".)
- Cause: phase types each as a `ChooseAndSacrificeRest` (chooser scope `EachPlayerSelf`) under
  a wrapper `player_scope` of `Opponent` (Liliana, Ajani) or `TriggeringPlayer` on a trigger
  whose `valid_target` is `Opponent` (Archfiend). `lanes._shared.sacrificing_side`, the links'
  side read, returned `either` for every `ChooseAndSacrificeRest` whatever its scope.
- Fix (a link gap; `reads.py`, read by `sacrificing_side`): `reads.rest_sacrificed_by_opponents`
  says the players who keep some and sacrifice the rest are the opponents alone where the
  owning wrapper's scope is an opponent tag (`OPPONENT_ACTOR_TAGS`) or a `TriggeringPlayer`
  whose trigger watches an opponent (`reads.triggering_actor_side`); such a link is `theirs`
  (CR 701.21a). "Each player chooses …" (Cataclysm) stays `either`.
- Shape-mate: No One Will Hear Your Cries (a Scheme, legal nowhere), the same shape.

### A: the kept count (commit 40a21d35)

- Duneblast: "Choose up to one creature. Destroy the rest." (ruling: "You decide which
  creature to spare as Duneblast resolves. This choice doesn't target the creature.") Mount
  Doom's last ability: "Choose up to two creatures, then destroy the rest." (ruling: "none of
  the chosen creatures are targets of the ability").
- Cause: phase types the choice as `ChooseObjectsIntoTrackedSet` (chooser `Controller`, `min`
  0, `max` 1 or 2) and the destroy as `DestroyAll` of creatures with `Not InTrackedSet`
  (narrowed `Not:chosen`). `reads.kept_by_each_player` rightly refuses a choice its controller
  alone makes, and no other read gave the link a kept count, so the number read a full sweep
  on both sides.
- Fix (a link gap; `reads.py`, `deaths.py`, `impact.py`): `reads.kept_by_its_controller` finds
  the controller's choice whose set the instruction spares; `deaths._creatures_kept_in_all`
  reads its `max` where it names creatures and no narrower kind; the link carries
  `keeps` = that count and the new fact `DeathLink.kept_in_all`, named so because the count is
  one for the whole board, chosen by one player of any player's creatures, where `keeps` alone
  is one a player (Divine Reckoning, Cataclysm, Archfiend). The number reads it by the reading
  the code already holds: `Board.names` reads `Not:chosen` at 1.0 with the stated reading "the
  one kept is theirs" (its player's), so the kept creatures are on the controller's side
  alone; `impact._kept_on` gives `keeps` on your side and none on an opponent's, and `per_use`
  reads your side by `Board.past_kept` (one player, the measured spread), as Divine
  Reckoning's keep is read. The opponents' side, and the timed-sweep reading of the card
  (`_timed_sweep`, which asks whether an opponent's creatures are kept), are unchanged.

### Stopped on (read as before; the candidates and their numbers in `candidates.txt`)

Each kept bound below has no reading the code holds; each card's links are unchanged. The
numbers are Commander's, theirs / yours, with the candidate link facts put in place of the
built ones (`numbers.py --candidates`, nothing built).

- Last One Standing: "Choose a creature at random, then destroy the rest." One kept in all,
  at random: whose it is is the chance a random creature is yours, which no reading places.
  Today (a full sweep) 5.8173 / 2.1111; Duneblast's reading (kept on your side) 5.8173 /
  1.1335; one kept a player 2.3797 / 1.2559.
- Slaughter the Strong, Destined Confrontation: "Each player chooses any number of creatures
  they control with total power 4 or less, then sacrifices all other creatures they control."
  (phase's `total_power_cap` 4, no `keeper_constraint`). A power total is no count; the plain
  sweep less nothing is today's reading. Slaughter the Strong today 5.8173 / 2.1111; one kept
  a player 2.3797 / 1.2559; two 1.4618 / 0.8329; four 0.5542 / 0.3467. Destined
  Confrontation today 6.1879 / 1.9960; one 2.3375 / 1.2336; two 1.4359 / 0.8181; four
  0.5443 / 0.3405.
- Balancing Act: "Each player chooses a number of permanents they control equal to the number
  of permanents controlled by the player who controls the fewest, then sacrifices the rest."
  (a `Sacrifice` of a `Difference` count under `player_scope: All`, read `each_player` at reach
  one). The fewest's count of permanents, lands among them, is no figure the board holds.
  Today 0.4580 / 0.6089; reach all with nothing kept 4.1407 / 2.2976; one kept a player
  2.3375 / 1.2336; four 0.5443 / 0.3405.
- Stick Together: "Each player chooses a party from among creatures they control, then
  sacrifices the rest." Phase parks the choice (`Unimplemented`) and sacrifices its
  `TrackedSet` at reach one; the link carries no type and no creature, so the number reads 0.
  A party is at most four (CR 700.8c), of four creature types; reading that bound needs a read
  of the parked clause and of the rule's four types, which the code does not hold. Today 0 /
  0; typed a creature at today's reach 1.8221 / 0.6056; reach all with nothing kept 6.4962 /
  2.0510; one kept 2.2699 / 1.1980; four kept 0.5286 / 0.3307.
- The Day of the Doctor (found by the census): chapter IV "Choose up to three Doctors. You may
  exile all other creatures. If you do, this Saga deals 13 damage to you." The controller's
  choice in Duneblast's form, but only Doctors are kept, a count the board does not hold; a
  first build read it as three of any creature (Commander yours 1.5016 to 0.6846), so the
  read now skips a kept choice of a narrower kind. Today 2.7062 / 1.5016.

### The census (`~/mtg/tuner-work/cause-graph/impact/wipe-keep-n/`: `census.py`, `census_report.py`, `census.json`, `census.txt`)

Every card of the kit baseline's pool (35,447, main a5cfaf86), every leave link on the
controller's share and another player's, built on main and on the branch: 6 cards' link facts
change, 0 errors.

- `whose` either to theirs on the `ChooseAndSacrificeRest` link, both shares: Archfiend of
  Depravity, Liliana, Dreadhorde General, Ajani, Nacatl Pariah // Ajani, Nacatl Avenger, No One
  Will Hear Your Cries (legal nowhere).
- `keeps` 0 to 1 / 2 with `kept_in_all`: Duneblast, Mount Doom.
- No other card's facts change; no card gains a kept count or loses a side its text does not
  give.

Removal numbers, before (pool.json) and after, theirs / yours, Commander; Brawl; limited:

- Duneblast: theirs unchanged 7.1529; 1.3797; 1.3831. Yours 2.0566 to 1.1043; 1.1561 to
  0.5404; 0.8744 to 0.5309.
- Mount Doom: theirs unchanged 4.3187; 1.1038; 1.6139. Yours 2.4312 to 0.8657; 1.6754 to
  0.4820; 1.8492 to 0.6279.
- Ajani: theirs unchanged 1.8774; 0.5196; 0.5588. Yours 0.9908 to 0.5163; 0.6526 to 0.5071;
  0.7911 to 0.4839 (its [0]'s damage alone now).
- No One Will Hear Your Cries: yours 1.3054 / 0.7831 / 1.0143 to 0.
- Archfiend of Depravity and Liliana, Dreadhorde General: no number moves (Archfiend's yours
  side was 0 already, on an opponent's end step; Liliana's yours side is her [−4]'s).
- No card enters or leaves a removal row or a wipe row on any board.
- Lanes: the wipe-family keys these cards hold (baseline `lanes.json`; not this slice's to
  change): Duneblast and Mount Doom `keep_n_wrath|each|` with `mass_removal|you|creature` and
  `mass_removal|you|`; Archfiend `keep_n_wrath|opponents|` with both `mass_removal` keys;
  Liliana and Ajani `keep_n_wrath|opponents|`; the stopped cards' in `census.txt`.

### The hand recomputation (`hand-recomputation.txt`, `hand_inputs.py`, `hand-inputs.txt`)

Duneblast on the Commander board, your side: uses 0.75335 (its spell class `sweep_spell`: E29's
timed-sweep arrival row with rule C's delay 2.79 turns, measured on limited, modelled for
Commander) times the creatures past the one kept over your pooled spread (measured, E16:
0x0.2301 + 1x0.1600 + 2x0.0999 + 3x0.0684 + 4x0.0458 + 5x0 + 6x0.1196 = 1.4658) = 1.104261,
code 1.1042604, inside [1.08, 1.13], which rules out the keep ignored (2.0566), the keep off
the board's mean (1.3033), Divine Reckoning's uses (1.2336) and two kept (0.7323). Beside it by
the same arithmetic: Wrath of God 0.73114 x 2.73 = 1.996012 (code 1.9960122, unchanged);
Divine Reckoning 0.8416 x 1.4658 = 1.233617 (code 1.2336173, unchanged). The opponents' side
of Duneblast and Wrath of God, the timed sweep summed over cast turns (uses x 3 x 1.233 x
mean_on(theirs, turn)): 7.152851 and 6.187861, both as before.

### Proof

- Tests on real cards (`tests/mtg-utils/test_links_keep_n.py`, through `mtg_utils.testkit`,
  numbers through `impact` on the Commander board inside two-sided ranges): Duneblast and
  Mount Doom keep 1 and 2 in all; Duneblast's yours 1.104 and theirs 7.153; Divine Reckoning
  and Wrath of God as before; The Day of the Doctor, Slaughter the Strong, Stick Together and
  Balancing Act keep nothing; Archfiend, Liliana and Ajani theirs, Cataclysm either; Ajani's
  numbers. `test_links_removal_key_misreads.py` keeps Last One Standing at no keep, and
  `test_links_deaths.py`'s Archfiend row now reads theirs (commit 78012273). Each fails with
  its fix removed (`mutations.txt`: four mutations, each failing its tests, restored after).
  No misparse row, so no canary.
- The census above (`census.txt`): 6 cards' link facts, no others.
- The quick comparison against the baseline of main a5cfaf86
  (`quick-40a21d35/`, `quick-verdict.txt`): numbers moved on 4 cards, `yours` only (Ajani,
  Duneblast, Mount Doom, No One Will Hear Your Cries); lanes changed on 0 cards; 0 loose or
  errored links; link facts differ on every card with a leave link (9,888), the new
  `kept_in_all` field written on every link, of which the census shows the 6 above change;
  need pages (Commander 284 of 503, Historic Brawl 168 of 342) change in value only for the
  census's cards (Ajani, Archfiend, Duneblast, Liliana, Mount Doom: `need-pages.txt`) (Archfiend of Depravity leaves 239 Commander pages for your creatures dying or leaving, where it sat at 0; Ajani leaves 3 Commander and 2 Historic Brawl "creatures that sacrificed" pages; Liliana and Ajani move down a rung, reach one from all, on 239 and 236 Commander pages), the
  rest of each change those cards' places; the clean-card samples equal. No precon of the 55
  scored holds a mover (`decks.txt`).
- The standing checks (`standing-checks-0a35ceba.txt`): PASS (a/b 40 PASS, c PASS), equal to
  the last run's on main's ancestor 046420da but for the run time.
- The whole mtg-utils suite 16,190 passed, 973 skipped; the whole deck-forge suite 3,023
  passed (under an empty HOME and cache); ruff, ruff format and `ty` clean.

### What stays known wrong

- The stopped cards above read as before: Last One Standing and Slaughter the Strong /
  Destined Confrontation as full sweeps on both sides, Balancing Act as one permanent a
  player, Stick Together as nothing, The Day of the Doctor as a full sweep on your side.
- `Board.past_kept` reads the measured spread, whose mean of your creatures (2.1896 pooled)
  is below the stated mean the plain sweep reads (2.73), so a keep of one lowers your side by
  1.26 creatures a use; Divine Reckoning and Cataclysm read it so today.
- Duneblast's kept creature is read as the controller's own (the stated reading of
  `Not:chosen`); a controller with no creature of their own could spare an
  opponent's; the number reads that free option as not taken.

### Odd offers (both readings; the kept creature on the caster's own side settled as built by the coordinator's G151; the stopped cards left as they read, Slaughter the Strong's kind a question for the owner)

- Last One Standing's random keep: (a) as today, a full sweep on both sides; (b) Duneblast's
  reading, one kept on your side (Commander yours 2.1111 to 1.1335); (c) one kept a player
  (theirs 5.8173 to 2.3797). Neither (b) nor (c) is what the text gives.
- Stick Together's party: (a) as today, no creature link (0); (b) the text's upper bound, four
  kept a player at reach all (theirs 0.5286 / yours 0.3307), which needs a read of the parked
  clause; (c) a plain sweep less nothing (6.4962 / 2.0510).
- Balancing Act and Slaughter the Strong: (a) as today; (b) the counts above.
- The Day of the Doctor: (a) as built, nothing kept (a full sweep on your side); (b) three of
  any creature kept on your side (yours 0.6846).

### The independent review, the scoring run and the merge gate (the coordinator's, 2026-12-14)

- The independent review (`~/mtg/tuner-work/cause-graph/drafts/review-wipe-keep-n.md`):
  merge after text fixes, applied. Its hand recomputation of Duneblast's own side on
  Commander, 0.75335 x 1.4658 = 1.1043, equals the code's; both of its mutations
  (`rest_sacrificed_by_opponents` always false; `_kept_on` ignoring `kept_in_all`) fail
  named tests; `lanes._shared.sacrificing_side` has one caller, `deaths.py`, so no lane
  reads the change.
- The coordinator's G151: the creature a "choose up to N, destroy the rest" sweep spares
  comes off its caster's own side (the existing `Not:chosen` reading, Divine Reckoning's
  too): as built. The stopped cards stay as they read (the backlog, with The Nipton
  Lottery and Deadly Vanity, which the review found); reading Slaughter the Strong's and
  Destined Confrontation's power bound as a kept count is a later slice.
- For the owner: Duneblast's own side drops by 0.95 creatures a game for one creature
  spared, since `past_kept` reads the spread's mean of creatures (2.19 on Commander)
  where a plain sweep reads the stated 2.73: older than the slice, Divine Reckoning and
  Cataclysm alike (the backlog); Duneblast, a seven-mana spell, reads more opposing
  creatures (7.153) than Wrath of God (6.188).
- Scoring run N191 against N186 (the 55 precons): 0 changed pairs (no precon holds a
  mover).
- The coordinator's run on the frozen head 89e14b32: lint, format and types clean; the
  whole mtg-utils suite 16,190 passed and the whole deck-forge suite 3,023 passed, under
  an empty HOME and cache.
- The merge gate: the branch on main a5cfaf86; ONE full dump of the head 02ead2dd (its
  source tree equal to 89e14b32's) from main's checkout against main's baseline
  `74d467c7…` (`~/mtg/tuner-work/cause-graph/impact/wipe-keep-n/dump-02ead2dd/`,
  `verdict-mine-02ead2dd.txt`): numbers on 4 cards' own side and no other value; link
  values on 6 cards, none loose or errored; link facts on 9,888 cards by the new field
  `kept_in_all`; lanes and card basics none; need pages 284 on the Commander board and
  168 on Historic Brawl's, by these cards' values and places.

