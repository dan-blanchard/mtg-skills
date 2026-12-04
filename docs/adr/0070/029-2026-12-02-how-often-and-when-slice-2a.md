## Amendment, 2026-12-02: how often and when (slice 2a)

The first of the misread-link slices (the work list
`~/mtg/tuner-work/cause-graph/drafts/prep-step2-misreads.md`, rows A1, A3, A4 and D1): how many
times, and when, a link goes off, fixed in the shared reads every per-card number uses. Each
cause moves only the cards it covers (the pool before and after each commit, its scripts and
outputs in `~/mtg/tuner-work/cause-graph/impact/slice-2a/`).

**A step trigger watching one player** (A1). A step is part of every turn (CR 500.1: "Each of
these phases takes place every turn") and a turn is its active player's (CR 102.1: "The active
player is the player whose turn it is"), so a trigger at "enchanted player's upkeep", "the
upkeep of enchanted creature's controller" or "the chosen player's upkeep" goes off once a
round, on that player's turn, and its "that player" is that player, whoever controls the Aura
(CR 303.4e: "An Aura's controller is separate from the enchanted object's controller or the
enchanted player"). The shared read `reads.step_player` gives the player whose step it is off
phase's `valid_target` (`AttachedTo`, `ParentTargetController`, `SourceChosenPlayer`; a
`PlayerMatching` of every player but you is each other player's): the Aura's printed enchant
restriction (Enchant opponent: an opponent; Enchant creature you control: you), an
Equipment's creature yours, the card's own choice of an opponent (Black Vise), else a player
the controller picks (`chosen`: Enchant player, Enchant creature). `deaths.event_facts` gives
such a trigger `turns` `""` (your own), `"one"` (one player's, once a round: `impact._turns`
and `draw_impact._step_rate` count one a round) or `"opponents"`, and
`reads.instruction_player` reads its "that player" as that player (the card-draw links'
`whose`). Before, a phase trigger with no turn constraint read as every player's step and its
"that player" as you. Six cards move, all named by the work list: Tenuous Truce 11.83 /
13.51 / 30.51 cards to 2.96 / 3.38 / 3.81 (once a round; the opponent's card is theirs),
Curse of Obsession 6.74 / 10.16 / 24.48 to 3.37 / 5.08 / 6.12 (`chosen`, in the gaining
label by the owner's ruling of 2026-12-01), Super Intelligence 5.71 to 2.86 on limited,
Righteous Authority 3.37 to 1.69, Well of Ideas 5.55 to 2.79 (the other players' cards
theirs), and Cruel Reality's removal 6.72 to 2.24 on Commander (one opponent's upkeep, not
three; limited and Brawl, one opponent, unchanged). The one-shot Auras on a creature
(Aggression, Lingering Death, Slow Motion and the rest) do not move: one player's step and
every player's both come round after the cast without waiting. Asylum Visitor's "each
player's upkeep" (phase's `Player`), Howling Mine and a "your upkeep" trigger read as before.
Since the review's first fix round (its finding 4), a `chosen` step trigger, whose gain the
card-draw number reads as yours, is timed as yours too (`draw_impact._own_step`): your own step,
which has passed on the turn the card is cast (CR 603.2b: "When a phase or step begins, all
abilities that trigger 'at the beginning of' that phase or step trigger"), so it first goes off
the turn after, as Phyrexian Arena's upkeep does. Curse of Obsession 3.37 / 5.08 / 6.12 to 2.19
/ 3.62 / 4.54, Super Intelligence 2.86 to 2.12 and Righteous Authority 1.69 to 1.10 on limited;
a trigger read as another player's (Cruel Reality's removal, Tenuous Truce's enchanted
opponent) comes round after the cast and does not move.

**An ability that spends its own card** (A3). An ability whose every use removes its card from
the battlefield (CR 701.21a: "To sacrifice a permanent, its controller moves it from the
battlefield directly to its owner's graveyard") goes off once. The shared repeat read
`reads.unit_repeats` (read by `bodies`, the mana, card-draw and death links,
`card_reads.makes_tokens_repeatedly` and the limited closer's engine read) now asks
`reads.removes_its_card` (the walk the removal number had as `deaths._removes_its_card`, moved
to the crosswalk, its host set read as the existing `ATTACHED_OBJECT_PREDICATES`) whether
the ability's cost sacrifices or exiles the card (from the graveyard too: CR 113.6m) or an
instruction removes it with no condition; a "you may" removal the ability does something
without still repeats (`_used_again_when_declined`: Preferred Selection's look each upkeep).
Before, only an activated ability's cost that sacrificed the card typed as its `target` ended
it, and no trigger's own effect did. The removal number's links were already one-shot by the
same walk: no death or leave link changes key or repeat. 61 cards move in `bodies` and none
elsewhere but the card-draw number: The Fantasticar 5.76 / 6.57 / 7.60 to 3.22 / 3.34 / 3.48,
Promise of Bunrei 4.68 / 2.65 / 7.19 to the same, Robot Domination 3.35 to 2.07, Pinnacle
Starcage 0.04 to 0.55 on limited, and the abilities that exile their card from the graveyard
(embalm, eternalize, Dauntless Cathar 0.50 to 0.84) one use each. In the card-draw number 33
cards' links stop repeating; the 23 the conservative rule held to once do not move, nor does
Coercive Portal (its draw reads nothing by R15), and nine priced each turn do: Sensei's Divining Top 1.64 to 0.84 on limited ("then put this artifact on
top of its owner's library"), Gandalf, Wandering Wizard 0.27 to 1.69 (a {6} ability once, in the
games that reach its mana, no longer at the use rate's share each turn), Diviner's Lockbox,
Survivor's Med Kit, Pumpkin Bombs and Humble Defector (the card given to an opponent), Silent
Gravestone, Mtenda Griffin and Hithlain Rope. Unlucky Cabbage Merchant's land no longer repeats,
and its `mana_made` does not move: the conservative rule counted it once already (its watched
Food has no rate). Left, each a limit of the walk: phase drops Demonic Covenant's "If two cards
that share all their card types were milled this way", so its sacrifice reads unconditional and
its Demon once (`bodies` 1.45 to 0.55 on limited; its death links were so already); a card
returned by a token's own ability (Sengir Nosferatu's Bat) or to its owner's hand to be cast
again (Nurgle's Rot) counts once. Since the review's first fix round (its finding 3) the walk
reads a removal that does not always happen as conditional: one in an exclusive outcome
(`reads.effect_arms`, the arms `reads.exclusive_arms` gives along the shared effect walk, a new
sentence closing an "instead" or "if you don't" as the card-draw walk closes it,
`reads.open_arms`: Coercive Portal's carnage, Pillar Tombs of Aku's "If that player doesn't",
Mistbreath Elder's "Otherwise") or under an "unless" (`unless_pay`: Icy Prison), so the
ability repeats; the instructions that happen only with that removal (`reads.with_its_removal`:
Coercive Portal's "destroy all nonland permanents") stay once in the removal number. An exile
paid as the cost that the same ability returns to the battlefield is no removal (Tatsumasa, the
Dragon's Fang; Shifty Doppelganger; the craft artifacts, which come back transformed, CR
702.167a). 163 cards change their read; two numbers move: Mistbreath Elder's return of another
creature each upkeep (1.74 to 3.40 on your side, limited; an over-read, about 2.61 at most by
its text, which asks for another creature and makes its own return the "otherwise" arm:
backlog) and Tatsumasa's Dragon (0.55 to 0.12 in `bodies`: a {6} ability at the use rate,
finding 5's question).

**An ability that works only from the graveyard** (A4). An ability that states the zone it
works in works only there (CR 113.6b), and embalm and eternalize work "while the card … is in a
graveyard" (CR 702.128a, 702.129a), so such an ability is no battlefield ability: it cannot be
used on the turns its card is out. The shared read `reads.works_only_from_graveyard` (the
unit's zones, `reads.unit_zones`, the graveyard alone, less a trigger on the card's own arrival
there: its death, cycling or discard, read as those events are) makes `reads.unit_repeats`
false, and `deaths.event_facts` carries it as a use fact, `graveyard` (`DeathLink`, `DrawLink`
and `ManaLink.graveyard`, and since the review's first fix round `BodyLink.graveyard`). Each
number then counts the use once, and on a permanent (`impact.on_its_leaving`: a creature or
another permanent) in the share of games in which the card leaves play, on those turns
(`impact.leave_turns`, the measured stay): the card-draw and mana numbers from the slice, the
removal number (`impact.uses_by_turn`, reading the board of those turns through `_turn_known`)
and `bodies` since the fix round. The removal number's older reading of a trigger on the
card's own death or leaving is not this one and is kept: its count at the cast, re-timed to
the turns the card leaves, as if every cast copy left (backlog). An instant or sorcery is in
the graveyard as it resolves (CR 608.2n) and keeps its once at the cast. A condition that only
says the card is in the zone the ability works from (phase's `SourceInZone` of the one zone the
ability functions in, `reads.is_zone_fact`: "if this card is in your graveyard" on a graveyard
trigger, "Activate only if this card is in your graveyard", cumulative upkeep's "if this
permanent is on the battlefield", CR 702.24a) is that zone fact, not a condition: since the
review's first fix round (its finding 6) no number reads it as the 0.70 (`reads.effect_
conditional`'s gating conditions, `deaths._condition_blockers`, the card-draw and mana
numbers' activation gates). 107 cards carry one; five numbers move: Vengeful Pharaoh's
removal (0.24 to 0.35 on limited, entering Commander's removal row at 0.52), Stalking Yeti's
"if it's on the battlefield" fight (0.46 to 0.66), Animate Dead's and Dance of the Dead's
return (0.47 to 0.68 on your side) and Braid of Fire's cumulative-upkeep mana (0.58 to 0.83).
Genesis, Master of Death and the other "you may pay … If you do" graveyard triggers do not
move: their 0.70 is that "If you do" after the controller's own "you may", a condition by the
owner's ruling (the amendment "one value for every condition"), not the zone. Gigapede's
"you may discard a card. If you do, return this card to your hand" has no number that reads
it: its only number is the removal number's count of that return as one of your creatures
leaving, the leave share (0.35 on limited) before and after, which is itself a misread
(backlog, the fix round's verification). Such an ability is used after the card's stay, never
in place of it, so since the fix round (the review's finding 7) it keys apart from the card's
battlefield abilities (`deaths.ability_key`: `graveyard:ends` where it exiles the card, so two
that each do are alternatives, else `graveyard:N`) and `impact.sum_by_ability` adds it to the
better of the stay and an ability that ends it (before, its cost's exile gave it the `ends`
key, the stay's alternative). Soul of Innistrad reads its battlefield return plus its graveyard one, 0.75 to 1.10 cards on limited
(0.35 + 0.75); five other cards move in the card-draw number (Soul of Ravnica, Lochmere
Serpent, Seasoned Cryomancer, Faerie Dreamthief, Merfolk Pupil), and Tymaret, the Murder King
and Soul of Shandalar in the removal number (Soul of Shandalar's opponents' side 0.39 to 0.79
on Commander, back in its removal row). The standing check `sum_check.py` (check c, outside the
repo: `~/mtg/tuner-work/cause-graph/impact/measured-values-tools/sum_check.py`) follows: a
`graveyard:` key's per-turn resources (your mana each turn, its tap, the tap of the permanent it
grants to) are compared only with other `graveyard:` keys, since the card is in one zone at a
time and the number never puts a battlefield use and a graveyard use on the same turn (a
battlefield turn counts only while the card is still out at its end, the graveyard use on the
turn it leaves); every other resource (the tokens it makes, a counter it places, its cast) is
still compared across the two. Before the edit it failed Soul of Shandalar's "your mana each
turn" alone. Check c reads the opponents' side only, so a sum on your own side (Tymaret) is not
checked (backlog).
Out of scope, said so: a use from a graveyard the card reached by being discarded or milled,
never cast, is not read; nor is one that goes off again while the card stays there (Bridge from
Below's Zombie for each creature of yours dying counts once). 439 cards have such an ability;
101 move in the card-draw number (Deathless Pilot 0.30 / 0.51 / 0.46 to 0.44 / 0.45 / 0.61,
its use rate each turn out replaced by the share of games the card leaves, at 0.95;
Soul of Innistrad 1.69 to 0.75 and Runehorn Hellkite 1.83 to 0.94 on limited, a once at the
cast moved to the leaving), four in the removal number on your own side (Necrosavant, Nim
Devourer, Tymaret, the Murder King and Gollum, Patient Plotter: a sacrifice of your creature
in the cost, once), Colossal Rattlewurm's mana (1.19 to 0.28 on limited) and Bridge from
Below's `bodies` (1.17 to 0.81). Dauntless Cathar, Fanatic of Rhonas and Honored Hydra moved
with A3 (their graveyard cost exiles the card) and do not move again; Vengeful Pharaoh's
removal moves to the turns it leaves, its count kept and its taking no different there. Those
counts were each cast copy's; the review's first fix round weighs them by the card having left
(its finding 1): 46 cards move in `bodies` (Mother Bear 1.46 to 0.93 on limited, Champion of
Wits 0.61 to 0.44, Glyph Keeper 0.61 to 0.35, Suspicious Shambler 1.19 to 0.80, Bridge from
Below 0.81 to 0.20, Dauntless Cathar 0.84 to 0.44), 24 in the removal number on your side
(Necrosavant 0.59 to 0.26) and three on the opponents' (Vengeful Pharaoh 0.51 to 0.24, Soul of
Shandalar, Carrionette), which leave Commander's removal row (0.60 / 0.69 / 0.57 to 0.36 / 0.39
/ 0.41, under its line); the card-draw and mana numbers do not move.

**A Saga's later chapter** (D1). Chapter N goes off N - 1 of your turns after the Saga enters
(CR 714.3c: "As a player's precombat main phase begins, that player puts a lore counter on each
Saga they control with one or more chapter abilities"), so it is counted only in the games that
reach that turn: the one helper both numbers share, `impact.at_chapter(profile, chapter,
board)`, now scales each use it moves by the board's reach of the later turn over its reach of
the turn the Saga came (a turn past the board's last drops). Before, the use was moved to its
turn with its count kept, as if every game reaching the cast reached chapter III. Nothing reads
the Saga staying for a one-shot, so nothing else is scaled. 237 cards have a chapter II or
later; 36 move in the removal number on the opponents' side and 38 on yours, 75 in the
card-draw number, none in `bodies` or the mana number, and no card crosses a row's line: All
Good Things... 3.81 / 4.38 / 4.75 to 3.16 / 3.73 / 4.24 cards, Heaven Sent 4.97 to 4.06,
Genesis of the Daleks 0.84 / 0.89 / 3.67 to 0.36 / 0.46 / 2.23 creatures, Trial of a Time Lord
2.03 to 1.77 and Vault 11: Voter's Dilemma 1.55 to 1.21 on limited. A chapter I, as the Saga
enters, does not move (The Eldest Reborn's edict).

**Two tuner reads outside the numbers** (the review's finding 2). `reads.unit_repeats` is read
by `card_reads.makes_tokens_repeatedly` (the polymorph fodder admission,
`signal_specs/data_3._polymorph_fodder_body`, and an order in `_tuner/issues.py`) and by
`_tuner/metrics._engine_reason` (the limited closer read), so A3 and A4 change them. Over the
whole Commander-legal pool against local main 5cb9fc51, after the fix round
(`~/mtg/tuner-work/cause-graph/impact/slice-2a-fix1/tokdiff-5cb9fc51-1f294597.txt`; the review
counted 33 and 11 before it; Tatsumasa, the Dragon's Fang and Pillar Tombs of Aku are restored
by finding 3's fix, and the fix round flips nothing new; `plays_extra_lands` does not move):
`makes_tokens_repeatedly` turns false on 32 cards: Awaken the Sky Tyrant, Bridge from Below
(debatable: it goes off again while it stays in the graveyard), Dauntless Cathar, Defenders of
Humanity, Demonic Covenant (wrong: phase drops its mill condition), Eternal Student, Expendable
Lackey, Fairgrounds Patrol, Ghoulcaller's Accomplice, Goldmeadow Nomad, Heron-Blessed Geist,
Illustrious Historian, Inquisitive Puppet, Kathari Bomber, Leering Onlooker, Mechtitan Core,
Monkey Cage, Mother Bear, Myriad Construct, Nearheath Chaplain, Nurgle's Rot (debatable: it
returns to its owner's hand), Parasitic Implant, Photosynthetic Physician, Pinnacle Starcage,
Promise of Bunrei, Robot Domination, Seasoned Pyromancer, Sengir Nosferatu (debatable: its
Bat's own ability returns it, which the walk does not read), Spider-Slayer, Hatred Honed, Stoic
Grove-Guide, Suspicious Shambler and The Fantasticar; the limited closer read loses its reason
on 9: Bridge from Below (debatable), Defenders of Humanity, Demonic Covenant (wrong), Mechtitan
Core, Monkey Cage, Nurgle's Rot (debatable), Pinnacle Starcage and The Fantasticar
(`creature_engine`), and Throwing Knife (`repeat_reach`). The rest are corrections: each
ability spends its card.
