"""Read and priced (decisions 159 to 170): a line is counted elsewhere or learned."""

from __future__ import annotations

import hashlib
import inspect
import pathlib

import pytest

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import learned
from mtg_utils._proof_kit import coverage as cv
from mtg_utils.testkit import test_card


def _classed(name: str) -> list[ac.Ability]:
    return ac.classify(fm.card_row(test_card(name), im.BOARDS["limited"]))


def _unread(name: str, flag: str) -> dict:
    """``name``'s row as a card whose payment no way reads would have it: every
    card of the snapshot with one is read now, so the row is built by hand."""
    row = fm.card_row(test_card(name), im.BOARDS["limited"])
    row[flag] = False
    return row


def _kinds(name: str) -> list[str]:
    return [k for a in _classed(name) for k in a.kinds]


def _lines(name: str) -> list[tuple[str, str, str, float]]:
    """On the kinds' reading (a card's own count is ``test_links_own_door.py``'s)."""
    return [
        (x.kind, x.group, x.side, round(x.amount, 2))
        for x in learned.learned_lines(test_card(name), im.LIMITED)
    ]


@pytest.mark.parametrize(
    ("name", "lines"),
    [
        ("Town Greeter", [("mill", "graveyard", "benefit", 3.49)]),
        # a cast's tap and the untap step it is kept down for
        ("Crippling Chill", [("taps", "taps", "benefit", 0.76)] * 2),
        ("Fear of Missing Out", [("AdditionalPhase", "extra", "benefit", 0.27)]),
        (
            "Hama, the Bloodbender",
            [
                # from the code; by hand .57 to .65: .743 arrivals, a noncreature,
                # nonland card among the three milled and what lay there on .77 to .87
                ("graveyard theirs", "limits", "benefit", 0.62),
                ("mill theirs", "limits", "benefit", 2.23),  # from the code
                # .74 arrivals x .84 with a card exiled x .83 with Hama there on your
                # next turn x .75, the longer share of a card you may play later
                ("CastFromZone", "extra", "benefit", 0.39),
            ],
        ),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_every_line_keeps_its_kinds_beside_a_priced_one(name, lines):
    got = learned.learned_lines(test_card(name), im.BY_KIND["limited"])
    assert [(x.kind, x.group, x.side, round(x.amount, 2)) for x in got] == lines
    assert not ac.priced(_classed(name))


@pytest.mark.parametrize(
    ("name", "kind", "group"),
    [
        ("Codie, Vociferous Codex", "static:CantBeCast/yours", "drawback"),
        ("Goblin Rabblemaster", "static:MustAttack/yours", "drawback"),
        ("Goldnight Castigator", "replacement:DamageDone/yours", "drawback"),
        ("Rivaz of the Claw", "GenericEffect/GrantTrigger/yours", "drawback"),
        ("Stitcher's Graft", "GenericEffect/AddStaticMode/yours", "drawback"),
        ("Fiery Emancipation", "replacement:DamageDone", "extra"),
        ("Fogwalker", "GenericEffect/AddStaticMode/untap", "taps"),
        ("Stalked Researcher", "GenericEffect/AddStaticMode/rules", "rules"),
        ("The Last Agni Kai", "GenericEffect/AddStaticMode/spend", "spend"),
        ("Teferi, Mage of Zhalfir", "static:CastWithFlash", "rules"),
        ("Imoti, Celebrant of Bounty", "static:CastWithKeyword/extra", "extra"),
        ("Final Act", "LoseAllPlayerCounters", "limits"),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_the_side_and_the_group_follow_whom_the_line_binds(name, kind, group):
    got = {(k, g, s) for k, g, s, _amount in _lines(name)}
    side = "drawback" if group == "drawback" else "benefit"
    assert (kind, group, side) in got


def test_your_experience_counter_is_fuel():
    assert "GivePlayerCounter" not in _kinds("Ezuri, Claw of Progress")


@pytest.mark.parametrize("name", ["Nahiri, the Harbinger", "Whip of Erebos"])
def test_a_body_for_one_turn_is_priced_and_not_owed(name):
    assert ac.MISSING_BODY not in [a.owed for a in _classed(name)]
    assert "put into play" not in _kinds(name)


def test_a_siege_whose_back_creature_is_read_is_priced():
    # read by ``back_face`` (row BB.4): owed before batch BB
    abilities = _classed("Invasion of Mercadia")
    assert ac.priced(abilities)


def test_turning_another_card_is_not_the_card_turning():
    # an Incubator of yours turned over: an event of its own (packet effects-3), no N7
    (line,) = [a for a in _classed("Attentive Skywarden") if a.unit == 0]
    assert (line.cls, line.kinds) == (ac.A, ("turns-another",))


@pytest.mark.parametrize("name", ["Loan Shark", "Insatiable Gorgers"])
def test_a_plot_or_madness_that_saves_nothing_is_a_zero_answer(name):
    assert ac.card_class(_classed(name)) == "covered"


# invariant: a static no other number holds is learned on the turns its card is out
@pytest.mark.parametrize(
    ("name", "board", "turns"),
    [
        ("Gandalf, Friend of the Shire", "limited", 1.93),
        ("Gandalf, Friend of the Shire", "brawl", 1.76),
        ("Eidolon of Rhetoric", "limited", 2.27),
        ("Eidolon of Rhetoric", "brawl", 2.12),
        # four card types in your graveyard: counted by turn, most of them late
        ("The Rollercrusher Ride", "limited", 0.81),
        ("The Rollercrusher Ride", "brawl", 0.70),
        ("Hushwing Gryff", "limited", 2.27),
        ("Hushwing Gryff", "brawl", 2.12),
    ],
)
def test_turns_in_force(name, board, turns):
    lines = learned.learned_lines(test_card(name), im.BY_KIND[board])
    got = [x.amount for x in lines if x.measure == "turns"]
    # a ban on both players holds yours as long as theirs
    halves = 1 + (name == "Eidolon of Rhetoric")
    assert got == [pytest.approx(turns, abs=0.02)] * halves


def test_hexproof_for_you_is_learned():
    """Leyline of Sanctity: "You have hexproof" is a line the refit learns."""
    lines = learned.learned_lines(
        test_card("Leyline of Sanctity"), im.BOARDS["limited"]
    )
    got = {(x.kind, x.group, x.side, x.measure) for x in lines}
    assert ("your-hexproof", "limits", "benefit", "turns") in got
    assert ac.card_class(_classed("Leyline of Sanctity")) == "covered"


# invariant: what stays unread here is unread on the base too
def test_an_auras_armor_beside_its_lock_is_read():
    # protection's, on a creature of yours (the packet p3-worth)
    assert ac.card_class(_classed("Dog Umbra")) == "covered"


def test_firebending_is_a_learned_benefit_of_events():
    (line,) = learned.learned_lines(test_card("Fire Sages"), im.BOARDS["limited"])
    assert (line.kind, line.side, line.measure) == ("N9", "benefit", "events")
    assert line.amount > 0
    # a learned line is read
    assert ac.card_class(_classed("Fire Sages")) == "covered"


# invariant: an earlier cast stays owed, before this slice and after
@pytest.mark.parametrize(
    ("name", "flag", "why"),
    [
        ("Sowing Mycospawn", "extra_read", "the extra cost"),
        ("Elder Deep-Fiend", "cut_paid", "the earlier cast"),
    ],
)
def test_a_line_owed_is_read_and_not_priced(name, flag, why):
    abilities = ac.classify(_unread(name, flag))
    assert ac.card_class(abilities) == "covered"
    assert not ac.priced(abilities)
    assert why in ac.not_priced(abilities)
    assert [a.kinds for a in abilities if a.owed == why] == [()]


# invariant: a back no reading turns to stays owed, before batch BB and after
def test_a_back_creature_nothing_reads_is_owed():
    # disturb: the back is cast from the graveyard (CR 702.146a), no turning over
    abilities = _classed("Baithook Angler // Hook-Haunt Drifter")
    assert not ac.priced(abilities)
    assert ac.MISSING_BACK in ac.not_priced(abilities)


# invariant: an unread body is owed and stands in no group
def test_a_creature_put_into_play_is_owed_its_body_and_stands_in_no_group():
    card = test_card("Torrent Elemental")
    abilities = _classed("Torrent Elemental")
    assert ac.MISSING_BODY in [a.owed for a in abilities]
    kinds = [x.kind for x in learned.learned_lines(card, im.LIMITED)]
    assert "put into play" not in kinds


# invariant: the meter prints what is owed apart, on a card still owed
def test_the_meter_prints_owed_apart():
    pool = {}
    rows = {}
    for name in ("Sowing Mycospawn", "Celestial Regulator"):
        rows[name] = (
            _unread(name, "extra_read")
            if name == "Sowing Mycospawn"
            else fm.card_row(test_card(name), im.BOARDS["limited"])
        )
        pool[name] = cv.PoolCard(0.5, land=False)
    for u in rows["Celestial Regulator"]["units"]:
        u["typed"] = []  # its "can't block" is silent (``answers``): not this test's
    cen = cv.Census.of(rows, pool)
    assert "OWED (nonland): 50.0% of play (1 of 2 cards)" in cv.headline(cen)
    table = "\n".join(cv.read_not_priced(cen))
    assert "| OWED: the extra cost | 1 |" in table
    assert "| taps | 1 |" in table


def test_a_tap_has_no_worth():
    abilities = _classed("Celestial Regulator")
    assert any("taps" in a.kinds and not a.worth for a in abilities)


def test_a_paid_sacrifice_is_no_drawback_and_a_forced_one_is():
    assert [a.key for a in _classed("Hopeful Vigil") if a.cls in "NW"] == ["N1s"]
    assert "N1e" in _kinds("Static Prison")


def test_read_ahead_is_learned_and_another_choice_is_not():
    kinds = _kinds("The Weatherseed Treaty")
    assert "replacement:Choose" in kinds
    assert "replacement:Choose" not in _kinds("Banner of Kinship")


def test_an_enchant_line_is_carried_whole():
    (line,) = [a for a in _classed("Dead Weight") if a.key == "N5"]
    assert line.cls == ac.N
    assert line.worth


def test_a_vanilla_creature_is_read_and_priced():
    # invariant: a body alone has a number on both
    abilities = _classed("Grizzly Bears")
    assert ac.card_class(abilities) == "covered"
    assert ac.priced(abilities)


def test_a_hand_size_line_is_learned():
    assert "N15" in _kinds("Wizard Class")


def test_a_target_players_mill_is_filed_where_the_number_aims_it():
    abilities = _classed("Pelargir Survivor")
    assert any("mill theirs" in a.kinds and not a.worth for a in abilities)


def test_a_spell_is_in_force_no_turns():
    row = fm.card_row(test_card("Treasure Cruise"), im.BOARDS["limited"])
    assert row["in_force"] == 0.0


def test_every_kind_has_a_side_and_a_measure():
    table = ac.learned_table()
    for kind in ac.LEARNED.values():
        assert kind.measure in ("turns", "events", "a card")
        side = table["groups"][kind.group]["side"] if kind.group else "none"
        assert kind.side == side
    assert set(table["statics"].values()) <= set(ac.LEARNED)
    # "": the price of its line, counted elsewhere
    assert set(table["events"].values()) <= set(ac.LEARNED) | {""}


def test_a_kind_filed_nowhere_refuses():
    with pytest.raises(KeyError):
        ac._filed("N99")
    assert not set(ac.COUNTED_ELSEWHERE) & set(ac.LEARNED)


def test_every_counted_event_kind_has_a_home():
    from mtg_utils._analysis.links import effect_events as ev

    assert set(ev.table()["in"]) <= set(ac.learned_table()["events"])


#: sha256 of data/learned_lines.json
TABLE = "9a278ff6e38c362bf8a39e01dbe3136479e4c73427b839321251e595bfe8008c"


def test_the_table_is_pinned():
    path = pathlib.Path(inspect.getfile(ac)).parents[2] / "data/learned_lines.json"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == TABLE


def _graveyard_kinds(name: str) -> set[tuple[str, str, str]]:
    return {(k, g, s) for k, g, s, _a in _lines(name) if k.startswith("graveyard")} - {
        ("graveyard theirs", "limits", "benefit")
    }


@pytest.mark.parametrize(
    ("name", "kinds"),
    [
        # the price of its own line, and Toluz's: another line reads the cards
        ("Heated Argument", set()),
        ("Practiced Scrollsmith", set()),
        ("Toluz, Clever Conductor", set()),
        ("Necropotence", {("graveyard lost", "drawback", "drawback")}),
        ("Rest in Peace", {("graveyard all", "limits", "benefit")}),
        ("Treason of Isengard", {("graveyard", "graveyard", "benefit")}),
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_your_own_graveyard_is_cut_by_what_the_card_does(name, kinds):
    assert _graveyard_kinds(name) == kinds


def _subs(name: str) -> list[str]:
    return [a.sub for a in _classed(name)]


def test_a_damage_line_takes_its_side_from_the_tree_and_stays_open_without_one():
    raised, taken = "replacement:DamageDone", "replacement:DamageDone/yours"
    for name in ("City on Fire", "Obosh, the Preypiercer"):  # a source you control
        assert _kinds(name).count(raised) == 1, name
        assert taken not in _kinds(name), name
    # dealt to you. The line that doubles damage dealt to the card itself was filed
    # under the same name; the read-through's judges called that a line under the
    # wrong name (2026-12-22), so it is OPEN, learned as nothing, until it has its own
    assert _kinds("Goldnight Castigator").count(taken) == 1
    # any source, anyone: no side is guessed
    assert _subs("Furnace of Rath").count(ac.SIDE_UNREAD) == 1


@pytest.mark.parametrize(
    ("name", "kind", "group"),
    [
        ("Fear of Being Hunted", "static:MustBeBlocked", "limits"),
        ("Lure", "static:MustBeBlockedByAll", "limits"),
        ("Alpha Authority", "static:CantBeBlockedByMoreThan", "limits"),
        # Tattered Haunter left (packet bodies-2): its body reads what it can't block
    ],
)
# invariant: the kinds' reading, which no card's own count moves
def test_the_block_statics_are_learned_by_the_turns_out(name, kind, group):
    assert (kind, group) in {(k, g) for k, g, _s, _a in _lines(name)}
    assert ac.LEARNED[kind].measure == "turns"


def test_the_groups_are_seven_and_more_to_spend_stands_alone():
    """49 cards of the twelve sets hold a line of it (40 is the mark)."""
    groups = ac.learned_table()["groups"]
    assert len(groups) == 7
    assert groups["extra"]["name"] == "Gives you extra effects"
    assert groups["spend"]["name"] == "More to spend"
    assert ac.LEARNED["N9"].group == ac.LEARNED["Untap"].group == "spend"


# a line that stops YOUR life gain is a drawback of yours; one that stops the
# opponents' a benefit
@pytest.mark.parametrize(
    ("name", "kind"),
    [
        ("Platinum Emperion", "static:CantGainLife/yours"),
        ("Erebos, God of the Dead", "static:CantGainLife"),
    ],
)
def test_whose_life_gain_a_static_stops(name: str, kind: str) -> None:
    kinds = {x.kind for x in learned.learned_lines(test_card(name), im.LIMITED)}
    assert kind in kinds
    assert (ac.LEARNED[kind].side == "drawback") is kind.endswith("/yours")
