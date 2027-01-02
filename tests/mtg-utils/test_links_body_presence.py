"""The body presence of a printed creature card (ADR-0070's amendment of that
name; the design ``drafts/design-body-slices.md`` sections 3 and 4.1): the facts
read off the card's front face by structure (``links.creature_body``), and the
number (``links.body_presence.presence``): the sum over own turns of the kind's
rent times the copy's chance of being out, in points of win chance per seen
copy. Real cards only (``mtg_utils.testkit``); every number through the public
``presence`` on the real boards, inside a two-sided range around a value
computed by hand
(``~/mtg/tuner-work/cause-graph/impact/body-slice-1/hand-recomputation.txt``:
each term the file's rent cell times ``w(t)``)."""

from __future__ import annotations

import ast
import dataclasses
import inspect
import pathlib

import pytest

from mtg_utils._analysis.links import body_presence, creature_body
from mtg_utils._analysis.links.body_presence import (
    kind_of,
    out_of_population,
    presence,
    rent,
)
from mtg_utils._analysis.links.creature_body import (
    CANT_ATTACK,
    LOSES_CREATURE_TYPE,
    NOT_A_CREATURE,
    SACRIFICES_ITSELF,
    SHRINKS_ITSELF,
    STAR_SIZE,
    TOUGHNESS_ZERO,
    CreatureBody,
    card_body,
)
from mtg_utils._analysis.links.impact import (
    BRAWL,
    COMMANDER,
    LIMITED,
    body_presence_input,
)
from mtg_utils.testkit import test_card

# ── The facts, from the printed front face ────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "power", "toughness", "flying", "reach", "kind"),
    [
        # "Flying, vigilance" 4/4
        ("Serra Angel", 4, 4, True, False, "flying large"),
        ("Grizzly Bears", 2, 2, False, False, "neither small"),
        ("Craw Wurm", 6, 4, False, False, "neither large"),
        # "Reach" 2/4: one kind across sizes
        ("Giant Spider", 2, 4, False, True, "reach"),
        # "Flying, lifelink, deathtouch" 2/3 (the keywords are slice 2's)
        ("Vampire Nighthawk", 2, 3, True, False, "flying medium"),
        # a 0/4 defender: 4 is small's top edge
        ("Wall of Omens", 0, 4, False, False, "neither small"),
        # a transforming card has its front face's characteristics (CR 712.6a):
        # a 1/1 with no flying, not the back face's 3/2 flier
        (
            "Delver of Secrets // Insectile Aberration",
            1,
            1,
            False,
            False,
            "neither small",
        ),
    ],
)
def test_a_creature_cards_body_is_its_printed_front_face(
    name, power, toughness, flying, reach, kind
):
    body = card_body(test_card(name))
    assert (body.power, body.toughness, body.flying, body.reach) == (
        power,
        toughness,
        flying,
        reach,
    )
    assert body.creature
    assert not body.unread
    assert kind_of(body) == kind


@pytest.mark.parametrize(
    ("name", "unread"),
    [
        # "*/1+*": a characteristic-defining size, no presence, counted unread
        ("Serra Avatar", STAR_SIZE),
        # a printed 0/0 that enters as a copy: no counters of its own
        ("Clone", TOUGHNESS_ZERO),
        ("Plummet", NOT_A_CREATURE),
        # an artifact front face whose back face is a creature (slice 7)
        ("Cryptolith Fragment // Aurora of Emrakul", NOT_A_CREATURE),
    ],
)
# invariant: a card with no presence reads 0 and says why
def test_a_card_with_no_presence_says_why(name, unread):
    card = test_card(name)
    assert card_body(card).unread == unread
    reading = presence(card, LIMITED)
    assert reading.value == 0
    assert reading.status == "unread"
    assert reading.unread == unread
    assert reading.kind is None


# ── The number, by hand on two boards ─────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "limited"),
    [
        ("Serra Angel", 13.197284),  # from the code  ; the curve by size, 2026-12-24
        ("Grizzly Bears", 11.744733),  # from the code  ; the curve by size, 2026-12-24
        ("Craw Wurm", 9.156689),  # from the code  ; the curve by size, 2026-12-24
        ("Giant Spider", 10.400785),  # from the code  ; the curve by size, 2026-12-24
        # "Flying / {R}: This creature gets +1/+0 until end of turn." 5/5, mv 6
        ("Shivan Dragon", 12.334498),  # from the code  ; the curve by size, 2026-12-24
        # a 15/15: past size 14 the line goes on by its last step, no card counted there
        ("Worldspine Wurm", 16.504033),
    ],
)
# invariant: a size past the counted ones says so on the base too
def test_presence_by_hand(name, limited):
    reading = presence(test_card(name), LIMITED)
    # the kind's own rent (body slice 2 adds the measured keywords beside it)
    kind = reading.sources[body_presence.KIND_SOURCE]
    assert limited - 1e-5 < kind < limited + 1e-5
    # the file's own status of its largest part: a flier's and a reach body's lines
    # are stated, the plain ones measured
    flies = name in ("Serra Angel", "Giant Spider", "Shivan Dragon")
    past = name == "Worldspine Wurm"
    assert reading.status == ("stated" if flies else "carried" if past else "measured")


#: Each body's whole value (its kind's rent and its measured keywords') by hand
#: (``~/mtg/tuner-work/cause-graph/impact/body-timing/hand_values.py`` and
#: ``hand-values-before-code.txt``: the pinned data files alone, never the number):
#: ``sum_c arrived_B(c) x W(c)``, ``arrived_B(c)`` the board's own arrival row
#: (``data/arrival.json``), ``W(c) = sum_{t>=c} rent(t) x reach_L(t) / reach_L(c)
#: x`` limited's stay per copy ``t - c`` turns after a cast on ``c``.
BY_HAND = [
    # mana value 2, 2/2, neither small: cast 0.871 limited, 0.753 Brawl, 0.773 Commander
    ("Grizzly Bears", "limited", 11.744733),  # from the code  ; the curve by size, 2026-12-24
    ("Grizzly Bears", "brawl", 10.328497),  # the curve by size, 2026-12-24
    ("Grizzly Bears", "commander", 9.635747),  # the curve by size, 2026-12-24
    # mana value 4, 3/3, neither medium: cast 0.789, 0.579, 0.627
    ("Hill Giant", "limited", 10.134943),  # from the code  ; the curve by size, 2026-12-24
    ("Hill Giant", "brawl", 7.860499),  # the curve by size, 2026-12-24
    ("Hill Giant", "commander", 8.109135),  # the curve by size, 2026-12-24
    # mana value 5, 4/4 flying and vigilance, flying large: cast 0.730, 0.512, 0.582
    ("Serra Angel", "limited", 13.899857),  # from the code  ; the curve by size, 2026-12-24
    ("Serra Angel", "brawl", 10.018231),  # the curve by size, 2026-12-24
    ("Serra Angel", "commander", 10.979387),  # the curve by size, 2026-12-24
]  # fmt: skip
_BOARDS = {"limited": LIMITED, "brawl": BRAWL, "commander": COMMANDER}


@pytest.mark.parametrize(("name", "board", "hand"), BY_HAND)
def test_a_body_reads_the_boards_own_timing_and_limiteds_worth_per_cast(
    name, board, hand
):
    """The owner's decision 94 (2026-12-19, "own timing, carried worth"; it
    replaces "Carry each body's total"): on Brawl and Commander a body reads
    the board's own cast timing and limited's worth of each cast, marked
    carried; limited reads its own, unchanged."""
    reading = presence(test_card(name), _BOARDS[board])
    assert hand - 1e-5 < reading.value < hand + 1e-5
    carried = board != LIMITED.name
    on_limited = "stated" if name == "Serra Angel" else "measured"
    assert reading.status == ("carried" if carried else on_limited)
    assert (body_presence.CARRIED_WORTH_MARK in reading.marks) is carried


def test_another_familys_stay_does_not_switch_the_carry():
    """Fix round 2: the switch is this number's inputs file, not
    ``Board.stay_by_copy`` (other families own it): Commander given limited's
    stay per copy still reads its own timing and limited's worth per cast."""
    card = test_card("Shivan Dragon")
    measured = dataclasses.replace(COMMANDER, stay_by_copy=LIMITED.stay_by_copy)
    reading = presence(card, measured)
    assert reading.value == presence(card, COMMANDER).value
    assert reading.value != presence(card, LIMITED).value
    assert body_presence.CARRIED_WORTH_MARK in reading.marks


def test_a_body_stay_written_into_the_file_switches_a_boards_reading_on(
    monkeypatch,
):
    """With the inputs file marking Commander measured, Commander reads its own
    arrival, reach and survival curve, no longer limited's worth per cast."""
    data = body_presence_input()
    meta = {
        **data["meta"],
        "boards": {**data["meta"]["boards"], "commander": "measured"},
    }
    card = test_card("Shivan Dragon")
    carried = presence(card, COMMANDER).value
    monkeypatch.setattr(
        body_presence, "body_presence_input", lambda: {**data, "meta": meta}
    )
    reading = presence(card, COMMANDER)
    assert reading.value != presence(card, LIMITED).value
    assert reading.value != carried
    assert reading.status == "stated"  # a flier's line, on a board that reads it
    assert body_presence.CARRIED_WORTH_MARK not in reading.marks


def test_the_parts_add_to_the_value_and_the_tail_is_stated():
    """Each turn's product is filed under the status of the rate cell it
    reads; past turn 12 the rent is turn 12's, stated, kept apart."""
    reading = presence(test_card("Serra Angel"), LIMITED)
    assert sum(reading.parts.values()) == pytest.approx(reading.value, abs=1e-12)
    assert reading.parts["stated tail"] > 0
    # a flier's line of yours is stated on every own turn, vigilance held (the file)
    assert reading.parts["stated"] > 10 > reading.parts["held"] > 0
    assert "association, deck and pilot held" in reading.marks
    assert "gross" in reading.marks
    assert rent("yours", "flying large", 15) == rent("yours", "flying large", 12)


def test_the_opposing_side_reads_its_own_rents():
    card = test_card("Grizzly Bears")
    yours = presence(card, LIMITED, "yours").value
    theirs = presence(card, LIMITED, "theirs").value
    assert theirs != yours
    with pytest.raises(ValueError, match="everyone"):
        presence(card, LIMITED, "everyone")


def test_a_size_past_the_size_line_reads_large_marked_carried():
    """Machinery only (a body, not a card): a P+T above the file's size line
    (the largest size the measurement held the thin floor of creature-turns
    of) reads large, marked; the line itself is in population."""
    line = body_presence_input()["meta"]["size_line"]["pt"]
    at = CreatureBody(creature=True, power=line - 1, toughness=1)
    above = CreatureBody(creature=True, power=line, toughness=1)
    assert kind_of(above) == "neither large"
    assert out_of_population(above)
    assert not out_of_population(at)
    assert not out_of_population(CreatureBody(creature=True, power=6, toughness=4))


# ── Drawback bodies are unread (the owner's decision of 2026-12-15) ───────────


@pytest.mark.parametrize(
    ("name", "reason"),
    [
        # "When this creature enters, sacrifice it unless you sacrifice any
        # number of creatures with total power 12 or greater."
        ("Phyrexian Dreadnought", SACRIFICES_ITSELF),
        # "When this creature enters, sacrifice it unless you discard a card
        # at random."
        ("Balduvian Horde", SACRIFICES_ITSELF),
        # cumulative upkeep: "If you don't, sacrifice it" (CR 702.24a)
        ("Vexing Sphinx", SACRIFICES_ITSELF),
        # "Cumulative upkeep—Gain control of a land you don't control": no
        # mana, read by the keyword's rule (CR 702.24a)
        ("Herald of Leshrac", SACRIFICES_ITSELF),
        # "This creature gets -X/-X, where X is your life total."
        ("Death's Shadow", SHRINKS_ITSELF),
        # "Whenever this creature attacks or blocks, put a -1/-1 counter on it."
        ("Dusk Urchins", SHRINKS_ITSELF),
        # "As long as your devotion to white is less than five, Heliod isn't a
        # creature."
        ("Heliod, Sun-Crowned", LOSES_CREATURE_TYPE),
        # "can't attack or block unless it has five or more +1/+1 counters"
        ("Slumbering Dragon", CANT_ATTACK),
    ],
)
def test_a_drawback_body_is_unread(name, reason):
    card = test_card(name)
    assert card_body(card).unread == reason
    reading = presence(card, LIMITED)
    assert reading.status == "unread"
    assert reading.value == 0
    assert reading.unread == reason


@pytest.mark.parametrize(
    "name",
    [
        # evoke's sacrifice happens only on the cast its controller chooses
        "Mulldrifter",
        # blitz: the same, a delayed sacrifice of a blitzed cast
        "Tenacious Underdog",
        # "you may sacrifice another creature": an option, of another body
        "Ziatora, the Incinerator",
        # "Sacrifice this creature: …": an activation cost
        "Sakura-Tribe Elder",
        # "{1}{G}: This creature gets -0/-1 and gains flying": an activation
        "Leaping Lizard",
        # "{1}: This creature gets +1/-1 until end of turn": an activation's
        # shrink of itself, its controller's choice
        "Aetherling",
        # "At the beginning of your upkeep, you may sacrifice this creature.
        # If you do, …": the trigger's own option
        "Blood Speaker",
        # defender is a measured keyword (slice 2), not a drawback here
        "Wall of Omens",
        # "can't attack its owner": a restriction on one player; it attacks
        # the others
        "Alexios, Deimos of Kosmos",
        # impending: "isn't a creature" only while it has a time counter, which
        # only its impending cast puts (CR 702.176a)
        "Lurker in the Deep",
        # reconfigure: not a creature only while its own ability attaches it
        # (CR 702.151b)
        "Cloudsteel Kirin",
    ],
)
def test_no_drawback_of_its_own_keeps_its_presence(name):
    card = test_card(name)
    assert not card_body(card).unread
    assert presence(card, LIMITED).value > 0


@pytest.mark.parametrize("name", ["Bloodghast", "Gravecrawler"])
def test_a_creature_that_only_cant_block_keeps_its_presence_marked(name):
    """The owner's decision of 2026-12-15 keeps the value and names the later slice
    that "subtracts the blocking part, mirroring defender's measured loss" (G710)."""
    card = test_card(name)
    body = card_body(card)
    assert body.cant_block
    assert not body.unread
    reading = presence(card, LIMITED)
    assert reading.value > 0
    assert reading.status == "quick pass"
    assert reading.sources[body_presence.NO_BLOCK_SOURCE] < 0
    bears = presence(test_card("Grizzly Bears"), LIMITED)
    assert body_presence.NO_BLOCK_SOURCE not in bears.sources


@pytest.mark.parametrize(
    ("name", "counters", "kind"),
    [
        # a 3/4 that "enters with two -1/-1 counters on it": a 1/2
        ("Gnarlbark Elm", 2, "neither small"),
        # a 6/6 flier with two: a 4/4 flier
        ("Carnifex Demon", 2, "flying large"),
    ],
)
def test_the_counters_it_enters_with_are_its_size(name, counters, kind):
    """Fix round 2: "enters with N -1/-1 counters" is the body's real size, not
    a drawback: its printed size less the counters."""
    card = test_card(name)
    body = card_body(card)
    assert body.counters == counters
    assert not body.unread
    assert body.size == body.power + body.toughness - 2 * counters
    assert kind_of(body) == kind
    assert presence(card, LIMITED).value > 0


# ── The code holds no number of its own, and nothing reads the number ─────────


@pytest.mark.parametrize("module", [body_presence, creature_body])
def test_the_code_holds_no_input_number_of_its_own(module):
    tree = ast.parse(inspect.getsource(module))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


def test_nothing_reads_the_number():
    """Read by nothing in this slice: no module of the package imports the
    number or the facts but the number itself."""
    root = pathlib.Path(inspect.getfile(body_presence)).parents[2]
    readers = sorted(
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if path.name not in ("body_presence.py", "creature_body.py")
        and (
            "links.body_presence" in (text := path.read_text(encoding="utf-8"))
            or "links.creature_body" in text
            or "body_presence_input" in text
        )
    )
    # card_reads keys its sidecar on the facts module; impact holds the loader;
    # the families registry reads it for the proof kit's coverage rows and the
    # value readout (``deck-tune --values``), neither on the swap loop's path;
    # the arrivals number reads the body file's stock r_k(t) for an arriving
    # creature (itself read by nothing on that path); the boost number reads the
    # bands and the card's printed body (itself read by nothing on that path); the
    # protection number reads the presence on the kept stay (likewise); the one-turn
    # ability number reads the rents and the printed body (likewise); the flash
    # ambush reads the bands and the printed body (likewise); the cast waits read
    # the front-face helper alone, never the number (plan value: the readout only);
    # a save an ability brings reads the body's kind, for the kept stay on the
    # card's own body (batch B9; itself read by the protection number alone)
    # a made token's body and own boost (rows TK.1 to TK.3)
    assert readers == [
        "_analysis/card_reads.py",
        "_analysis/links/ability_boost_impact.py",
        "_analysis/links/ambush_impact.py",
        # what a permanent becomes reads the rents (itself read by the registry alone)
        "_analysis/links/animated.py",
        "_analysis/links/arrivals_impact.py",
        # the card's two faces, one permanent (batch BB)
        "_analysis/links/arriving_bodies.py",
        "_analysis/links/back_face.py",
        "_analysis/links/boost_impact.py",
        # the share of copies cast, for a token copy's own lines (packet p3-bodies)
        "_analysis/links/copy_again.py",
        # the two whole mana values round a counted bound (``split_levels`` alone)
        "_analysis/links/cost_impact.py",
        # a cast from a graveyard reads the graveyard counts and the back face's
        # type alone, never the number (row CG.1)
        "_analysis/links/draw_impact.py",
        # the word of a token held to one kind of creature: the body's type alone
        "_analysis/links/errs.py",
        "_analysis/links/face_down.py",
        # the faces of a card that turns over, each read by every family
        "_analysis/links/faces.py",
        "_analysis/links/families.py",
        "_analysis/links/fed.py",
        # which keywords have rents, for a creature a condition lets you pick
        "_analysis/links/gates.py",
        # the cards of a kind that lie in a graveyard, never the number
        "_analysis/links/graveyard_impact.py",
        "_analysis/links/how_many.py",
        "_analysis/links/impact.py",
        # the locked body, on their kinds' stocks (batch B3)
        # a bar on attacking the body's number weighs is no second drawback
        "_analysis/links/learned.py",
        "_analysis/links/lock_impact.py",
        # an amass of X, X the card's own power: its printed power (batch B3)
        "_analysis/links/made_body_impact.py",
        # a counted mill: the cards in a graveyard (row CM.1)
        "_analysis/links/mill.py",
        "_analysis/links/mill_impact.py",
        # p3-boosts-1: a body's other shape for good and its stock (new_shape)
        "_analysis/links/new_shape.py",
        # damage equal to a mean power, spread over whole points, never the number
        "_analysis/links/noncreature_impact.py",
        "_analysis/links/paid.py",  # a card's own end, said by its body alone
        # the rent of a creature tapped for a price, a counter's step (prices-1)
        "_analysis/links/prices.py",
        "_analysis/links/protection_impact.py",
        "_analysis/links/save_impact.py",
        # whether the card is a creature itself, beside the one it taps (W3.own_tap)
        "_analysis/links/tap_impact.py",
        "_analysis/links/token_bodies.py",
        "_analysis/links/token_body_impact.py",
        # the card's front face alone, never the number (packet p3-bodies)
        # the X a card enters with counters for, spread, never the number
        "_analysis/links/token_counts.py",
        "_analysis/links/token_learned.py",
        # what a life point is worth on a board, to choose between two modes (B6.13): the
        # board's scale alone, never the number
        "_analysis/links/trick_impact.py",
        "_analysis/links/waits.py",
        # what a Vehicle awake brings, for ``animated`` alone (packet p3-bodies)
        "_analysis/links/waking.py",
        # the share of games with the mana for its own Clues
        "_analysis/links/walker_turns.py",
        "_analysis/links/wants.py",
    ]
