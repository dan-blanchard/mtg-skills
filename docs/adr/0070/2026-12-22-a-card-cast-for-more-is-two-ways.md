## Amendment: a card cast for more is two ways that share out one cast (slice W-C, first part)

Census against `7a229d11d`, the played pool (`census.txt` of the slice): the families with moved cards are tokens
(19 on limited), card draw (15), removal (11), boosts (8), mana (7), arrivals (4), life (3), counterspells, effect
events (2), mill and taps; the creature body, protection and most mana rows move in status alone (two ways are read
on their turn: stated). All of them are cards with one payment in mana. PROVISIONAL (counts as on the base).

A card with one optional extra cost in mana (kicker, CR 702.33a; offspring, CR 702.175a) is two cards (decision
167): its record with "if it was kicked" answered no, and answered yes (`_card_ir/paid_costs.settled`), each read
by every family as any card is, on its own share of the printed card's casts (`links/ways.card_ways`). The two
ways' figures add, part by part; what both do is not moved. The share by own turn (`paid_shares`): the lands for
both costs given the card's own; a colour the card does not ask for by the joint count of lands and colour, in
limited alone (CR 903.4, 903.5c: a commander's deck always holds it); an instant or a sorcery times the counted
share of the casts with that mana on which it was paid. STATED on counted inputs; Brawl and Commander carried.

A number that reads its own curve of casts, not the arrival's table (the counterspells'), takes each way's share of
it (`Arrival.of_casts`), and a save's likewise: neither reads the whole cast twice. An "instead" phase leaves unread
keeps the plain line. A bigger way whose own effect no number reads (Maddening Cacophony: half a library) never takes
the card below itself: the casts that pay read the plain card (`families.floored`), a floor.

Owed by name, as printed: a cost in colourless mana (Sowing Mycospawn, Voidpouncer, Depth Defiler: CR 107.4c, {C}
takes colourless mana alone and no deck's colourless sources are counted) or with {X} (Thieving Skydiver), and a
card whose settled record still asks about its payment (the three Inscriptions' limit on modes, Vigorous Charge,
Spellchain Scatter).

Not read, as printed: a cost paid more than once (multikicker, squad, replicate), two kickers, a mode's own cost
(spree, tiered, escalate, entwine), a limit on modes under a kick, a cost that gives something up, gifts.

### BEFORE ANYTHING READS THIS NUMBER
- HIGH: a creature's extra mana spent on a second spell; Brawl's and Commander's colour always there.
- LOW: Maddening Cacophony's kicked casts (the plain eight stand for half a library).
- LOW: an off-colour instant or sorcery in a deck that holds it for its kicker (Tolarian Geyser: fit); a kicked
  creature by players' counts (0.47 against 0.50 to 0.59); a kicker waited for; a line with a parked clause keeps
  its words, and so its condition value.
