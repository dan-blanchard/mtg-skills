---
title: A card's own counts in limited: its casts, the uses of its abilities, its stay
files:
  - mtg-utils/src/mtg_utils/data/own_counts.json
kind: measured
script: listed.py, given.py, count.py and attach.py, kept with the measurements outside the repo (impact/count-own/, impact/mend-own-data-2/, impact/counts-file-3/by-deck/), then mend-granted-lines/count.py and mend-granted-lines/attach.py, then write_down.py and write_done.py (impact/mend-popular-gaps/), then lost_casts.py (impact/mend-last-look-b/), then taken.py, their_turn.py and write_taken.py (impact/mend-last-cards/), then count.py, warp.py and build.py (impact/own-casts-2/), then count.py and build.py again (impact/mend-own-casts-2/: `casts` of the cards with a second cast), then add_still.py (impact/own-shares/: `still`), then write_hands.py and write_mantle.py (impact/mend-judged-top-price/: `drawn`, `hand_given`, Lunarch Mantle's `handed`), then counts.py and write_shares.py (impact/mend-judged-top-often/), then hands.py and write_hands.py (impact/known-top-a/: `hand_given`, `cards`, `exchanged`, Narset's `drawn`), then amounts.py and write_sizes.py (impact/unread-shapes-unsized/: `sizes`, `met`) with impact/mend-unread-shapes-unsized/met.py, then asks.py, count.py, scale.py and write_scale.py (impact/ceilings/: `average`), then count.py and write_met.py (impact/mend-next-86/: `met` of three lines), then ransom.py and write_ransom.py (impact/mend-unread-top-parser-2/: Hold for Ransom's `handed`), then p1_uses.py and write_p1.py (impact/mend-next-88/: the sacrifice lines of five creatures, under ids the map holds as unmatched or shared), then p2_treasures.py and write_p2.py (the same folder: `treasures_spent`), then p3_bomb2.py and write_p3.py (`kills`), then p4_breaker.py and write_p4.py (`no_creature`), then p6_powerups.py and write_p6.py (`as_it_came` of two), then p7_station.py and write_p7.py (`station_taps`), then write_scale.py (impact/ceilings/) again and write.py (impact/own-scale-1/), then returns.py and write.py (impact/mend-returns-90/: `returned`), then halves_onecopy.py (impact/mend-next-91/) and write.py (impact/open-top-3d/: `casts_half` and `half_followed` of the thirteen Omens, ruling G817), then count.py and write.py (impact/mend-next-93b/: `followed` of a spell), then write_marks.py (impact/next-92/), last of all
sha256:
  - 72347c84c04ac0cc393721803de487e88e4003ce63d0f76d931900b1ed8e7f2f
---

## WHAT IT DOES

For every card the recorded limited games hold often enough (500 copies or more, 25 sets), one entry by oracle id: how often
an average copy was cast, by its player's own turn; how often each of its abilities was used, by own turn; of an offer that
costs something, the share that was taken; for an artifact or enchantment without a body, how long it stayed, by the turn it
arrived and each later one, with the number of copies each row stands on. Copies are those the player held: drawn, searched
for, or gained some other way; a copy that comes back to hand is no new one. Each turn's count is divided by the share of the
card's own copies whose game lasted that long and multiplied by the same share of all nonland copies of its set, so that a
card that shortens or lengthens games is not paid for that here.

The file also says from how many copies on a card's curve by own turn is its own (`own_curve_copies`, 3,000): the kind's curve
put at the card's own level misplaces 11% of the casts, where chance alone would misplace 1 to 2% of so many copies. Under it
only how often the card is cast is its own.

An ability is named by the key of its printed paragraph (`_card_ir/unit_text.paragraph_key`); no words stand in the file.
Each entry carries its mark, set by `links/own_counts.lines` from the typed unit: `own` (the card itself sets it off: the
count takes the place of our reading), `ceiling` (it asks what else its player has: with an `average` beside it the count times that share is
read, or bounds our reading, below; without one our reading comes down to the count, `ceiling_times` it on the one line that has that, and never up), `printed
only` (other cards set it off), and from the count itself `silent` (a trigger logged less than once in a hundred copies, or an
activated ability nobody used once: a player's own use is always in the log, so a rare one keeps its small count) and `at least` (below).
Beside a mark of the count itself the file
keeps who sets the line off (`set_off`), so that no number ever comes to the lists of what a card asks of its deck.
`links/own_counts.py` reads the file, for the limited board alone. No game's result was read for it, and no sealed test set.

A use belongs to the card in every game in which its player's own DECK holds the card: a copy milled, looked at, fetched or
copied is the deck's own, and what only the opponent's deck brought (a card taken or handed over) counts for nobody. It is divided by
the copies seen, so a line used from the graveyard holds the uses of its milled copies too: what the card adds to a deck, and no
reader takes it off again. A use is every place the log's turn list gives the ability. Now and then it gives one use two places: of abilities that
end their own permanent, which a copy can use once, 2.6% of the uses with a target are more than the copies there, and .3% of
those without (`doubles.py`). It is not taken off.

**The log leaves triggers out.** Why: in the older sets two triggers put on the stack at the same moment are BOTH left out,
and one alone is listed. So a set's share is a fact about what comes at the same moment (with two copies of a card out,
its trigger is listed almost never), not about a card. `listed.py` lays the uses of plain lines (no "if", no "may", no target, an id of their own)
beside the events themselves, which other columns of the log hold: attackers declared, permanents that came and stayed, deaths,
unblocked attackers on a turn with damage, spells cast. Over all sets it lists 0.97 of arrivals, 0.98 of upkeeps,
0.92 of attacks, 0.90 of deaths, 0.90 of hits on a player, 0.78 of the casts a line waits for, 0.78 of other
creatures' arrivals, 0.68 of their deaths. The set decides, and in a set how many triggers go on the stack at once: with
two attack triggers together the older releases list next to none of them (LTR .00, DMU .00, MKM .07), the newer ones nearly
all (BLB .95, FIN .92). **An arrival is a copy that came face up.** DSK and MKM put cards face down under their own names (manifest dread,
cloak): such a copy has no text (CR 708.2a, 708.3). There a copy arrives only if it was cast, had been cast before and came
back, or (from then on) its own ability is logged while no face-up copy is out; while it lies face down its attacks, hits,
deaths and steps are not its lines'. A card put onto the battlefield face up any other way cannot be told and is not counted.
Morph and disguise cards cast face down cannot be told from face-up casts; their lines are not counted by events.

So of a kind the log lists more than a twentieth short:

- a line that goes off with every event of its own card (it attacks, dies, hits a player; "enters or attacks": both) is counted
  by the events (CR 508.3a, 603.5), also where its id cannot be told from another card's;
- a plain line other cards set off is counted by their events on the turns it was out all through, else as the next;
  so are "your second spell each turn" and "attack with three or more", by what the board shows, in every copy that is out;
- a line with an "if", a target that must be there, company, a second face down (disguise, morph) has its listed uses divided by
  the share listed on the plain lines of its own set, with as many attackers or in the same stretch of turns;
- "when you cast this spell" is counted by the card's casts, or raised as above and never past them;
- of a step no plain line of the set tells (AFR's end step), in a set that lists other kinds short, the kind's share over all
  sets is used;
- where else fewer than 500 events tell a share and the set lists other kinds short, or where other cards set the line off and
  the share is under a half (its plain lines then lie as far apart as .00 and .50), the count is a LOWER BOUND, marked
  `at least`. It lifts our reading only of a line the card sets off itself, and never takes it down; a line other cards set
  off, or one that asks what else you have, keeps the average deck's reading (its holders are built round it).

`discards` beside a card's casts is the share of them on which the discard was made that its own line lets you off ("unless you
control another creature with power 2 or less"): own turns of one cast with a discard, less what the same games' own turns next to
it discard anyway (`impact/open-top-numbers/discards.py`; Rush of Inspiration and Waterbending Lesson, counted before by another
program, come out .238 for .240 and .608 for .625). Two cards: Splitskin Doll, Chart a Course. `write.py` of the same folder
writes it, after every other program.

`listed` beside a line is the share of its count the log has as uses: 969 lines have one and are not `at least`, and 236 are
`at least`. Kinds nobody
asked (a discard, a sacrifice, life gained, a second draw) stand as the log lists them.

**What a card hands to its bearer** (`handed`, beside `lines`). "Equipped creature has 'Whenever this creature attacks, you gain
1 life'": the log writes each use as the equipped creature's, under a number of its own that Arena keeps behind the card that
hands it out. Counted for 22 Equipment and Auras (`mend-granted-lines/count.py`), in the games whose player's own deck holds
the card or who held a copy, over the same copies and at the same reach as `lines`, raised by the share of such events the log lists. For a line that
offers something (Sunfire Torch, Spare Dagger, Dire Blunderbuss), `accepted` is how often its "when you do" followed; the log lists an
offer that was taken less often than the set's other attacks (.62 to .69 of them, for .85 to .87), so the offers are marked `at least`:
that share's figure, or turn by turn the more of the offers listed and of the "when you do"s, whichever is more. `accepted` is then the most
it can be, and the uses times `accepted`, the offers taken, hold. Of the 21 with an earlier
count of the same number, every one is that count to the last use. Two triggers handed out by one paragraph are not told apart and not in it, nor is a number whose words no source gives
(Combat Research). The opponent's list is read for a creature of theirs (Morgul-Knife Wound). Someone else counted
17 of the 22 blind (impact/recount-granted-lines/): as listed each is the same within .1%, and the offers above are its find. The five
left (Sage's Nouliths, Trickster's Talisman, Dire Blunderbuss, Summoner's Grimoire, Cement Shoes) no number reads. An ability to activate that a
card hands on is counted the same way for two cards. Of Lunarch Mantle ("{1}, Sacrifice a permanent: This creature gains flying until end of turn", number
64520): 6,194 uses over 14,269 copies, raised by nothing, since the log lists what is activated; the reviewer's count of all games is 6,236
(`impact/mend-judged-top-price/mantle.py`, `write_mantle.py`). Its price is held to it.
Of Hold for Ransom the one who pays is the other player: the enchanted creature's controller alone may activate "{7}: Hold for Ransom's
controller sacrifices it and draws a card" (CR 602.2, its ruling), number 149362, so the uses are read in the OPPONENT's list, in the games whose
player's own deck holds the card: 21,698 over 102,627 copies, .211 (.206 at the reach of all cards), no turn of theirs raised. On 21,596 of the
21,680 turns with a use a copy of the player's leaves the battlefield that very turn, and on 20 of the 5,434 turns the player's own list has one
(there it is the opponent's Aura, which goes on 5,332 of them) (`impact/mend-unread-top-parser-2/ransom.py`, `ransom_check.py`, `write_ransom.py`).
Nobody else has counted it yet.

**The casts** are a copy's first cast from the hand, but for the cards with `cast_from`: a plotted or suspended card, or one
its own ability exiles to be cast later, counts that cast from exile too (CR 702.170d, 702.62a); a Siege, whose cast the log
hardly lists, its copies that left the hand and were not discarded. A curve that scaling carried past 1 is cut there.
Of a card that is no creature and can be cast face down (disguise: two cards), `casts_down` is the part of its casts made so: the log
lists it among the creatures cast that turn, and among the lands played or the other spells where it was not (`c1b_down.py`: .474 and .673 of
the copies seen, .497 and .70 by the reviewer's own count of every such cast). Of a creature the log's list is the same either way.

**The first casts of a card with a second cast** (its `casts`) come from the count of the second ones: on the player's own
turn the listed casts, at most the copies the hand lost that turn, so that a cast from the graveyard beside a copy in the hand
is no first cast. Every other card's `casts` are as `seen` pairs them.

**The second casts** (`casts_again`, beside `casts` of the 109 cards with flashback, harmonize, escape, rebound, paradigm or warp): the
casts of the same copies that come after that first one, by own turn, on the same scale, so the two divide (a paradigm card's may pass 1: its copy
is cast every turn). A cast no copy leaving the hand accounts for is one from elsewhere; how it is given to a copy, and what is left out, says
`a-spell-cast-a-second-time.md`. Of a warp card `casts_warped` is the part of `casts` made for the warp cost (CR 702.185a: the copy is exiled at the next end
step): the share of first casts whose copy is no longer there as that turn ends, less the share of the same cards' second casts, always at the full price, that are
not there either (.03 to .05). So a copy that stays is `casts` less `casts_warped` and with `casts_again`. The control: how many ends of one's own turns
a copy of 26 warp creatures stands there, by the logs' own lists, is .98 of what that gives, and .97 for the 101 other creatures of the set; by the first casts alone it
was 1.35. Timeline Culler, which is cast for its warp cost from the graveyard too, has no `casts_warped`.

**The share still out as the game ends** (`still`, beside `stay`): of the copies that came, how many lay there at the end of the game's last
turn. The count that wrote `stay` and `came` had it (`still_out` over the arrivals, `counts-file-3/by-deck/counts.json`); `add_still.py`
(40059907ab90e0d7) lays it beside them and touches nothing else. What a card's own lines end can be no more than the casts less this share, so a
reader needs it to know what is left for a line nobody counted. Another count of the same logs by its own queries (`impact/own-counts/stay_rows.json`)
gives, a copy seen, .024 more on average over the 850 cards both hold; the farthest are cards that begin the game in play. Only of a card of one face: a Room lies there under the
name of either door and a card that turns over under its back's, and the count followed one of them (for ten Rooms `stay` itself is far
too short by the same cause: Dazzling Theater 0.0 turns, the other count 3.3).

**The share of an offer that is taken** (`accepted`). Of 52 lines their own "when you do" tells it (CR 603.12), of 33 a discard on that
turn. Where a permanent is given up and no "when you do" follows (34 lines), it was read until 2026-12-26 by "a permanent of the asked kind
gone that turn", called the most it can be; it was the least: the log's lists do not show a basic land given up for another of its name, a
card that came back and was played again, or what kind a token is. Now it is told by WHAT THE TAKEN OFFER DOES that turn (`taken.py`): of
the own turns with one use, those that show it (two cards drawn or more, three life, a land in play that was not played, a creature that was
not cast, a card back in the hand or searched for, a permanent of theirs gone), less the like turns of the same games without a use
that show it too (same own turn, attackers and other spells cast), over what is left: (with - without) / (1 - without). For a line no attack
sets off, "a permanent of the asked kind gone" is read the same way, by the printed kinds and turn by turn. The control are the lines
whose "when you do" is known: a card drawn .813 for .828, three Treasures made .470 for .473, their permanent gone within a tenth on
the seven that destroy it, exile it or deal it the creature's power (.881 for .813, .866 for .914, .858 for .918, .845 for .871, .561 for
.621, .533 for .568, .734 for .797). It does not hold on the two of OTJ (Unscrupulous Contractor .806 for .679, Ruthless Lawbringer .825
for .679), where the log leaves the "when you do" out: with exactly the two cards drawn that Contractor gives, it is listed on .82 of
the turns. Those two keep their "when you do", which is too low.

Six lines do something no list shows (a counter, a boost, a surveil), and all are offered again and again, at each attack. A line offered once, as its card
arrives, is taken .57 to .95 of the times, one offered again and again .44 to .78 (Scavenger's Talent, which asks for three permanents, .28). They take the pooled share of the counted lines offered
again and again that give up the same kind of thing, `accepted_from: carried`: .615 for another creature (six lines, .47 to .65), .564 for an
artifact, a creature or artifact, or a token (six lines, .44 to .78). Three keep the least it can be, `accepted_from: at least`: the lines
two cards set off by spells (an artifact of theirs gone that turn), and Braids, whose card is drawn only where the opponent gives nothing up.

**An offer to give up the whole hand** ("you may discard your hand. If you do, draw two cards": Vaultguard Trooper, Byway Barterer) is taken
most often with nothing in it, and a discard misses that. `drawn` is its share by the two cards drawn that turn, less what the turns with the
card out and no offer draw: .627 of 7,336 and .558 of 16,236, where the discard tells .323 and .337; `hand_given` the cards given up at each one
taken, .65 and .76. A second count by another program: .647 and .584, .65 and .76. Their `accepted` stays in the file as the least it can
be, as does that of Sauron, the Dark Lord, whose takes nobody counted (`impact/mend-judged-top-price/hands.py`, `write_hands.py`).

**The hand given up, on three more cards** (`impact/known-top-a/hands.py`): the cards discarded on the turns of the player's own on which the line
was used once: Battlewing Mystic .672 (14,592 uses), Fugitive Codebreaker .541 (3,091; the log lists none of a player's draws and few of their
discards on the other player's turn), Stoke Genius .585 (25,328 casts, `hand_given` beside the card's name: a spell has no line of its own).
Each drew what it prints (2, 3 and 2) on the turns where nothing else was logged. **Narset, Jeskai Waymaster** draws as many cards as spells were
cast that turn: an offer was taken where that many cards came and that many are the hand as the turn ends, less how often a turn of that many
spells shows that without her (.6% of one spell, 1.9% of two, 4.2% of three): .344 of 15,606 (`drawn`), 2.05 cards each (`cards`), .99 given up.
**"Discard any number of cards, then draw that many cards plus one"** (Colossus of the Blood Age): `exchanged`, 1.05 cards discarded on its
player's own turn, over the 2,885 turns that show one card more drawn than discarded. Counted once each: nobody has counted them again.

**An offer nobody pays for** ("you may exile it. You may play that card from exile this turn") is not told by the uses, for the trigger goes on
the stack before the player chooses. Of one card what the taken offer does shows in the log: a creature of the player's that was
blocked and is cast again on that turn. `done` beside the line's uses is how often that came, by own turn (`c3_norin.py`: 13,821 such
casts after 41,586 uses, less the .061 a blocked attacker that games without the card have, for a second copy cast on the turn: .272 of the uses). Someone
else's count of the same, by the creatures that were out before the turn: 11,876 casts.

**The second time in one turn** (`second`). "If this is the second time this ability has resolved this turn": of the line's logged uses, the
share that is the second of its number on its turn, on turns with one copy of the card about at most (a second copy's ability counts its
own). Asked of the seven cards that say so (`impact/mend-judged-top-often/counts.py`, part S), and written for the three whose sets list
such triggers whole: Tannuk, Memorial Ensign .243 of 46,406 uses, Harvestrite Host .223 of 108,390, South Pole Voyager .263 of 50,411. In
SNC and LTR two triggers that come at one moment are both left out, so the four cards there would read low and have none. What a second
use gave shows: on Tannuk's own turns with two uses .95 cards more were drawn than on those with one. A reviewer who did not see this
count had .237 of its uses.

**A forage** (`accepted`). It stood as an offer that costs nothing. Curious Forager's "when you do" has a number of its own: 33,246 of
43,127 arrivals, .771. Treetop Sentries draws: of 71,223 own turns with one use, .847 drew a card more, of like turns of the same games
without one (same own turn, as many other spells cast) .090: .836. The same way of counting, asked of Curious Forager by the card that came
back to the hand, gives .751 where its "when you do" says .754 of the same turns (`forage_control.py`). The third card that offers one,
Bushy Bodyguard, puts counters, which no list shows: it has none.

**What a line sets up for the turn** (`followed`). Captain Howler, Sea Scourge: "Whenever that creature deals combat damage to a player this
turn, you draw a card" has a number of its own, 7,645 uses after 17,236 of the discards: .444. It stands on no turn without combat damage but
three of 6,661, and with it .95 cards more are drawn.

"When you next cast a Lesson spell this turn" (Jeong Jeong, the Deserter .662 of 5,879 uses), and an instant or sorcery (Loki Laufeyson .882 of
4,798, Cursed Recording .974 of 4,970), are the same: the count of the line and of what it set up, both in `impact/count-own/counts.json`.

A spell that hands a creature a trigger for the turn has no line of its own in the log, so its `followed` stands beside its `casts`. Dreadmaw's Ire
("whenever this creature deals combat damage to a player, destroy target artifact that player controls"): 17,904 uses after 32,115 casts, .557,
where any attacker of an average turn hits .44 of the time. It is cast on an attacker that gets through: .90 of its turns deal combat damage.
The log lists the trigger only with its target there (CR 603.3d; .80 of the turns with a hit and an artifact of theirs, .04 of those with a hit and
none), so no reader asks for the target again. On its turns .82 artifacts of theirs go, .24 on like turns without it: .575 a cast, .91 a trigger.
Counted twice, each without the other's figures (`impact/mend-next-93b/count.py`, `verify-next-93/report.md`): the same.

**The size of a use two creatures make** (`size`). Backup hands Voldaren Thrillseeker's "It deals damage equal to its power" to the creature that
gets the counters, for the turn (CR 702.165a), and the log names both by one ability. Of its 13,825 uses .476 came on the turn it arrived; of
3,894 of those with one creature gone, .719 were the other's: printed power 2.15, and the two counters. The card's own dealt 2.63 as it
came and 2.22 later (54 and 59 turns on which the opponent's life fell and nothing else could have done it): 2.93 a use. LOW: on such turns
the other creature dealt 6.7 where 3.5 is printed on it.

**What the average deck has of the thing a line asks for** (`average`, beside the `ceiling` lines). "Activate only if you control a legendary
creature": the players who hold the card build for it, so their count is no average deck's. `asks.py` reads from the typed tree what each such line asks for
(540 lines: what must be out, tapped, given up, have attacked, have entered or died that turn; a chance, or a number where each use takes some away).
`count.py` counts that thing, one set at a time, in the same games, at the end of each of the player's own turns up to the last on which the line is used: for
every deck of the card's sets (A), and for the decks that hold the card on their turns without a copy out (H). What is there beyond H on their turns with a copy
out is the card's own (its body, the tokens it makes: o), and comes to both alike: `average` = (A + o) / (H + o), of two chances the one or the other
(`scale.py`), each own turn weighed by the line's uses on it. Where the thing is an event (an artifact that came this turn) no own part is taken.
A share of .95 and over is no difference: the line is marked `own` (its `set_off` stays `ceiling`), 145 lines; but where the holders have under .9 of what
anyone has, and it is no rarity (.1 and over for both), the share is over 1 (26 lines, most of them cards that eat what they ask for). 256 lines have an `average`.

**Your attack** (`asks_attack.py`, then `count.py` and `scale.py` of the same folder, then `write_scale.py`). A line your attack sets off is no other card's doing: its `average` is the average deck's
share of own turns with an attack over that of the decks that hold the card, or, where it asks for a kind or a number of attackers, the same of the share of attack turns that have them.
An attack count that asks nothing beyond the attack stands as it is (G807 (2)). A target that must wear an Equipment or an Aura asks for attack turns with one in play
(the replay data holds no attachments: `impact/mend-own-scale-1/asks_attack.py`).
A line whose event nobody has read keeps its own count whole. `write.py` marks these, and the lines that ask of the turn what another line of the card brings.

**The casts of a prepare spell** (`casts_prepared`, 36 cards). The log lists the cast of the copy (CR 723.3c) by the spell's own number. Counted by own turn, one made on the other player's turn with the own turn
before it, at the reach of `casts`; the raw totals agree to the cast with those `count.py` had counted by name for the 32 whose spell's name is no other card's (`prepared.py`).

**How many tokens a use made** (`sizes`, `tokens`, 29 lines: those that make a number the card counts and no file holds). What came to the board on the turn of the use, by the token's own name,
less what as many of the same games' other turns bring, over the uses; not on a game's last turn. Ten lines that print two or three read 1.79 to 1.94 and 2.86 to 2.88 by it, so a figure is the least it was.
Left out: a number our own reading has above it (Assemble the Legion: 2.43 by the ordinal of each logged use, `ordinals.py`, 1.94 by this way), fewer than 100 uses, tokens that are gone by the turn's end, and a size under one of tokens that can be (`made_lines.py`, `made.py`).
Under 1 the product is read. Over 1 the holders' count is the least that is read and the product the most, and our own figure stands between the two: nobody
saw what the average deck would do with more. The other
144 stay without: nobody can count what a graveyard holds, evidence, energy, exploit, a second spell of a turn before, power put on by others. The control: the
kinds in play by set of an earlier count (`known.py`) agree. Thirteen lines were aimed at a kind the card itself is, and are marked `own` by the tree.

**A small hand** (`hand`, beside a card's casts). "If you would draw a card while you have no cards in hand" is no ability the log lists. Counted
instead: of the player's own turns that began with the card out, the share whose hand held no more before the draw. Blood Scrivener .127 of 14,727
turns, Phial of Galadriel .194 of 54,421, Quantum Riddler (one card or none) .169 of 6,153; the same games' turns without the card out have
.045 and .020. Marina Vendrell's Grimoire has 155 turns, too few. `counts.py`, parts B, D3 and H.

What an ability id of the log says is taken from the tables of the earlier counts (`impact/e28-cards-<SET>.json`), which leave out
the second faces of two-faced cards, the keywords and what stands behind another ability; for those from Arena's own card table
(`given.py`). On .97 of the uses of the ids so given the face that has the ability stands there or is cast that turn, on .995
the card. A second face's "when this enters" is counted at its own id: it does not come with the cast.

The words of an ability come from the log publisher's own card list and, where that list leaves an ability out (a second face, a
keyword, an ability behind another), from the game's own card table, by the ability's number. Nine numbers that neither names could only
be told by leaving out all others; that way found 57 of 60 known ones, under the bar set for it, so those nine are not counted.

Not in it, each with its reason in the script's own output: an ability whose log id several cards of a set share where it
cannot be told whose use it was, a plain "when this enters" (that is the casts), mana abilities (the log hardly holds
them), the single modes of a choice, and cards or abilities of fewer than 500 copies. Those keep their kind's reading.

## WHY NOTHING WE HAVE CAN DO IT

The counts that stood before (`arrival.json`, `use_turns`, `event_rates.json`, `back_faces.json`, `offers_taken.json`, the stay
by type and mana value) are pooled over kinds of cards: a use rate by what an ability costs, a cast curve by mana value.
None holds a card's own figure but the turned faces, and the comparison of our uses with the log
(`impact/uses-key/`) found abilities of a fifth to three tenths of the play, by release, off by more than a half.

## WHAT THE OWNER SAID ABOUT IT

Rates are measured, never guessed or pooled where a card's own can be had (the measurement rules of 2026-12-01). A line
that other cards set off is worth what the average deck gives it, and the rest is fit (decision 259), hence the marks. A
figure is used only for the kind of card it was counted on (2026-12-16): the file is read for limited alone. A count is
checked before anything reads it: on 2026-12-24 someone else counted 31 of
the cards blind, with queries of their own over the raw turns (92 entries of casts and uses, five accepted shares, four stays), before
seeing this file. Every number of casts and uses is the same, set by set. The copies differed by 1 to 5% on four cards, because the
second count let a copy's own cast explain how that copy came to the hand; with that taken out they agree within .3%.
The review of 2026-12-25 found the attack triggers short, by the attackers and by what cannot come without its trigger (CR
603.12), and the casts of plotted cards and Sieges missing; the events, the marks and the casts above are its mends. The same day
the question whose use it is was settled as above, and someone else counted 24 cards (48 abilities) blind by that rule: on the file's own
scale every figure is within 1.2%.

The programs that wrote the file as it stands, by sha256 (first 16): listed.py 86fb9e7e0f29c83a, events.py 57f775ced457c4c5, count.py cfdb1e49b91d1515, put_together.py 15dd1807b137e5b6, attach.py 823f3fb141bd52b0; for `handed`, mend-granted-lines/count.py 83f1bfadbc448483 and mend-granted-lines/attach.py b5f3a66c6e01841d, run after attach.py each time.

`sizes` stands beside 34 cards whose line counts how many cards or how much life one use of it brings and whose count no file
holds (Keruga, the Macrosage's other permanents of mana value 3 or more). One use is one place of the line in a turn's list; of a
spell, one cast. Every turn's inflow (cards, or life lost less combat damage; a gain that stands in the combat column, with it) is
modelled as the turn number, the hand before and what every other logged thing of that turn brings elsewhere (casts, abilities of
both players, attackers), fitted on the same side's turns without the line; a use turn's size is what is left, over its uses, the
two players' turns pooled by uses. None has fewer than 100 uses. TWO COUNTS AGREE: the program that writes the file and a
reviewer's own, written first, give the same figures but for three (a tenth apart and two errors: Asmodeus the Archfiend's cards,
read as the life lost since the card says so; Niv-Mizzet, Guildpact's life and damage, read as its cards, one X in the text).
On six lines whose count is printed (4, 3, 3, 1, 1, 2) it gives 3.96, 2.90, 2.96, 1.02, .98, 1.99: within 4%. The way used
before it, the line's turns less turns with as many other spells, read 3 to 15% low and is gone; Midnight Snack alone keeps
its figure (5.8: the life of that turn was 6.1 by the board, the new way reads 5.1).
`met` is the share of a line's logged uses on which its own condition held: of Hellish Sideswipe's draw the cards a cast drew
(.240, the reviewer's .24); Demonic Junker's arrivals with a creature of yours destroyed outside combat on the turn (.168; a
reviewer had .20); Cecil, Dark Knight's triggers with the life at the turn's end at 10 or less (.195, the reviewer's .195).
Of three lines paid with "Sacrifice another creature" that ask what was given up (mend-next-86/count.py and write_met.py): of the
turns with one use and one creature of the player's fewer than the turn before and its casts leave, those whose creature was of
the kind: Gríma Wormtongue's legendary ones .290 of 9,630 (.399 at most over all its turns), Shilgengar's Angels .005 of 2,695
(.011 at most), Boneyard Desecrator's outlaws .671 of 6,227 (.734 at most; a Treasure is still there at the end of .82 of those
turns, of .06 of the others). An attacker given up is filed by the logs as killed in combat, so those are not left out. NOBODY
ELSE HAS COUNTED THESE THREE YET.
The hands given up are counted the same way as the sizes (`hand_given`; of Wheel of Potential, whose hand is exiled, the
cards drawn less the hand's gain). No game's result was read, and no sealed set.

`casts_lost` stands beside four cards (Ugin, Eye of the Storms, Craterhoof Behemoth, Ureni, the Song Unending, Death Begets Life):
the logs of their set hold no record at all of the turn such a card is cast on. Of the permanents, the share of a copy's first
sights on its owner's board that fall on a turn with nothing logged and lands enough for it: .60, .57, .28 (every nonland permanent
of every set was looked through; no other of 500 sights loses a quarter that way but those that begin the game in play). Death
Begets Life is never seen lying there; it was cast on .07 of its copies, limited's other noncreature cards of its cost on .48. Their
`casts` are what is left and nothing reads them: they are cast as often as their kind. Their lines stand for the turns after.

## HOW IT ENDS

The same script over more sets replaces the file whole; it is never edited by hand. A move of the pin that cuts a card's
paragraphs another way leaves entries no unit answers: `own_counts.orphans()` lists them, and their kind's reading serves until
the file is written again. The few uses the log lists of a mana ability are left out: it uses no stack (CR 605.3b), so they are no count. If players' logs stop being published, the entries stand for the sets they name and no other.

**A power-up made as its card came** (`impact/reading-b-1/power-ups/count.py`, `write.py`). Power-up costs less by its card's
mana cost on the turn the card entered (CR 702.193a). `as_it_came` beside the line's uses is the share of them made on an own turn
on which the card was cast, in the logs of MSH, the one set with the keyword: `min(uses, casts)` of the turn over all uses, those on
the opponent's turns among them. 21 lines, .07 (Stature, Size Shifter) to .77 (Ninja of the Hand). Left without: a card with flash,
whose casts on the opponent's turn the log does not list; one of under 500 uses; Kang the Conqueror, whose uses here are twice the file's.
A creature that came another way than by a cast is not seen (low). The logs hold which of a set's abilities a use was by its number.

**An attack alone the log lists for neither line** (`impact/reading-b-2/talisman/count.py` 874de9651cff1a15, `write.py` 648ff49be228f6c8). The logs of AFR leave
out two triggers put on the stack together, so an attack alone with Reaper's Talisman, which sets both of its attack triggers off,
stands on neither of its lines. It is seen by what it does: its player gains exactly 2 on an own turn with one attacker, less the
share of such turns without the card (24,543 of 35,286 turns with one attacker; none of 30,157 turns with no attacker, none of the
5,760 with two or more). The line "attacks alone" reads 1.655 a copy seen, "attacks" 1.89 (those and the .235 the log listed), both
`own`. A turn that gained 2 and something else is not seen (LOW). One card, one set; it wants a second count, blind.

**A trigger's discard, and what lets it off** (`impact/open-top-2d/trigger_discards.py`, `bookworm_offer.py`, `let_off.py`, `write.py`).
`discards` beside a line's uses: own turns with one use logged and a card discarded, less what the same games' own turns without a
use discard, by turn number. A trigger that always discards (Bellowing Crier, 57,260 uses) reads .996, three that never do -.01 to
.01. Uses on the other player's turn are left out: the log lists no discard of yours there. `accepted` of Oblivious Bookworm: its uses
that drew past the regular draw, over the same of a use that always draws. `let_off`: what the average deck of the set has of the thing
asked over what the holders' decks have, on turns without the card out; a graveyard of seven is told by creatures that died, instants
and sorceries cast and discards (no mill), a face-down permanent by the spells and abilities that make one: both low on both sides.

**The cards a return spell brought back** (`impact/mend-returns-90/returns.py`, `write.py`): `returned`, beside a card's `casts`. Over the
own turn of one cast: what the hand holds at its end and what was cast, played, discarded or foretold, less what it held before and what
was drawn or tutored, by card id, a spell half's id taken as its card's (Adventure, Omen), the spell's own copies left out. Each cast
counts up to the most its spell can bring (read off its text; of a spell of X, what the turn's mana pays for: Divergent Equation) and no
further: like turns are not taken off, for the turn's mana went into the spell. The reading is a little HIGH: what else came back on a
cast that brought fewer than the most stays in, at most about what a plain kill spell's turn shows (Claim the Precious .034 of 134,600
casts). Casts on the other player's turn are left out: draws there are not listed. Sam's Desperate Rescue, which returns exactly one,
reads .977 of 89,687 casts.

**A life total above its start with the card out** (`impact/open-top-2d/elenda.py`, `write.py`): `life_above`, by how far above 20 a
line asks, the share of the own turns with the card out: the mean of those that began so (31,262 for Elenda, Saint of Dusk) and those
that ended so (44,917). The same games' own turns before she came end above 20 on .23, by ten on .01.

**Which mode a use took** (`impact/open-top-2d/attacks.py`, `attacks2.py`, `write.py`): `modes`, beside the uses of Silent Hallcreeper's
trigger, in printed order. The card is told by the cards drawn on the turn of the first, second and third hit beyond like turns (over what
a sure draw shows, .976), the counters by the damage of the next hit made alone (3 for 1), the copy, which ends the hits, by how many go on;
its share of the second hit rests on the first hit's rate of going on (stated). 20,497 games with one copy cast.

**Your own creatures lost to your sweep** (`impact/open-top-3d/yours_lost.py`, `sweep_kinds.py`, `write.py`; the counting frame is
`impact/count-2`'s, counted again blind in `impact/recount-2`): `yours_lost`, beside a card's `casts`. On own turns whose one spell was the
sweep, your creatures gone by its end, less what turns with the same number, board and attackers and no sweep lose; brought to every cast
by the board those had (G810 (1)). 76 cards with 500 casts or more, and Massacre Girl, marked thin (148). `meta.sweep_yours` has for
each kind of sweep (all, narrowed, one of its modes, sized by a count, its route and size) the creatures counted over those our reading
gives, .32 to .54: for a card of the kind without a count of its own.

**A line another player answers** (`taken_as_life`, `impact/recount-2/c2.py`): beside the uses of Zoyowa Lava-Tongue's trigger, the share on
which the opponent took the 3 damage, by the life lost on turns with it logged once, less that on like turns of theirs without: 12,163.

**Which half of an Adventure was cast** (`impact/open-top-3d/halves_count.py`, `write.py`): `casts_half`, those of `casts` made as its
Adventure, by own turn. The log has an id for each half; the first cast from the hand of the only copy seen, the Adventure first where both
came on one turn (CR 716.3d). Nine cards counted before by another program (`impact/recount-2d`) read the same to .001. 71 cards; an
Omen's share is counted and not written.

**The marks at phase v0.155.0** (`impact/next-92/write_marks.py`, the last program to write the file): the counting program works a line's
mark out from the parse, and phase reads four lines otherwise now. No use of the log changed. Geralf, the Fleshwright's second line and
Luxurious Locomotive's attack are their own logged uses, Sharae of Numbing Depths' draw is held to the printed event, and "Equip worthy
{1}" of Mjölnir, Hammer of Thor lost its line: phase parks that clause now. Each is under .01% of limited's play.
