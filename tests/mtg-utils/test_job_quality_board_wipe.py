"""The board-wipe read (``job_quality.board_wipe``): how well a card sweeps the
board, off its own trees — real cards (ADR-0056)."""

from dataclasses import replace

import pytest

from mtg_utils._analysis.job_quality import board_wipe, job_score
from mtg_utils._analysis.links.labels import removal_links, sweeps_for_the_row
from mtg_utils._analysis.signal_trees import signal_trees_for
from mtg_utils.testkit import test_card, test_phase_records, test_signals


def _real(name: str) -> dict:
    test_signals(name)  # seed the concept-tree memo (CI-safe, no sidecar)
    return test_card(name)


def _score(name: str) -> float:
    score = job_score(_real(name), "board_wipe")
    assert score is not None, name
    return score


@pytest.mark.parametrize("clean", ["Wrath of God", "Toxic Deluge", "Farewell"])
def test_a_clean_sweep_reads_above_a_two_damage_one(clean):
    """Pyroclasm's 2 damage leaves most of a Commander board standing; a sweep
    that destroys, exiles or shrinks without limit clears it."""
    assert board_wipe.features(_real(clean))["clean"] == 1.0
    assert board_wipe.features(_real("Pyroclasm"))["small"] == 1.0
    assert _score(clean) > _score("Pyroclasm")


def test_a_self_discounted_sweep_reads_as_cheap():
    """Blasphemous Act costs {1} less for each creature on the battlefield: on a
    Commander table that wants a wipe it is a cheap clean sweep, not a 9-drop."""
    features = board_wipe.features(_real("Blasphemous Act"))
    assert features["cheap_clean"] == 1.0
    assert _score("Blasphemous Act") > _score("Wrath of God")


def test_a_one_sided_sweep_reads_above_its_symmetric_twin():
    """Ruinous Ultimatum destroys the nonland permanents only your opponents
    control; Exterminatus destroys every nonland permanent, yours too."""
    assert board_wipe.features(_real("Ruinous Ultimatum"))["one_sided"] == 1.0
    assert board_wipe.features(_real("Exterminatus"))["one_sided"] == 0.0
    assert _score("Ruinous Ultimatum") > _score("Exterminatus")


def test_an_overload_spell_reads_as_its_overloaded_sweep():
    """Phase keeps only Cyclonic Rift's and Damn's targeted modes; overload makes
    them a sweep (CR 702.96a), cast for the overload cost."""
    rift = board_wipe.features(_real("Cyclonic Rift"))
    assert rift["one_sided"] == 1.0
    assert rift["flexible"] == 1.0
    assert rift["cost"] == 7.0
    damn = board_wipe.features(_real("Damn"))
    assert damn["clean"] == 1.0
    assert damn["cost"] == 4.0
    assert _score("Cyclonic Rift") > _score("Evacuation")


def test_a_one_sided_mass_shrink_reads_as_a_one_sided_sweep():
    """Massacre Wurm's "creatures your opponents control get -2/-2" is a sweep
    the lanes hand the read (``mass_shrink_effects``), one-sided and small."""
    features = board_wipe.features(_real("Massacre Wurm"))
    assert features["one_sided"] == 1.0
    assert features["small"] == 1.0


def test_an_overloaded_power_only_shrink_is_no_sweep():
    """Downsize's "-4/-0", overloaded, shrinks no toughness, so it kills nothing
    (CR 704.5f): no sweep (``crosswalk.overload_sweep`` reads only a negative
    toughness as one). The read once took any overloaded pump."""
    assert board_wipe.features(_real("Downsize")) is None


@pytest.mark.parametrize("name", ["Lightning Bolt", "Swords to Plowshares"])
def test_a_card_with_no_sweep_is_none(name):
    """Single-target removal is the removal job, not this one."""
    assert job_score(_real(name), "board_wipe") is None


def test_a_spree_sweep_costs_its_mode():
    """Final Showdown's "Destroy all creatures" is a spree mode costing {3}{W}{W}
    on top of its {W} (CR 702.172a): a six-mana sweep, below Wrath of God."""
    card = _real("Final Showdown")
    assert signal_trees_for(card, bulk=card)[0].card_modal_mode_costs == (1, 1, 5)
    assert board_wipe.features(card)["cost"] == 6.0
    assert _score("Wrath of God") > _score("Final Showdown")


def test_an_enters_sweep_costs_the_x_paid_to_cast_it():
    """The Meathook Massacre's enters trigger reads the X paid to cast it (CR
    107.3m), so its -X/-X costs that X beside {B}{B}, not two mana."""
    assert board_wipe.features(_real("The Meathook Massacre"))["cost"] > 2.0
    assert _score("Wrath of God") > _score("The Meathook Massacre")


def test_the_four_mana_wrath_is_a_reference_sweep():
    """A clean sweep of every creature at four mana is the board wipe a deck is
    built around: Wrath of God reads as a cheap clean sweep, about as well as
    Toxic Deluge, never below a six-mana one."""
    assert board_wipe.features(_real("Wrath of God"))["cheap_clean"] == 1.0
    assert _score("Toxic Deluge") - _score("Wrath of God") < 0.1


def test_an_event_triggered_sweep_is_not_clean():
    """Sarkhan's Unsealing sweeps only when you cast a power-7 creature: no wipe
    you can cast when you need one."""
    assert board_wipe.features(_real("Sarkhan's Unsealing"))["clean"] == 0.0


@pytest.mark.parametrize(
    "name",
    [
        # "Exile all creatures", then the next end step returns them: a mass
        # flicker (the shared tree's blink return, ``ConceptNode.returns_to``).
        "Planar Guide",
        # The Great Synthesis's bounce is on a transform back face, reached by
        # transforming (its mana value is only the front's, CR 712.6d): the
        # read's own decision is that it is no wipe on demand.
        "Jin-Gitaxias // The Great Synthesis",
    ],
)
def test_a_returning_or_transformed_sweep_is_no_wipe(name):
    assert job_score(_real(name), "board_wipe") is None


def test_the_wipe_calibration_order():
    """The reference wipes in the read's order. A {1}-per-creature discount is
    read at a board of eight creatures (two a seat at a four-player table) and
    never touches the colored mana (CR 118.7a), so Blasphemous Act ({8}{R}) is
    cast for {R} and Vanquish the Horde ({6}{W}{W}) for {W}{W}: Act reads above
    Vanquish, Vanquish above Toxic Deluge, Deluge above Wrath of God and
    Damnation (four), which read alike."""
    scores = {
        name: _score(name)
        for name in (
            "Vanquish the Horde",
            "Blasphemous Act",
            "Toxic Deluge",
            "Wrath of God",
            "Damnation",
        )
    }
    assert board_wipe.features(_real("Blasphemous Act"))["cost"] == 1.0
    assert board_wipe.features(_real("Vanquish the Horde"))["cost"] == 2.0
    assert scores["Damnation"] == scores["Wrath of God"]
    assert (
        scores["Blasphemous Act"]
        > scores["Vanquish the Horde"]
        > scores["Toxic Deluge"]
        > scores["Wrath of God"]
    )


def test_an_x_paid_in_cards_is_an_x():
    """Sickening Dreams discards X cards as its additional cost (CR 107.3a: the
    caster announces X): X damage at a card each, not a two-mana clean sweep."""
    features = board_wipe.features(_real("Sickening Dreams"))
    assert features["flexible"] == 1.0
    assert features["cheap_clean"] == 0.0
    assert features["cost"] > 4


def test_a_pitch_cost_is_the_cards_it_pitches():
    """Force of Despair may be cast by exiling a black card from hand instead of
    its mana cost (CR 118.9): a card's worth, not three mana."""
    assert board_wipe.features(_real("Force of Despair"))["cost"] == 1.0


def test_keeping_your_lands_tapped_costs_the_next_turn():
    """Bontu's Last Reckoning keeps every land you control tapped through your
    next untap step (CR 502.3, its ruling): no three-mana reference wipe."""
    features = board_wipe.features(_real("Bontu's Last Reckoning"))
    assert features["cheap_clean"] == 0.0
    assert _score("Bontu's Last Reckoning") < _score("Damnation")


def test_a_death_triggered_shrink_chains():
    """Massacre Girl's delayed trigger gives each other creature -1/-1 again
    whenever a creature dies this turn (CR 603.7a; its ruling: once per death),
    so the chain kills, not a -1/-1 sweep."""
    features = board_wipe.features(_real("Massacre Girl"))
    assert features["lethal"] == 1.0
    assert features["small"] == 0.0


def test_a_draw_each_player_may_get_is_no_rider():
    """Shatter the Sky's draw goes to each player who controls a power-4
    creature, not to the caster: no rider, unlike Kaya's Wrath's life."""
    assert board_wipe.features(_real("Shatter the Sky"))["rider"] == 0.0
    assert board_wipe.features(_real("Kaya's Wrath"))["rider"] == 1.0
    assert _score("Shatter the Sky") == _score("Wrath of God")


def test_a_choice_the_filter_never_reads_limits_the_sweep():
    """Phase keeps Sudden Demise's "choose a color" as a Choose node but drops the
    clause the choice limits: it reaches one colour (narrow). Harsh Mercy's "aren't
    of a type chosen this way" (typed since v0.148.0: each player keeps their type,
    a spare) and Kindred Dominance's filter read the choice themselves."""
    mercy = board_wipe.features(_real("Harsh Mercy"))
    assert mercy["spares"] == 1.0
    assert mercy["clean"] == 0.0
    assert board_wipe.features(_real("Sudden Demise"))["narrow"] == 1.0
    assert board_wipe.features(_real("Kindred Dominance"))["spares"] == 1.0


@pytest.mark.parametrize(
    ("name", "feature"),
    [
        ("Extinction", "narrow"),
        ("Swarmyard Massacre", "spares"),
        ("Do or Die", "one_sided"),
    ],
)
def test_a_limiting_clause_is_read(name, feature):
    """Extinction reaches one creature type and Do or Die destroys one pile of a
    target player's creatures (CR 700.3), both read by name
    (``board_wipe._CLAUSE_DROPPED``); Swarmyard Massacre spares four types, typed
    since phase v0.118.0 (the membership pin of its retired row)."""
    assert board_wipe.features(_real(name))[feature] == 1.0


@pytest.mark.retirement_canary
@pytest.mark.parametrize("name", ["Extinction", "Do or Die"])
def test_clause_dropped_canary(name):
    """Phase (v0.104.0) leaves these sweeps' limiting clause out: the sweep's
    filter is a bare ``Creature`` with no predicate, and nothing chooses.
    RETIRE-READY when this fails: delete the card's ``_CLAUSE_DROPPED`` row."""
    (face,) = test_phase_records(name)
    (ability,) = face["abilities"]
    node = ability
    while node["effect"]["type"] not in ("DestroyAll", "PumpAll"):
        node = node["sub_ability"]
    target = node["effect"]["target"]
    assert target["type_filters"] == ["Creature"]
    assert target["properties"] == []
    assert target["controller"] is None
    assert "Choose" not in str(face)


@pytest.mark.parametrize(
    ("name", "scales"),
    [
        ("Deluge of Doom", False),
        ("Essence Pulse", False),
        ("Planar Despair", False),
        ("Kagemaro, First to Suffer", False),
        ("Mutilate", True),
        ("Terror Tide", True),
        ("Terisiare's Devastation", True),
        ("Gates Ablaze", False),
    ],
)
def test_an_x_the_card_defines_scales_when_the_deck_fills_it(name, scales):
    """An X the card defines (CR 107.3) is narrow when its count is bounded:
    Deluge of Doom's distinct card types (CR 205.2a), Planar Despair's basic land
    types (five, CR 305.6), Essence Pulse's life gained this turn (its own 2
    first), Kagemaro's cards in hand (cut to seven at cleanup, CR 402.2). It
    scales when the deck fills the count: Mutilate's Swamps, Terror Tide's
    permanent cards in your graveyard, Terisiare's Devastation's artifacts; not a
    type only a deck built on it holds (Gates Ablaze's Gates)."""
    features = board_wipe.features(_real(name))
    assert features["lethal"] == float(scales)
    assert features["small"] == float(not scales)


def test_a_coin_flip_gates_the_sweep():
    """Boompile destroys every nonland permanent only if you win the flip (CR
    705.2), half the time (705.1): a conditional sweep, not a clean one."""
    features = board_wipe.features(_real("Boompile"))
    assert features["lethal"] == 1.0
    assert features["clean"] == 0.0
    assert _score("Boompile") < _score("Wrath of God")


@pytest.mark.parametrize(
    ("name", "cost"), [("Jaya Ballard, Task Mage", 9.0), ("Infected Vermin", 6.0)]
)
def test_a_creatures_activation_costs_its_mana(name, cost):
    """The activation cost is paid each time the ability is activated (CR
    602.1a), a creature's as much as an artifact's: Jaya Ballard's six damage is
    {5}{R}{R} on top of the card (capped at nine), Infected Vermin's ping {2}{B}."""
    features = board_wipe.features(_real(name))
    assert features["cost"] == cost
    assert features["cheap_clean"] == 0.0


def test_a_board_count_discount_is_taken_whole():
    """Hour of Revelation costs {3} less with ten or more nonland permanents on
    the battlefield: the board the read casts a wipe into meets it, as it meets
    Blasphemous Act's per-creature discount, so the sweep costs {W}{W}{W}."""
    features = board_wipe.features(_real("Hour of Revelation"))
    assert features["cost"] == 3.0
    assert features["cheap_clean"] == 1.0


def test_a_conditional_discount_is_taken_at_half():
    """Avenge costs {2} less only if a player attacked you during their last
    turn: the condition decides the cost as it is locked in (CR 601.2f), so the
    read takes half the discount, and Avenge is no four-mana Wrath."""
    features = board_wipe.features(_real("Avenge"))
    assert features["cost"] == 5.0
    assert features["cheap_clean"] == 0.0
    assert _score("Avenge") < _score("Wrath of God")


@pytest.mark.parametrize(
    "name", ["March of Souls", "The Phasing of Zhalfir", "Mogg Infestation"]
)
def test_tokens_for_the_wiped_players_refill_the_board(name):
    """Each creature destroyed gives its controller a token, and the player who
    creates a token controls it (CR 111.2): no rider for the caster, and the
    board comes back as bodies, so the sweep is not clean."""
    features = board_wipe.features(_real(name))
    assert features["lethal"] == 1.0
    assert features["rider"] == 0.0
    assert features["clean"] == 0.0


@pytest.mark.parametrize(
    ("name", "lethal"),
    [
        ("Ichor Explosion", True),
        ("Corpse Explosion", True),
        ("Cloudkill", True),
        ("Specter of Mortality", True),
        ("Chandra's Ignition", True),
        ("Waltz of Rage", True),
        ("Nibelheim Aflame", True),
        ("Rupture", True),
        ("Volcanic Eruption", False),
        ("Kindle the Carnage", False),
        ("Too Greedily, Too Deep", False),
    ],
)
def test_an_amount_that_is_no_count_reads_by_what_it_names(name, lethal):
    """No wrapper decides an amount that counts nothing. The size of an object
    the caster picks reads at the kill size: one paid as a cost (Ichor
    Explosion's sacrificed creature, its ruling: "as it last existed on the
    battlefield"; Corpse Explosion's exiled creature card); a target among the
    creatures they control (Chandra's Ignition's "Target creature you control
    deals damage equal to its power", its power read as the spell resolves, its
    ruling; Nibelheim Aflame's "It" back to one); or the creature the sweep's own
    instruction has them sacrifice (Rupture's "Sacrifice a creature": no player
    named, so the caster follows it, CR 608.2c, and sacrifices one they control,
    CR 701.21a). So does the greatest mana value of a commander you own
    (Cloudkill). Specter of Mortality's creature cards exiled from your own
    graveyard scale. Narrow: Volcanic Eruption's "Destroy X target Mountains" may
    take anyone's, yours too, but nothing makes them yours and X caps them;
    Kindle the Carnage's card is discarded at random, no pick; Too Greedily, Too
    Deep's creature card may come from any graveyard."""
    features = board_wipe.features(_real(name))
    assert features["lethal"] == float(lethal)
    assert features["small"] == float(not lethal)


def test_the_sources_own_power_is_its_printed_power():
    """Jack of Hearts, Volatile Hero's dying "he deals damage equal to his power
    to each creature" uses his power as he last existed (CR 608.2h); the read
    takes the card's printed 2, its own call. A printed power is read as it is
    and an amount it becomes is never below 0 (CR 107.1b): the tree's power set
    to 5 and to -1 (machinery, no real card) sweeps for 5 and for 0."""
    card = _real("Jack of Hearts, Volatile Hero")
    (sweep,) = board_wipe._sweeps(card)
    assert sweep.mag == 2
    (tree,) = signal_trees_for(card, bulk=card)
    links = [link for link in removal_links(card) if sweeps_for_the_row(link)]
    effects, _ = board_wipe._view_effects(tree, links)
    for printed, mag in ((5, 5), (-1, 0)):
        (sweep,) = board_wipe._tree_sweeps(
            replace(tree, power=printed), walker=False, sweeps=effects
        )
        assert sweep.mag == mag


def _deck(*names: str, size: int = 100) -> tuple[dict, ...]:
    """A deck of ``names``, filled to ``size`` cards with Forests."""
    return tuple(_real(n) for n in [*names, *["Forest"] * (size - len(names))])


def test_a_count_of_a_type_the_deck_holds_reads_what_it_has_out():
    """Olivia's Wrath's -X/-X counts the Vampires you control, Gates Ablaze's
    damage the Gates: a deck has out its share of them over a board of eight of
    its own permanents, so the sweep kills in proportion, rising smoothly with
    the count — no step. Blood Rites' 36 Vampires of 100 read 2.88."""
    wrath, gates = _real("Olivia's Wrath"), _real("Gates Ablaze")
    assert board_wipe.features(wrath)["lethal"] == 0.0
    vampires = board_wipe.features(wrath, _deck(*["Sengir Vampire"] * 36))
    assert vampires["lethal"] == pytest.approx(0.72)
    assert vampires["small"] == pytest.approx(0.28)
    # A deck of none has no Vampires out and none the sweep spares: no more
    # than the deck-free read (2026-11-02, the deck-read spares).
    assert job_score(wrath, "board_wipe", _deck()) <= job_score(wrath, "board_wipe")
    lethal = [
        board_wipe.features(gates, _deck(*["Gateway Plaza"] * n))["lethal"]
        for n in (0, 3, 7, 8, 15, 50)
    ]
    assert lethal == pytest.approx([0.0, 0.06, 0.14, 0.16, 0.3, 1.0])
    scores = [
        job_score(gates, "board_wipe", _deck(*["Gateway Plaza"] * n))
        for n in (3, 7, 8, 15)
    ]
    assert scores == sorted(scores)
    assert scores[2] - scores[1] < 0.05  # no cliff between seven Gates and eight


@pytest.mark.parametrize("name", ["Ichor Explosion", "Chandra's Ignition"])
def test_a_picked_creatures_power_is_the_decks_biggest(name):
    """Ichor Explosion's X is the sacrificed creature's power, Chandra's
    Ignition's damage the power of the creature you target among your own: in a
    deck of 2/2s half a kill; with a 6/6 to pick, lethal."""
    card = _real(name)
    assert board_wipe.features(card, _deck("Grizzly Bears"))["lethal"] == (
        pytest.approx(0.5)
    )
    assert board_wipe.features(card, _deck("Colossal Dreadmaw"))["lethal"] == 1.0


def test_a_negative_power_stays_negative_in_the_deck_read():
    """Loot, the Anomaly is a -2/4. A rule that checks his power uses the real
    value (his ruling; a comparison uses a negative value, CR 107.1b), so the
    deck read's size keeps the sign. An effect's amount computed from it is 0,
    never negative (CR 107.1b; his ruling: damage "equal to a creature's power"
    is none): Ichor Explosion with only him to sacrifice is a -0/-0, no kill and
    no pump."""
    loot = _real("Loot, the Anomaly")
    (facts,) = (f for _r, f in board_wipe._board((loot,)))
    assert board_wipe._size(loot, facts, "power") == -2
    ichor = _real("Ichor Explosion")
    deck = _deck("Loot, the Anomaly")
    (sweep,) = board_wipe._in_deck(board_wipe._sweeps(ichor), deck)
    assert sweep.mag == 0
    features = board_wipe.features(ichor, deck)
    assert features["lethal"] == 0.0
    assert features["small"] == 1.0


def test_a_card_with_no_deck_decided_amount_scores_alike_in_any_deck():
    """Wrath of God's sweep owes nothing to the deck: one score everywhere."""
    assert board_wipe.deck_features(_real("Wrath of God"), _deck()) is None
    assert job_score(_real("Wrath of God"), "board_wipe", _deck()) == _score(
        "Wrath of God"
    )


def test_a_sweep_sparing_the_decks_auras_is_one_sided_there():
    """Winds of Rath destroys "all creatures that aren't enchanted": in a deck
    of ten Auras it spares the deck's own board, so it reads one-sided there
    and nowhere else (Virtue and Valor's twenty, 2026-11-02)."""
    winds = test_card("Winds of Rath")
    auras = [test_card("Ethereal Armor")] * 10
    assert board_wipe.features(winds)["one_sided"] == 0.0
    assert board_wipe.features(winds, auras)["one_sided"] == 1.0
    assert board_wipe.features(winds, auras[:3])["one_sided"] == 0.0
    assert board_wipe.deck_features(winds, auras)["one_sided"] == 1.0
    coup = test_card("Martial Coup")
    assert board_wipe.features(coup, auras)["one_sided"] == 0.0


def test_minus_counters_on_each_creature_are_a_sweep():
    """Black Sun's Zenith puts X -1/-1 counters on each creature: they lower
    toughness as -X/-X does (CR 122.1a) and kill at 0 (CR 704.5f), so it is a
    board wipe (Revenant Recon, 2026-11-02)."""
    from mtg_utils._analysis.roles import is_board_wipe

    zenith = test_card("Black Sun's Zenith")
    assert is_board_wipe(zenith)
    assert board_wipe.features(zenith)["creatures"] == 1.0


def test_a_power_bound_sweep_is_one_sided_in_a_deck_it_spares():
    """Dusk destroys "creatures with power 3 or greater": a deck of face-down
    2/2s (CR 708.2a) keeps its board. Slaughter the Strong keeps "total power 4
    or less", so a deck of 0-power walls keeps them all (Deadly Disguise,
    Abzan Armor, 2026-11-02)."""
    dusk = test_card("Dusk // Dawn")
    small = [test_card("Wall of Omens")] * 10
    big = [test_card("Colossal Dreadmaw")] * 10
    assert board_wipe.features(dusk, small)["one_sided"] == 1.0
    assert board_wipe.features(dusk, big)["one_sided"] == 0.0
    slaughter = test_card("Slaughter the Strong")
    walls = [test_card("Wall of Roots")] * 10
    assert board_wipe.features(slaughter, walls)["one_sided"] == 1.0


def test_a_caster_picked_power_line_spares_a_small_deck():
    """Expel the Interlopers destroys power "greater than or equal to the
    chosen number" and Fell the Mighty power "greater than target creature's
    power": the caster sets the line, so a deck of small creatures keeps its
    board (Abzan Armor, Food and Fellowship, 2026-11-02)."""
    small = [test_card("Wall of Omens")] * 10
    big = [test_card("Colossal Dreadmaw")] * 10
    for name in ("Expel the Interlopers", "Fell the Mighty"):
        sweep = test_card(name)
        assert board_wipe.features(sweep, small)["one_sided"] == 1.0, name
        assert board_wipe.features(sweep, big)["one_sided"] == 0.0, name


def test_a_power_line_hits_a_commander_at_or_over_it():
    """Dusk destroys "creatures with power 3 or greater": Ellivere of the Wild
    Court (power 4) dies, Kaust, Eyes of the Glade (power 2) does not; a
    caster-picked line is set above the commander."""
    dusk = test_card("Dusk // Dawn")
    assert board_wipe.power_bound_hits(dusk, test_card("Ellivere of the Wild Court"))
    assert not board_wipe.power_bound_hits(dusk, test_card("Kaust, Eyes of the Glade"))
    expel = test_card("Expel the Interlopers")
    assert not board_wipe.power_bound_hits(
        expel, test_card("Ellivere of the Wild Court")
    )


def test_a_sweep_leaving_out_a_type_spares_a_deck_of_it():
    """Extinguish All Hope destroys "all nonenchantment creatures": under
    enchantment creatures it is one-sided, and it spares an enchantment
    commander (Anikthea) where The One Ring to Rule Them All's "nonlegendary"
    spares a legendary one (Enduring Enchantments, 2026-11-02)."""
    extinguish = test_card("Extinguish All Hope")
    enchanted = [test_card("Courser of Kruphix")] * 10
    big = [test_card("Colossal Dreadmaw")] * 10
    assert board_wipe.features(extinguish, enchanted)["one_sided"] == 1.0
    assert board_wipe.features(extinguish, big)["one_sided"] == 0.0
    anikthea = test_card("Anikthea, Hand of Erebos")
    assert not board_wipe.type_bound_hits(extinguish, anikthea)
    assert board_wipe.type_bound_hits(
        extinguish, test_card("Ellivere of the Wild Court")
    )
    assert not board_wipe.type_bound_hits(
        test_card("One Ring to Rule Them All"), anikthea
    )


def test_a_sweep_that_gives_your_creatures_back_is_one_sided():
    """Ceaseless Conflict makes "a 3/2 red and white Spirit creature token
    for each nontoken creature you controlled that was destroyed this way"
    (Lorehold Spirit, 2026-11-02); Wrath of God does not."""
    assert board_wipe.features(test_card("Ceaseless Conflict"))["one_sided"] == 1.0
    assert board_wipe.features(test_card("Wrath of God"))["one_sided"] == 0.0


def test_a_shrink_sized_by_the_sacrificed_toughness_spares_tough_decks():
    """Tip the Scales gives "-X/-X ... where X is the sacrificed creature's
    toughness": sacrifice a small one, and a deck of walls keeps its board
    (Abzan Armor, 2026-11-02); a deck of 2/2s doesn't."""
    tip = test_card("Tip the Scales")
    walls = [test_card("Wall of Omens")] * 10
    bears = [test_card("Grizzly Bears")] * 10
    assert board_wipe.features(tip, walls)["one_sided"] == 1.0
    assert board_wipe.features(tip, bears)["one_sided"] == 0.0


def test_a_small_sweep_spares_a_tough_deck_and_repeats_its_mode():
    """Fiery Confluence may choose "1 damage to each creature" three times
    (``allow_repeat_modes``): a 3-damage sweep, sparing a deck of 4-toughness
    creatures (Veloci-Ramp-Tor, 2026-11-02); 2/2s die to it."""
    confluence = test_card("Fiery Confluence")
    assert max(s.mag for s in board_wipe._sweeps(confluence)) == 3
    tough = [test_card("Siege Rhino")] * 10
    bears = [test_card("Grizzly Bears")] * 10
    assert board_wipe.toughness_spares(confluence, tough)
    assert not board_wipe.toughness_spares(confluence, bears)
    # A gate read only: the sweep's own score takes no one-sided weight.
    assert board_wipe.features(confluence, tough)["one_sided"] == 0.0


def test_a_delirium_deck_reads_deluge_of_doom_at_four():
    """Deluge of Doom's -X/-X counts "card types among cards in your
    graveyard": a deck of cards counting them fills four (Death Toll's
    Deluge went to Phyresis Outbreak read at 2, 2026-11-02); a deck of
    bears reads the narrow 2."""
    deluge = test_card("Deluge of Doom")
    delirium = [test_card("Grim Flayer")] * 6 + [test_card("Grizzly Bears")] * 4
    bears = [test_card("Grizzly Bears")] * 10
    assert board_wipe.features(deluge, delirium)["lethal"] == 1.0
    assert board_wipe.features(deluge, bears)["lethal"] < 1.0


def test_a_sweep_that_keeps_your_pick_keeps_the_commander():
    """Promise of Loyalty has each player keep "a creature they control" and
    sacrifice the rest: the caster keeps Killian, Decisive Mentor (it went
    to Damn, Silverquill Influence, 2026-11-02); Damn keeps nothing."""
    killian = test_card("Killian, Decisive Mentor")
    assert board_wipe.keeps_commander(test_card("Promise of Loyalty"), killian)
    assert not board_wipe.keeps_commander(test_card("Damn"), killian)


def test_a_kicked_sweep_costs_its_kicker_and_spares_only_the_deck_s_types():
    """Slinn Voda sweeps "if it was kicked": its {1}{U} kicker is on top of
    its eight; and the Merfolk, Krakens, Leviathans, Octopuses and Serpents
    it leaves spare a deck of bears nothing (2026-11-02)."""
    slinn = test_card("Slinn Voda, the Rising Deep")
    bears = [test_card("Grizzly Bears")] * 10
    assert board_wipe.features(slinn)["cost"] == 9.0
    assert board_wipe.features(slinn)["spares"] == 1.0
    assert board_wipe.features(slinn, bears)["spares"] == 0.0


# The read's population is the board-wipe row's view (ADR-0070's amendment "the
# board-wipe job read's population reads the views").


@pytest.mark.parametrize(
    ("name", "breadth", "cost", "score"),
    [("Rebuild", 1.0, 3.0, 0.19), ("Reduce to Dreams", 2.0, 5.0, 0.22)],
)
def test_a_mass_bounce_of_noncreature_permanents_is_a_sweep(name, breadth, cost, score):
    """ "Return all artifacts to their owners' hands" (Rebuild) and "Return all
    artifacts and enchantments to their owners' hands" (Reduce to Dreams) are
    sweeps of the row's view (``labels.bounces_en_masse``) that the hand-written
    walk read none of (it bounced only creatures or permanents). The read scores
    them as its features give: a bounce of no creature, one or two types."""
    card = _real(name)
    assert any(sweeps_for_the_row(link) for link in removal_links(card))
    features = board_wipe.features(card)
    assert features["bounce"] == 1.0
    assert features["creatures"] == 0.0
    assert features["breadth"] == breadth
    assert features["cost"] == cost
    assert _score(name) == score


@pytest.mark.parametrize(
    ("name", "score"), [("Wrath of God", 0.76), ("Cyclonic Rift", 0.8)]
)
def test_the_reference_sweeps_read_as_before(name, score):
    """Wrath of God's "Destroy all creatures" and Cyclonic Rift's overloaded
    bounce of the nonland permanents you don't control read as the walk read
    them: the view's link lands on the same instruction (an overload link on
    the targeted effect overload makes a sweep, CR 702.96a)."""
    assert _score(name) == score


@pytest.mark.parametrize(
    "name",
    [
        # a rider on one object: "and all other permanents with the same name"
        "Maelstrom Pulse",
        # a planeswalker's ultimate: [-7] "Destroy all non-Zombie creatures"
        "Liliana, Death's Majesty",
        # one creature's combat: "destroy all creatures that blocked or were
        # blocked by it this turn"
        "Venomous Breath",
    ],
)
def test_a_sweep_the_rows_view_refuses_has_no_score(name):
    """The row's view refuses a rider, an ultimate and one creature's combat
    (``labels.sweeps_for_the_row``), so the read finds no sweep of the card's:
    Venomous Breath, which the walk scored, now has none."""
    card = _real(name)
    assert any(
        link.reach == "all" and not sweeps_for_the_row(link)
        for link in board_wipe.card_leave_links(card)
    )
    assert board_wipe.features(card) is None


def test_a_card_the_links_read_no_sweep_of_keeps_the_walk():
    """Raise the Palisade's "Return all creatures that aren't of the chosen
    type to their owners' hands" has no link that reaches all (the bridge
    ledger keeps its ``mass_bounce`` key): the read keeps the hand-written walk
    and its score."""
    card = _real("Raise the Palisade")
    assert not board_wipe._read_by_the_links(card)
    assert _score("Raise the Palisade") == 0.68


# "Each player sacrifices all" is a sweep in the read's mode ``sacrifice``
# (ADR-0070's amendment "the board-wipe job read scores 'each player sacrifices
# all'"; the coordinator's G168).


@pytest.mark.parametrize(
    ("name", "clean", "score"),
    [
        # "Each player sacrifices all permanents they control that are one or
        # more colors": every permanent type, the colorless spared (below)
        ("All Is Dust", 0.0, 0.29),
        # "... then sacrifices all creatures they control ..."
        ("Living Death", 1.0, 0.3),
        # "For each creature, its controller sacrifices it unless they pay X
        # life": a sweep each player may pay out of, gated
        ("Killing Wave", 0.0, 0.3),
    ],
)
def test_each_player_sacrificing_all_is_a_symmetric_sacrifice_sweep(name, clean, score):
    """A ``Sacrifice`` whose link reaches every permanent its filter names
    (``reads.sacrifices_every_match``, or each object of a population the
    ability repeats over, ``reads.looped_population``) is a sweep of every
    player's permanents (CR 701.21a: each sacrifices what they control), in
    the mode ``sacrifice``, a kill. Killing Wave's "unless they pay X life"
    (CR 118.12a) gates it: no clean sweep."""
    card = _real(name)
    assert any(
        link.verb == "Sacrifice" and link.reach == "all" and sweeps_for_the_row(link)
        for link in removal_links(card)
    )
    (sweep,) = board_wipe._sweeps(card)
    assert sweep.mode == "sacrifice"
    assert sweep.ctrl is None
    features = board_wipe.features(card)
    assert features["lethal"] == 1.0
    assert features["creatures"] == 1.0
    assert features["one_sided"] == 0.0
    assert features["clean"] == clean
    assert _score(name) == score


def test_an_each_player_edict_of_one_stays_unscored():
    """Barter in Blood's "Each player sacrifices two creatures" is an edict
    (G152): its sacrifice's count is a number, so its link reaches one
    permanent of each player's, and the read takes no sweep of it."""
    card = _real("Barter in Blood")
    links = [link for link in removal_links(card) if sweeps_for_the_row(link)]
    assert links
    assert all(link.each_player and link.reach == "one" for link in links)
    assert board_wipe.features(card) is None


# A sweep of "one or more colors" is no narrow slice: it spares the colorless,
# and the commander checks read its colour (ADR-0070's amendment "a sweep of
# 'one or more colors' is not narrow, and the commander checks read colour";
# the coordinator's G170).


@pytest.mark.parametrize(
    ("name", "score"),
    [
        # "Each player sacrifices all permanents they control that are one or
        # more colors"
        ("All Is Dust", 0.29),
        # [-X]: "Exile each permanent with mana value X or less that's one or
        # more colors"
        ("Ugin, the Spirit Dragon", 0.47),
    ],
)
def test_one_or_more_colors_spares_the_colorless(name, score):
    """An object is one or more colours or none (CR 105.2, 105.2c): "one or
    more colors" is no slice of the colours, so the sweep is not ``narrow``; it
    leaves the colorless standing (``spares``), so it is no clean sweep."""
    (sweep,) = board_wipe._sweeps(_real(name))
    assert sweep.colour_spared is not None
    assert "ColorCount" not in sweep.preds
    features = board_wipe.features(_real(name))
    assert features["narrow"] == 0.0
    assert features["spares"] == 1.0
    assert features["clean"] == 0.0
    assert _score(name) == score


def test_a_multicolored_sweep_stays_narrow():
    """Ravnica at War exiles "all multicolored permanents": a slice of the
    colours (two or more), which stays ``narrow`` and spares nothing."""
    (sweep,) = board_wipe._sweeps(_real("Ravnica at War"))
    assert sweep.colour_spared is None
    assert "ColorCount" in sweep.preds
    features = board_wipe.features(_real("Ravnica at War"))
    assert features["narrow"] == 1.0
    assert features["spares"] == 0.0
    assert _score("Ravnica at War") == -0.05


@pytest.mark.parametrize("sweep", ["All Is Dust", "Ugin, the Spirit Dragon"])
@pytest.mark.parametrize(
    ("commander", "kept"),
    [
        # {5}{C}: colorless by its cost
        ("Zhulodok, Void Gorger", True),
        # devoid: "This object is colorless" (CR 702.114a)
        ("Ulalek, Fused Atrocity", True),
        # {G}{W}{U}{B}
        ("Atraxa, Praetors' Voice", False),
        # a double-faced card whose record carries its colours per face: its
        # front face, {1}{B}, is up on the battlefield (CR 712.6c)
        ("Valki, God of Lies", False),
    ],
)
def test_the_commander_checks_read_the_sweep_s_colour(sweep, commander, kept):
    """A sweep of "one or more colors" keeps a colorless commander and kills a
    coloured one: the checks ask the sweep's colour count of the commander's
    colours (``crosswalk.color_count_admits``)."""
    card, record = _real(sweep), _real(commander)
    assert board_wipe.keeps_commander(card, record) is kept
    assert board_wipe.kills_commander(card, record) is not kept


@pytest.mark.parametrize("name", ["Solar Blaze", "Wave of Reckoning", "The Akroan War"])
def test_a_creature_that_damages_itself_is_swept(name):
    """ "Each creature deals damage to itself equal to its power": the creatures that
    deal it are the ones it is dealt to."""
    assert board_wipe.features(_real(name))["creatures"] == 1.0


def test_each_tapped_creature_is_a_slice_of_the_board():
    """The Akroan War's last chapter hits "each tapped creature", Solar Blaze each."""
    assert board_wipe.features(_real("The Akroan War"))["narrow"] == 1.0
    assert board_wipe.features(_real("Solar Blaze"))["narrow"] == 0.0


@pytest.mark.parametrize("name", ["Bonfire of the Damned", "Flame Wave", "Lavalanche"])
def test_a_target_players_creatures_are_a_one_sided_sweep(name):
    """Bonfire of the Damned "deals X damage to target player or planeswalker and each
    creature that player or that planeswalker's controller controls"."""
    assert board_wipe.features(_real(name))["one_sided"] == 1.0


def test_a_die_roll_sweep_is_read_by_its_likeliest_result():
    """Thunderwave deals 3 damage on nineteen of the d20's twenty results and spares
    a creature of your choice on ten; 6 to each creature your opponents control on
    one."""
    features = board_wipe.features(_real("Thunderwave"))
    assert features["small"] == 1.0
    assert features["one_sided"] == 0.0


def test_a_condition_on_another_sentence_leaves_the_sweep_alone():
    """Zero Point Ballad destroys "all creatures with toughness X or less" at any X;
    only its return "if X is 6 or more" asks for one."""
    assert board_wipe.features(_real("Zero Point Ballad"))["clean"] == 1.0
