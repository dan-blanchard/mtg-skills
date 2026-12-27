"""How often a line comes over a game (ADR-0070's amendment of 2026-12-26, a line that can
come every turn): real cards on limited's board, each worked by hand first."""

from dataclasses import replace

import pytest

from mtg_utils._analysis import value_readout
from mtg_utils._analysis.links import ability_classes, learned, own_counts
from mtg_utils._analysis.links.effect_events_impact import unit_use_turns
from mtg_utils._analysis.links.families import FAMILIES, figures_of, rows_of
from mtg_utils._analysis.links.impact import BOARDS
from mtg_utils._analysis.links.life import card_life_links
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]


#: Limited without a card's own counts: what its kind is read at.
KINDS = replace(LIMITED, own_counts=False)


def _figure(card: dict, family: str, part: str) -> float:
    """``card``'s figure on limited's board, its own logged counts read."""
    fam = next(one for one in FAMILIES if one.name == family)
    found = figures_of(fam, card, LIMITED, None)
    return sum(one.value or 0 for one in found if one.part == part)


def _as_its_kind(card: dict, family: str, part: str) -> float:
    """``card``'s figure on limited's board where nobody counted its own uses."""
    fam = next(one for one in FAMILIES if one.name == family)
    found = figures_of(fam, card, KINDS, None)
    return sum(one.value or 0 for one in found if one.part == part)


def _words(card: dict, family: str, part: str, board=LIMITED) -> tuple[str, ...]:
    """What the sheet says beside ``card``'s figure (the family by its printed name)."""
    read = value_readout.card_readout(card, board)
    shown = next(one for one in read.families if one.family == family)
    return next(one.words for one in shown.figures if one.part == part)


def _errs(words: tuple[str, ...]) -> list[str]:
    """Those of a figure's words that say which way it errs."""
    return [word for word in words if word.startswith(("LOW", "HIGH", "STATED"))]


# ── a line that can come every turn, held to one use a game ──────────────────────────
def test_creatures_to_tap_pay_again_on_the_next_turn():
    """ "Tap two untapped artifacts and/or creatures you control: This creature deals 1
    damage to each opponent": 2.90 uses logged a copy, and its own decks have no more to
    tap than the average one (2.05 for 2.02 on its turns): 2.75 with the .95. By the
    turns it is out and the use rate of a price beside mana it read .66."""
    militia = test_card("Sunshot Militia")
    assert 2.6 < _figure(militia, "life", "theirs") < 2.9


def test_one_mana_is_offered_at_every_event():
    """Extort (CR 702.101a: "Whenever you cast a spell, you may pay {W/B}. If you do,
    each opponent loses 1 life and you gain that much life"): 2.28 spells cast while it
    is out, each paid for at the one condition value: 1.6. One payment a game read .6;
    the logs list 2.82 triggers a copy in the decks that hold it."""
    screecher = test_card("Basilica Screecher")
    for side in ("theirs", "yours"):
        assert 1.2 < _figure(screecher, "life", side) < 1.9


def test_a_state_counted_on_each_turn_is_not_said_to_hold_a_line_to_once():
    """ "Activate only if you control a legendary creature" is read on each turn the
    land lies there: nothing holds the scry to one use a game, and its row says none."""
    draw = next(family for family in FAMILIES if family.name == "draw")
    rows, _units = rows_of(draw, test_card("Rivendell"), LIMITED)
    scries = [row for _link, row in rows if row["verb"] == "Scry"]
    assert scries
    assert not any(row.get("once") for row in scries)


# ── a forage, asked as the line resolves ─────────────────────────────────────────────
@pytest.mark.parametrize(
    ("card", "low", "high", "kind_low", "kind_high"),
    [
        # "When this creature enters, you may forage. If you do, draw a card": .85
        # arrivals a copy logged; on the turns with one a card more was drawn than on
        # like turns of the same games: .84 foraged, .71, .67 cards at .95. Three cards
        # in the graveyard or a Food (CR 701.61a) are the average deck's on .24 .40 .63
        # .80 .90 .96 of turns 4 to 9: .44 by its kind
        (test_card("Treetop Sentries"), 0.6, 0.75, 0.38, 0.52),
        # the same offer for a permanent card out of the graveyard, its "when you do"
        # logged on its own: 33,246 of 43,127 arrivals, .77 of .80 a copy: .61, .58
        # cards at .95 (.40 by its kind)
        (test_card("Curious Forager"), 0.52, 0.65, 0.34, 0.48),
    ],
    ids=lambda x: x["name"] if isinstance(x, dict) else "",
)
def test_a_forage_is_taken_as_often_as_its_own_log_shows(
    card, low, high, kind_low, kind_high
):
    """A card whose log was read keeps its own share; every other board and card the
    ladder's, by the graveyard and the Foods of the turn."""
    assert low < _figure(card, "draw", "yours") < high
    assert kind_low < _as_its_kind(card, "draw", "yours") < kind_high


def test_an_instead_waits_for_both_kinds_in_the_graveyard():
    """ "Look at the top three cards ... Put one of them into your hand ... If there is
    an instant card and a sorcery card in your graveyard, instead put two of them into
    your hand": .81 casts; both lie there on .06 of the casts of turn 4, .24 of turn 6,
    .41 of turn 8: .20 second cards, 1.01 in all, and the choice of three each time is
    worth .3 more (1.56 at the one condition value)."""
    flow = test_card("Flow State")
    assert 1.15 < _figure(flow, "draw", "yours") < 1.42


# ── the card feeds its own event ─────────────────────────────────────────────────────
def test_a_card_milled_and_played_leaves_the_graveyard():
    """ "Whenever one or more cards leave your graveyard, this artifact deals 1 damage to
    each opponent and you gain 1 life", beside "{T}: Mill a card. You may play that card
    this turn", used 2.69 times a copy in the logs: 1.28 of those cards are played and
    leave it, .19 others do: 1.47 times, 1.4 life (.18 with nothing of its own; the logs
    list 3.38 in the decks that hold it)."""
    ark = test_card("Ark of Hunger")
    for side in ("theirs", "yours"):
        assert 1.1 < _figure(ark, "life", side) < 1.7


def test_a_card_shown_is_there_at_its_counted_share():
    """ "When Sarkhan enters, you may behold a Dragon. If you do, create a Treasure
    token" (CR 701.4a: a Dragon card shown from the hand, or one on the battlefield):
    counted in its own set on .43 to .48 of turns 2 to 6: .41 Treasures of .89 arrivals,
    three quarters of them of use: .31 mana (.48 at the one condition value)."""
    sarkhan = test_card("Sarkhan, Dragon Ascendant")
    assert 0.24 < _figure(sarkhan, "mana", "had a use") < 0.38


# ── a state of the game asked by turn ────────────────────────────────────────────────
# invariant: the rows left are as they were; a small hand has a test of its own below
@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # "Draw two cards. Then discard a card unless you attacked this turn": you had
        # on .74 to .88 of turns 3 to 7: a discard on .15 of the casts, .92 x 1.85 = 1.7
        # at most, 1.55 with the late casts (1.24 at the one condition value)
        (test_card("Chart a Course"), 1.4, 1.7),
        # three cards less the two put back, 1.1; as it dies "if it's an instant or
        # sorcery card, you may cast it": .16 of a deck, .04 cards (.18)
        (test_card("Hidetsugu and Kairi"), 1.05, 1.22),
    ],
    ids=lambda x: x["name"] if isinstance(x, dict) else "",
)
def test_a_counted_state_stands_in_for_the_one_condition_value(card, low, high):
    assert low < _figure(card, "draw", "yours") < high


@pytest.mark.parametrize(
    ("card", "low", "high", "kind_low", "kind_high"),
    [
        # "If you would draw a card while you have no cards in hand, instead you draw two
        # cards": your draw step comes each turn (CR 504.1) and finds the hand the turn
        # before left. 14,727 of its holders' turns began with it out, 2.0 a copy, .127
        # of them with an empty hand, 1.1 cards more on each: .25 to .28. Of the average
        # deck's hands .01 .03 .07 .11 .14 are empty after turns 5 to 9: .1
        (test_card("Blood Scrivener"), 0.22, 0.36, 0.05, 0.15),
        # 54,421 such turns, 3.66 a copy, .194 of them empty: .71 at one card each (.84
        # by the cards drawn, spells that draw among them)
        (test_card("Phial of Galadriel"), 0.52, 0.85, 0.1, 0.25),
    ],
    ids=lambda x: x["name"] if isinstance(x, dict) else "",
)
def test_an_empty_hand_is_its_holders_own(card, low, high, kind_low, kind_high):
    """Where nobody counted the holders' hands the average deck's stand and say LOW."""
    assert low < _figure(card, "draw", "yours") < high
    assert not _errs(_words(card, "card draw", "yours"))
    assert kind_low < _as_its_kind(card, "draw", "yours") < kind_high
    (word,) = _errs(_words(card, "card draw", "yours", KINDS))
    assert word.startswith("LOW")
    assert "hand" in word


def test_a_static_line_is_in_force_only_while_its_level_is():
    """ "Level 3: If you would put one or more counters ... put twice that many": 4.7
    turns out, level 3 on a third of them ({G}, then {3}{G}, each as a sorcery): 1.6
    turns (3.3 at the one condition value)."""
    lines = learned.learned_lines(test_card("Innkeeper's Talent"), LIMITED)
    turns = [one.amount for one in lines if one.kind == "replacement:AddCounter"]
    assert len(turns) == 1
    assert 1.1 < turns[0] < 2


# ── mana that comes on every turn, held to one tap a game ────────────────────────────
@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # "Max speed - {T}: Add {C}{C}", one more than its own {C}: max speed is had on
        # .04 .20 .32 of turns 6, 9 and 12, each turn the land lies there: .4 (.21)
        (test_card("Muraganda Raceway"), 0.3, 0.55),
        # "Whenever you tap a land for mana, add {G}": six lands or more by then, each
        # turn it is out; as far as the use of more mana was counted, 1.7 to 1.9 (.20)
        (test_card("Groundchuck & Dirtbag"), 1.4, 2.4),
        # "Creatures you control have "{T}: Add one mana of any color"": itself and the
        # others, 2.1 on turn 4 and 2.7 on turn 6, from the turn after: 1.9 of use, at
        # most, for one that attacks is not tapped for mana (.23)
        (test_card("Enduring Vitality"), 1.3, 2.4),
    ],
    ids=lambda x: x["name"] if isinstance(x, dict) else "",
)
def test_mana_of_every_turn_is_not_one_tap_a_game(card, low, high):
    assert low < _figure(card, "mana", "had a use") < high


# ── a logged use found what it asked for ─────────────────────────────────────────────
@pytest.mark.parametrize(
    ("card", "family", "part", "low", "high"),
    [
        # "Whenever equipped creature attacks, each opponent loses 1 life": 1.575
        # attacks a copy logged, at .95: 1.50 life (.7 of them for a condition it has not)
        (test_card("Drossclaw"), "life", "theirs", 1.4, 1.6),
        # "X is the number of permanents you've sacrificed this turn": .647 uses a copy
        # logged, nobody paying {1} and the tap for none: .61 life at the least (.06)
        (test_card("Pyre-Sledge Arsonist"), "life", "aimed", 0.5, 0.75),
        # "When you next cast an instant or sorcery spell ... copy that spell": .45 uses
        # a copy logged, paid with that spell in hand (.09)
        (
            test_card("Loki Laufeyson"),
            "effect_events",
            "CopySpell: yours",
            0.36,
            0.46,
        ),
    ],
    ids=lambda x: x["name"] if isinstance(x, dict) else "",
)
def test_a_logged_use_is_not_weighed_again(card, family, part, low, high):
    assert low < _figure(card, family, part) < high


# ── a line lost from the card's total ────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("card", "family", "part", "low", "high"),
    [
        # the discards' damage, .06, and "When you cycle this card, it deals 1 damage":
        # .264 cyclings a copy logged, at .95 (.06 for both)
        (test_card("Magmakin Artillerist"), "life", "theirs", 0.27, 0.36),
        # the edict, .58, and the enchanted creature dealt damage, .74 at the stated half
        # of the games such an event comes: it is another creature (.58 for both)
        (test_card("Sporogenic Infection"), "leave", "theirs", 0.8, 1.05),
        # "mills three cards. If five or more mana was spent ... ten cards instead": 1.2
        # casts, .24 of them at ten: .96 x 3 + .24 x 10 = 5.3 (3.6, every cast at three)
        (test_card("Exhibition Tidecaller"), "mill", "theirs", 4.7, 5.8),
    ],
    ids=lambda x: x["name"] if isinstance(x, dict) else "",
)
def test_no_line_is_lost_from_the_total(card, family, part, low, high):
    assert low < _figure(card, family, part) < high


# ── the card feeds its own event ─────────────────────────────────────────────────────
def test_a_creature_of_the_kind_dies_itself():
    """ "Whenever a creature you control with toughness 4 or greater dies, you gain 4
    life" on a 3/4: its own death, .46 a copy, comes whole beside the kind's share of
    the others', .06: 4 x .52 x .95 = 1.97; at least .47 logged (.61, the others')."""
    flayer = test_card("Sultai Flayer")
    assert 1.6 < _figure(flayer, "life", "yours") < 2.3


def test_an_arrival_is_the_first_that_its_own_line_saw():
    """The back face's "{T}: Create a 4/4 ... Activate only if this artifact or another
    artifact entered the battlefield under your control this turn": it turns over the
    turn it comes itself, no creature, so that turn has its arrival (CR 302.6): the
    share of turns with one .57 for .32. Its own line went off .771 times a copy, in
    decks where an artifact came on .52 of its turns for the average deck's .37: .56."""
    manufactory = test_card("Master's Guide-Mural // Master's Manufactory")
    assert 0.52 < _figure(manufactory, "body", "turned over: yours") < 0.60


# ── the second time in one turn ──────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("card", "low", "high"),
    [
        # the second land of one turn: 11,302 of its 46,485 logged landfalls are the
        # second of their turn (.243), and .95 cards came above the turns with one: 2.30
        # a copy x .243 x .95 = .53 (all sets' turns, .026 of the lands that come: .06)
        (test_card("Tannuk, Memorial Ensign"), 0.48, 0.6),
        # the second creature of one turn, .18 to .29 of those that come from turn 4 on:
        # .43 turns with one a copy, .37 cards at .95 (.59)
        (test_card("Rumor Gatherer"), 0.2, 0.45),
    ],
    ids=lambda x: x["name"] if isinstance(x, dict) else "",
)
def test_the_second_of_a_turn_is_counted(card, low, high):
    assert low < _figure(card, "draw", "yours") < high


def test_a_second_land_nobody_counted_says_low():
    """Off limited no log of the card's own is read: the share is every set's turns',
    .02 to .03 of the lands that come, for the .24 its own decks have, and says so.
    Another Rabbit is the average deck's on limited too: its own decks' share is said
    beside the figure, and does not lift it."""
    tannuk, host = test_card("Tannuk, Memorial Ensign"), test_card("Harvestrite Host")
    away = _words(tannuk, "card draw", "yours", BOARDS["brawl"])
    assert any(w.startswith("LOW") and "second land" in w for w in away)
    here = _words(tannuk, "card draw", "yours")
    assert not any(w.startswith("LOW") for w in here)
    assert any("0.24 of it the second of its turn" in w for w in here)
    rabbits = _words(host, "card draw", "yours")
    assert any("0.22 of it the second of its turn" in w for w in rabbits)
    assert any(w.startswith("LOW") for w in rabbits)
    assert _figure(host, "draw", "yours") < 0.25


# ── once a copy, a search that runs out, a permission, each that dies ────────────────
@pytest.mark.parametrize(
    ("card", "family", "part", "low", "high"),
    [
        # "If you do, this creature is no longer suspected": at most once a copy, .96
        # casts at the one condition value: .67 (1.21, one at each arrival)
        (
            test_card("Frantic Scapegoat"),
            "effect_events",
            "Unsuspect: yours",
            0.55,
            0.75,
        ),
        # "search your library for a card named Tempest Hawk": .99 hits a copy logged,
        # the found ones' too, and a copy left in .42 of all looks: .40 (.84)
        (test_card("Tempest Hawk"), "draw", "yours", 0.33, 0.47),
        # "For as long as you control Hama, you may cast the exiled card": .72 arrivals,
        # the longer stated share of a card you may play later: .54 (.72; HIGH, for its
        # waterbending price stands in no field)
        (
            test_card("Hama, the Bloodbender"),
            "effect_events",
            "CastFromZone: yours",
            0.3,
            0.6,
        ),
        # "Whenever a creature dies this turn, you gain 1 life" beside -2/-2 on all:
        # .86 of theirs and .60 of yours die of it: 1.46 at .95 (.50, once a cast)
        (test_card("Death Frenzy"), "life", "yours", 1.2, 1.6),
    ],
    ids=lambda x: x["name"] if isinstance(x, dict) else "",
)
def test_a_line_does_what_its_words_leave_it(card, family, part, low, high):
    assert low < _figure(card, family, part) < high


# ── a line handed on or set up for later, and an arrival that comes again ────────────
# invariant: the figures are as they were; whose share of the hit it is, the next test asks
@pytest.mark.parametrize(
    ("card", "family", "part", "low", "high"),
    [
        # "Whenever that creature deals combat damage to a player this turn, you draw a
        # card": the average deck's discards, .07 a copy, and a hit on .44 of the pumps:
        # .03 (.82, once a cast). Its own decks discard 1.15 times a copy: .51 cards
        (test_card("Captain Howler, Sea Scourge"), "draw", "yours", 0.02, 0.045),
        # backup hands on its own printed line, which the log names by one ability: .81
        # uses logged, whoever made them, at .95 (.86, the handed one's at each cast)
        (test_card("Scorn-Blade Berserker"), "draw", "yours", 0.7, 0.85),
        # 1.15 loots logged, the backed-up creature's among them (.39, twice)
        (test_card("Hangar Scrounger"), "draw", "yours", 0.15, 0.25),
        # "When this creature enters, create a 1/1": .80 casts and .44 returns logged,
        # each return a new object (CR 400.7): 1.24 Spirits (.80)
        (test_card("Haunted Dead"), "body", "yours", 1.1, 1.35),
        # its scry as it enters: .85 casts and .54 returns, at the .25 cards of a scry
        # and .95: .33 (.20)
        (test_card("Haunt of the Dead Marshes"), "draw", "yours", 0.31, 0.35),
    ],
    ids=lambda x: x["name"] if isinstance(x, dict) else "",
)
def test_a_line_goes_off_as_often_as_its_own_event(card, family, part, low, high):
    assert low < _figure(card, family, part) < high


def test_a_trigger_set_up_for_the_turn_goes_off_as_often_as_logged():
    """7,645 hits after 17,236 of Captain Howler's pumps, .444 each at .95 cards: the
    holders' own share of the average deck's few discards."""
    howler = test_card("Captain Howler, Sea Scourge")
    pumps = unit_use_turns(howler, howler["name"], 0, LIMITED)
    a_pump = _figure(howler, "draw", "yours") / sum(count for _turn, count in pumps)
    assert 0.4 < a_pump < 0.46
    said = _words(howler, "card draw", "yours")
    assert any("the hit it waits for on 0.44 of it" in word for word in said)


def test_a_line_at_its_own_count_says_no_row_of_its_kinds():
    """ "Whenever this creature becomes tapped" is read off limited by its attacks alone
    and says LOW; at its own 1.15 logged uses, crews and all, it does not. Bloodhall
    Priest's "if you have no cards in hand" is in its count too (CR 603.4)."""
    scrounger, priest = test_card("Hangar Scrounger"), test_card("Bloodhall Priest")
    assert any(
        "tapped" in w for w in _errs(_words(scrounger, "card draw", "yours", KINDS))
    )
    assert not _errs(_words(scrounger, "card draw", "yours"))
    assert any("hand" in w for w in _errs(_words(priest, "life", "aimed", KINDS)))
    assert not _errs(_words(priest, "life", "aimed"))


def test_a_line_backup_hands_on_deals_its_users_power(monkeypatch):
    """ "Sacrifice this creature: It deals damage equal to its power to any target" is
    used by the creature that got the two counters too (CR 702.165a): .34 of the 13,825
    logged uses, of power 2.15 before them, .13 as it came with them on itself (2.63 lost
    of it) and .52 later (2.22): 2.93 each, 2.1 of .76 uses at .95 (.72 at the printed
    power of 1). A count without that size leaves the handed uses to their kind's."""
    card = test_card("Voldaren Thrillseeker")
    assert 1.9 < _figure(card, "life", "aimed") < 2.7
    said = _words(card, "life", "aimed")
    assert any("2.93 each by the power of the creature" in word for word in said)
    entry = own_counts.table()["cards"][card["oracle_id"]]
    lines = {
        key: {k: v for k, v in line.items() if k != "size"}
        for key, line in entry["lines"].items()
    }
    unsized = {card["oracle_id"]: {**entry, "lines": lines}}
    made_up = {**own_counts.table(), "cards": unsized}
    monkeypatch.setattr(own_counts, "table", lambda: made_up)
    (_own, handed) = (
        link for link in card_life_links(card) if link.verb == "DealDamage"
    )
    assert not own_counts.in_the_printed_line(card, handed, LIMITED)


@pytest.mark.parametrize("name", ["Scorn-Blade Berserker", "Hangar Scrounger"])
def test_a_line_backup_hands_on_says_where_its_uses_are(name):
    """The handed-on line reads none beside the printed one, and answers why: it is
    read, and no line the meter counts as open."""
    draw = next(family for family in FAMILIES if family.name == "draw")
    rows, units = rows_of(draw, test_card(name), LIMITED)
    handed = [
        row for (_link, row), unit in zip(rows, units, strict=True) if unit[-1:] == "1"
    ]
    assert [row["why"] for row in handed] == [own_counts.IN_THE_PRINTED_LINE]
    assert own_counts.IN_THE_PRINTED_LINE in ability_classes.ZERO_ANSWERS


# ── three lines a wrong reading would move ───────────────────────────────────────────
# invariant: what a wrong reading of the base would move
def test_during_your_turn_is_when_a_line_is_used_and_no_state():
    """ "Permanents your opponents control can't be turned face up during your turn"
    (Karlov Watchdog): 2.0 turns out at the one condition value, 1.41; your own turn is
    half of all turns, and asked as a state that comes and goes it left 1.0."""
    (line,) = learned.learned_lines(test_card("Karlov Watchdog"), LIMITED)
    assert line.measure == "turns"
    assert 1.2 < line.amount < 1.65


# invariant: what a wrong reading of the base would move
@pytest.mark.parametrize(
    ("card", "family", "part", "low", "high"),
    [
        # "You may cast that card this turn without paying its mana cost" (CR 118.9):
        # .312 activations a copy, each one a cast at once, and no more Spirits in his
        # decks than he brings himself (.11, taken for a permission that waits for the
        # mana)
        (
            test_card("Quintorius, Loremaster"),
            "effect_events",
            "CastFromZone: yours",
            0.28,
            0.35,
        ),
        # "[0]: Surveil 2. Then draw a card for each opponent who lost life this turn":
        # .71 logged, a card on about half of them (.33) and two looked at (.34): .66.
        # He is used for the surveil alone too, so no use is sure of its card (1.01)
        (test_card("Kaito, Bane of Nightmares"), "draw", "yours", 0.5, 0.85),
    ],
    ids=lambda x: x["name"] if isinstance(x, dict) else "",
)
def test_a_use_brings_what_its_words_say(card, family, part, low, high):
    assert low < _figure(card, family, part) < high


# ── what stays off, and says so ──────────────────────────────────────────────────────
@pytest.mark.parametrize(
    ("card", "family", "part", "way", "of"),
    [
        # "can't block unless you control another Wolf or Werewolf": there on .11 of the
        # average deck's turns and .60 of its holders', so too few of its blocks are read
        (
            test_card("Howlpack Wolf"),
            "creature body",
            "yours",
            "HIGH",
            "the turns it is held back",
        ),
        # "Whenever one or more cards leave your graveyard, ... each opponent": cast off
        # its own mill on .63 to .95 of the taps; 3.38 logged, others' cards among them
        (test_card("Ark of Hunger"), "life", "theirs", "LOW", "counted 3.38"),
        # "discard a card unless you control another creature with power 2 or less": a
        # deck of small creatures keeps it more often than the average one: the cards LOW
        (
            test_card("Splitskin Doll"),
            "card draw",
            "yours",
            "LOW",
            "creatures that small",
        ),
        # "{T}, Tap an untapped permanent you control: Add one mana": once a game read
        (
            test_card("Gene Pollinator"),
            "mana",
            "had a use",
            "LOW",
            "taps another permanent",
        ),
        # 1.15 discards a copy in its own decks, .07 in the average one
        (
            test_card("Captain Howler, Sea Scourge"),
            "card draw",
            "yours",
            "LOW",
            "counted 1.15",
        ),
    ],
    ids=lambda x: x["name"] if isinstance(x, dict) else "",
)
def test_a_figure_off_by_a_quarter_says_which_way(card, family, part, way, of):
    said = _errs(_words(card, family, part))
    assert [word for word in said if word.startswith(way) and of in word]
    assert not [word for word in said if not word.startswith((way, "STATED"))]


def test_a_spell_to_come_follows_as_often_as_logged():
    """ "Exhaust, {3}: Put a +1/+1 counter on Jeong Jeong. When you next cast a Lesson
    spell this turn, copy it": 5,879 uses and 3,891 of the copies after them: .66 of .37
    a copy, .24 (.37 with one after every use; the counter is worth three mana alone)."""
    jeong = test_card("Jeong Jeong, the Deserter")
    assert 0.2 < _figure(jeong, "effect_events", "CopySpell: yours") < 0.28
    said = _words(jeong, "effect events", "CopySpell: yours")
    assert any("the spell it waits for on 0.66 of it" in word for word in said)
