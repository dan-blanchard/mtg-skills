# Lines read wrongly that no row could open (slice open-shapes)

The owner's decision 218: a card known to be read wrongly does not count as read until it is fixed. The eleventh
stack opened 73 lines by rows; its review found what no row could reach. Two extensions of `links/opened.py`.

**A Siege whose back is no creature** (twelve cards). Its back's lines gave their figures at every cast of the front,
as if every Siege were defeated (CR 310.12b: only when its last defense counter is removed is it exiled and may then
be cast transformed): Invasion of Kylem 1.38 tokens and 15.4 points, Invasion of Tolvada 1.77 and 13.5. The count the
repo holds (`data/back_faces.json`, `siege`) does NOT cover them: 23 Sieges of one set, each with a creature on the
back, the share of casts with that creature STANDING at the end of an own turn. A creature's stay is inside it; a
sorcery never stands and an enchantment stays longer; card by card its peak runs from .26 to .45. So the backs are
opened by their typed shape (`_uncounted_back`: a Siege in front, and `back_face.way` reads no turning), with the
planeswalkers' word. No figure of the back stands: each was read at more casts than it can have. The front is untouched.

**A row by place, a row for one card.** Phase prints some abilities and modes without words, and a row found its line
by its words: such a row now finds it by its place in phase's own list of the face (`unit.origin`, `unit.index`) and
holds the typed shape it expects there (`holds`: the tags of the line's effects). Where another line stands at the place
nothing is opened and `test_links_open_shapes.py` fails. A row with `only` opens its line on the card that has a face of
that name alone. The key is still phase's whole reading. Seven rows:

| card | line | stands | errs |
|---|---|---|---|
| Breya, Etherium Shaper | the three modes | all | a fact: -4/-4 on one creature is linked as two; no figure rests on it |
| Wild Slash | ferocious | none | .78 events read as always on: HIGH |
| Crumb and Get It | the pump | all | the +2/+2 has no figure: LOW |
| Epic Fight | the fight | all | a part "yours, if aimed at your own" that cannot happen: LOW (HIGH where the tuner counts your own deaths) |
| Cityscape Leveler | unearth | all | its own exile read as a creature of yours lost (.61): LOW |
| Scheming Silvertongue // Sign in Blood | the prepared spell | none | read at every cast, with no 2 life gained: HIGH |
| Coerced to Kill | "you control enchanted creature" | none | the body gained is a 1/1 and read whole (4.10): HIGH |

`Flaring Pain`, `Sign in Blood`, `Control Magic` and the other cards that hold the same abilities read as before.

### Merged (DATE)

<CENSUS>

### BEFORE ANYTHING READS THIS NUMBER

- LOW: the twelve Sieges read their front alone. A back that comes up in some games is worth more than nothing.
- LOW: Coerced to Kill's opposing creature gone (5.78, right) goes out with the body gained: a row takes a family out whole.
- HIGH: nothing this slice adds. Still high and not opened: 66 other two-faced cards whose back is no creature
  (backlog), and on this slice's own code the prepared spells of the other creatures that become prepared by an event or
  a condition (about fifteen beside Scheming Silvertongue: Emeritus of Conflict, Emeritus of Truce, Joined Researchers),
  each read at every cast.
- A row opens nothing on a card read on a WAY to cast it (a kicker, a gift, a spree): that reading is another digest. No
  figure moves today, since the two rows of such cards keep every figure; a row that takes one out must wait for the mend.
- NOTHING: Scheming Silvertongue's prepared spell; how often 2 life is gained in a turn is not counted.
- Invasion of Kaldheim is no longer in the removal row: its damage was on the back. Invasion of Alara keeps its place there
  on its opened back alone: its creature number is 0, and the row still counts it as ONE removal a game, since the label
  "takes another permanent" reads the card itself. Invasion of New Phyrexia and Grist, Voracious Larva stand there the
  same way.
