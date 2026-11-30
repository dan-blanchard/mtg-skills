"""The fixing pass's search (ADR-0071): which swaps it scores and which it
takes. Every add class against the cuts by the deck's own number, the cheapest
of the near-best, the cuts competing, the tune's rejected adds and the lands
whose colours are not their own never added; a bigger budget never ending worse.
Real cards via the testkit (ADR-0056); prices are per-printing facts, overlaid."""

import pytest

from mtg_utils import card_classify, testkit
from mtg_utils._analysis.colour_screw import FIXING_LINE
from mtg_utils._tuner import cuts as cuts_mod
from mtg_utils._tuner import mana_base
from mtg_utils.card_classify import DeckLands, extract_price, is_basic_land


def _priced(name: str, usd: float) -> dict:
    return {**testkit.test_card(name), "prices": {"usd": f"{usd:.2f}"}}


_BASIC = {
    "W": testkit.test_card("Plains"),
    "U": testkit.test_card("Island"),
    "B": testkit.test_card("Swamp"),
    "R": testkit.test_card("Mountain"),
    "G": testkit.test_card("Forest"),
}

#: Lands whose colours are not their own: an energy or sacrifice cost, a
#: colour an opponent's land decides, one that works from the graveyard, one an
#: opponent takes, one that gives up two lands, one that doesn't untap, or a
#: colour phase parks.
_UNREAL = [
    _priced("Corrupted Crossroads", 0.10),
    _priced("Aether Hub", 0.10),
    _priced("Archaeological Dig", 0.10),
    _priced("Paliano, the High City", 0.10),
    _priced("Rainbow Vale", 0.10),
    _priced("Lotus Vale", 0.10),
    _priced("Forsaken City", 0.10),
    _priced("Riftstone Portal", 0.10),
    _priced("Exotic Orchard", 0.10),
]

_LANDS = [
    _priced("Watery Grave", 12.0),
    _priced("Drowned Catacomb", 3.0),
    _priced("Sunken Hollow", 0.28),
    _priced("Underground River", 1.5),
    _priced("River of Tears", 0.33),
    _priced("Overgrown Tomb", 10.0),
    _priced("Woodland Cemetery", 2.0),
    _priced("Llanowar Wastes", 1.0),
    _priced("Breeding Pool", 6.0),
    _priced("Hinterland Harbor", 0.29),
    _priced("Yavimaya Coast", 1.0),
    _priced("Hallowed Fountain", 10.0),
    _priced("Glacial Fortress", 0.24),
    _priced("Adarkar Wastes", 0.5),
    _priced("Port Town", 0.16),
    _priced("Prairie Stream", 0.17),
    _priced("Steam Vents", 10.0),
    _priced("Sulfur Falls", 0.5),
    _priced("Shivan Reef", 1.0),
    _priced("Sacred Foundry", 9.0),
    _priced("Clifftop Retreat", 0.6),
    _priced("Battlefield Forge", 0.21),
    _priced("Godless Shrine", 9.0),
    _priced("Isolated Chapel", 0.5),
    _priced("Caves of Koilos", 0.4),
    _priced("Blood Crypt", 9.0),
    _priced("Dragonskull Summit", 0.5),
    _priced("Sulfurous Springs", 0.6),
    _priced("Command Tower", 0.21),
    _priced("City of Brass", 1.5),
    _priced("Tarnished Citadel", 4.36),
    _priced("Forbidden Orchard", 2.0),
    *_UNREAL,
    *_BASIC.values(),
]
_UNREAL_NAMES = {r["name"] for r in _UNREAL}
#: Never an automatic add either: its any colour costs 3 life a use, more than
#: ``card_classify.MAX_LAND_HARM``.
_NEVER_ADDED = _UNREAL_NAMES | {"Tarnished Citadel"}

# SultaiArisen_TDC: every nonbasic land replaced by basics in proportion to the pips.
_SULTAI: list[dict] = []
for _n in (
    "Afterlife from the Loam",
    "Amphin Mutineer",
    "Arcane Signet",
    "Avenger of Zendikar",
    "Casualties of War",
    "Colossal Grave-Reaver",
    "Conduit of Worlds",
    "Consuming Aberration",
    "Crawling Sensation",
    "Cultivate",
    "Dauthi Voidwalker",
    "Disciple of Bolas",
    "Diviner of Mist",
    "Essence Anchor",
    "Farseek",
    "Floral Evoker",
    "Forbidden Alchemy",
    "Grapple with the Past",
    "Gravecrawler",
    "Grisly Salvage",
    "Harrow",
    "Hedron Crab",
    "Jarad, Golgari Lich Lord",
    "Junji, the Midnight Sky",
    "Kishla Skimmer",
    "Kotis, Sibsig Champion",
    "Lethal Scheme",
    "Life from the Loam",
    "Living Death",
    "Lord of Extinction",
    "Lord of the Forsaken",
    "Meren of Clan Nel Toth",
    "Millikin",
    "Multani, Yavimaya's Avatar",
    "Necromantic Selection",
    "Necropolis Fiend",
    "Noxious Gearhulk",
    "Nyx Weaver",
    "Ob Nixilis, the Fallen",
    "Phyrexian Reclamation",
    "Putrefy",
    "Rampant Growth",
    "Reassembling Skeleton",
    "River Kelpie",
    "Sakura-Tribe Elder",
    "Satyr Wayfinder",
    "Shigeki, Jukai Visionary",
    "Skull Prophet",
    "Sol Ring",
    "Springbloom Druid",
    "Steward of the Harvest",
    "Stitcher's Supplier",
    "Tasigur, the Golden Fang",
    "Tear Asunder",
    "Teval's Judgment",
    "Timeless Witness",
    "Treasure Cruise",
    "Victimize",
    "Welcome the Dead",
    "Will of the Sultai",
    "Woe Strider",
    "Wonder",
):
    _SULTAI.append(testkit.test_card(_n))
_SULTAI_COMMANDER = testkit.test_card("Teval, the Balanced Scale")
_SULTAI_BASICS = {"Island": 5, "Swamp": 18, "Forest": 14}

# JeskaiStriker_TDC: every nonbasic land replaced by basics in proportion to the pips.
_JESKAI: list[dict] = []
for _n in (
    "Abrade",
    "Adaptive Training Post",
    "Aligned Heart",
    "Ancestral Vision",
    "Arcane Signet",
    "Archmage Emeritus",
    "Azorius Signet",
    "Baral and Kari Zev",
    "Baral's Expertise",
    "Big Score",
    "Boros Signet",
    "Caldera Pyremaw",
    "Compulsive Research",
    "Consider",
    "Curse of Opulence",
    "Curse of the Swine",
    "Deep Analysis",
    "Dismantling Wave",
    "Electrodominance",
    "Elsha, Threefold Master",
    "Expansion // Explosion",
    "Expressive Iteration",
    "Faithless Looting",
    "Fellwar Stone",
    "Frantic Search",
    "Ghostly Prison",
    "Goblin Electromancer",
    "Guttersnipe",
    "Haughty Djinn",
    "Izzet Signet",
    "Lier, Disciple of the Drowned",
    "Magma Opus",
    "Mana Geyser",
    "Manaform Hellkite",
    "Mangara, the Diplomat",
    "Monastery Mentor",
    "Narset's Reversal",
    "Opt",
    "Ponder",
    "Pongify",
    "Preordain",
    "Prismari Command",
    "Rite of Replication",
    "Shiny Impetus",
    "Sol Ring",
    "Storm-Kiln Artist",
    "Sublime Epiphany",
    "Swords to Plowshares",
    "Talisman of Progress",
    "Tempest Technique",
    "Think Twice",
    "Third Path Iconoclast",
    "Time Wipe",
    "Transcendent Dragon",
    "Transforming Flourish",
    "Vanquish the Horde",
    "Velomachus Lorehold",
    "Veyran, Voice of Duality",
    "Voracious Bibliophile",
    "Whirlwind of Thought",
    "Will of the Jeskai",
    "Young Pyromancer",
):
    _JESKAI.append(testkit.test_card(_n))
_JESKAI_COMMANDER = testkit.test_card("Shiko and Narset, Unified")
_JESKAI_BASICS = {"Plains": 6, "Island": 18, "Mountain": 13}

# MultiverseReforged_FRC: every nonbasic land replaced by basics in proportion to the pips.
_REFORGED: list[dict] = []
for _n in (
    "Akroma, Angel of Fury",
    "Arcane Signet",
    "Archfiend of Despair",
    "Archon of Cruelty",
    "Avacyn, Angel of Horror",
    "Azorius Signet",
    "Brainstorm",
    "Brainsurge",
    "Chromatic Lantern",
    "Currency Converter",
    "Cursed Mirror",
    "Dack Fayden, Helping Hand",
    "Darksteel Angel",
    "Despark",
    "Dimir Signet",
    "Dreadhorde Invasion",
    "Elspeth, Sun's Champion",
    "Fact or Fiction",
    "Fatehold Charm",
    "Fellwar Stone",
    "Flawless Maneuver",
    "Ginger, Queen of Sweets",
    "Grand Crescendo",
    "Izzet Signet",
    "Jhoira, Weatherlight Corsair",
    "Lingering Souls",
    "Martial Coup",
    "Mass Polymorph",
    "Memnarch, the Warden",
    "Nissa, Leyline Tamer",
    "Niv-Mizzet, Ghost Counsel",
    "Ob Nixilis, the Ascended",
    "Occult Epiphany",
    "Omnath, Locus of the Void",
    "Overlord of the Mistmoors",
    "Path to Exile",
    "Plan for All Outcomes",
    "Proteus Staff",
    "Rakdos Signet",
    "Secure the Wastes",
    "Serra's Emissary",
    "Shark Typhoon",
    "Skrelv's Hive",
    "Sol Ring",
    "Staff of the Storyteller",
    "Stroke of Midnight",
    "Sunfall",
    "Swords to Plowshares",
    "Synthetic Destiny",
    "Talisman of Creativity",
    "Talisman of Dominance",
    "Talisman of Indulgence",
    "Talisman of Progress",
    "Tamiyo, Upriser Crowned",
    "Teferi's Reproach",
    "The Ur-Sphinx",
    "Venser, Fervent Forger",
    "Whirlwind of Thought",
    "White Sun's Twilight",
    "Windcrag Siege",
):
    _REFORGED.append(testkit.test_card(_n))
_REFORGED_COMMANDER = testkit.test_card("Jace, Multiverse Architect")
_REFORGED_BASICS = {"Plains": 19, "Island": 7, "Swamp": 8, "Mountain": 5}
_DECKS = {
    "sultai": (_SULTAI, _SULTAI_COMMANDER, _SULTAI_BASICS),
    "jeskai": (_JESKAI, _JESKAI_COMMANDER, _JESKAI_BASICS),
    "reforged": (_REFORGED, _REFORGED_COMMANDER, _REFORGED_BASICS),
}


def _library(name: str) -> tuple[list[tuple[dict, int]], dict, frozenset[str]]:
    spells, commander, basics = _DECKS[name]
    cards = [(r, 1) for r in spells] + [
        (testkit.test_card(n), q) for n, q in basics.items()
    ]
    return cards, commander, frozenset(commander.get("color_identity") or ())


def _run(
    cards: list[tuple[dict, int]],
    *,
    commanders: tuple[dict, ...],
    identity: frozenset[str] | None,
    budget: float,
    max_swaps: int,
    multiplayer: bool = True,
    pool: list[dict] = _LANDS,
    exclude: frozenset[str] = frozenset(),
    cap: int | None = None,
) -> tuple[dict, list[tuple[str, str, str]]]:
    """The pass with the tune's purse rules (``swaps.propose_swaps``): a quarter
    of the budget for lands, at most twice the even share a land, a basic free;
    the pool limited to the identity."""
    land_budget = budget * mana_base.LAND_BUDGET_SHARE
    price_cap = mana_base.LAND_PRICE_SHARE * budget / max_swaps
    spent = [0.0]
    taken: list[tuple[str, str, str]] = []
    held = {r["name"]: q for r, q in cards}
    used: dict[str, int] = {}

    def cost(card: dict) -> float | None:
        if is_basic_land(card):
            return 0.0
        price = extract_price(card)
        if price is None or price > price_cap or spent[0] + price > land_budget:
            return None
        return price

    def take(cut: dict, add: dict, price: float, _reason: str, why: str) -> None:
        spent[0] += price
        used[cut["name"]] = used.get(cut["name"], 0) + 1
        taken.append((cut["name"], add["name"], why))

    in_identity = [
        r
        for r in pool
        if identity is None or set(r.get("color_identity") or ()) <= identity
    ]
    setup = mana_base.FixingSetup(
        cards=tuple(cards),
        commanders=commanders,
        multiplayer=multiplayer,
        identity=identity,
        keep=lambda _r: False,
    )
    report = mana_base.fixing_pass(
        setup,
        land_pool=in_identity,
        exclude={r["name"] for r, _q in cards if not is_basic_land(r)} | exclude,
        cap=cap or max(1, int(mana_base.FIXING_SWAP_SHARE * max_swaps)),
        room=lambda: max_swaps,
        cut_ok=lambda r: used.get(r["name"], 0) < held.get(r["name"], 0),
        cost=cost,
        take=take,
    )
    return report, taken


@pytest.mark.parametrize("max_swaps", [10, 30])
@pytest.mark.parametrize("deck", sorted(_DECKS))
def test_a_bigger_budget_never_ends_worse(deck, max_swaps):
    cards, commander, identity = _library(deck)
    after = []
    for budget in (0.0, 20.0, 100.0):
        report, taken = _run(
            cards,
            commanders=(commander,),
            identity=identity,
            budget=budget,
            max_swaps=max_swaps,
        )
        assert report["before"] > FIXING_LINE
        assert report["swaps"] == len(taken)
        # a land whose colours are not its own is never added
        assert not {add for _c, add, _w in taken} & _NEVER_ADDED
        after.append(report["after"])
    # The pass stops at the line, so two runs that both reach it are equal
    # however far under it each step left them.
    at_line = [max(a, FIXING_LINE) for a in after]
    assert at_line[0] >= at_line[1] >= at_line[2], after


def test_no_land_whose_colours_are_not_its_own_is_offered():
    deck = DeckLands.of(list(_BASIC.values()), frozenset("WUBRG"))
    offered = mana_base.fixing_adds(
        _LANDS, frozenset("WUBRG"), deck, exclude=set(), basics=()
    )
    names = {r["name"] for r in offered}
    assert not names & _UNREAL_NAMES
    # the real ones are
    assert {"Command Tower", "City of Brass", "Watery Grave", "Island"} <= names


def _esper(plains: int, swamps: int, islands: int) -> list[tuple[dict, int]]:
    spells = [
        testkit.test_card(n)
        for n in (
            "Counterspell",
            "Doom Blade",
            "Swords to Plowshares",
            "Gray Merchant of Asphodel",
            "Wrath of God",
            "Esper Charm",
            "Opt",
            "Divination",
            "Duress",
            "Day of Judgment",
            "Mortify",
            "Cryptic Command",
        )
    ]
    return [(r, 1) for r in spells] + [
        (_BASIC["W"], plains),
        (_BASIC["B"], swamps),
        (_BASIC["U"], islands),
    ]


_RAFFINE = testkit.test_card("Raffine, Scheming Seer")

#: Lands making only blue, untapped: ahead of every dual in the candidates'
#: own order (the fewest colours beyond the short ones first).
_MONO_BLUE = [
    _priced("Minamo, School at Water's Edge", 0.5),
    _priced("Oboro, Palace in the Clouds", 0.5),
    _priced("Otawara, Soaring City", 0.5),
    _priced("Castle Vantress", 0.5),
    _priced("Hall of Storm Giants", 0.5),
]


def test_the_best_add_is_a_dual_far_down_the_candidates_order():
    cards = _esper(8, 8, 4)
    pool = [
        *_MONO_BLUE,
        _priced("Watery Grave", 1.0),
        _priced("Hallowed Fountain", 1.0),
    ]
    deck = DeckLands.of([r for r, _q in cards] + [_RAFFINE], frozenset("WUB"))
    order = [
        r["name"]
        for r in mana_base.land_candidates(
            pool, needed=frozenset("U"), exclude=set(), deck=deck
        )
    ]
    assert order.index("Watery Grave") >= len(_MONO_BLUE)
    _report, taken = _run(
        cards,
        commanders=(_RAFFINE,),
        identity=frozenset("WUB"),
        budget=100.0,
        max_swaps=30,
        pool=pool,
        cap=1,
    )
    assert taken[0][1] in {"Watery Grave", "Hallowed Fountain"}


def test_the_cuts_compete_by_the_deck_number():
    # The stated order lists the off-colour basics before Reliquary Tower; the
    # pass measures each in place of a Watery Grave and cuts the Tower, the
    # largest drop (a Plains would also cost white a source).
    tower = testkit.test_card("Reliquary Tower")
    cards = [*_esper(8, 8, 4), (tower, 1)]
    fixer = mana_base.Fixer(
        cards, commanders=[_RAFFINE], multiplayer=True, identity=frozenset("WUB")
    )
    listed = mana_base.fixing_cuts(
        fixer.lands(),
        mana_base.short_colours(fixer.now),
        fixer.deck(),
        keep=lambda _r: False,
    )
    assert [r["name"] for r, _w in listed][:3] == [
        "Plains",
        "Swamp",
        "Reliquary Tower",
    ]
    _report, taken = _run(
        cards,
        commanders=(_RAFFINE,),
        identity=frozenset("WUB"),
        budget=100.0,
        max_swaps=30,
        pool=[_priced("Watery Grave", 1.0)],
        cap=1,
    )
    assert taken == [("Reliquary Tower", "Watery Grave", mana_base.CUT_OFF_COLOUR)]


def test_the_cut_order_and_its_reasons():
    tower = testkit.test_card("Reliquary Tower")
    lands = [(_BASIC["W"], 5), (_BASIC["B"], 9), (_BASIC["U"], 4), (tower, 1)]
    deck = DeckLands.of([r for r, _q in lands], frozenset("WUB"))
    listed = mana_base.fixing_cuts(
        lands, frozenset("U"), deck, keep=lambda r: r["name"] == "Nothing kept"
    )
    assert [(r["name"], why) for r, why in listed] == [
        ("Swamp", mana_base.CUT_OFF_COLOUR),  # the basic held most first
        ("Plains", mana_base.CUT_OFF_COLOUR),
        ("Reliquary Tower", mana_base.CUT_OFF_COLOUR),  # a land making no colour
        ("Island", mana_base.CUT_SHORT_BASIC),  # a basic of the short colour last
    ]
    # each reason says what is true of the cut
    assert "none of the colours" in cuts_mod._cut_why(mana_base.CUT_OFF_COLOUR)
    basic_why = cuts_mod._cut_why(mana_base.CUT_SHORT_BASIC)
    assert "none of the colours" not in basic_why
    assert "short of" in basic_why
    # a land the plan keeps is never cut
    kept = mana_base.fixing_cuts(
        lands, frozenset("U"), deck, keep=lambda r: r["name"] == "Swamp"
    )
    assert "Swamp" not in {r["name"] for r, _w in kept}


_DOUBLE_PIPS: list[tuple[dict, int]] = []
for _n in (
    "Counterspell",
    "Wrath of God",
    "Supreme Verdict",
    "Cryptic Command",
    "Baneslayer Angel",
    "Opt",
    "Swords to Plowshares",
    "Mana Leak",
    "Thraben Inspector",
):
    _DOUBLE_PIPS.append((testkit.test_card(_n), 4))
_DOUBLE_PIPS += [(_BASIC["W"], 13), (_BASIC["U"], 11)]
_WU_POOL = [
    _priced("Mystic Sanctuary", 1.32),
    _priced("Glacial Fortress", 0.24),
    _priced("Hallowed Fountain", 10.0),
    _priced("Adarkar Wastes", 0.5),
    _BASIC["W"],
    _BASIC["U"],
]


def test_a_double_pip_deck_takes_one_dual_not_a_basic_then_a_dual():
    # The review's case: an Island for a Plains, then a dual bought for an
    # Island. Scored together, one swap does it: a dual for a Plains.
    report, taken = _run(
        _DOUBLE_PIPS,
        commanders=(),
        identity=None,
        budget=20.0,
        max_swaps=30,
        multiplayer=False,
        pool=_WU_POOL,
        cap=1,
    )
    assert report["swaps"] == 1
    cut, add, _why = taken[0]
    assert cut == "Plains"
    assert add in {"Glacial Fortress", "Adarkar Wastes", "Hallowed Fountain"}
    # and over the whole pass no land it added is cut again
    _report, taken = _run(
        _DOUBLE_PIPS,
        commanders=(),
        identity=None,
        budget=20.0,
        max_swaps=30,
        multiplayer=False,
        pool=_WU_POOL,
    )
    added = [a for _c, a, _w in taken]
    assert not {c for c, _a, _w in taken} & set(added) - {"Plains"}
    assert "Island" not in {c for c, _a, _w in taken}


def test_among_equal_adds_the_cheapest_is_taken():
    # City of Brass at $5 and Mana Confluence at $1 are the same source here,
    # each a life a use: the pass scores one of them, the cheaper.
    cards = _esper(8, 8, 4)
    pool = [_priced("City of Brass", 5.0), _priced("Mana Confluence", 1.0)]
    _report, taken = _run(
        cards,
        commanders=(_RAFFINE,),
        identity=frozenset("WUB"),
        budget=100.0,
        max_swaps=10,
        pool=pool,
        cap=1,
    )
    assert taken[0][1] == "Mana Confluence"


def test_price_comes_before_no_condition_beyond_the_stated_difference():
    # Drowned Catacomb ("unless you control an Island or a Swamp": met here)
    # and Watery Grave make the same colours. Within 25 cents the land with no
    # condition first; beyond it, the cheaper.
    cards = _esper(8, 8, 4)

    def first_add(grave: float, catacomb: float) -> str:
        _report, taken = _run(
            cards,
            commanders=(_RAFFINE,),
            identity=frozenset("WUB"),
            budget=1000.0,
            max_swaps=10,
            pool=[
                _priced("Watery Grave", grave),
                _priced("Drowned Catacomb", catacomb),
            ],
            cap=1,
        )
        return taken[0][1]

    assert first_add(9.0, 1.0) == "Drowned Catacomb"
    assert first_add(1.10, 1.0) == "Watery Grave"


def test_a_rejected_add_is_never_taken():
    cards = _esper(8, 8, 4)
    pool = [
        _priced("Watery Grave", 1.0),
        _priced("Hallowed Fountain", 1.0),
        _priced("Drowned Catacomb", 1.0),
        _BASIC["U"],
    ]
    _report, taken = _run(
        cards,
        commanders=(_RAFFINE,),
        identity=frozenset("WUB"),
        budget=100.0,
        max_swaps=30,
        pool=pool,
        exclude=frozenset({"Watery Grave", "Hallowed Fountain"}),
    )
    assert taken
    assert {a for _c, a, _w in taken} <= {"Drowned Catacomb", "Island"}


def test_tarnished_citadel_is_never_an_automatic_add():
    deck = DeckLands.of(list(_BASIC.values()), frozenset("WUBRG"))
    citadel = _priced("Tarnished Citadel", 0.01)
    # it costs 3 life a use; City of Brass, Mana Confluence and a pain land 1
    assert card_classify.land_harm(citadel, deck) == 0  # no colour it may count
    assert not mana_base.land_candidates(
        [citadel], needed=frozenset("WUBRG"), exclude=set(), deck=deck
    )
    for name in ("City of Brass", "Mana Confluence", "Adarkar Wastes"):
        card = testkit.test_card(name)
        assert card_classify.land_harm(card, deck) == 1, name
        assert mana_base.land_candidates(
            [card], needed=frozenset("WUBRG"), exclude=set(), deck=deck
        ), name
    assert card_classify.land_harm(testkit.test_card("Watery Grave"), deck) == 0
    # a drawback of any kind: life, or a trigger on its tapping
    assert not card_classify.land_drawback(testkit.test_card("Watery Grave"), deck)
    assert card_classify.land_drawback(testkit.test_card("City of Brass"), deck)
    orchard = testkit.test_card("Forbidden Orchard")
    assert card_classify.land_harm(orchard, deck) == 0
    assert card_classify.land_drawback(orchard, deck)
    # the cheapest any-colour land in the pool, and still never taken
    _report, taken = _run(
        _DOUBLE_PIPS,
        commanders=(),
        identity=None,
        budget=100.0,
        max_swaps=30,
        multiplayer=False,
        pool=[citadel, _BASIC["W"], _BASIC["U"]],
    )
    assert "Tarnished Citadel" not in {a for _c, a, _w in taken}


def test_a_plain_dual_beats_city_of_brass_on_a_near_tie():
    # In a white-blue deck City of Brass and Glacial Fortress are the same
    # source to the measure; within 25 cents the one with no drawback, beyond
    # it the cheaper.
    def first_add(city: float, fortress: float) -> tuple:
        _report, taken = _run(
            _DOUBLE_PIPS,
            commanders=(),
            identity=None,
            budget=100.0,
            max_swaps=30,
            multiplayer=False,
            pool=[
                _priced("City of Brass", city),
                _priced("Glacial Fortress", fortress),
            ],
            cap=1,
        )
        return taken[0]

    assert first_add(0.30, 0.50) == (
        "Plains",
        "Glacial Fortress",
        mana_base.CUT_OFF_COLOUR,
    )
    assert first_add(0.20, 0.50)[1] == "City of Brass"


_BB_ESPER: list[tuple[dict, int]] = []
for _n, _q in (
    ("Counterspell", 4),
    ("Wrath of God", 4),
    ("Swords to Plowshares", 4),
    ("Brainstorm", 4),
    ("Baneslayer Angel", 4),
    ("Opt", 4),
    ("Mana Leak", 4),
    ("Supreme Verdict", 2),
    ("Liliana of the Veil", 3),
    ("Damnation", 3),
):
    _BB_ESPER.append((testkit.test_card(_n), _q))
_BB_ESPER += [(_BASIC["W"], 10), (_BASIC["U"], 9), (_BASIC["B"], 5)]


@pytest.mark.parametrize("budget", [0.0, 20.0])
def test_the_pass_never_gives_up_a_short_colour_to_lower_the_average(budget):
    # The review's Esper deck: five Swamps for six double-black cards. Cutting
    # the Swamps for Plains and Islands lowers the deck's mean and leaves black
    # uncastable; no swap may raise a colour's own number.
    pool = [
        _priced("Hallowed Fountain", 1.0),
        _priced("Glacial Fortress", 0.24),
        _priced("Port Town", 0.16),
        _BASIC["W"],
        _BASIC["U"],
        _BASIC["B"],
    ]
    report, taken = _run(
        _BB_ESPER,
        commanders=(),
        identity=None,
        budget=budget,
        max_swaps=30,
        multiplayer=False,
        pool=pool,
    )
    # no Swamp goes for a land that makes no black
    black = {
        "Swamp",
        *(r["name"] for r in pool if "B" in (r.get("produced_mana") or ())),
    }
    assert all(a in black for c, a, _w in taken if c == "Swamp")
    fixer = mana_base.Fixer(_BB_ESPER, commanders=[], multiplayer=False, identity=None)
    before = {c.colour: c.screw for c in fixer.now.colours}
    for cut, add, _w in taken:
        fixer.take(testkit.test_card(cut), next(r for r in pool if r["name"] == add))
    for c in fixer.now.colours:
        assert c.screw <= before[c.colour] + mana_base.FIXING_COLOUR_TOLERANCE
    assert report["after"] > FIXING_LINE
    if budget == 0.0:
        assert not taken
        assert report["stop"].startswith(
            "every land swap that lowers the colour screw would push a colour past "
            "the line, or further past it, without helping the worst colour: black "
            "is short by"
        )


def test_a_land_whose_condition_fails_is_not_offered_and_one_whose_condition_holds_is():
    cards = _esper(8, 8, 4)
    deck = DeckLands.of([r for r, _q in cards] + [_RAFFINE], frozenset("WUB"))

    def offered(name: str, *, multiplayer: bool = True, on: DeckLands = deck) -> bool:
        return bool(
            mana_base.land_candidates(
                [testkit.test_card(name)],
                needed=frozenset("WUB"),
                exclude=set(),
                deck=on,
                multiplayer=multiplayer,
            )
        )

    # a life total, a planeswalker, a Treefolk the deck doesn't run: tapped
    for name in (
        "Lakeside Shack",
        "Dedicated Commons",
        "Fatehold Annex",
        "Murmuring Bosk",
    ):
        assert not offered(name), name
    # a check land and a reveal land where the deck runs the types
    assert offered("Glacial Fortress")
    assert offered("Port Town")
    # a check land where it doesn't
    swamps = DeckLands.of([_BASIC["B"]] * 20 + [_RAFFINE], frozenset("WUB"))
    assert not offered("Glacial Fortress", on=swamps)
    # a bond land: in a multiplayer game, not in a two-player one
    assert offered("Sea of Clouds", multiplayer=True)
    assert not offered("Sea of Clouds", multiplayer=False)
    # a land whose tapping gives an opponent a creature is never offered
    assert not offered("Forbidden Orchard")


# AhoyMateys_LCC: every land replaced by basics by pips, its lightest colour cut to one basic.
_AHOY: list[dict] = []
for _n in (
    "Admiral Beckett Brass",
    "Amphin Mutineer",
    "Angrath's Marauders",
    "Arcane Signet",
    "Arm-Mounted Anchor",
    "Azure Fleet Admiral",
    "Bident of Thassa",
    "Black Market Connections",
    "Blasphemous Act",
    "Blood Money",
    "Breeches, Brazen Plunderer",
    "Broadside Bombardiers",
    "Captain Lannery Storm",
    "Captivating Crew",
    "Chaos Warp",
    "Coercive Recruiter",
    "Commander's Sphere",
    "Corsair Captain",
    "Daring Saboteur",
    "Departed Deckhand",
    "Dimir Signet",
    "Dire Fleet Daredevil",
    "Dire Fleet Ravager",
    "Distant Melody",
    "Don Andres, the Renegade",
    "Enterprising Scallywag",
    "Evacuation",
    "Faithless Looting",
    "Fathom Fleet Captain",
    "Feed the Swarm",
    "Francisco, Fowl Marauder",
    "Gemcutter Buccaneer",
    "Ghost of Ramirez DePietro",
    "Herald's Horn",
    "Hostage Taker",
    "Icon of Ancestry",
    "Izzet Signet",
    "Kari Zev, Skyship Raider",
    "King Narfi's Betrayal",
    "Lethal Scheme",
    "Malcolm, Keen-Eyed Navigator",
    "Merchant Raiders",
    "Pitiless Plunderer",
    "Port Razer",
    "Prismari Command",
    "Rakdos Charm",
    "Rakdos Signet",
    "Ramirez DePietro, Pillager",
    "Shared Animosity",
    "Siren Stormtamer",
    "Skeleton Crew",
    "Sol Ring",
    "Spectral Sailor",
    "Storm Fleet Negotiator",
    "The Grim Captain's Locker",
    "The Indomitable",
    "Timestream Navigator",
    "Vanquisher's Banner",
    "Warkite Marauder",
    "Wayfarer's Bauble",
    "Windfall",
    "Zara, Renegade Recruiter",
):
    _AHOY.append(testkit.test_card(_n))
_AHOY_COMMANDER = testkit.test_card("Admiral Brass, Unsinkable")
_AHOY_BASICS = {"Swamp": 1, "Island": 20, "Mountain": 16}


def test_a_colour_with_lands_to_spare_gives_one_to_a_short_colour():
    # Ahoy Mateys on basics, black cut to one Swamp: an Island for a Swamp, at
    # no cost; blue, with twenty Islands, stays under the line.
    cards = [(r, 1) for r in _AHOY] + [
        (testkit.test_card(n), q) for n, q in _AHOY_BASICS.items()
    ]
    _report, taken = _run(
        cards,
        commanders=(_AHOY_COMMANDER,),
        identity=frozenset("UBR"),
        budget=0.0,
        max_swaps=30,
        pool=list(_BASIC.values()),
    )
    assert taken[0][:2] == ("Island", "Swamp")


_W_SURPLUS: list[tuple[dict, int]] = []
for _n, _q in (
    ("Swords to Plowshares", 4),
    ("Thraben Inspector", 4),
    ("Wrath of God", 2),
    ("Counterspell", 4),
    ("Brainstorm", 4),
    ("Liliana of the Veil", 4),
    ("Thoughtseize", 4),
    ("Opt", 4),
    ("Mana Leak", 4),
    ("Baneslayer Angel", 2),
):
    _W_SURPLUS.append((testkit.test_card(_n), _q))
_W_SURPLUS += [(_BASIC["W"], 14), (_BASIC["U"], 6), (_BASIC["B"], 4)]


def test_a_surplus_plains_goes_for_an_island_at_no_cost():
    # The review's 60-card deck: fourteen Plains with white at 0.095, blue and
    # black far short. A Plains for an Island lowers the deck's number and
    # leaves white under the line.
    _report, taken = _run(
        _W_SURPLUS,
        commanders=(),
        identity=None,
        budget=0.0,
        max_swaps=30,
        multiplayer=False,
        pool=list(_BASIC.values()),
    )
    assert taken
    assert taken[0][0] == "Plains"
    assert taken[0][1] in {"Island", "Swamp"}
    assert ("Plains", "Island") in {(c, a) for c, a, _w in taken}
    # black, the worst colour, ends helped; white, which gave its lands, ends
    # at or under the line, or every swap that pushed it over lowered black
    fixer = mana_base.Fixer(_W_SURPLUS, commanders=[], multiplayer=False, identity=None)
    start = {c.colour: c.screw for c in fixer.now.colours}
    for cut, add, _w in taken:
        was = {c.colour: c.screw for c in fixer.now.colours}
        fixer.take(testkit.test_card(cut), testkit.test_card(add))
        got = {c.colour: c.screw for c in fixer.now.colours}
        if got["W"] > FIXING_LINE and got["W"] > was["W"]:
            assert got["B"] < was["B"]
    end = {c.colour: c.screw for c in fixer.now.colours}
    assert end["B"] < start["B"]


def test_you_control_a_land_of_a_type_is_read_by_share():
    isle = testkit.test_card("Tainted Isle")
    one_swamp = DeckLands.of(
        [_BASIC["U"]] * 20 + [_BASIC["B"]] + [_BASIC["R"]] * 16, frozenset("UBR")
    )
    many = DeckLands.of(
        [_BASIC["U"]] * 12 + [_BASIC["B"]] * 13 + [_BASIC["R"]] * 12, frozenset("UBR")
    )
    # "activate only if you control a Swamp": one Swamp in 37 lands is not met
    assert not {"U", "B"} & card_classify.own_land_colors(isle, one_swamp, strict=True)
    assert {"U", "B"} <= card_classify.own_land_colors(isle, many, strict=True)
    assert not mana_base.land_candidates(
        [isle], needed=frozenset("B"), exclude=set(), deck=one_swamp, multiplayer=True
    )
    # "enters tapped unless you control a basic land", by the same share
    koh = testkit.test_card("Realm of Koh")
    assert card_classify.enters_untapped(koh, many, multiplayer=True)
    duals = DeckLands.of([_priced("Watery Grave", 1.0)] * 10 + [_BASIC["B"]], None)
    assert not card_classify.enters_untapped(koh, duals, multiplayer=True)


def test_river_of_tears_is_a_black_source():
    # "If you played a land this turn, add {B} instead": on the turns the
    # measure asks about, black.
    river = testkit.test_card("River of Tears")
    deck = DeckLands.of([_BASIC["U"], _BASIC["B"]], frozenset("UB"))
    source = card_classify.mana_source(river, deck)
    assert source is not None
    assert source.colors == frozenset("B")


# MarduSurge_TDC's spells on basics, the review's split: eight Plains, eight Swamps,
# twenty-one Mountains (white and black short, red with lands to spare).
_MARDU: list[dict] = []
for _n in (
    "Abrade",
    "Adeline, Resplendent Cathar",
    "Ainok Strike Leader",
    "Angel of Invention",
    "Arcane Signet",
    "Aron, Benalia's Ruin",
    "Bastion of Remembrance",
    "Beetleback Chief",
    "Bitter Triumph",
    "Blade of Selves",
    "Bone Devourer",
    "Chittering Witch",
    "Commander's Insignia",
    "Deadly Dispute",
    "Divine Visitation",
    "Eliminate the Competition",
    "Emeria Angel",
    "Fellwar Stone",
    "Gix, Yawgmoth Praetor",
    "Goldlust Triad",
    "Goldnight Commander",
    "Grand Crescendo",
    "Grenzo, Havoc Raiser",
    "Hero of Bladehold",
    "Hour of Reckoning",
    "Idol of Oblivion",
    "Infantry Shield",
    "Ironwill Forger",
    "Kaya, Geist Hunter",
    "Legion Loyalty",
    "Legion Warboss",
    "Lightning Greaves",
    "Lingering Souls",
    "Loyal Apprentice",
    "Mindblade Render",
    "Morbid Opportunist",
    "Myr Battlesphere",
    "Neriv, Crackling Vanguard",
    "Ogre Battledriver",
    "Ophiomancer",
    "Redoubled Stormsinger",
    "Release the Dogs",
    "Selfless Spirit",
    "Shadow Summoning",
    "Siege-Gang Commander",
    "Skullclamp",
    "Sol Ring",
    "Solemn Simulacrum",
    "Stroke of Midnight",
    "Sun Titan",
    "Swords to Plowshares",
    "Talisman of Conviction",
    "Talisman of Hierarchy",
    "Tempt with Vengeance",
    "Thalisse, Reverent Medium",
    "Tocasia's Welcome",
    "Twilight Drover",
    "Viscera Seer",
    "Wayfarer's Bauble",
    "Will of the Mardu",
    "Within Range",
    "Yahenni, Undying Partisan",
):
    _MARDU.append(testkit.test_card(_n))
_MARDU_COMMANDER = testkit.test_card("Zurgo Stormrender")
_MARDU_BASICS = {"Plains": 8, "Swamp": 8, "Mountain": 21}


@pytest.mark.parametrize("budget", [0.0, 20.0])
def test_a_spare_colour_is_never_pushed_past_the_line_while_the_worst_waits(budget):
    # Mardu with twenty-one Mountains: red has lands to spare, white and black
    # are short. Red may end past the line only if the swaps that took it
    # there helped the worst colour; black is never left untouched.
    cards = [(r, 1) for r in _MARDU] + [
        (testkit.test_card(n), q) for n, q in _MARDU_BASICS.items()
    ]
    pool = [
        _priced("Command Tower", 0.21),
        _priced("Isolated Chapel", 0.24),
        _priced("Caves of Koilos", 0.33),
        *_BASIC.values(),
    ]
    _report, taken = _run(
        cards,
        commanders=(_MARDU_COMMANDER,),
        identity=frozenset("WBR"),
        budget=budget,
        max_swaps=30,
        pool=pool,
    )
    assert taken
    fixer = mana_base.Fixer(
        cards,
        commanders=[_MARDU_COMMANDER],
        multiplayer=True,
        identity=frozenset("WBR"),
    )
    start = {c.colour: c.screw for c in fixer.now.colours}
    by_name = {r["name"]: r for r in pool}
    for cut, add, _w in taken:
        was = {c.colour: c.screw for c in fixer.now.colours}
        worst = max(was, key=lambda c: was[c])
        fixer.take(testkit.test_card(cut), by_name[add])
        got = {c.colour: c.screw for c in fixer.now.colours}
        for colour, number in got.items():
            if number > FIXING_LINE and number > was[colour] + 0.002:
                assert got[worst] < was[worst] - 0.002, (cut, add, colour)
    end = {c.colour: c.screw for c in fixer.now.colours}
    if end["R"] > FIXING_LINE:
        assert end["B"] < start["B"]
