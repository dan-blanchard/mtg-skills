# What a card's own lines bring (2026-12-24)

A trigger is fed by its card's own lines beside the rate of its event
(`fed.beside`; the amendment "a card's own lines beside its event's count"). It knew
sacrifices, draws, discards, scries, the Ring, manifests and counters. Five kinds of event
more, each read off the typed trigger and counted by the number of the family that owns it
(`fed._KINDS`, `fed.activates_it`), over the turns the card is out:

- **Cards put into a graveyard** from a library, or from anywhere, by the card's own MILLS
  (CR 701.17a): as often as the mill number uses each line. "One or more creature cards" goes
  off once a mill that brings one, "a creature card" once for each (CR 603.2c); how often a
  card off a library is of the kind is `card_kinds.off_the_top`, 0 for a subtype. Both
  graveyards where the text says "a graveyard". Sidisi, Brood Tyrant .12 to 1.01 Zombies,
  Crawling Sensation .21 to 1.63 Insects.
- **An ability of a kind activated**: its own outlast or exhaust ability (CR 702.107a,
  702.177a) at that ability's own uses; a planeswalker's loyalty abilities once a turn it is
  out, never once for each printed (CR 606.3). "This creature's outlast ability" and a
  planeswalker's own have no other source: the row `its own alone` is 0. Herald of Anafenza
  .25 to .42, Ajani Unrelenting .69 to 1.38, Rangers' Refueler .22 to .88 cards. Rangers'
  Aetherhive has no exhaust ability and stays at .21.
- **Excess damage** (CR 120.4a, 120.10): the creatures its own damage of a printed amount
  kills, times the share of those with a toughness below it. Magmatic Galleon .12 to .70.
- **A creature given back** as the turn ends (CR 514.3a): each one it takes until end of
  turn. Zidane, Tantalus Thief .09 to .76.
- **A spell its caster does not own**: the cards of an opponent's its own lines let you
  play, a land among them no spell. Gonti, Night Minister .08 to .41, Vaan, Street Thief.

A line feeds nothing that goes off on what the waiting line itself does, nor does one its card
is gone by (CR 603.10): Toothy, Imaginary Friend's draw as it leaves puts no counter on it, 1.83
to 1.39 counters.

Beside them:

- **Several ways in one trigger** (`zone_change_clauses`: "a creature dies or a creature card
  is put into a graveyard from a library") are counted each as itself. Dreadhound .07 to 1.57
  life, Syr Konrad, the Grim .09 to 1.56, Ultron the Annihilator .09 to .34.
- **The card that dies is one of the creatures that died this turn** (`gates.AS_IT_DIES`):
  Inga Rune-Eyes' "three or more" is a share of the turns with a death.
- **"Tap two untapped creatures you control"** on a creature asks ONE other
  (`supplies.others_tapped`): Raff, Weatherlight Stalwart .35 to .54 cards. Not where it
  says "another" or its cost has {T} already, nor where the line is about the card itself
  (Altar Golem's untapping, Captain Janeway's own attack): tapped for it, the card gains
  nothing by it. A price the card pays alone (Field Surgeon) asks no supply.

Which way it errs: LOW for a card a surveil or a look puts into the graveyard (Unshakable Tail;
Soulcipher Board, Oglor), which no mill link reads, for a land given up (The Gitrog Monster)
and for a discard; and for a noncreature whose text taps N creatures of yours, still read as if
it were one of them and N more were asked. Not read: a wait phase leaves untyped ("... from anywhere during your
turn", Crawling Infestation), a return of a milled card no arrivals view holds (Colossal
Grave-Reaver), cards played from exile by their counter (Grolnok, the Omnivore; Tasha, the
Witch Queen).
