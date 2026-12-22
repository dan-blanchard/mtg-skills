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

### Merged (DATE)
