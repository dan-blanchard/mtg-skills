# A card reads its own sets, and each effect of a line its condition

**2026-12-25.** Five shapes that cards judged by hand showed. No new rate of ours: the shares are the counts that stand, before
their sets were joined, and the rest is what a card's own text says.

**1. On limited a card is played in its own sets** (`impact.Board.sets`, `card_kinds.at_home`; set once, where every number asks
for its board, `ways.card_ways` and `as_cast`). A share of a KIND was the average over all the sets counted: .275 of the spells
instants and sorceries for a card that is played in SOS, where .458 are. Four readers now take the sets the card's copies are in,
each by its part of them: how much of the mana a kind can use and how often such a spell is cast (`cost_impact._series`,
`how_often._casts`; `data/casts_by_set.json`), whether you have one and what share of your creatures is one (`having._counted`,
`group_share`, `hitter_share`), how often one enters (`having.event_curves`; both `data/kinds_in_play_by_set.json`), and the
shares of a deck's cards (`card_kinds.in_its_sets`, `data/kinds_by_set.json`: every card a counted set plays, where it was 254). A
kind with fewer than 2,000 of its own entries on every turn takes the joined count; a thin turn beside a counted one moves from
that one as the joined count does. Spells of any sort and the creatures you have of any sort stay joined; a creature SPELL is a
kind of spell (Honest Rutstein's cut .86 to .90, Soul Warden's life 3.44 to 3.10). Brawl and Commander keep theirs: a card's sets
say nothing of its decks there (`card_kinds.asker`). Abstract Paintmage .38 to .68 mana that had a use, Pelargir Survivor .19 to
.30, Guidelight Optimizer .08 to .26, Purple Dragon Punks .08 to .24. Temple of the Dragon Queen asks for a Dragon shown (.038 of
AFR's nonland cards) or in play, not for the two basic types of a check land: tapped at -.25 for -.19.

**2. A Saga's mana comes with its chapter** (CR 715.3c; `mana_impact.at_chapter`): it was read on the turn the Saga is cast.
Summon: G.F. Ifrit 1.57 to 1.12, Avengers: Under Siege .47 to .27, The Legend of Roku .64 to .55.

**3. A line's condition holds for each of its effects** (`legacy.beside_the_event`, `ManaLink.unit`, `life._a_holder`).
- Mana, life and a land put into play kept what the line asks only where the effect stood first. Wickerfolk Thresher's land asks
  for delirium AND a land on top (.074 to .021); Reaper's Talisman, Ravening Warg, Aurelia, the Law Above, Heartless Pillage
  alike. The arm "if you don't" is what the first arm leaves of the turns the line's condition holds, not of every turn.
- A land that gives nothing without what it asks (`mana.BARE`, CR 106.5) costs the turns it gives none: Meteor Crater 0 to -.32.
- A mode's own cost is that mode's: Tifa's Limit Break, Trash the Town, Great Train Heist.
- Mana beside another effect of the same spell pays for the spell only as far as it goes: Dark Petition 0 to .32, Jeska's Will 0
  to .35.
- An ability a static hands to a kind of land asks that you have one: Forgotten Monument's life -.80 to -.25.
- One that fell out of it: "if it's a land card" beside an "otherwise" took the land's share twice, now once (Fecund Greenshell
  .13 to .31).

**4. The legend rule asks for one name of the two** (CR 704.5j; `deaths._legend_link`): a copy under a name of its own
(Taskmaster, Mercenary Mimic) and a copy of a card in a graveyard (Shifting Woodland, Likeness Looter, the back of Invasion of
Amonkhet) lose no creature. A copy that keeps the size it is printed with ("except it's a 4/4 black Zombie", CR 707.9b) is the
body it prints.

**5. A bar on attacking is counted once** (`learned._weighed_by_the_body`): "can't attack unless" lowers the body's figure where
the body reads its condition, and was a learned drawback of the turns too. Tiger-Dillo, Topiary Stomper, Hazoret, Godseeker and
eight others. It stays learned where the body has no figure (Sab-Sunen, Luxa Embodied), and a bar on blocking is untouched.

## Before anything reads this number

- The counts by set are those of the joined files, split; joined again they give the files back to .00002. They were made and
  checked by the builder of this change.
- A card played in few copies of a set (a guest sheet's) reads that set all the same: Goblin Warchief the Goblins of MKM.
- A deck built round the kind plays more of it than its set's average deck: still LOW, by less.
