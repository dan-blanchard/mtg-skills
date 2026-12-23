"""The removal floor's guard (``_tuner.removal_guard``; the owner's ruling of
2026-12-13, "never make it worse"): on a board whose interaction row is a floor
in events, the swap loop keeps the deck's expected removals as its swaps land
and refuses a swap that would take them under the floor, or, for a deck that
started under it, lower than it started. It adds no removal to a short deck.

Each deck here is real cards (``mtg_utils.testkit``) read on Commander's board,
its interaction row the one ``slot_budgets`` reads; each guarded result is shown
beside the one the loop makes with the guard switched off, so every test fails
without it."""

import pytest

from mtg_utils._analysis.budgets import removal_worth, slot_budgets
from mtg_utils._analysis.links.impact import COMMANDER
from mtg_utils._analysis.roles import DeckMana, role_of
from mtg_utils._analysis.signal_specs import spec_for
from mtg_utils._analysis.signals import Signal
from mtg_utils._tuner import TuneParams, tune
from mtg_utils._tuner import swaps as swaps_mod
from mtg_utils._tuner.classify import CardClass
from mtg_utils._tuner.issues import Sourcing
from mtg_utils._tuner.removal_guard import RemovalGuard
from mtg_utils._tuner.swaps import SwapContext, propose_swaps
from mtg_utils.hydrated_deck import HydratedDeck
from mtg_utils.testkit import test_card

ON_BOARD = DeckMana.of([], board=COMMANDER)
SIG = Signal(
    key="proliferate_matters",
    scope="you",
    subject="",
    text="",
    source="X",
    confidence="high",
)
LABEL = spec_for(SIG).label


def _card(name, rank=8000):
    """A real deck card as the tuner classifies it: its roles on the board."""
    record = {**test_card(name), "edhrec_rank": rank}
    roles = role_of(record, deck_mana=ON_BOARD)
    return CardClass(
        name=name,
        bucket="spine" if roles else "filler",
        roles=tuple(sorted(roles)),
        served=(),
        dual_purpose=False,
        cmc=float(record.get("cmc") or 0.0),
        record=record,
        edhrec_rank=rank,
    )


def _junk(name):
    """A do-nothing filler slot (test machinery: a fictional card)."""
    return CardClass(
        name=name,
        bucket="filler",
        roles=(),
        served=(),
        dual_purpose=False,
        cmc=3.0,
        record={"name": name, "edhrec_rank": 1000, "oracle_text": ""},
        edhrec_rank=1000,
    )


def _offer(name, rank, usd="1.00"):
    return {**test_card(name), "edhrec_rank": rank, "prices": {"usd": usd}}


def _events(classes):
    """The deck's expected removals by hand: each card's own worth times the
    share of a 100-card deck a game sees."""
    seen = COMMANDER.cards_seen / 100
    return sum(
        removal_worth(c.record, c.roles, COMMANDER) * seen
        for c in classes
        if c.bucket != "commander"
    )


def _rows(classes, **hand_rows):
    """The interaction row as ``slot_budgets`` reads the deck on Commander's
    board (a floor in events), beside any rows given by hand."""
    records = [c.record for c in classes]
    row = slot_budgets(records, deck_size=100, land_band=(36, 38), deck_mana=ON_BOARD)[
        "interaction"
    ]
    return {"interaction": row, **hand_rows}


def _run(
    classes,
    issues,
    budgets,
    search,
    *,
    guard=True,
    monkeypatch,
    settle_up=True,
    **focus,
):
    """``propose_swaps`` over the issues (built through ``Sourcing``, as the
    tuner does), the guard on or switched off; the (cut, add) pairs."""
    if not guard:
        monkeypatch.setattr(swaps_mod.RemovalGuard, "of", lambda *_a, **_k: None)
    ctx = SwapContext(
        budgets=budgets,
        focus_result={
            "viable_avenues": [{"label": LABEL, "depth": 20, "cards": []}],
            "emerging": [],
            "stranded_avenues": [],
            "verdict": "FOCUSED",
            "mains": [LABEL],
            **focus,
        },
        deck_signals=[SIG],
        search_fn=search,
        identity="",
        fmt="commander",
        paper_only=True,
        owned={},
        budget=20.0,
        max_swaps=5,
        top_heavy=False,
        deck_mana=ON_BOARD,
        settle_up=settle_up,
    )
    sourcing = Sourcing(ctx.focus_result, ctx.deck_signals, ctx.budgets)
    built = [
        sourcing.issue(
            i["kind"],
            severity=i.get("severity", 1),
            message=i.get("message", ""),
            **{k: i[k] for k in ("role", "count") if k in i},
        )
        for i in issues
    ]
    out = propose_swaps(classes, built, ctx)
    monkeypatch.undo()
    return [
        (s["cut"]["name"] if s["cut"] else None, s["add"]["name"]) for s in out["swaps"]
    ]


def _pages(*, theme, job):
    """The theme's page and every job's page (the search the tuner injects)."""

    def search(**kw):
        is_theme = kw.get("serve") is not None or "proliferate" in kw["preset_names"]
        return list(theme if is_theme else job)

    return search


# Answers the removal number counts at one removal each on Commander's board.
ONE_EACH = (
    "Counterspell",
    "Disenchant",
    "Vindicate",
    "Hero's Downfall",
    "Anguished Unmaking",
    "Feed the Swarm",
    "Despark",
    "Beast Within",
)

# Damn, Ruinous Ultimatum, Murder, Despark, Beast Within, Anguished Unmaking, Swords
# to Plowshares and Path to Exile: on Commander's board just at the floor, by less than
# a Murder-for-Shock swap's worth (0.016) and less than one removal card's worth (the
# row's card room is one). At the floor of 2.87 (the owner's decision 58) this set
# reads 2.881 events, eight cards. Damn reads its sweep alone, the floor over a card's
# ways to cast it (the coordinator's G537, G538). Ruinous Ultimatum, a sweep of the
# opponents' side timed as a sweep of creatures (1.100 events, Damn 0.851), stands
# where Cyclonic Rift did: a return to hand counts only the share of turns away
# (Rift's overload 0.597 events).
AT_FLOOR = (
    "Damn",
    "Ruinous Ultimatum",
    "Murder",
    "Despark",
    "Beast Within",
    "Anguished Unmaking",
    "Swords to Plowshares",
    "Path to Exile",
)


def _at_floor():
    classes = [_card(n) for n in AT_FLOOR]
    budgets = _rows(classes)
    row = budgets["interaction"]
    assert row["events_floor"] <= _events(classes) < row["events_floor"] + 0.03
    assert row["events_exact"] == pytest.approx(_events(classes))
    assert row["min"] + 1 - row["current"] == 1
    return classes, budgets


FILL_THEN_UPGRADE = [
    {"kind": "role_short", "role": "interaction", "message": "interaction"},
    {"kind": "upgrade", "count": 1},
]


# invariant: the guard's own mechanics; the set sits at the floor on the base too
def test_the_guard_starts_at_the_rows_own_sum():
    """One read: the guard starts at the row's unrounded events and moves by
    each card's ``removal_worth`` times the row's ``seen`` share."""
    classes, budgets = _at_floor()
    guard = RemovalGuard.of(budgets, ON_BOARD)
    assert guard is not None
    assert guard.start == guard.now == budgets["interaction"]["events_exact"]
    murder = classes[AT_FLOOR.index("Murder")]
    guard.book(murder.record, murder.roles, -1)
    assert guard.now == pytest.approx(_events(classes) - _events([murder]))
    # Off a board with a floor in events there is no guard.
    assert RemovalGuard.of(budgets, DeckMana.of([])) is None
    assert RemovalGuard.of({"interaction": {"min": 8, "max": 12}}, ON_BOARD) is None


# invariant: the guard's own mechanics; the set sits at the floor on the base too
def test_a_weak_interaction_add_frees_no_removal_slot_for_the_theme(monkeypatch):
    """At the floor, a fill takes Shock (fewer removals than a kill spell; Doom
    Blade is past the purse) for a do-nothing slot: by the card count the
    row is then full, so Murder's upgrade moves onto the theme (Evolution
    Sage) and the deck ends under the floor. The guard refuses that move, and
    with no affordable add of its own job Murder keeps its slot."""
    classes, budgets = _at_floor()
    classes.append(_junk("Junk Slot"))
    search = _pages(
        theme=[_offer("Evolution Sage", 9000)],
        job=[_offer("Doom Blade", 14, usd="30.00"), _offer("Shock", 20)],
    )
    run = {
        "classes": classes,
        "issues": FILL_THEN_UPGRADE,
        "budgets": budgets,
        "search": search,
        "monkeypatch": monkeypatch,
        "upgrade_cards": ["Murder"],
    }
    unguarded = _run(guard=False, **run)
    assert unguarded == [("Junk Slot", "Shock"), ("Murder", "Evolution Sage")]
    murder, junk, shock = classes[AT_FLOOR.index("Murder")], classes[-1], _card("Shock")
    floor = budgets["interaction"]["events_floor"]
    assert _events(classes) - _events([murder, junk]) + _events([shock]) < floor
    assert _run(**run) == [("Junk Slot", "Shock")]


# invariant: the guard's own mechanics; the set sits at the floor on the base too
def test_an_in_row_downgrade_that_takes_the_deck_under_is_refused(monkeypatch):
    """At the floor, Murder's upgrade to Shock (better played, and fewer
    removals on this board) would take the deck under the floor: refused, the
    cut passed over."""
    classes, budgets = _at_floor()
    murder, shock = classes[AT_FLOOR.index("Murder")], _card("Shock")
    floor = budgets["interaction"]["events_floor"]
    assert _events(classes) - _events([murder]) + _events([shock]) < floor
    run = {
        "classes": classes,
        "issues": [{"kind": "upgrade", "count": 1}],
        "budgets": budgets,
        "search": _pages(theme=[], job=[_offer("Shock", 20)]),
        "monkeypatch": monkeypatch,
        "upgrade_cards": ["Murder"],
    }
    assert _run(guard=False, **run) == [("Murder", "Shock")]
    assert _run(**run) == []


# invariant: the guard's own mechanics, unchanged by the fall-through; holds on the base
def test_a_deck_under_the_floor_ends_no_lower_than_it_started(monkeypatch):
    """Under the floor, Murder's upgrade to Path to Exile (a hair fewer
    removals) is refused on its own: the deck would end lower than it
    started. After an interaction fill has raised the deck's removals, the
    same kind of upgrade leaves it above its start and is made: the bar is
    where the deck started, not where it stands. (Path to Exile and Swords to
    Plowshares remove the same here: whichever the fill takes, Murder's
    upgrade takes the other.)"""
    classes = [_card(n) for n in ("Murder", "Doom Blade", "Tragic Slip")]
    budgets = _rows(classes)
    row = budgets["interaction"]
    assert _events(classes) < row["events_floor"]
    path = [_offer("Path to Exile", 14)]
    alone = {
        "classes": classes,
        "issues": [{"kind": "upgrade", "count": 1}],
        "budgets": budgets,
        "search": _pages(theme=[], job=path),
        "monkeypatch": monkeypatch,
        "upgrade_cards": ["Murder"],
    }
    assert _run(guard=False, **alone) == [("Murder", "Path to Exile")]
    # LOGIC CHANGED: hold's level (slice H): Path to Exile reads 0.1244 events to
    # Murder's 0.1181 now (it was a hair under), so the upgrade lowers nothing and
    # the guard lets it through
    assert _run(**alone) == [("Murder", "Path to Exile")]
    filled = {
        **alone,
        "classes": [*classes, _junk("Junk Slot")],
        "issues": FILL_THEN_UPGRADE,
        "search": _pages(theme=[], job=[*path, _offer("Swords to Plowshares", 15)]),
    }
    made = _run(**filled)
    assert [cut for cut, _add in made] == ["Junk Slot", "Murder"]
    assert {add for _cut, add in made} == {"Path to Exile", "Swords to Plowshares"}


# invariant: the guard's own mechanics, unchanged by the fall-through; holds on the base
def test_a_swap_that_keeps_the_deck_over_the_floor_is_made(monkeypatch):
    """Far over the floor (three sweepers and eleven other answers), the row
    is full by its card count and Murder's slot moves onto the theme, as
    before: the deck's removals stay past the floor, so the guard lets it
    through."""
    classes = [
        _card(n)
        for n in (
            "Damn",
            "Wrath of God",
            "Day of Judgment",
            *ONE_EACH,
            "Doom Blade",
            "Murder",
        )
    ]
    budgets = _rows(classes)
    row = budgets["interaction"]
    assert row["min"] + 1 - row["current"] <= 0
    assert _events(classes) - _events([_card("Murder")]) > row["events_floor"]
    run = {
        "classes": classes,
        "issues": [{"kind": "upgrade", "count": 1}],
        "budgets": budgets,
        "search": _pages(
            theme=[_offer("Evolution Sage", 9000)], job=[_offer("Path to Exile", 14)]
        ),
        "monkeypatch": monkeypatch,
        "upgrade_cards": ["Murder"],
    }
    assert _run(**run) == _run(guard=False, **run) == [("Murder", "Evolution Sage")]


def test_an_over_full_wipe_row_trims_no_sweeper_under_the_floor(monkeypatch):
    """One sweeper among many one-for-one answers: past the floor by two of
    the row's average cards, so the card count lets a removal card go. The
    board-wipe row is over its band (given by hand), so Damn is trimmed for
    the theme, and its removals take the deck under the floor: refused. A
    board wipe is removal too."""
    classes = [
        _card(n)
        for n in (
            "Damn",
            *ONE_EACH,
            "Doom Blade",
            "Infernal Grasp",
            "Murder",
            "Path to Exile",
            "Swords to Plowshares",
            "Tragic Slip",
            "Shock",
            "Boseiju, Who Endures",
            "Otawara, Soaring City",
            # LOGIC CHANGED: the Commander floor re-derived (decision 58): with
            # the floor at 2.87, Terminate and Cyclonic Rift (added after the
            # hold's level) are dropped again: the eighteen cards read 3.545
            # events, 2.694 without Damn, under the floor, and over the row's minimum
        )
    ]
    budgets = _rows(classes)
    row = budgets["interaction"]
    assert row["min"] < row["current"]
    assert _events(classes) - _events([classes[0]]) < row["events_floor"]
    budgets["board_wipe"] = {
        "current": 3,
        "min": 1,
        "max": 2,
        "target": 2,
        "remaining": 0,
        "deviation": 1,
        "label": "Board wipes",
        "advisory": False,
    }
    run = {
        "classes": classes,
        "issues": [{"kind": "role_over", "role": "board_wipe", "message": "over"}],
        "budgets": budgets,
        "search": _pages(theme=[_offer("Evolution Sage", 9000)], job=[]),
        "monkeypatch": monkeypatch,
    }
    assert _run(guard=False, **run) == [("Damn", "Evolution Sage")]
    assert _run(**run) == []
    # A trim falls through too: the next theme card that keeps the deck at the floor
    # (one removal, 3.545 less Damn's 0.851 and with 0.188 back: 2.88).
    theme = [_offer("Evolution Sage", 9000), _offer("Assassin's Trophy", 9100)]
    run["search"] = _pages(theme=theme, job=[])
    assert _run(**run) == [("Damn", "Assassin's Trophy")]


# invariant: the guard's own mechanics; the set sits at the floor on the base too
def test_a_fill_for_another_row_takes_no_removal_slot_under_the_floor(monkeypatch):
    """A card-draw fill whose own pool is dry takes a lane slot: Murder, a lane
    card, at the floor. Divination brings no removal back, so the guard
    passes the slot over and the fill finds no cut."""
    classes, budgets = _at_floor()
    budgets["card_draw"] = {
        "current": 0,
        "min": 10,
        "max": 12,
        "target": 12,
        "remaining": 10,
        "deviation": -10,
        "label": "Card draw",
        "advisory": False,
    }
    run = {
        "classes": classes,
        "issues": [{"kind": "role_short", "role": "card_draw", "message": "draw"}],
        "budgets": budgets,
        "search": _pages(theme=[], job=[_offer("Divination", 30)]),
        "monkeypatch": monkeypatch,
        "lane_upgrade_cards": ["Murder"],
    }
    assert _run(guard=False, **run) == [("Murder", "Divination")]
    assert _run(**run) == []


def test_a_format_with_no_events_row_makes_the_same_swaps(monkeypatch):
    """With a card-count interaction row (no measured board), the guard does
    not exist and the swaps are the same with it switched off: Murder's full
    row moves its slot onto the theme, Doom Blade's to Path to Exile."""
    classes = [_card("Murder"), _card("Doom Blade")]
    plain = {
        "current": 10,
        "min": 8,
        "max": 10,
        "target": 10,
        "remaining": 0,
        "deviation": 0,
        "label": "Interaction",
        "advisory": False,
    }
    run = {
        "classes": classes,
        "issues": [{"kind": "upgrade", "count": 1}],
        "budgets": {"interaction": plain},
        "search": _pages(
            theme=[_offer("Evolution Sage", 9000)], job=[_offer("Path to Exile", 14)]
        ),
        "monkeypatch": monkeypatch,
        "upgrade_cards": ["Murder", "Doom Blade"],
    }
    guarded = _run(**run)
    assert guarded == _run(guard=False, **run)
    assert ("Murder", "Evolution Sage") in guarded


# invariant: the guard's own mechanics, unchanged by the fall-through; holds on the base
def test_a_settle_up_takes_no_card_worth_fewer_removals_under_the_floor(monkeypatch):
    """Under the floor, Murder's upgrade takes Hero's Downfall ($1), Shock
    ($10, ranked ahead) past the even share. Settled up, the purse affords
    Shock, but it removes fewer than Murder did: the deck would end lower than
    it started, so the slot keeps Hero's Downfall."""
    classes = [_card(n) for n in ("Murder", "Tragic Slip")]
    budgets = _rows(classes)
    assert _events(classes) < budgets["interaction"]["events_floor"]
    assert _events([_card("Shock")]) < _events([classes[0]])
    page = [_offer("Shock", 5, usd="10.00"), _offer("Hero's Downfall", 50)]
    run = {
        "classes": classes,
        "issues": [{"kind": "upgrade", "count": 1}],
        "budgets": budgets,
        "search": _pages(theme=[], job=page),
        "monkeypatch": monkeypatch,
        "upgrade_cards": ["Murder"],
    }
    assert _run(guard=False, settle_up=False, **run) == [("Murder", "Hero's Downfall")]
    assert _run(guard=False, **run) == [("Murder", "Shock")]
    assert _run(**run) == [("Murder", "Hero's Downfall")]


# The Sultai Arisen precon (Teval, the Balanced Scale) as printed, but for its eleven
# nonbasic lands the snapshot lacks: basics in their place. On Commander's board it
# starts at the floor (2.876 events to 2.87), so any fewer removals fall under it.
SULTAI_ARISEN = (
    "Kotis, Sibsig Champion",
    "Diviner of Mist",
    "Afterlife from the Loam",
    "Teval's Judgment",
    "Welcome the Dead",
    "Floral Evoker",
    "Steward of the Harvest",
    "Will of the Sultai",
    "Colossal Grave-Reaver",
    "Gravecrawler",
    "Life from the Loam",
    "Casualties of War",
    "Amphin Mutineer",
    "River Kelpie",
    "Dauthi Voidwalker",
    "Disciple of Bolas",
    "Junji, the Midnight Sky",
    "Lethal Scheme",
    "Living Death",
    "Lord of the Forsaken",
    "Necromantic Selection",
    "Necropolis Fiend",
    "Noxious Gearhulk",
    "Ob Nixilis, the Fallen",
    "Tasigur, the Golden Fang",
    "Woe Strider",
    "Avenger of Zendikar",
    "Conduit of Worlds",
    "Multani, Yavimaya's Avatar",
    "Shigeki, Jukai Visionary",
    "Consuming Aberration",
    "Jarad, Golgari Lich Lord",
    "Lord of Extinction",
    "Meren of Clan Nel Toth",
    "Command Beacon",
    "Crypt of Agadeem",
    "Exotic Orchard",
    "Hinterland Harbor",
    "Llanowar Wastes",
    "Sunken Hollow",
    "Woodland Cemetery",
    "Essence Anchor",
    "Arcane Signet",
    "Sol Ring",
    "Command Tower",
    "Forbidden Alchemy",
    "Hedron Crab",
    "Treasure Cruise",
    "Wonder",
    "Phyrexian Reclamation",
    "Reassembling Skeleton",
    "Stitcher's Supplier",
    "Victimize",
    "Kishla Skimmer",
    "Crawling Sensation",
    "Cultivate",
    "Farseek",
    "Grapple with the Past",
    "Harrow",
    "Rampant Growth",
    "Sakura-Tribe Elder",
    "Satyr Wayfinder",
    "Springbloom Druid",
    "Tear Asunder",
    "Timeless Witness",
    "Grisly Salvage",
    "Nyx Weaver",
    "Putrefy",
    "Skull Prophet",
    "Millikin",
    "Haunted Mire",
    "Memorial to Folly",
    "Terramorphic Expanse",
)
SULTAI_BASICS = {"Island": 8, "Swamp": 9, "Forest": 9}
SULTAI_CARDS = [test_card(n) for n in SULTAI_ARISEN]
SULTAI_LANDS = [test_card(n) for n in ("Island", "Swamp", "Forest")]


def _tune_sultai(**wipes):
    """The (cut, add, reason) of ``tune`` on the whole deck: the board-wipe page is
    ``wipes`` (their prices) and every other page is empty. The deck's short wipe row
    is filled first, by Spectral Deluge ($1): the dearer wipes are past an even share
    of $50 over five swaps ($10), not of what is left over four. Then Living Death's
    upgrade reads the page (4.40 creature removals; the fill's 0.75 leave the deck
    0.15 events over the floor, 0.78 removals). The settle-up spends the rest."""
    records = [test_card("Teval, the Balanced Scale"), *SULTAI_CARDS, *SULTAI_LANDS]
    counts = {**dict.fromkeys(SULTAI_ARISEN, 1), **SULTAI_BASICS}
    deck = {
        "format": "commander",
        "deck_size": 100,
        "commanders": [{"name": "Teval, the Balanced Scale", "quantity": 1}],
        "cards": [{"name": n, "quantity": q} for n, q in counts.items()],
    }
    names = {
        "rift": "Cyclonic Rift",
        "toxic": "Toxic Deluge",
        "rebuke": "River's Rebuke",
    }
    page = [
        _offer(names[key], 10 * (i + 1), usd=usd)
        for i, (key, usd) in enumerate(wipes.items())
    ]
    page.append(_offer("Spectral Deluge", 90))

    def search(**kw):
        asked = {*(kw.get("preset_names") or ()), *(kw.get("any_preset_names") or ())}
        return list(page) if "board-wipe" in asked else []

    hydrated = HydratedDeck.from_parsed(deck, by_name={r["name"]: r for r in records})
    out = tune(hydrated, search_fn=search, params=TuneParams(max_swaps=5, budget=50.0))
    row = out["scorecard"]["template"]["budgets"]["interaction"]
    assert row["events_floor"] <= row["events_exact"] < row["events_floor"] + 0.02
    return {s["cut"]["name"]: (s["add"]["name"], s["reason"]) for s in out["swaps"]}


def test_a_refused_pick_falls_through_to_the_pages_next_candidate():
    """Living Death's first pick, Cyclonic Rift (3.18), would take the deck under the
    floor. The cut takes the next wipe on the page, Toxic Deluge (4.63), and the
    reason names the card it took."""
    swaps = _tune_sultai(rift="12.00", toxic="11.00")
    add, reason = swaps["Living Death"]
    assert add == "Toxic Deluge"
    assert reason.startswith("upgrade board wipe: Toxic Deluge")


# invariant: a pick the guard allows is taken as before, whatever stands behind it
def test_an_allowed_first_pick_is_the_add():
    """With no Cyclonic Rift, Toxic Deluge fills the short row and raises the deck by
    0.87 events, so Living Death's own first pick is allowed: it is the add."""
    swaps = _tune_sultai(toxic="11.00", rebuke="11.00")
    assert {cut: add for cut, (add, _why) in swaps.items()} == {
        "Dauthi Voidwalker": "Toxic Deluge",
        "Living Death": "Spectral Deluge",
    }


# invariant: with no candidate the guard allows, the cut is passed over as before
def test_a_cut_whose_every_candidate_is_refused_is_passed_over():
    """Cyclonic Rift (3.18) and River's Rebuke (1.00) are both refused."""
    swaps = _tune_sultai(rift="12.00", rebuke="11.00")
    assert [add for add, _why in swaps.values()] == ["Cyclonic Rift"]
    assert "Living Death" not in swaps


WEAKER = ("Shock", "Disfigure", "Magma Jet")


@pytest.mark.parametrize(("window", "add"), [(None, "Skred"), (3, "Skred"), (2, None)])
def test_the_fall_stops_at_the_near_ties_window(monkeypatch, window, add):
    """At the floor, Murder's page holds three weaker cards the guard refuses, then
    Skred, which removes more. The first is the pick and Skred the third next
    candidate: taken with the loop's window (ten) or one of three, not with one of
    two. The refused cards are refused for Murder alone: the fill after it takes
    Shock."""
    classes, budgets = _at_floor()
    classes.append(_junk("Junk Slot"))
    if window is not None:
        monkeypatch.setattr(swaps_mod, "_CHEAPER_WINDOW", window)
    page = [_offer(n, 10 * (i + 1)) for i, n in enumerate((*WEAKER, "Skred"))]
    made = _run(
        classes,
        [
            {"kind": "upgrade", "count": 1},
            {"kind": "role_short", "role": "interaction", "message": "interaction"},
        ],
        budgets,
        _pages(theme=[], job=page),
        monkeypatch=monkeypatch,
        upgrade_cards=["Murder"],
    )
    upgraded = [("Murder", add)] if add else []
    assert made == [*upgraded, ("Junk Slot", "Shock")]


def test_a_dropped_adds_cut_falls_through_too(monkeypatch):
    """Murder's upgrade to Doom Blade is dropped by the recheck (its fuel read is
    patched: Doom Blade asks none). The cut's next add, Shock, would take the deck
    under the floor, so it takes the one behind it."""
    classes, budgets = _at_floor()

    def unfueled(committed, *_deck):
        return [i for i, c in enumerate(committed) if c[1]["name"] == "Doom Blade"]

    monkeypatch.setattr(swaps_mod, "_unfueled_adds", unfueled)
    page = [_offer("Doom Blade", 10), _offer("Shock", 20), _offer("Skred", 30)]
    made = _run(
        classes,
        [{"kind": "upgrade", "count": 1}],
        budgets,
        _pages(theme=[], job=page),
        monkeypatch=monkeypatch,
        upgrade_cards=["Murder"],
    )
    assert made == [("Murder", "Skred")]
