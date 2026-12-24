"""The removal read (``job_quality.removal``): how well a card does single-target
removal, off its own trees — real cards (ADR-0056)."""

import pytest

from mtg_utils._analysis.job_quality import job_score, read_for, removal
from mtg_utils.testkit import test_card, test_phase_records, test_signals


def _real(name: str) -> dict:
    test_signals(name)  # seed the concept-tree memo (CI-safe, no sidecar)
    return test_card(name)


def _score(name: str) -> float | None:
    return job_score(_real(name), "interaction")


def test_cheap_unconditional_instant_removal_reads_best():
    """Swords to Plowshares and Path to Exile (one mana, any creature, instant,
    exile) read above Murder (three mana), which reads above Doom Blade (the
    same, held to nonblack creatures)."""
    swords, path = _score("Swords to Plowshares"), _score("Path to Exile")
    assert swords == path
    assert swords > _score("Murder") > _score("Doom Blade")


def test_a_small_burn_reads_below_a_kill():
    """Three damage misses most of a Commander board: Lightning Bolt reads as
    conditional removal, below Swords to Plowshares."""
    assert removal.features(_real("Lightning Bolt"))["small"] == 1.0
    assert _score("Lightning Bolt") < _score("Swords to Plowshares")


def test_a_sacrifice_activation_reads_as_a_poor_engine():
    """Goblin Firebomb destroys any permanent, but only for {7}, tapping and
    sacrificing itself: below Beast Within's three-mana instant."""
    assert removal.features(_real("Goblin Firebomb"))["activated_sac"] == 1.0
    assert _score("Goblin Firebomb") < _score("Beast Within")


def test_a_land_back_reads_as_a_free_slot():
    """A modal double-faced card whose back is a land costs no spell slot."""
    assert removal.features(_real("Fell the Profane // Fell Mire"))["land_back"] == 1.0


@pytest.mark.parametrize(
    "name",
    [
        "Stifle",  # countering an ability alone is no interaction answer
        "Animate Dead",  # a -1/-0 on the creature it returns never removes one
        "Llanowar Elves",
    ],
)
def test_no_removal_reads_none(name):
    """A card the read can't see scores None, never a low number."""
    assert _score(name) is None


def test_an_edict_on_each_opponent_is_removal():
    """Grave Pact's "each other player sacrifices a creature" is removal, and
    one that regeneration can't answer: sacrificing doesn't destroy (CR
    701.21a)."""
    assert removal.features(_real("Grave Pact"))["edict_each"] == 1.0


def test_a_sacrifice_an_opponent_may_decline_takes_no_edict_weight():
    """Braids, Arisen Nightmare's "each opponent may sacrifice a permanent of
    their choice that shares a card type with it. For each opponent who
    doesn't, that player loses 2 life and you draw a card" is an edict (the
    owner's decision of 2026-12-11) and an answer of the read, but its link is
    not certain, so it takes none of the ``edict_each`` weight fitted on forced
    edicts (the owner's ruling of 2026-12-12). Goblin Assassin's "each player
    flips a coin. Each player whose coin comes up tails sacrifices a creature
    of their choice" (a clause phase left unparsed) is no decline: a coin flip
    decides it, and a player whose coin comes up tails must sacrifice."""
    braids = removal.features(_real("Braids, Arisen Nightmare"))
    assert braids is not None
    assert braids["edict_each"] == 0.0
    assert removal.features(_real("Goblin Assassin"))["edict_each"] == 1.0
    assert removal.features(_real("Fleshbag Marauder"))["edict_each"] == 1.0


@pytest.mark.parametrize("name", ["Global Ruin", "Stick Together"])
def test_a_keep_n_sweep_gives_no_edict_answer(name):
    """Global Ruin ("Each player chooses from the lands they control a land of
    each basic land type, then sacrifices the rest") and Stick Together ("Each
    player chooses a party from among creatures they control, then sacrifices
    the rest") sacrifice what each player did not keep: the links read no
    player picking a permanent to give up, so the edict walk gives the read no
    answer (a keep-N sweep is disjoint from edicts; a sweeper is the board-wipe
    job)."""
    assert _score(name) is None


def test_job_score_routes_interaction_to_the_removal_read():
    card = _real("Murder")
    feats = removal.features(card)
    assert feats is not None
    weighted = round(sum(removal.WEIGHTS[k] * v for k, v in feats.items()), 3)
    assert job_score(card, "interaction") == weighted
    assert job_score(card, "card_draw") is None
    assert job_score(card, None) is None


def test_read_for_names_which_reads_order_candidates():
    """Removal and ramp only gate an upgrade's candidates; board wipes, card draw
    and protection also order them, blended with play-rate (ADR-0060)."""
    orders = {
        job: read.orders
        for job in ("interaction", "protection", "board_wipe", "ramp", "card_draw")
        if (read := read_for(job)) is not None
    }
    assert orders == {
        "interaction": False,
        "protection": True,
        "board_wipe": True,
        "ramp": False,
        "card_draw": True,
    }
    assert read_for("counter") is None
    assert read_for(None) is None


def test_read_for_names_where_theme_fit_and_the_read_order_the_tuner():
    """Theme fit breaks a near tie on the read for card draw and ramp; the wipe
    read orders the wipe fill (measured on the 25 precons, 2026-10-24)."""
    jobs = ("interaction", "protection", "board_wipe", "ramp", "card_draw")
    assert {j for j in jobs if read_for(j).theme_ties} == {"card_draw", "ramp"}
    assert {j for j in jobs if read_for(j).fill_orders} == {"board_wipe"}


def test_a_double_faced_card_is_priced_by_its_front_face():
    """A modal double-faced card carries its mana cost per face, not on the
    record: Fell the Profane costs {2}{B}{B}, not the no-mana-cost constant."""
    from mtg_utils._analysis.job_quality._common import front_mana_cost, unpriced

    card = _real("Fell the Profane // Fell Mire")
    assert front_mana_cost(card) == "{2}{B}{B}"
    assert not unpriced(card)


def test_a_fight_the_synthesis_stage_adds_reads_as_removal():
    """The read walks the signal trees (``signal_trees_for``), so a clause phase
    leaves to the tree-synthesis stage reaches it as it reaches the lanes:
    Tolsimir's Wolves fight a creature you don't control (a fight is each
    creature dealing damage equal to its power to the other, CR 701.14a)."""
    assert _score("Tolsimir, Friend to Wolves") is not None


def test_an_exile_on_a_card_that_leaves_by_itself_reads_below_cast_out():
    """An exile that lasts until the card leaves (CR 610.3) ends when the card
    goes on its own: an Aura is put into the graveyard once its host leaves (CR
    704.5m — Sheltered by Ghosts), and Static Prison sacrifices itself each turn
    unless you pay energy. Both read below Cast Out, which leaves only when an
    opponent removes it, and the one that sacrifices itself lowest."""
    sheltered = removal.features(_real("Sheltered by Ghosts"))
    prison = removal.features(_real("Static Prison"))
    assert sheltered["aura_host"] == 1.0
    assert sheltered["self_sacrifice"] == 0.0
    assert prison["self_sacrifice"] == 1.0
    assert prison["aura_host"] == 0.0
    cast_out = removal.features(_real("Cast Out"))
    assert cast_out["aura_host"] == cast_out["self_sacrifice"] == 0.0
    assert _score("Static Prison") < _score("Sheltered by Ghosts") < _score("Cast Out")


@pytest.mark.parametrize("name", ["Deadly Rollick", "Snuff Out"])
def test_a_free_alternative_cost_reads_as_cheap(name):
    """Phase carries a free alternative cost in ``casting_options``: Deadly
    Rollick is cast without paying its mana cost while you control a commander,
    Snuff Out for 4 life while you control a Swamp. Neither costs four mana."""
    assert removal.features(_real(name))["cheap"] == 1.0


def test_winnow_reads_as_conditional_removal():
    """Winnow destroys its target only "if another permanent with the same name
    is on the battlefield": a conditional answer, not the unconditional
    two-mana instant phase's parse alone would read."""
    features = removal.features(_real("Winnow"))
    assert features["unconditional"] == 0.0
    assert features["cheap_instant_unconditional"] == 0.0


@pytest.mark.retirement_canary
def test_winnow_condition_dropped_canary():
    """Phase (v0.104.0) drops Winnow's same-name condition whole: its Destroy
    carries no condition and no filter predicate, so ``removal._CONDITION_DROPPED``
    names it. RETIRE-READY when this fails: delete Winnow's row there."""
    (face,) = test_phase_records("Winnow")
    (spell,) = face["abilities"]
    assert spell["effect"]["type"] == "Destroy"
    assert spell["condition"] is None
    assert spell["effect"]["target"]["properties"] == []


def test_a_searched_card_put_on_top_is_not_a_tuck():
    """Insatiable Avarice searches your library and puts the found card on top:
    card selection (the search precedes the library placement, as a reveal or a
    mill does), never a permanent tucked off the battlefield. The read used to
    score it as soft removal with no permanent type at all."""
    assert removal.features(_real("Insatiable Avarice")) is None
    assert _score("Insatiable Avarice") is None
    # A real single-target tuck still reads.
    assert _score("Condemn") is not None


def test_a_counterspell_is_an_interaction_answer():
    """A Counter whose target reaches a spell on the stack is read (membership:
    the interaction read gates, ADR-0060), so a counterspell can replace a
    removal spell on the interaction page as the guides' Fierce Guardianship
    does; one that counters only an ability (Stifle) is not the row's answer.
    A counter of any spell is unconditional; one of a class (Negate's
    noncreature) is not."""
    assert _score("Counterspell") is not None
    assert _score("Fierce Guardianship") is not None
    assert _score("Stifle") is None
    assert removal.features(_real("Counterspell"))["unconditional"] == 1.0
    assert removal.features(_real("Negate"))["unconditional"] == 0.0
    assert removal.features(_real("Fierce Guardianship"))["cheap"] == 1.0  # free


def test_a_sorcery_speed_activation_is_not_instant_removal():
    """The one instant-speed read (``crosswalk.at_instant_speed``): an activation
    held to sorcery timing (CR 602.5d — Westfold Rider's "Sacrifice this creature:
    Destroy target artifact or enchantment. Activate only as a sorcery") is not
    usable in response, where the read used to call every activation instant; an
    unrestricted activation (Seal of Doom's sacrifice, CR 117.1b) and an instant
    (Murder, CR 117.1a) are."""
    assert removal.features(_real("Westfold Rider"))["instant"] == 0.0
    assert removal.features(_real("Seal of Doom"))["instant"] == 1.0
    assert removal.features(_real("Murder"))["instant"] == 1.0


def test_a_sorcery_cast_as_though_it_had_flash_is_instant_removal():
    """Mutual Destruction's "This spell has flash as long as you control a
    permanent with flash" rides phase's record-level ``casting_options``
    (``AsThoughHadFlash``), never an ability: CR 702.8a lets it be cast any time
    you could cast an instant, so it answers in response like Murder."""
    assert removal.features(_real("Mutual Destruction"))["instant"] == 1.0


def test_a_minus_counter_kills_only_what_it_shrinks():
    """Each -1/-1 counter takes a point of toughness (CR 122.1a): Contagion
    Clasp's one counter is small removal, below Spine of Ish Sah's "destroy
    target permanent" (Tinker Time, 2026-11-02)."""
    assert removal.features(test_card("Contagion Clasp"))["small"] == 1.0
    read = read_for("interaction")
    assert read.score(test_card("Contagion Clasp")) < read.score(
        test_card("Spine of Ish Sah")
    )


def test_a_spell_that_sacrifices_a_creature_pays_for_it():
    """Fling's "As an additional cost to cast this spell, sacrifice a
    creature" is the price an activation's sacrifice is charged
    (``activated_sac``): Fling is no upgrade of Palace Jailer (Riders of
    Rohan, 2026-11-02). Lightning Bolt pays nothing."""
    assert removal.features(test_card("Fling"))["activated_sac"] == 1.0
    assert removal.features(test_card("Lightning Bolt"))["activated_sac"] == 0.0


def test_an_equipments_granted_removal_costs_its_equip():
    """Thornbite Staff's ping is granted to the equipped creature, so it
    costs "Equip {4}" on top of the Staff (Riders of Rohan, 2026-11-02)."""
    assert removal.deploy_cost(test_card("Thornbite Staff")) == 6.0
    assert removal.deploy_cost(test_card("Lightning Bolt")) == 1.0


@pytest.mark.parametrize("name", ["Fireblast", "Flare of Denial", "Lava Dart"])
def test_a_sacrifice_paid_by_choice_is_no_price_of_the_removal(name):
    """A sacrifice paid in place of the mana cost (Fireblast's two Mountains,
    a Flare's creature) or as a flashback cost (Lava Dart) leaves the card
    castable for mana alone, so it is not "a card and a body for one answer"
    (``ConceptNode.cost_surface``)."""
    assert removal.features(test_card(name))["activated_sac"] == 0.0


# The read on the links (ADR-0070's amendment "the interaction job read reads
# the links"): an answer is a removal link the rows count, no sweep.


def _modes(name: str) -> set[str]:
    return {a.mode for a in removal._answers(_real(name))}


def test_a_targeted_kill_an_exile_and_a_bounce_are_answers():
    """Murder's destroy, Swords to Plowshares' exile and Unsummon's return to
    hand each make a permanent an opponent controls leave the battlefield
    (``labels.removes``): each is an answer that can take a creature, read by
    where the permanent goes (``DeathLink.to``)."""
    assert _modes("Murder") == {"destroy"}
    assert _modes("Swords to Plowshares") == {"exile"}
    assert _modes("Unsummon") == {"bounce"}
    for name in ("Murder", "Swords to Plowshares", "Unsummon"):
        assert removal.answers_creatures(_real(name)) is True
    assert removal.features(_real("Swords to Plowshares"))["exile"] == 1.0
    assert removal.features(_real("Murder"))["exile"] == 0.0


def test_any_target_damage_is_one_answer_of_three_types():
    """Lightning Bolt's "3 damage to any target" (CR 115.4) is a creature's,
    a planeswalker's and a battle's link of one instruction: one answer of
    three types."""
    assert removal.features(_real("Lightning Bolt"))["breadth"] == 3.0


def test_a_forced_edict_takes_the_edict_weight_a_punisher_does_not():
    """Fleshbag Marauder's "each player sacrifices a creature" is an edict
    every player must make (``giver``, ``each_player``, ``certain``); Braids,
    Arisen Nightmare's sacrifice each opponent may decline is an edict
    (``giver``) and an answer, without that weight."""
    forced = removal.features(_real("Fleshbag Marauder"))
    punisher = removal.features(_real("Braids, Arisen Nightmare"))
    assert forced["edict_each"] == 1.0
    assert punisher is not None
    assert punisher["edict_each"] == 0.0


@pytest.mark.parametrize(
    "name",
    [
        # "deals 8 damage to each opponent", then exiles itself: no
        # permanent of an opponent's leaves
        "Blood for the Blood God!",
        # an exile of a card from a hand, never a permanent
        "Planeswalker's Mischief",
        # a planeswalker's ultimate ([-6]) is no answer (the coordinator's
        # G118, ``labels.removes_for_the_row``)
        "Sorin, Lord of Innistrad",
        # a sweep is the board-wipe job
        "Wrath of God",
    ],
)
def test_no_permanent_of_an_opponents_removed_is_no_answer(name):
    assert _score(name) is None


def test_a_static_toughness_cut_is_an_answer():
    """Dead Weight's "Enchanted creature gets -2/-2" puts a creature with
    toughness 2 or less into its owner's graveyard (CR 704.5f): a shrink link,
    so an answer, which the walk never read."""
    assert _modes("Dead Weight") == {"shrink"}


# ── fix round 1 (the review of "the interaction job read reads the links") ──


@pytest.mark.parametrize("name", ["Trigon of Corruption", "Angel of Condemnation"])
def test_an_activation_is_read_at_the_links_own_unit(name):
    """Two activated abilities can share a key and an instruction: Trigon of
    Corruption's two {T} abilities both put a counter, and only the one whose
    cost also removes a charge counter puts the -1/-1 counter; Angel of
    Condemnation's two "{2}{W}, {T}" abilities both exile, and only the exert
    one's exile lasts (the other returns the card at the next end step). The
    answer is read at the unit the link was built from (``unit_index``), so
    its cost beyond mana and tapping makes it a priced activation
    (``activated_sac``), as main's walk read both."""
    assert removal.features(_real(name))["activated_sac"] == 1.0


def test_a_conditional_broad_answer_does_not_hide_a_stronger_one():
    """Tear Asunder exiles "target artifact or enchantment", or, kicked, "target
    nonland permanent instead": its broad answer waits on the kicker, a
    condition. The read takes the answer that scores highest (the
    coordinator's G140 (1)), its unconditional exile of two types, not the
    broadest one first."""
    feats = removal.features(_real("Tear Asunder"))
    assert feats["unconditional"] == 1.0
    assert feats["breadth"] == 2.0


def test_a_broadest_answer_that_scores_best_is_read_as_before():
    """Unholy Heat deals 2 damage to target creature or planeswalker, or 6
    "instead" with delirium: its unconditional answer of two types is both
    its broadest and its best, so the read keeps it (small: 2 damage)."""
    feats = removal.features(_real("Unholy Heat"))
    assert feats["breadth"] == 2.0
    assert feats["unconditional"] == 1.0
    assert feats["small"] == 1.0


@pytest.mark.parametrize(
    "name",
    [
        # "5 damage to target player or planeswalker": damage that can only
        # remove a planeswalker is out of the removal key (the owner's
        # decision of 2026-12-12) and no answer (the coordinator's G140 (2))
        "Lava Axe",
        "Hellrider",
        # a switch of power and toughness (CR 613.4d) and a static buff at a
        # toughness cost: the owner's "Leave them out" of 2026-12-14
        "Twisted Image",
        "Boon of Emrakul",
        "Guise of Fire",
    ],
)
def test_what_the_removal_key_and_preset_leave_out_is_no_answer(name):
    assert _score(name) is None


@pytest.mark.parametrize("name", ["Kataki, War's Wage", "Hellish Rebuke"])
def test_a_sacrifice_a_granted_trigger_makes_its_holder_give_up_is_no_answer(name):
    """A static that hands the permanents it names a trigger sacrificing
    "this" permanent (all artifacts, on every side; or only an opponent's
    permanents) is a tax or a drawback handed to a population, no single
    answer (the coordinator's G140 (4))."""
    assert _score(name) is None


def test_a_granted_trigger_whose_sacrifice_a_player_picks_stays_an_answer():
    """Inevitable End's enchanted creature has "At the beginning of your
    upkeep, sacrifice a creature": its controller picks the creature (a
    ``giver``), an edict on the player whose creature it enchants."""
    assert _score("Inevitable End") is not None


@pytest.mark.parametrize("name", ["Prey Upon", "Warbriar Blessing", "Bite Down"])
def test_a_fight_or_a_bite_is_no_unconditional_answer(name):
    """A fight (CR 701.14a: each creature deals damage equal to its power to
    the other) and a bite (a creature of yours deals damage equal to its
    power) kill only where a creature of yours is there and big enough: no
    unconditional answer (the coordinator's G144 (1)). Warbriar Blessing's
    enchanted creature fights "up to one target creature you don't control"."""
    feats = removal.features(_real(name))
    assert feats["unconditional"] == 0.0
    assert feats["cheap_instant_unconditional"] == 0.0


@pytest.mark.parametrize("name", ["Rashida Scalebane", "Aim for the Head"])
def test_a_subtype_restriction_on_the_target_is_a_condition(name):
    """Rashida Scalebane destroys "target attacking or blocking Dragon"; Aim
    for the Head exiles "target Zombie": a restriction on what can be taken
    that is no card type, so a condition (the coordinator's G144 (2)); the
    subtype still counts its creature as breadth."""
    feats = removal.features(_real(name))
    assert feats["unconditional"] == 0.0
    assert feats["breadth"] == 1.0


def test_a_non_word_naming_a_subtype_stays_no_condition():
    """Werefox Bodyguard exiles "up to one other target non-Fox creature": a
    "non-" word naming a subtype, which neither G144 (2) nor (3) places, is
    read as before, no condition (the slice's stop class)."""
    assert removal.features(_real("Werefox Bodyguard"))["unconditional"] == 1.0


@pytest.mark.parametrize("name", ["Murder", "Ravenous Chupacabra"])
def test_whose_the_target_is_is_no_condition(name):
    """Murder destroys "target creature"; Ravenous Chupacabra "target creature
    an opponent controls": whose the permanent is restricts no condition (the
    coordinator's G144 (3)), so both are unconditional answers."""
    assert removal.features(_real(name))["unconditional"] == 1.0


def test_a_card_type_word_is_breadth_and_no_condition():
    """Sheltered by Ghosts exiles "target nonland permanent an opponent
    controls": "nonland" says which card types it takes (breadth), and is no
    condition."""
    feats = removal.features(_real("Sheltered by Ghosts"))
    assert feats["unconditional"] == 1.0
    assert feats["breadth"] == 4.0


def test_any_target_that_is_no_dragon_is_still_every_kind_of_target():
    """Wrathful Red Dragon: "any target that isn't a Dragon" is a creature, a
    planeswalker, a battle or a player (CR 115.4)."""
    features = removal.features(_real("Wrathful Red Dragon"))
    assert features["breadth"] == removal.features(_real("Lightning Bolt"))["breadth"]


@pytest.mark.parametrize("name", ["Chandra's Incinerator", "Sadistic Shell Game"])
def test_a_permanent_no_player_can_point_at_you_reads_as_the_opponents(name):
    """ "Target creature or planeswalker that player controls", the opponent dealt the
    damage (Chandra's Incinerator); "each player chooses a creature you don't control"
    (Sadistic Shell Game). The Incinerator's creature and planeswalker are one answer."""
    features = removal.features(_real(name))
    assert features["opp_only"] == 1.0
    assert features["breadth"] == (2.0 if name == "Chandra's Incinerator" else 1.0)
