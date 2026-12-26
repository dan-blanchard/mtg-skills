"""An optional trigger is no count-once reason (ADR-0070's amendment "an
optional trigger is no count-once reason", the table step's C13, part one).

Card draw's count-once word "an optional trigger" (``legacy.R6``, row DRAW L2)
held a repeating trigger whose instruction says "you may" to one use. S0 gives
a word row's predicate the records the link's facts were read at
(``legacy.draw_words``), so a row can hold a link by its record and unit, not
the finished link alone. S1 narrows L2: a free "you may" (CR 603.5: "The
choice is made when the ability resolves") is no count-once reason; nine
rows (L2a to L2i) keep the word on the families that would read wrong by
their text, each by structure, each on the link's option as the table read
it before C13 (``legacy.tabled_option``).
"""

from __future__ import annotations

import dataclasses

import pytest

from mtg_utils._analysis.links import draw_impact, draws, legacy, mana, mana_impact
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import terms as tm
from mtg_utils._card_ir.crosswalk.reads import iter_typed_nodes, present, tag_of
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card


def _links(name: str, table: tuple[legacy.Departure, ...]) -> list[draws.DrawLink]:
    """Every card-draw link of a card, built with ``table`` as the legacy
    table (a plain helper: the snapshot's scan finds the names it is called
    with)."""
    saved = legacy.DRAW
    legacy.DRAW = table
    try:
        return [
            link
            for tree in trees_for(test_card(name))
            for link in draws._tree_links(tree)
        ]
    finally:
        legacy.DRAW = saved


def test_a_word_row_reads_the_records_its_link_was_read_at():
    """Peace in Our Time: "At the beginning of combat on each player's turn,
    that player may draw a card. ..." A word row's predicate is asked of the
    record the draw's facts were read at, on the share they were read on, with
    the finished link beside it."""
    seen: list[legacy.DrawRead] = []

    def watch(d: legacy.DrawRead) -> bool:
        seen.append(d)
        return False

    probe = legacy.Departure(
        "L99", ("unpriced",), "a probe", 1, watch, words=lambda _link: ("probe",)
    )
    (draw,) = [
        link
        for link in _links("Peace in Our Time", (*legacy.DRAW, probe))
        if link.verb == "Draw"
    ]
    assert seen
    tree = trees_for(test_card("Peace in Our Time"))[0]
    for d in seen:
        assert d.verb == "Draw"
        assert d.link is not None
        assert d.link.verb == "Draw"
        assert d.share == draws.counted_share(draw.whose)
        found = tm.site(tree, d.node)
        assert found is not None
        assert found.key == d.site.key
    assert "probe" not in draw.unpriced


def test_a_link_read_at_no_record_raises():
    """A link with no record its facts were read at fails loudly (the owner's
    G50), as one with no terms record does."""
    (draw,) = [
        link for link in _links("Peace in Our Time", legacy.DRAW) if link.verb == "Draw"
    ]
    with pytest.raises(LookupError):
        legacy.draw_words(dataclasses.replace(draw, unpriced=()), ())


def _commander(name: str) -> float:
    """The card's cards gained over a game on the Commander board, through
    the public entry."""
    return draw_impact.cards_gained(test_card(name), im.COMMANDER)


def test_a_free_option_is_no_count_once_reason():
    """ "At the beginning of your upkeep, you may draw two cards." (Bringer of
    the Blue Dawn): the draw is the controller's own free "you may" on a
    trigger the board has a rate for; no row words it. "Whenever you cast an
    instant spell, you may pay {1}. If you do, draw a card." (Lunar Mystic):
    its draw waits on mana paid as the trigger resolves, which the board does
    not price, so it keeps "a condition" (the count-once ceiling, G55) but no
    word for its option."""
    (bringer,) = [
        k for k in _links("Bringer of the Blue Dawn", legacy.DRAW) if k.verb == "Draw"
    ]
    assert bringer.optional
    assert bringer.repeatable
    assert legacy.R6 not in bringer.unpriced
    assert bringer.unpriced == ()
    (mystic,) = [k for k in _links("Lunar Mystic", legacy.DRAW) if k.verb == "Draw"]
    assert legacy.R6 not in mystic.unpriced
    assert "a condition" in mystic.unpriced


@pytest.mark.parametrize(
    ("name", "value"),
    [
        # "At the beginning of your upkeep, you may draw two cards." Commander:
        # the use profile (draw_impact.uses: each own turn's chance the card is
        # out, from the board's arrival and stay, the upkeep once a turn) sums
        # to 1.3057 uses over a game; 1.3057 x 2 cards x 0.95 delivered =
        # 2.4808 (main: 1.0120, once)
        ("Bringer of the Blue Dawn", 1.3678),  # repinned: hold's level (slice H)
        # "At the beginning of combat on each player's turn, that player may
        # draw a card." On your turn, your own "may" (the share's player);
        # 3.4075 uses x 1 x 0.95 = 3.2371 (main: 0.7923) (before the hold's level; repinned after slice H)
        ("Peace in Our Time", 2.5046),  # repinned: hold's level (slice H)
        # "At the beginning of your upkeep, you may look at the top three cards
        # of your library, then put them back in any order." 3.3762 uses x 3
        # filtered x 0.95 x 0.25 a filtered card = 2.4055 (main: 0.4859) (before the hold's level; repinned after slice H)
        ("Mirri's Guile", 2.2856),  # repinned: hold's level (slice H)
        # "Whenever you cast a noncreature spell, you may draw a card. If you
        # do, discard a card." 2.6029 uses x 0.95 = 2.4728 drawn and as many (before the hold's level; repinned after slice H)
        # discarded: 2.4728 filtered x 0.25 = 0.6182 (main: 0.2064) (before the hold's level; repinned after slice H)
        (
            "Jeskai Ascendancy",
            0.2997,
        ),  # repinned: hold's level (slice H)  ; casts counted (G731; worked: Archmage of Runes)
        # "Whenever Hakbal attacks, you may put a land card from your hand onto
        # the battlefield. If you don't, draw a card." The free decline at its
        # better arm: the draw, 0.7118 uses x 0.95 = 0.6762, plus its explores (before the hold's level; repinned after slice H)
        # (unchanged) 0.8390 filtered x 0.25 = 0.2097: 0.8859 (main: 0.7868) (before the hold's level; repinned after slice H)
        # slice road-draws: its .5955 explores find a land at .425, not never:
        # .480 + .5955 x (.425 + .575 x .25) = .8187
        (
            "Hakbal of the Surging Soul",
            1.4687,
        ),  # shapes-7: a counted amount comes at every use
    ],
)
def test_a_free_option_reads_at_its_rate(name, value):
    """Five movers through the public entry, each inside a range narrower
    than its move, around the value worked from its use profile (the
    profile's sum is the number's own intermediate, ``draw_impact.uses``)."""
    assert value - 0.002 < _commander(name) < value + 0.002


# invariant: what no file counts stays at one use, now that creature cards are counted
@pytest.mark.parametrize(
    ("flag", "name", "verb", "value"),
    [
        # W1 "Whenever a creature an opponent controls dies, you may return target
        # artifact card from your graveyard to your hand.": how many lie there is
        # nobody's count, as creature cards' is
        (
            "L2a",
            "Glissa, the Traitor",
            "ChangeZone",
            0.0651,
        ),
        # W2 "At the beginning of your upkeep, you may put a card you own
        # exiled with this enchantment into your hand." (2.445)
        (
            "L2b",
            "Endless Horizons",
            "ChangeZone",
            0.4587,
        ),  # repinned: hold's level (slice H)
        # W3 "At the beginning of your upkeep, you may search your library for
        # a Rat card, reveal it, put it into your hand, then shuffle." (1.330)
        (
            "L2c",
            "Ratcatcher",
            "SearchLibrary",
            # read-tenth-A (SL.1): a Rat card is 0.0159 of the average deck, held
            # by 84 library cards 0.739 of the time: 0.3279 x 0.739 = 0.242
            0.242,
        ),  # repinned: hold's level (slice H)
        # W4 "At the beginning of each player's draw step, that player may
        # draw an additional card. If they do, spells they cast this turn cost
        # {2} more to cast." (1.829; Oblivious Bookworm's "unless" discard is
        # read since record fixes, part seven, fix round 1)
        (
            "L2d",
            "Academy Loremaster",
            "Draw",
            0.5126,
        ),  # repinned: hold's level (slice H)
        # W5 "you may put an instant or sorcery card from your graveyard on
        # the bottom of your library. If you do, exile the top two cards of
        # your library. You may play those cards this turn." (record fixes,
        # part five, fix 5: the wait carried to the play, a give-up the board
        # does not measure; 0.387 with L2e and L65 deleted)
        (
            "L2e",
            "Ardent Dustspeaker",
            "GrantCastingPermission",
            0.3746,
        ),  # repinned: hold's level (slice H)
        # (W9, Izzet Keyrune, went with L2i: record fixes, part seven, fix 2)
    ],
)
def test_a_held_family_keeps_the_word(flag, name, verb, value):
    """Each family the rulings do not yet read right keeps the count-once word
    by its row alone, and the card its value before C13 (main's, the number's
    own output, inside a range far narrower than the move the row holds back,
    in the comment)."""
    rest = tuple(dep for dep in legacy.DRAW if dep.flag != flag)
    full = [k for k in _links(name, legacy.DRAW) if k.verb == verb]
    alone = [k for k in _links(name, rest) if k.verb == verb]
    assert any(legacy.R6 in k.unpriced for k in full)
    assert not any(legacy.R6 in k.unpriced for k in alone)
    assert value - 0.002 < _commander(name) < value + 0.002


@pytest.mark.parametrize(
    ("name", "verb"),
    [
        # "… look at the top five cards of your library. You may reveal a
        # historic card from among them and put it into your hand." (an "up
        # to" L10 drops)
        ("Weatherlight", "Dig"),
        # "You may exert this creature as it attacks. When you do, draw a
        # card." (exert's "may" L10c drops)
        ("Watchful Naga", "Draw"),
        # "Whenever you sacrifice a Food, you may pay {1}. If you do, look at
        # the top two cards of your library. You may reveal a permanent card
        # from among them …" (L45 writes the trigger's "may" on the dig)
        ("Trail of Crumbs", "Dig"),
    ],
)
def test_a_word_row_reads_the_option_as_tabled(name, verb):
    """The rows hold a link by its option as the table read it before C13
    (``legacy.tabled_option``), not the finished link's: deleting L10, L10c
    or L45 moves no count-once word."""
    full = [k.unpriced for k in _links(name, legacy.DRAW) if k.verb == verb]
    for flags in ({"L10"}, {"L10c"}, {"L10", "L45"}):
        rest = tuple(dep for dep in legacy.DRAW if dep.flag not in flags)
        assert [k.unpriced for k in _links(name, rest) if k.verb == verb] == full


@pytest.mark.parametrize(
    ("name", "verb"),
    [
        # "When this creature enters, look at the top four cards of your
        # library. You may reveal a land card from among them and put it into
        # your hand."
        ("Contagious Vorrac", "Dig"),
        # "Look at the top five cards of your library. You may reveal a
        # creature card from among them and put it into your hand."
        ("Commune with Nature", "Dig"),
        # "… look at the top five cards of your library. You may reveal a
        # historic card from among them and put it into your hand."
        ("Weatherlight", "Dig"),
    ],
)
def test_an_up_to_is_the_controllers_option(name, verb):
    """S2 deleted DRAW L10: the record's "up to" of the controller's (CR
    107.1c: "any number" may be zero) is the link's option, by the owner's
    G69 for mana, reached by REACH; nothing reads it for a number."""
    links = [k for k in _links(name, legacy.DRAW) if k.verb == verb]
    assert links
    assert all(k.optional for k in links)


def test_known_wrong_inscribed_tablets_put_reads_optional():
    """KNOWN WRONG (the backlog, beside G69's Cavalier of Thorns and Hit It!):
    "{1}, {T}, Sacrifice this artifact: Reveal the top five cards of your
    library. Put a land card from among them into your hand and the rest on
    the bottom of your library in a random order. If you didn't put a card
    into your hand this way, draw a card." has no "may", "up to" or "any
    number", but phase types the put as the "up to" of "You may reveal a land
    card from among them", so with L10 deleted the link reads ``optional``.
    No number moves (an activated one-shot: card draw reads ``optional`` as
    unconditional either way). Fails once a ``misparsed_shapes`` row tells
    the two forms apart."""
    links = [k for k in _links("Inscribed Tablet", legacy.DRAW) if k.verb == "Dig"]
    assert links
    assert all(k.optional for k in links)


def test_a_triggers_may_is_held_where_the_record_writes_it():
    """S3 deleted DRAW L45 and MANA L45: a trigger's own "may" is read once,
    on the instruction the record writes it on, and an "if you do" waits on
    it. "Whenever you cast an instant spell, you may pay {1}. If you do, draw
    a card." (Lunar Mystic): the draw is no option of its own; it waits on the
    mana paid, a condition. "… you may pay {1}. If you do, look at the top
    two cards of your library. You may reveal a permanent card from among
    them and put it into your hand." (Trail of Crumbs): the dig is optional
    by its own "You may reveal" (the record's "up to"), as before. "When this
    Spacecraft enters, you may sacrifice a land or Lander. If you do, search
    …" (Larval Scoutlander): the search is no option of its own."""
    (mystic,) = [k for k in _links("Lunar Mystic", legacy.DRAW) if k.verb == "Draw"]
    assert not mystic.optional
    assert mystic.conditional
    digs = [k for k in _links("Trail of Crumbs", legacy.DRAW) if k.verb == "Dig"]
    assert digs
    assert all(k.optional for k in digs)
    searches = [
        k
        for tree in trees_for(test_card("Larval Scoutlander"))
        for k in mana._held_links(tree)
        if k.verb == "SearchLibrary"
    ]
    assert searches
    assert not any(k.optional for k in searches)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        # main's mana number on Commander, the number's own output: no mana
        # number moves with MANA L45 deleted (mana_impact.chooses floors a use
        # at what declining it leaves; these uses add mana, never below it)
        ("Larval Scoutlander", 2.6100),  # repinned: hold's level (slice H)
        ("Done for the Day", 0.223),  # each end step, at .07 of a Robot there
    ],
)
def test_the_mana_floor_reads_nothing_differently(name, value):
    card = test_card(name)
    assert value - 0.002 < mana_impact.mana_made(card, im.COMMANDER) < value + 0.002


def test_known_wrong_done_for_the_days_treasure_reads_no_option():
    """KNOWN WRONG (the backlog): "At the beginning of your end step, if you
    control an Employee, a Performer, or a Robot, you may get {TK} or create a
    Treasure token." The record holds the "may" on the ticket and not on the
    Treasure, so with MANA L45 deleted the Treasure's mana link reads
    ``optional`` False against its text. No number moves (the mana floor,
    ``mana_impact.chooses``, never binds on a use that adds mana)."""
    links = [
        k
        for tree in trees_for(test_card("Done for the Day"))
        for k in mana._held_links(tree)
    ]
    assert links
    assert not any(k.optional for k in links)


@pytest.mark.parametrize(
    ("name", "value"),
    [
        # "Whenever equipped creature deals combat damage to a player, you may
        # draw two cards. If you do, discard a card." Commander: 1.0693 uses
        # at its combat rate (the use profile's sum, the number's own
        # intermediate) x 0.95 x 0.70 = 0.7111 uses; each 2 drawn, 1 (before the hold's level; repinned after slice H)
        # discarded: 0.7111 cards + 0.7111 filtered x 0.25 = 0.8889, under (before the hold's level; repinned after slice H)
        # once (0.8773 x 0.95 x 1.25 = 1.0418) (before the hold's level; repinned after slice H)
        ("Mask of Memory", 0.8279),  # repinned: hold's level (slice H)
        # "Whenever equipped creature deals combat damage to a player, you may
        # draw a card. If you do, discard a card." 0.7111 uses, each a loot:
        # 0.7111 filtered x 0.25 = 0.1778, under once (0.2084) (before the hold's level; repinned after slice H)
        ("Skeleton Key", 0.1656),  # repinned: hold's level (slice H)
    ],
)
def test_an_equipments_own_trigger_reads_the_condition_value(name, value, monkeypatch):
    """The owner's G73: the ruling on an Equipment's carried ability (G51)
    reaches a trigger printed on the Equipment itself: it needs a creature
    wearing it, so it reads the one condition value under the count-once
    ceiling (G55) until an Equipment's carrier is a supply. The shared
    whitelist words such a link "a condition" (``legacy.A_CONDITION``;
    ``deaths.waits_for_its_carrier``, which replaced row L2h); without that
    read, the free "may" reads at its rate, uncapped."""
    from mtg_utils._analysis.links import deaths

    links = [k for k in _links(name, legacy.DRAW) if k.verb == "Draw"]
    assert links
    assert all(legacy.A_CONDITION in k.unpriced for k in links)
    assert not any(legacy.R6 in k.unpriced for k in links)
    assert value - 0.002 < _commander(name) < value + 0.002
    monkeypatch.setattr(deaths, "waits_for_its_carrier", lambda _tree, _unit: False)
    alone = [k for k in _links(name, legacy.DRAW) if k.verb == "Draw"]
    assert not any(legacy.A_CONDITION in k.unpriced for k in alone)


def test_a_keyword_actions_give_up_is_a_cost():
    """S5 (the owner's G44 and G74) deleted DRAW L10c. "Exploit (When this
    creature enters, you may sacrifice a creature.) When this creature
    exploits a creature, you draw two cards and you lose 2 life." (Vulturous
    Aven; CR 702.110a): the creature exploited is a plain creature given up,
    a cost, so the draw is no option and carries it (``sacrifices``). "You may
    exert this creature as it attacks. When you do, draw a card." (Watchful
    Naga; CR 701.43a): the exert is priced by the number's exert reading, the
    slower attack rate, and "When you do" adds no condition (G74), so the
    draw is no option and no condition; its number stays main's (0.3633 on
    Commander, the number's own output)."""
    assert "L10c" not in {dep.flag for dep in legacy.DRAW}
    (aven,) = [k for k in _links("Vulturous Aven", legacy.DRAW) if k.verb == "Draw"]
    assert not aven.optional
    assert aven.sacrifices == 1
    (naga,) = [k for k in _links("Watchful Naga", legacy.DRAW) if k.verb == "Draw"]
    assert not naga.optional
    assert not naga.conditional
    assert naga.sacrifices == 0
    assert (
        0.2746 < _commander("Watchful Naga") < 0.2776
    )  # repinned: hold's level (slice H)


def test_known_wrong_yennetts_cast_has_no_parity_constraint():
    """KNOWN WRONG (G77; the backlog): "Whenever Yennett attacks, reveal the
    top card of your library. You may cast it without paying its mana cost if
    its mana value is odd. If you don't cast it, draw a card." Phase drops "if
    its mana value is odd": the cast carries no constraint and no condition,
    and phase's cast constraint has no parity form (the strict loader rejects
    one), so the link reads every revealed card castable. Carried as a
    known-wrong fact, not built as a condition: no number moves (each attack
    gives one card either way; the draw, the better outcome, reads 0.6190 on
    Commander). Fails once phase types the parity."""
    trees = trees_for(test_card("Yennett, Cryptic Sovereign"))
    casts = [
        node
        for tree in trees
        for unit in tree.units
        for node in iter_typed_nodes(unit.node)
        if tag_of(node) == "CastFromZone"
    ]
    assert casts
    assert not any(present(getattr(node, "constraint", None)) for node in casts)
    (cast,) = [
        k
        for k in _links("Yennett, Cryptic Sovereign", legacy.DRAW)
        if k.verb == "CastFromZone"
    ]
    assert not cast.conditional
    assert (
        0.4180 < _commander("Yennett, Cryptic Sovereign") < 0.4207
    )  # repinned: hold's level (slice H)


# ── G73 reaches an Equipment's own trigger with no "may" ───────────────────────


@pytest.mark.parametrize(
    ("name", "number", "values"),
    [
        # "Whenever equipped creature deals combat damage to a player, this
        # Equipment deals 2 damage to any target and you draw a card." Its draw
        # at its combat rate (1.0512 uses on Commander; 0.8553, 0.7296 on
        # limited, Brawl) x 0.95 x 0.70, under once (0.8691 x 0.95 = 0.8256 on (before the hold's level; repinned after slice H)
        # Commander). Main read the rate with no condition: 0.8126 / 0.6932 /
        # 0.9986
        (
            "Sword of Fire and Ice",
            "gained",
            (0.5688, 0.3614, 0.5772),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # its 2 damage, main's reading at its rate (0.5773 / 0.3729 / 0.8979)
        # x 0.70, under once (0.4192 / 0.3383 / 0.6594)
        (
            "Sword of Fire and Ice",
            "theirs",
            (0.4041, 0.19315, 0.519),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # "Whenever equipped creature attacks, you may search your library for
        # a basic land card, put it onto the battlefield tapped, then
        # shuffle." Main's reading at its rate (4.0305 / 3.8758 / 5.9491) x
        # 0.70, under once (3.5088 / 4.1427 / 4.9042)
        (
            "Sword of the Animist",
            "mana",
            (2.8214, 2.066, 3.879),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
        # "Whenever equipped creature dies, draw two cards." Counted once
        # already (no measured rate for a dying equipped creature): 0.8806 /
        # 0.8726 / 0.8905 uses x 2 x 0.95; G73 changes nothing
        (
            "Skullclamp",
            "gained",
            (1.6731, 1.561, 1.6076),  # repinned: hold's level (slice H)
        ),  # repinned: Brawl length 8.225 (slice L)
    ],
)
def test_an_equipments_mandatory_trigger_reads_the_condition_value(
    name, number, values
):
    """G73 by its reason (the coordinator's note under it): an Equipment's
    trigger on its equipped creature needs a creature wearing it whether or
    not it says "may", so it reads the one condition value under the
    count-once ceiling (G55): the smaller of once and the condition value
    times its reading at its rate, never above main's. The word is the shared
    whitelist's (``deaths.waits_for_its_carrier``), in the three numbers."""
    card = test_card(name)
    for board, value in zip((im.LIMITED, im.BRAWL, im.COMMANDER), values, strict=True):
        if number == "gained":
            got = draw_impact.cards_gained(card, board)
        elif number == "mana":
            got = mana_impact.mana_made(card, board)
        else:
            got = im.impact(card, board, number)[0]
        assert got == pytest.approx(value, rel=0.002), (name, board.name)


def test_an_equipment_that_attacks_itself_has_no_carrier_word():
    """Tanuki Transplanter: "Whenever this creature or equipped creature
    attacks, add an amount of {G} equal to its power." While it is not
    attached it is a creature (CR 702.151b) and attacks with no carrier, so
    the trigger is not an Equipment's trigger on its equipped creature
    alone: no word, main's reading."""
    links = [
        k
        for tree in trees_for(test_card("Tanuki Transplanter"))
        for k in mana._held_links(tree)
    ]
    assert links
    assert not any(legacy.A_CONDITION in k.unpriced for k in links)
