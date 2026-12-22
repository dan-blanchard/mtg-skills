## What a trigger asks before it is a use (2026-12-22; the slice trigger-rates-2; rulings G541, G547, G549, G567, G578)

**The arrival-turn uses, by class** (`ability_boost_impact.arrival_class_of`, `_arrival_cell`;
`data/ability_boost_rates.json` `arrival.<row>.able` / `idle`, `arrival_pools`; written by
`impact/arrival-split/inputs.py`). A row's one rate pooled cards that could not use their ability the turn
they came with cards that could. By the tree: `waits` (its own attack or {T}, no haste, CR 302.6) reads no
arrival use, as does an ability the card does not have as it comes (a Class's level, CR 717.2a; a counter's:
`boost_impact.NOT_AS_IT_COMES`; a level bought the same turn is unread, low); `idle` (a pump of its own body on a body that cannot attack as it comes) counts its uses' mana
and no worth; `able` is all others. A thin cell of an activated row reads the activated rows of its class; a
thin cell of an attack row reads its kind of attack, a plain "whenever you attack" (.625, four cards, thin)
apart from an attacker narrowed by a state (enchanted, equipped; .266, two cards, thin). A use and a firing
per arrival, on the arrival turn. Exalted and "attacks alone" read the plain attack's pool although attacking
alone is rarer: high.

**A price on a trigger** (`BoostLink.price`, `boosts.price_of`; CR 118.12, 603.12): the logs hold such a
trigger's id paid or not. A discard reads the share of firings on which it was paid (`price_paid.card`,
.8165: one card, an upper end, thin), the worth, the uses and what is given up by the one share. The share is an
ATTACK trigger's alone: Furyblade Vampire's step (a card for +3/+0) is another act, and its cards given up already
carry a stated share taken. A mana, tapping, permanent or life price reads nothing, with its word; where what it
buys then has no number, what it gives up is nothing too (`paid._uncounted`). Energy keeps its own reading.

**A return with a price** (`arriving_bodies._share_row`, `data/returns.json`): a return trigger's id is logged
on turns with no return, so no count of ids says how often a card came back. A priced return trigger reads the
kind `trigger_paid` (.6357, a trigger's wait of 2): the five priced cards' own ids, logged paid or not, over the
model's chances, their plain mean (.236 to .913). An UPPER END, stated, high: no plain count of returns paid for
exists. An activated return's .838 is above what four of the five cards' logs can hold (G578). A free one reads the
two free cards' own ratio held at 1, stated, high; that row is also read by cards whose event is rare (Silversmote
Ghoul, Darklight Phoenix, Yidaro): high.

**What it moves** (played pool, against the seventh stack so far): removal (what a sacrifice outlet gives up),
card draw (Furyblade Vampire's cards given up, open), boosts and their mana, the priced returns (down: Persistent
Marshstalker .251 to .203, Forsaken Miner .264 to .213) and the free ones (up), Hunter's Talent (.591 to .510).
Open with their price's word: Furyblade Vampire's card draw and boost; what Swashbuckler Extraordinaire,
Provisions Merchant and Comet Crawler give up. Two played cards lose a figure to their price: Civil Servant
(limited: a tapped Citizen) and Lisette, Dean of the Root (mana). Furyblade Vampire is then read in part.
Limited's READ goes from 92.5% to 92.4%,
PRICED 78.4% to 78.3%, OWED 1.8% both.

**Not repriced:** a priced trigger that puts counters; the permanents a priced sacrifice trigger gives up in
the removal figures; the cards Inti, Seneschal of the Sun discards and exiles to play; and the priced triggers that are no one-turn
boost, still read at the ability's own rate (backlog).

### BEFORE ANYTHING READS THESE NUMBERS

Both attack pools are thin (the plain one four cards, the largest .57
of its arrivals; the narrowed one two); the discard share is one card's and an upper end; a priced return's share is an
upper end; a free return's ratio is held at 1 and reads high.
