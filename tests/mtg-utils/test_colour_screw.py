"""The colour-screw measure (``_analysis.colour_screw``) and the deck-aware source
reads it stands on (``card_classify.mana_source`` / ``fetch_finds``). Real cards
via the testkit (ADR-0056); decks are small lists of real cards."""

import random

import pytest

from mtg_utils._analysis.colour_screw import (
    NONLAND_CAST_SHARE,
    colour_screw,
    match_pips,
    pips_coverable,
    spell_pips,
)
from mtg_utils.card_classify import (
    DeckLands,
    color_sources,
    fetch_finds,
    is_land,
    mana_source,
    restricted_mana_pays,
)
from mtg_utils.testkit import test_card


def _deck(*spec: tuple[str, int]) -> list[tuple[dict, int]]:
    return [(test_card(name), copies) for name, copies in spec]


def _spell(result, name):
    return next(s for s in result.spells if s.name == name)


# 23 spells of a blue-black limited deck.
_UB_SPELLS = (
    ("Counterspell", 4),
    ("Doom Blade", 4),
    ("Divination", 5),
    ("Opt", 5),
    ("Gray Merchant of Asphodel", 5),
)


# --- the matching (moved from the goldfish) --------------------------------------


def test_the_matching_pays_each_pip_with_a_different_source():
    assert pips_coverable({"U": 2}, [{"U"}, {"U", "B"}])
    assert not pips_coverable({"U": 2}, [{"U"}, {"B"}])
    # A dual pays one pip, not two.
    assert not pips_coverable({"U": 1, "B": 1}, [{"U", "B"}])
    assert match_pips({}, []) == {}


def test_a_spells_pips_are_its_plain_coloured_symbols():
    assert spell_pips(test_card("Counterspell")) == (2, {"U": 2})
    assert spell_pips(test_card("Gray Merchant of Asphodel")) == (5, {"B": 2})


# --- the deck-aware sources --------------------------------------------------------


def test_evolving_wilds_finds_only_the_basics_the_deck_runs():
    wilds = test_card("Evolving Wilds")
    with_island = DeckLands.of([wilds, test_card("Island"), test_card("Swamp")])
    without = DeckLands.of([wilds, test_card("Swamp")])
    assert mana_source(wilds, with_island).colors == {"U", "B"}
    assert mana_source(wilds, without).colors == {"B"}
    # The card-only read still says any colour; with the deck it says the deck's.
    assert color_sources(wilds) == {"any"}
    assert color_sources(wilds, without) == {"B"}
    # Wilds puts the land onto the battlefield tapped: no untapped find.
    assert fetch_finds(wilds, with_island).untapped is False


def test_polluted_delta_finds_a_typed_dual_and_what_it_makes():
    # Steam Vents is an Island Mountain (CR 305.6): Polluted Delta's "Island or
    # Swamp card" finds it, so in this deck Delta makes red too.
    delta = test_card("Polluted Delta")
    deck = DeckLands.of([delta, test_card("Steam Vents"), test_card("Swamp")])
    found = fetch_finds(delta, deck)
    assert found is not None
    assert found.colors == {"U", "B", "R"}
    assert found.untapped
    # With no Island or Swamp in the deck it finds nothing.
    assert fetch_finds(delta, DeckLands.of([delta, test_card("Forest")])).colors == (
        frozenset()
    )


def test_a_basic_only_typed_search_never_finds_a_typed_dual():
    # Bant Panorama: "a basic Forest, Plains, or Island card" (CR 205.4c).
    panorama = test_card("Bant Panorama")
    deck = DeckLands.of([panorama, test_card("Hallowed Fountain"), test_card("Forest")])
    assert fetch_finds(panorama, deck).colors == {"G"}


def test_command_tower_makes_the_commanders_identity_and_nothing_without_one():
    tower = test_card("Command Tower")
    assert mana_source(tower, DeckLands.of([tower], identity="UB")).colors == {"U", "B"}
    # CR 903.4f: with no commander the ability adds nothing.
    assert mana_source(tower, DeckLands.of([tower])).colors == frozenset()


def test_a_signet_is_a_nonland_source_of_its_colours():
    signet = test_card("Dimir Signet")
    source = mana_source(signet, DeckLands.of([]))
    assert source is not None
    assert source.kind == "permanent"
    assert source.colors == {"U", "B"}
    assert source.mana_value == 2


def test_a_spell_that_puts_a_basic_onto_the_battlefield_is_a_search_source():
    growth = test_card("Rampant Growth")
    source = mana_source(
        growth, DeckLands.of([test_card("Forest"), test_card("Island")])
    )
    assert source is not None
    assert source.kind == "search"
    assert source.colors == {"G", "U"}


def test_restricted_mana_pays_only_the_spells_it_names():
    ziggurat = test_card("Ancient Ziggurat")
    source = mana_source(ziggurat, DeckLands.of([ziggurat]))
    assert source.colors == frozenset()
    (restricted,) = source.restricted
    assert restricted_mana_pays(restricted, test_card("Gray Merchant of Asphodel"))
    assert not restricted_mana_pays(restricted, test_card("Counterspell"))


# --- the measure on small decks ----------------------------------------------------


def test_a_two_colour_deck_of_basics_has_some_screw_and_names_its_colours():
    result = colour_screw(_deck(("Island", 8), ("Swamp", 9), *_UB_SPELLS))
    assert 0.05 < result.deck < 0.3
    assert {c.colour for c in result.colours} == {"U", "B"}
    # Counterspell's UU on turn two is the hardest cast in the deck.
    assert result.worst[0].name == "Counterspell"
    assert result.commander is None


def test_duals_in_place_of_basics_cut_the_screw():
    basics = colour_screw(_deck(("Island", 8), ("Swamp", 9), *_UB_SPELLS))
    duals = colour_screw(
        _deck(("Island", 6), ("Swamp", 7), ("Watery Grave", 4), *_UB_SPELLS)
    )
    assert duals.deck < basics.deck
    assert _spell(duals, "Counterspell").screw < _spell(basics, "Counterspell").screw


def test_a_splash_is_the_short_colour():
    result = colour_screw(
        _deck(
            ("Island", 8),
            ("Swamp", 8),
            ("Mountain", 1),
            *_UB_SPELLS,
            ("Lightning Bolt", 2),
        )
    )
    bolt = _spell(result, "Lightning Bolt")
    assert bolt.screw > 0.5
    red = next(c for c in result.colours if c.colour == "R")
    assert red.lands == 1
    assert red.more_sources is not None
    assert red.more_sources > 0


def test_evolving_wilds_fixes_the_splash_only_with_its_basic_in_the_deck():
    spells = (*_UB_SPELLS, ("Lightning Bolt", 2))
    with_basic = colour_screw(
        _deck(
            ("Island", 7), ("Swamp", 7), ("Mountain", 1), ("Evolving Wilds", 2), *spells
        )
    )
    without = colour_screw(
        _deck(("Island", 7), ("Swamp", 8), ("Evolving Wilds", 2), *spells)
    )
    # With no Mountain, Wilds can't find red: Bolt can never be cast.
    assert _spell(without, "Lightning Bolt").screw == pytest.approx(1.0)
    assert _spell(with_basic, "Lightning Bolt").screw < 0.75


def test_command_tower_counts_under_a_commander():
    # A Dimir commander (Lazav's {U}{B}); a Command Tower in place of a Wastes
    # makes both of its colours (CR 903.4f: the identity's).
    commander = [test_card("Lazav, the Multifarious")]
    spells = [(test_card("Counterspell"), 32), (test_card("Doom Blade"), 32)]
    lands = [(test_card("Island"), 17), (test_card("Swamp"), 17)]
    wastes = colour_screw(
        [*lands, (test_card("Wastes"), 1), *spells],
        commanders=commander,
        multiplayer=True,
    )
    tower = colour_screw(
        [*lands, (test_card("Command Tower"), 1), *spells],
        commanders=commander,
        multiplayer=True,
    )
    assert wastes.commander is not None
    assert tower.commander < wastes.commander
    assert _spell(tower, "Counterspell").screw < _spell(wastes, "Counterspell").screw
    assert any(s.commander for s in tower.spells)


def test_a_signet_lowers_the_screw_of_spells_that_cost_more():
    no_signet = colour_screw(
        _deck(
            ("Island", 8), ("Swamp", 9), ("Gray Merchant of Asphodel", 10), ("Opt", 13)
        )
    )
    signet = colour_screw(
        _deck(
            ("Island", 8),
            ("Swamp", 9),
            ("Gray Merchant of Asphodel", 10),
            ("Opt", 10),
            ("Dimir Signet", 3),
        )
    )
    assert (
        _spell(signet, "Gray Merchant of Asphodel").screw
        < _spell(no_signet, "Gray Merchant of Asphodel").screw
    )


def test_a_colourless_deck_and_a_mono_colour_deck_have_none():
    colourless = colour_screw(
        _deck(("Wastes", 17), ("Ornithopter", 12), ("Sol Ring", 11))
    )
    assert colourless.deck == 0.0
    assert colourless.colours == ()
    mono = colour_screw(_deck(("Island", 17), ("Counterspell", 12), ("Opt", 11)))
    assert mono.deck == pytest.approx(0.0, abs=1e-12)
    assert not mono.needs_fixing


def test_the_measure_is_deterministic():
    deck = _deck(
        ("Island", 8), ("Swamp", 8), ("Mountain", 1), *_UB_SPELLS, ("Lightning Bolt", 2)
    )
    assert colour_screw(deck) == colour_screw(deck)


def test_the_exact_engine_agrees_with_a_seeded_simulation():
    """The same question asked by sampling: N cards seen, at least N lands, the
    pips matched to the lands and to the Signets seen a turn earlier and cast."""
    spec = (
        ("Island", 7),
        ("Swamp", 8),
        ("Watery Grave", 2),
        ("Dimir Signet", 3),
        *_UB_SPELLS,
    )
    deck = _deck(*spec)
    result = colour_screw(deck)
    library = [r for r, q in deck for _ in range(q)]
    dl = DeckLands.of(library)
    sources = [mana_source(r, dl) for r in library]
    rng = random.Random(7)
    for spell in result.spells:
        if spell.name not in ("Counterspell", "Gray Merchant of Asphodel"):
            continue
        turn = spell.mana_value
        hits = fails = 0
        for _ in range(6000):
            n = 7 + turn - 1 + (rng.random() < 0.5)
            seen = rng.sample(range(len(library)), n)
            lands = [i for i in seen if is_land(library[i])]
            if len(lands) < turn:
                continue
            hits += 1
            pay = [set(sources[i].colors) for i in lands]
            for pos, i in enumerate(seen):
                src = sources[i]
                if (
                    src is not None
                    and src.kind != "land"
                    and src.mana_value < turn
                    and pos < n - 1
                    and rng.random() < NONLAND_CAST_SHARE
                ):
                    pay.append(set(src.colors))
            fails += not pips_coverable(spell.pips, pay)
        assert spell.screw == pytest.approx(fails / hits, abs=0.03)


def test_the_json_block_marks_the_line_pending_and_the_stated_numbers():
    block = colour_screw(_deck(("Island", 8), ("Swamp", 9), *_UB_SPELLS)).to_json()
    assert block["line_status"] == "pending Dan's word"
    assert set(block["stated"]) == {"two_player_draw_share", "nonland_cast_share"}
    assert block["worst"][0]["name"] == "Counterspell"


# --- the reads the 2026-11-30 review found wrong ------------------------------------


def test_an_activation_condition_holds_when_the_deck_runs_the_land_type():
    # "Activate only if you control a Swamp": the colours count where the deck
    # runs a Swamp, and only there (a stated reading: run, not yet in play).
    isle = test_card("Tainted Isle")
    assert mana_source(isle, DeckLands.of([isle, test_card("Swamp")])).colors == {
        "U",
        "B",
        "C",
    }
    assert mana_source(isle, DeckLands.of([isle, test_card("Island")])).colors == {"C"}
    # A Verge's second colour needs an Island or a Swamp.
    verge = test_card("Gloomlake Verge")
    assert mana_source(verge, DeckLands.of([verge, test_card("Island")])).colors == {
        "U",
        "B",
    }
    assert mana_source(verge, DeckLands.of([verge, test_card("Plains")])).colors == {
        "U"
    }


def test_a_hybrid_pip_is_paid_by_either_colour_and_a_phyrexian_or_2_brid_by_none():
    # CR 107.4e: {G/W} can be paid with either; {2/W} with W or two of any type.
    # CR 107.4f: {U/P} with U or 2 life.
    assert spell_pips(test_card("Kitchen Finks")) == (3, {"WG": 2})
    assert spell_pips(test_card("Spectral Procession")) == (6, {})
    assert spell_pips(test_card("Gitaxian Probe")) == (1, {})
    off = colour_screw(_deck(("Island", 9), ("Mountain", 8), ("Kitchen Finks", 23)))
    assert off.deck == pytest.approx(1.0)
    on = colour_screw(_deck(("Island", 9), ("Forest", 8), ("Kitchen Finks", 23)))
    assert on.deck < 0.5
    assert pips_coverable({"WG": 1}, [{"G"}])


def test_reflecting_pool_makes_only_what_the_decks_other_lands_could():
    # Its colours are the other lands' (``echo``), none of its own: the colour
    # balance counts it as a land making no colour.
    pool = test_card("Reflecting Pool")
    deck = DeckLands.of([pool, test_card("Island"), test_card("Swamp")])
    source = mana_source(pool, deck)
    assert source.echo == {"U", "B"}
    assert source.colors == frozenset()
    assert color_sources(pool, deck) == set()


def test_urborg_makes_every_land_tap_for_black():
    # CR 305.7: a land that gains a basic land type gains its mana ability.
    urborg = test_card("Urborg, Tomb of Yawgmoth")
    source = mana_source(urborg, DeckLands.of([urborg]))
    assert source.grants == {"B"}
    assert "B" in source.colors
    swamp = colour_screw(
        _deck(("Island", 16), ("Swamp", 1), ("Gray Merchant of Asphodel", 23))
    )
    tomb = colour_screw(
        _deck(
            ("Island", 16),
            ("Urborg, Tomb of Yawgmoth", 1),
            ("Gray Merchant of Asphodel", 23),
        )
    )
    # One Swamp never pays {B}{B}; one Urborg among the lands seen makes every
    # Island pay it.
    assert swamp.deck == pytest.approx(1.0)
    assert tomb.deck < 0.85


def test_chromatic_lantern_gives_every_land_every_colour():
    lantern = test_card("Chromatic Lantern")
    source = mana_source(lantern, DeckLands.of([]))
    assert source.kind == "permanent"
    assert source.grants == {"W", "U", "B", "R", "G"}


def test_a_thriving_land_makes_its_colour_and_the_one_the_deck_wants_most():
    isle = test_card("Thriving Isle")
    blue_black = DeckLands.of([isle, test_card("Doom Blade"), test_card("Island")])
    assert mana_source(isle, blue_black).colors == {"U", "B"}
    blue_red = DeckLands.of([isle, test_card("Lightning Bolt"), test_card("Island")])
    assert mana_source(isle, blue_red).colors == {"U", "R"}


def test_bloom_tender_makes_the_colours_of_the_decks_permanents():
    tender = test_card("Bloom Tender")
    deck = DeckLands.of([tender, test_card("Gray Merchant of Asphodel")])
    assert mana_source(tender, deck).colors == {"G", "B"}


def test_a_filter_is_a_source_of_its_colours():
    # Prophetic Prism's {1}, {T}: any one colour fixes without adding mana.
    prism = mana_source(test_card("Prophetic Prism"), DeckLands.of([]))
    assert prism is not None
    assert prism.colors == {"W", "U", "B", "R", "G"}
    # Utopia Sprawl's enchanted Forest adds one more of a chosen colour: the
    # deck's most wanted colour other than green.
    sprawl = test_card("Utopia Sprawl")
    deck = DeckLands.of([sprawl, test_card("Forest"), test_card("Doom Blade")])
    assert mana_source(sprawl, deck).colors == {"B"}


def test_a_nonland_source_counts_only_where_the_deck_can_cast_it():
    # Birds of Paradise in a deck with no green is no source of anything.
    base = (("Island", 8), ("Swamp", 9), ("Counterspell", 10), ("Doom Blade", 9))
    birds = colour_screw(_deck(*base, ("Birds of Paradise", 4)))
    thopter = colour_screw(_deck(*base, ("Ornithopter", 4)))
    assert _spell(birds, "Doom Blade").screw == pytest.approx(
        _spell(thopter, "Doom Blade").screw
    )


def test_two_fetches_share_the_one_land_they_can_find():
    # One Mountain: Evolving Wilds finds it only if it isn't drawn, and two
    # Wilds can't both find it, so {R}{R} is never paid; a single {R} is paid
    # more often with two Wilds than with one (more ways to reach the Mountain).
    lands = (("Island", 7), ("Swamp", 7), ("Mountain", 1))
    two = colour_screw(
        _deck(
            *lands,
            ("Evolving Wilds", 2),
            *_UB_SPELLS,
            ("Lightning Bolt", 1),
            ("Hellrider", 1),
        )
    )
    one = colour_screw(
        _deck(
            *lands,
            ("Swamp", 1),
            ("Evolving Wilds", 1),
            *_UB_SPELLS,
            ("Lightning Bolt", 1),
            ("Hellrider", 1),
        )
    )
    assert _spell(two, "Hellrider").screw == pytest.approx(1.0)
    assert _spell(two, "Lightning Bolt").screw < _spell(one, "Lightning Bolt").screw


def test_the_deck_number_over_coloured_spells_alone():
    result = colour_screw(
        _deck(("Island", 8), ("Swamp", 9), *_UB_SPELLS[:2], ("Ornithopter", 15))
    )
    assert result.coloured > result.deck > 0


def test_reflecting_pool_is_a_second_source_never_the_first():
    # "Add one mana of any type that a land you control could produce": with
    # one Swamp and a Reflecting Pool among the Islands, Doom Blade is cast
    # exactly as often as with the Swamp alone (CR 106.7).
    pool = colour_screw(
        _deck(("Island", 15), ("Swamp", 1), ("Reflecting Pool", 1), ("Doom Blade", 23))
    )
    two = colour_screw(_deck(("Island", 15), ("Swamp", 2), ("Doom Blade", 23)))
    one = colour_screw(_deck(("Island", 16), ("Swamp", 1), ("Doom Blade", 23)))
    assert pool.deck == pytest.approx(one.deck, abs=1e-9)
    assert pool.deck > two.deck + 0.1
    # {B}{B}: the Pool and the Swamp together pay it, as two Swamps would.
    pool_bb = colour_screw(
        _deck(
            ("Island", 15),
            ("Swamp", 1),
            ("Reflecting Pool", 1),
            ("Gray Merchant of Asphodel", 23),
        )
    )
    two_bb = colour_screw(
        _deck(("Island", 15), ("Swamp", 2), ("Gray Merchant of Asphodel", 23))
    )
    assert pool_bb.deck == pytest.approx(two_bb.deck, abs=1e-9)
