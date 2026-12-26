# Small faults the last looks left (2026-12-26)

Each point was read on the card first, worked by hand, and then mended where the fault still stood.

**One for each of a group.** "For each creature you control, create a token" made ONE: phase sets the count
beside the instruction (`repeat_for`), and only Incubate read it there; "for each nontoken creature you
control, create a token that's a copy of that creature" names the group on the copy itself (`source_filter`,
with no target). Both are now what the maker's number counts (`bodies._for_each`, the printed number times
the group's size on the turn of the cast or use). Moogles' Valor .63 to 1.91 creature tokens on limited, 4.1
to 12.2 points; Multiversal Incursion .46 to 1.07. No other limited card moves by more than Grist, whose
last ability is seldom reached (.23 to .25): Rhys the Redeemed's second ability shares its {T} with a first that
stays the better one. A group nobody counts (Valduk's Auras and Equipment; the cards an earlier sentence
exiled) is still read as one token, and the card's sheet says that its number is unread.

**One use at two rates** (Gorbag of Minas Morgul, Unlucky Cabbage Merchant): gone before this round. What a
line gives up reads its event with the card's own lines in it (`impact.at_its_count`).

**Held to one use where the stock is counted.** An optional trigger that returns a card from your graveyard to
your hand counted once, because nothing counted the cards of its kind there. Creature cards are counted: the
draw number takes the bound the arrivals number has (`draw_impact._stock`: what lies there as the card comes,
plus the refill of each round since) for every repeating return of them, optional or not. Two ways it moves
a card: up where one use was too few (Oversold Cemetery .08 to .22 on limited; Ravos, Soultender .25 to .78 on
Commander), down where a use each turn took more than lies there (Liliana, Death Mage 1.05 to .80;
on Commander Meren of Clan Nel Toth .33 to .25, Avengers Quinjet .88 to .81). An
ability that mills first finds what it milled, and a line whose counted uses had their card is left at its
count. Overlord of the Balemurk's 1.22 on limited is its own count's already. The card on top of the library
is no named kind and always there: Stronghold Arena draws as often as it takes life (.83 to .95; Commander .78
to 1.17). Glissa's artifact cards, a Rat or a basic land to find, stay at one use.

**One condition, one chance.** "When this Aura enters, if there are five or more cards in your graveyard, tap
enchanted creature" was read twice: the tap at the counted chance (.2 of the casts), the lock behind it, which
holds the creature that is tapped, at the one condition value (.7). The lock takes the tap's own chance now
(`tap_impact._its_own_tap`): the line's own count a cast, else the counted share of the condition, else the
condition value. Locked in the Cemetery is kept down 1.66 untap steps for 2.08 and its body locked 4.53 points
for 5.69; Ray of Frost, whose creature was red on .35 of its casts by its own count, 1.28 for 1.50 and 4.60 for
5.38. What nobody counts ("if you control a token", a price) stays at .7 in both.

**A boost read on the other side.** "Transform this enchantment, then attach it to a creature you control"
(Sidequest: Play Blitzball) was filed as an attach whose statics change no power, so its line counted as unread: the
front's statics were asked, and it is the back that gives +2/+0 and double strike (1.83 points, sized there). The
line names its other side now (`boost_impact.TURNED_OVER`, kind N28); no figure moves. And a test holds
`draws.unsorted_top`: a land among cards exiled off the top is played, never cast (CR 305.9; Etali, Primal Storm).

**The bodies of a card with a back are counted once, as its sheet counts them.** `impact.bodies`, the count the
tuner reads, asked its own list of the backs that are read on their own turns, and the sheet asked
`faces.reads`: a back turned over for mana, by an upkeep or by a craft stood in the tuner's count from the cast on,
and a preparation card's spell was cast as its creature came. It asks `faces.reads` alone now, as the removal number
does. 28 cards move, on all three boards (limited, before and after; pool order):

| card | was | is | why |
|---|---|---|---|
| Westvale Abbey | .36 | .32 | its Clerics end once it is a Demon |
| Blightreaper Thallid | 1.43 | .73 | turned on half its casts; by hand .5 to .8 |
| Invasion of Mercadia | 1.14 | .58 | falls on half its casts |
| Shrill Howler | .49 | .10 | six mana to turn, then a hit |
| Campus Composer, Strife Scholar | .73, 1.48 | .53, .96 | the spell is cast later, for five and six mana |
| Lluwen, Exchange Student | .78 | 1.46 | prepared again by the graveyard, which was not read |
| Extricator of Sin, Docent of Perfection | .57, .44 | .64, .45 | the back's own maker, beside the front's |
| Kuja, Genome Sorcerer | 2.06 | 1.48 | its Wizards end once it turns |
| The Legend of Kuruk, The Legend of Roku | 2.35, .04 | .57, .01 | the back comes with the third chapter |
| Polukranos Reborn, Mayor of Avabruck, Bloodline Keeper | .85, 3.10, .52 | .15, .72, .50 | seven mana; at night; five Vampires |

and off limited's played cards Tetzin, Gnome Champion (2.84, .59), Hanweir Militia Captain (2.78, .64), Runo Stromkirk
(1.25, .25), Edgar, Charmed Groom (1.19, .67), Infestation Expert (2.20, 1.35), Tovolar's Huntmaster (1.77, 1.50), Child of
the Pack (.24, .16), The Restoration of Eiganjo (1.18, .29), Fable of the Mirror-Breaker (.81, .97), Teachings of the Kirin
(.98, 1.06), Fatehold Chronologist (.87, .75), Eccentric Pestfinder (.80, .55), Inspired Skypainter (.87, 1.22), and Robot
Domination (0, .30: its third counter's Robots, which the sheet had and the tuner had not).

**Eight mana, counted without the casts the logs lose.** Limited's cards of eight mana that nothing makes cheaper
were read as cast on .445 of the copies seen. The count held four of one set whose cast turns are missing from the logs
whole (Craterhoof Behemoth, Ureni, the Song Unending, Death Begets Life, Dracogenesis) and one card that is cycled
instead: without the five .503 (28 cards, 124,395 copies, 62,609 casts). The rows of eight mana in `arrival.json`'s
`past_seven` stand on it; nine mana's (.377) and the stated ones past it stay. Every body and line of such a card rises by 1.13
(a sorcery's by 1.07, a sweep's by 1.05). And the four cards of 500 copies or more whose own `casts` are what the logs
left of them carry `casts_lost` in `own_counts.json`: they are cast as often as their kind, no longer on .08 to .19 of
the copies (Craterhoof Behemoth .503 for .082, Death Begets Life .375 for .072, Ureni .503 for .188, Ugin, Eye of the Storms as a
permanent of seven mana for .154). What their lines were logged with stands, for it comes after the lost turn: LOW
by the uses of that turn (Ugin's first loyalty ability). A creature of seven mana is HIGH by 7% (.577 without the eight that
cycle, .619 read), not by a fifth.

**A sorcery sneaked in after blocks keeps what an instant keeps.** Karai's Technique (+3/+3; "Sneak {W}{B}") was read as a
sorcery that comes before blocks, .063 creatures kept. A sneak cost is paid in the declare blockers step (CR
702.190a), on .468 of the casts of such cards (`cheaper_casts.json`): that share keeps the instant's cell, the rest the
sorcery's, .154 (`trick_impact._slowly`; row B6.1). One card has both.

Struck, for it is mended already: Noose Constrictor ("a reach body: a counter gains it nothing"). What a counter adds is
measured on the same creature since 2026-12-25, a reach body among them (Attercop's landfall .30); the
Constrictor's own line says that one turn of +1/+1 is worth less than the card it asks.

**A trigger that asks again at each step: looked through, nothing to mend.** Every legal card whose upkeep, combat or end step
trigger takes a permanent under a condition was read on limited's board beside one step of it and beside no condition at all. Where the
condition is counted, or the line's own uses are, it reads between the two (Reaper from the Abyss .67: one step .29, certain 2.28;
Thendar, the Overminer .18, .11, .74; Osseous Sticktwister .17, .06, .24; Witch of the Moors .24, .16, 1.44). Where nobody counts
the condition the line is held to one use at the condition value, as decided (decision 220): some two dozen cards, none of them with
as much as .01% of limited's play; the backlog names those it makes LOW.
