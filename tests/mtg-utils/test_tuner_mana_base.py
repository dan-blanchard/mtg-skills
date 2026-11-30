"""The tune's mana-base swaps (``_tuner.mana_base``): which lands are swapped,
for what, within what purse. Real cards via the testkit (ADR-0056)."""

from mtg_utils._tuner.mana_base import (
    enters_tapped_unconditionally,
    land_candidates,
    land_colours,
    land_plan,
    mana_only,
    pick_add,
    produced,
)
from mtg_utils.card_classify import (
    DeckLands,
    enters_untapped,
    mana_source,
    nonland_face,
)
from mtg_utils.testkit import test_card


def test_a_guildgate_enters_tapped_and_only_makes_mana():
    gate = test_card("Azorius Guildgate")
    assert enters_tapped_unconditionally(gate)
    assert mana_only(gate)
    assert produced(gate) == {"W", "U"}


def test_a_thriving_land_is_tapped_mana_only():
    # "As it enters, choose a color" is an as-enters replacement, still mana only.
    heath = test_card("Thriving Heath")
    assert enters_tapped_unconditionally(heath)
    assert mana_only(heath)


def test_a_bounce_land_and_a_temple_are_not_mana_only():
    # Azorius Chancery's return trigger and Temple of Enlightenment's scry are
    # reasons a deck keeps them beyond their mana.
    assert enters_tapped_unconditionally(test_card("Azorius Chancery"))
    assert not mana_only(test_card("Azorius Chancery"))
    assert not mana_only(test_card("Temple of Enlightenment"))


def test_a_conditional_or_optional_tap_is_not_unconditional():
    # Glacial Fortress: "unless you control a Plains or an Island"; Hallowed
    # Fountain: "you may pay 2 life. If you don't, it enters tapped."
    assert not enters_tapped_unconditionally(test_card("Glacial Fortress"))
    assert not enters_tapped_unconditionally(test_card("Hallowed Fountain"))
    assert not enters_tapped_unconditionally(test_card("Command Tower"))


def test_a_station_planet_is_not_mana_only():
    # Station is an activated ability (CR 702.184a) phase keeps on the card's
    # keywords, not as a unit: a reason to keep the land beyond its mana.
    for name in ("Evendo, Waking Haven", "Uthros, Titanic Godcore"):
        planet = test_card(name)
        assert enters_tapped_unconditionally(planet)
        assert not mana_only(planet)


def test_a_modal_spell_land_is_a_spell_not_a_tapped_land():
    # A creature // land modal double-faced card is cast as its creature or
    # played as its land (CR 712.11, 712.12): never a tapped land to cut.
    for name in (
        "Tangled Florahedron // Tangled Vale",
        "Glasspool Mimic // Glasspool Shore",
    ):
        card = test_card(name)
        assert nonland_face(card)
        assert not mana_only(card)
    assert not nonland_face(test_card("Azorius Guildgate"))


def test_an_optional_or_starting_player_tap_is_not_unconditional():
    # Echoing Deeps: "You may have this land enter tapped as a copy …" — the
    # player's choice, so it may enter untapped. Captivating Crossroads: tapped
    # only for the starting player (phase drops the condition; misparsed_shapes
    # writes it back).
    deeps = test_card("Echoing Deeps")
    assert not enters_tapped_unconditionally(deeps)
    assert enters_untapped(deeps, _ub_deck(), multiplayer=True)
    assert not enters_tapped_unconditionally(test_card("Captivating Crossroads"))
    # "Gates you control enter untapped" taps nothing of its own.
    assert not enters_tapped_unconditionally(test_card("Gond Gate"))


def test_a_bond_land_is_tapped_only_with_one_opponent():
    # "Unless you have two or more opponents": a player's opponent in a
    # two-player game is the other player (CR 102.2).
    bond = test_card("Bountiful Promenade")
    assert not enters_tapped_unconditionally(bond)
    assert enters_tapped_unconditionally(bond, multiplayer=False)
    audit = _audit({"G": 18, "W": 18}, 36, {"G": 50.0, "W": 50.0})
    two = land_plan([bond], audit, keep=lambda _r: False, multiplayer=False)
    many = land_plan([bond], audit, keep=lambda _r: False, multiplayer=True)
    assert [r["name"] for r, _m in two.cuts] == ["Bountiful Promenade"]
    assert many.cuts == ()


def test_mana_with_a_rider_or_a_dredge_is_more_than_mana():
    # CR 106.6: mana with an additional effect on the spell it pays for;
    # CR 702.52a: dredge, a draw replacement, not an as-enters one.
    for name in (
        "Boseiju, Who Shelters All",
        "Hall of the Bandit Lord",
        "Path of Ancestry",
        "Dakmor Salvage",
    ):
        card = test_card(name)
        assert enters_tapped_unconditionally(card), name
        assert not mana_only(card), name


def _audit(production: dict[str, int], land_count: int, pips: dict[str, float]) -> dict:
    # ``pip_demand_pct`` is a percentage, as ``mana_audit`` writes it.
    return {
        "pip_demand_pct": pips,
        "land_color_production": production,
        "land_count": land_count,
    }


def test_the_plan_cuts_tapped_mana_only_lands_and_keeps_plan_lands():
    gate, heath, plains = (
        test_card("Azorius Guildgate"),
        test_card("Thriving Heath"),
        test_card("Plains"),
    )
    audit = _audit({"W": 20, "U": 12}, 36, {"W": 60.0, "U": 40.0})
    plan = land_plan(
        [gate, heath, plains], audit, keep=lambda r: r["name"] == "Thriving Heath"
    )
    names = [r["name"] for r, _must in plan.cuts]
    assert "Azorius Guildgate" in names
    assert "Thriving Heath" not in names  # on the plan: kept
    # Blue is at demand (12 of 36 at 0.4 → 14.4 wanted): the Guildgate's
    # replacement must keep making blue.
    must = {r["name"]: m for r, m in plan.cuts}["Azorius Guildgate"]
    assert "U" in must


def test_surplus_basics_follow_the_tapped_lands():
    plains = test_card("Plains")
    audit = _audit({"W": 30, "U": 6}, 36, {"W": 50.0, "U": 50.0})
    plan = land_plan([plains, plains, plains], audit, keep=lambda _r: False)
    assert [r["name"] for r, _m in plan.cuts][:1] == ["Plains"]


def test_candidates_are_untapped_cover_the_needed_colours_and_respect_the_cap():
    pool = [
        test_card("Azorius Guildgate"),  # tapped: never a candidate
        test_card("Hallowed Fountain"),
        test_card("Glacial Fortress"),
        test_card("Command Tower"),
        test_card("Plains"),  # a basic: never a candidate
    ]
    cands = land_candidates(pool, needed={"W", "U"}, exclude=set())
    names = [c["name"] for c in cands]
    assert "Azorius Guildgate" not in names
    assert "Plains" not in names
    assert set(names) == {"Hallowed Fountain", "Glacial Fortress", "Command Tower"}
    # A cheap purse: the pick must make blue and cost under the cap.
    pick = pick_add(
        cands,
        must=frozenset({"U"}),
        used=set(),
        price_cap=1.0,
        affordable=lambda c: 0.5 if c["name"] == "Glacial Fortress" else 50.0,
    )
    assert pick is not None
    assert pick[0]["name"] == "Glacial Fortress"


def test_the_plan_reads_the_audits_percentages_as_shares():
    # Blue at 40% of the pips in a 36-land deck wants 14.4 blue lands; a basic
    # Island is surplus only past that, and white's Plains well past its 21.6.
    plains = test_card("Plains")
    audit = _audit({"W": 30, "U": 6}, 36, {"W": 60.0, "U": 40.0})
    plan = land_plan([plains, plains], audit, keep=lambda _r: False)
    assert [r["name"] for r, _m in plan.cuts] == ["Plains"]


def _ub_deck() -> DeckLands:
    return DeckLands.of(
        [test_card("Island"), test_card("Swamp"), test_card("Watery Grave")], "UB"
    )


def test_a_fetch_land_is_a_candidate_by_what_it_finds_in_the_deck():
    deck = _ub_deck()
    pool = [
        test_card("Polluted Delta"),  # finds Island, Swamp, Watery Grave: U and B
        test_card("Prismatic Vista"),  # a basic, untapped: U or B here
        test_card("Evolving Wilds"),  # the basic enters tapped: a tapped land
        test_card("Terramorphic Expanse"),  # the same
        test_card("Fabled Passage"),  # tapped until four lands: a tapped land here
        test_card("Arid Mesa"),  # Mountain or Plains: nothing in this deck
        test_card("Field of Ruin"),  # its search asks {2}
    ]
    cands = land_candidates(pool, needed={"U", "B"}, exclude=set(), deck=deck)
    names = [c["name"] for c in cands]
    assert set(names) == {"Polluted Delta", "Prismatic Vista"}
    assert land_colours(test_card("Polluted Delta"), deck) == {"U", "B"}
    # Without the deck the land-pass read is the land's own mana: none for a fetch.
    assert land_colours(test_card("Polluted Delta")) == frozenset()
    assert land_candidates(pool, needed={"U", "B"}, exclude=set()) == []


def test_a_fetch_finding_a_typed_dual_offers_the_duals_colours():
    # Steam Vents is an Island Mountain: in a deck that runs it, Polluted Delta
    # makes red as well.
    deck = DeckLands.of([test_card("Steam Vents"), test_card("Swamp")], "UBR")
    assert land_colours(test_card("Polluted Delta"), deck) == {"U", "B", "R"}


def test_the_price_cap_applies_to_a_fetch():
    deck = _ub_deck()
    cands = land_candidates(
        [test_card("Polluted Delta")], needed={"U", "B"}, exclude=set(), deck=deck
    )
    assert (
        pick_add(
            cands,
            must=frozenset({"U"}),
            used=set(),
            price_cap=5.0,
            affordable=lambda _c: 20.0,
            deck=deck,
        )
        is None
    )
    pick = pick_add(
        cands,
        must=frozenset({"U"}),
        used=set(),
        price_cap=50.0,
        affordable=lambda _c: 20.0,
        deck=deck,
    )
    assert pick is not None
    assert pick[0]["name"] == "Polluted Delta"


def test_restricted_mana_is_no_fixing_for_the_land_pass():
    # "Spend this mana only to cast a Dragon spell or an Omen spell" (CR 106.6) is
    # a typed ``Any`` restriction: the land makes only colorless for any spell.
    assert land_colours(test_card("Maelstrom of the Spirit Dragon")) == frozenset()
    assert land_colours(test_card("Unclaimed Territory")) == frozenset()


def test_a_colour_found_only_in_a_tapped_land_is_not_an_untapped_colour():
    # Haunted Mire is a Swamp Forest that enters tapped: Polluted Delta finds its
    # green, but only tapped, so the land pass reads Delta as blue and black.
    deck = DeckLands.of(
        [test_card("Island"), test_card("Swamp"), test_card("Haunted Mire")], "UBG"
    )
    assert land_colours(test_card("Polluted Delta"), deck) == {"U", "B"}


def test_a_second_fetch_does_not_find_the_land_the_first_one_finds():
    # The deck's one Sunken Hollow (an Island Swamp) is Flooded Strand's black;
    # a Misty Rainforest added beside it finds only blue.
    lands = [test_card("Island"), test_card("Swamp"), test_card("Sunken Hollow")]
    alone = DeckLands.of(lands, "UB")
    assert land_colours(test_card("Misty Rainforest"), alone) == {"U", "B"}
    beside = DeckLands.of([*lands, test_card("Flooded Strand")], "UB")
    assert land_colours(test_card("Misty Rainforest"), beside) == {"U"}


def test_plaza_of_heroes_is_no_land_pass_fixing():
    # Its any colour is for legendary spells only (CR 106.6), its other colours
    # need legendary permanents on the battlefield: the measure reads the deck's
    # legendary permanents' colours, the land pass none.
    plaza = test_card("Plaza of Heroes")
    legend = DeckLands.of(
        [plaza, test_card("Island"), test_card("Lazav, the Multifarious")], "UB"
    )
    assert land_colours(plaza, legend) == frozenset()
    assert mana_source(plaza, legend).colors >= {"U", "B"}


def test_a_verge_and_a_tainted_land_are_candidates_by_the_shared_read():
    deck = DeckLands.of([test_card("Island"), test_card("Swamp")], "UB")
    assert land_colours(test_card("Gloomlake Verge"), deck) == {"U", "B"}
    assert land_colours(test_card("Tainted Isle"), deck) == {"U", "B"}


def test_the_land_pass_wants_a_land_that_makes_the_colour_on_its_own():
    # Spire of Industry's any colour needs an artifact, Shimmering Grotto's a
    # mana in its cost: sources for the measure, not untapped fixing to add.
    deck = DeckLands.of([test_card("Island"), test_card("Swamp")], "UB")
    assert land_colours(test_card("Spire of Industry"), deck) == frozenset()
    assert land_colours(test_card("Shimmering Grotto"), deck) == frozenset()
    assert mana_source(test_card("Shimmering Grotto"), deck).colors >= {"U", "B"}


def test_a_land_that_only_copies_or_needs_a_counter_is_no_land_pass_colour():
    # Reflecting Pool makes a colour only while another land makes it: it never
    # replaces a land whose colour the deck must keep. Gemstone Caverns' any
    # colour needs its luck counter.
    deck = DeckLands.of([test_card("Island"), test_card("Forest")], "UG")
    assert land_colours(test_card("Reflecting Pool"), deck) == frozenset()
    assert land_colours(test_card("Gemstone Caverns"), deck) == frozenset()
    cands = land_candidates(
        [test_card("Reflecting Pool"), test_card("Breeding Pool")],
        needed={"G", "U"},
        exclude=set(),
        deck=deck,
    )
    assert (
        pick_add(
            cands,
            must=frozenset({"G"}),
            used=set(),
            price_cap=1e9,
            affordable=lambda _c: 1.0,
            deck=deck,
        )[0]["name"]
        == "Breeding Pool"
    )
