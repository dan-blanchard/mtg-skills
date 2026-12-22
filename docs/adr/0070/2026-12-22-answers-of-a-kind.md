## Amendment, 2026-12-22: answers of a kind

Three numbers left a card unsized because it answers, pays for or takes only a KIND of
card. On limited they now read it, QUICK PASS, by what a limited deck plays.

### The owner's decisions it builds

146 and 151 (the road to 90%, its batch B7, first half); 20 (restricted mana reads its
kind's share of your casts); the rule of 2026-12-16 (a figure is used only for the kind it
was measured on): off limited, where no composition was counted, the word stays.

### The file (`data/card_kinds.json`)

ONE ROW is one kind of nonland card with its share of the copies in limited's main decks,
each of 25 sets weighing the same: core types with mana value (the rows sum to 1), each
subtype, the legendary cards. Composition only: no result was read. A split card's or a
Room's mana value is its halves' together (CR 709.4b); Rooms are 6% of the noncreature
enchantments, so a dear enchantment reads a little high.

### The readings

| what the card says | how it reads | which way it errs |
|---|---|---|
| "artifact or enchantment with mana value 3 or less" (row B7.1) | the same removal without the mana value, kind by kind times the share of that kind's played cards that have it | low for one target (two enchantments are two chances), high early for "4 or greater" |
| "target artifact token" | the board's own count of artifact tokens, in the same states as the nontoken supply; no row needed | low: not held for a target |
| "spend this mana only to cast a Dragon spell" (row B7.2) | its mana that had a use times the kind's share of the nonland cards; the larger of two kinds | low: the deck that plays it holds more of them; doors, abilities and face-down cards unread |
| "choose an artifact, instant, or sorcery card" | the opposing cast mix's creature and noncreature columns, each split inside by what is played | either |

A union of types is split INSIDE the measured mix, not read straight off the file: the mix
is what was measured; the pool file only splits each of its two columns.

Where one tap makes plain mana or restricted mana (Delighted Halfling) the card's total
keeps the plain mana; the restricted ability reads its own figure and adds nothing.

"Choose one of them" with no narrowing (phase's `Any`) is any card of the hand.

### Hand figures

Natural State 0.379 beside Disenchant's 0.493; Murdock's Crusade's enchantment 0.075 (0.28
for any); Pinecone Strike's token 0.10 beside Smash to Smithereens's 0.30; Creeping Peeper
0.069 and Freya Crescent 0.019 mana beside a plain mana creature's 0.90; Nimble Larcenist
0.41 cards beside Duress's 0.37: it hits a little less often (0.196 of the hand's cards on
turn 4 against 0.203) and is cast oftener (0.84 uses a copy seen against 0.78).

### The census

`slice-kit census 9b18b1d38 b76f5407b`, on the played pool: 60 cards move, in card draw,
mana, removal and protection (Abrupt Decay and Long Goodbye: "can't be countered" keeps its
share of the card's own numbers, which now have a noncreature part). On limited's cards (the
pool of the 25 sets' main decks): 44 cards get a figure, 0.49% of its nonland play.

### Left out

Pelakka Predation and Transgress the Mind (phase reads "a card" as a subtype `A`: a parse
fix, then "mana value 3 or greater" is one less the mix's mana value 2 column); Distended
Mindbender (its two choices are unparsed); Lifebane Zombie (a colour); an X mana value; "choose
artifact or enchantment"; a Room; mana by cost (Troyan, Helga), by zone (Mm'menon, the Right
Hand) or for turning a permanent face up alone.

### BEFORE ANYTHING READS THIS NUMBER

The shares are of decks, not of boards, hands or casts: no comparison with a count of either
was made. Mana for a kind reads the AVERAGE deck (the deck that wants it is fit). The hit
share of "instant or sorcery" (0.68 of the noncreature column) and of "permanent" (the mix's
own column) come from two sources and need not add to one.

## Merged (2026-12-22)

- The merge gate on `9e9076df6` (on main `f32f2024a`) passed: VERDICT: nothing the tuner reads moved (no scoring run needed).
  - NUMBERS: 35447 cards, 850728 cells; cards moved per value: none
  - CARD BASICS: type line, mana value and formats differ on 0 cards []
  - LINK FACTS: cards differing 12248; body 5, boost 10935, death 8, draw 41, leave 21, mana 2, protection 2377; loose or errored: 0
  - LINK VALUES: cards differing 0; none; loose or errored: 0 (the pieces of the numbers above: printed, not counted again)
  - FAMILY VALUES: cards differing 2083; boosts 1047 cards, 5226 cells (changed status 192, changed word 839, gained a figure 684, lost a figure 6, moved 239); card draw 29 cards, 57 cells (changed word 29, gained a figure 27); creature body 191 cards, 557 cells (changed status 191, lost a figure 1, moved 191); flash ambush 36 cards, 108 cells (changed word 36, gained a figure 36); mana 18 cards, 15 cells (changed word 18, gained a figure 15); protection 749 cards, 2137 cells (changed status 7, changed word 736, gained a figure 292, moved 8); removal 47 cards, 227 cells (changed word 14, gained a figure 46); second cast 14 cards, 96 cells (changed word 10, gained a figure 14); cards whose readout raised: base 4, head 4 (every family's figures, the five families the lines above count among them: printed, not counted again; the tuner never reads the readout)
  - LANES: 35447 cards; changed 0 []; cards with an ERR value in base 0, in head 0
  - NEED PAGES (Commander board): 503 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - NEED PAGES (Historic Brawl board): 342 needs; needs on one side only 0; pages changed in order 0; per-card values changed 0; commanders' need lists differ False
  - source stamp: equal (e1a050179bfe)
- CI's checks (run the way CI sees the machine): 9 suites done, 23755 tests passed (20277, 10, 23, 6, 13, 210, 3023, 181, 12); none failed.
- Coverage (`proof-kit coverage --summary --against` the baseline):
  - nonland, cards (11,142): covered 62.9% (7,013), the land drop 0.3% (35), partly 32.1% (3,582), unread 4.6% (512), other 0.0% (0)
  - nonland, play-weighted: covered 66.5%, the land drop 1.8%, partly 27.8%, unread 3.9%, other 0.0%
  - lands, cards (726): covered 1.4% (10), the land drop 69.6% (505), partly 25.8% (187), unread 3.3% (24), other 0.0% (0)
  - lands, play-weighted: covered 1.3%, the land drop 85.6%, partly 11.0%, unread 2.1%, other 0.0%
  - nonland: 236 cards changed class (1.30% of play weight); covered +228 (1.22%), -3 (0.03%)
  - lands: 1 cards changed class (0.02% of play weight); covered +1 (0.02%), -0 (0.00%)
- Unscored: nothing the tuner reads moved, so no scoring run was needed.
- Gated as one stack of six half batches (B6, B10, B7, B4's growth half, B5, B9): the figures above are the stack's. A separate check compared every figure of the played pool with the batch it came from: the stack is the sum of its batches. Three cards are read no longer, each on purpose: Case of the Locked Hothouse and Case of the Lost Witness (a dropped permission is said to be unread), Fire Lord Zuko (casts no file counts).
