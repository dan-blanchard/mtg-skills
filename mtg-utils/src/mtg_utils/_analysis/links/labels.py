"""Labels: named views over the derived links (ADR-0070).

A label is a condition on a link's facts, stated once. It rules on membership
by the rules alone: a card that deals 1 damage to any target is removal. How
much a card does under a commander is the impact number's question, asked only
where a count or an offer is made.

* :func:`removal_links` — the links that take an opponent's permanent off the
  battlefield and leave it off.
* :func:`sweep_links` — those that reach every permanent their filter names.
* :func:`removes_for_a_row`, :func:`sweeps_for_a_row` — what a template row
  counts: the label, where the impact number reaches the row's line;
  :func:`removes_for_the_row` the removal links the rows count (no
  planeswalker's ultimate), :func:`sweeps_for_the_row` the sweeps the
  board-wipe row and its search read.
* :func:`outlet_links` / :func:`card_outlet_links` — the sacrifices of your
  own permanents a card makes you do (a sacrifice outlet).
* :func:`sacrifice_payoff_waits` — the triggers that wait for you to sacrifice
  (a sacrifice payoff).
* :func:`given_up_links` / :func:`card_given_up_links` — the permanents another
  player, or each player, must give up, picking it themselves (a forced
  sacrifice, exile, return to hand or tuck); :func:`edict_links` /
  :func:`card_edict_links` the sacrifices among them (an edict),
  :func:`edict_idents` the ``edict_makers`` scopes and subject they emit, and
  :func:`edicts_your_card` / :func:`card_own_edict_links` the edicts that can
  put a card of yours of the types a need names into your graveyard (the
  graveyard-fill need's edict arm; :func:`edicts_your_creature_card` its
  creature test).
* :func:`makes_mana` / :func:`ramp_links` — the ways a card's own text makes
  mana or a land available to its controller (the mana family). Nothing reads
  them yet.
* :func:`hates_graveyards`, :func:`exiles_own_graveyard` and
  :func:`refills_library` — the ways a card's own text removes cards from an
  opponent's graveyard or keeps them from one, exiles cards from your own
  graveyard, and puts your graveyard's cards back into your library (the
  graveyard-moves family). Nothing reads them yet.
* :func:`reduces_your_costs`, :func:`reduces_everyones_costs`,
  :func:`discounts_itself`, :func:`taxes_opponents`, :func:`taxes_you` and
  :func:`pays_instead` — the ways a card's own text lowers what your other
  spells or abilities cost, lowers every player's alike, lowers its own cost,
  raises what an opponent's cost, raises what your own other spells cost, and
  lets a cost be paid by tapping or exiling things (the cost-change family).
  Nothing reads them yet.
* :func:`gains_cards` / :func:`gain_links`,
  :func:`gains_cards_by_own_target` / :func:`own_target_gain_links` and
  :func:`selects_cards` / :func:`select_links` — the ways a card's own text
  puts cards at its controller's disposal, does so only when aimed at a
  permanent of its own, and lets them choose among cards with none gained
  (the card family). Nothing reads them yet.
* :func:`drains` and :func:`gains_life` — the ways a card's own text makes
  another player lose life or be dealt damage, and makes its controller gain
  life (the life family). Nothing reads them yet.
* :func:`counters_a_spell`, :func:`counters_hard`,
  :func:`counters_an_ability` and :func:`counters_what_targets` — the ways a
  card's own text counters another player's spell, does so outright and for
  good, counters an activated or triggered ability, and counters what targets
  a permanent or player of yours (the counter family). Nothing reads them yet.
* :func:`reanimates`, :func:`returns_itself`, :func:`cheats_in`,
  :func:`puts_from_library`, :func:`each_player_puts`,
  :func:`returns_its_exile` and :func:`begins_in_play` — the ways a card's own
  text puts a card from a graveyard onto the battlefield under your control,
  puts itself back from a graveyard or exile, puts a card from your hand or
  library onto the battlefield, has each player return cards, returns what its
  own exile took, and starts the game on it (the enters family). Nothing reads
  them yet.
* :func:`blinks` / :func:`card_blink_links`, :func:`blinks_others` and
  :func:`blinks_itself` (:data:`BLINK_KEY_VIEWS`) — the exiles that come
  straight back to their controller, those a maker can aim at another
  permanent of yours, and those of the card itself (the blink family): the
  ``blink_flicker|you|enabler`` and ``self_blink|you|`` lanes emit on them
  (:func:`blink_key_view_links`).
* :func:`commits_a_crime` / :func:`crime_links` — the removal by which a card
  commits a crime (CR 700.13): the permanent that leaves is a target, or a
  player the ability targets can be an opponent; the ``crime_makers|you|`` lane
  emits on them.
"""

from __future__ import annotations

from collections.abc import Callable, Collection
from typing import TYPE_CHECKING

from mtg_utils._analysis.links.choices import own_choice
from mtg_utils._analysis.links.cost_changes import CostLink
from mtg_utils._analysis.links.countering import CounteringLink
from mtg_utils._analysis.links.deaths import (
    SACRIFICE_EVENTS,
    DeathLink,
    DeathWait,
    _grants,
    card_leave_links,
    death_waits,
    feeds,
    is_back_face,
    kept_by_you,
    leave_links,
    returned_front_face_up,
)
from mtg_utils._analysis.links.draws import BATTLEFIELD, DrawLink, card_draw_links
from mtg_utils._analysis.links.draws import YOURS as CARDS_YOURS
from mtg_utils._analysis.links.enters import EnterLink
from mtg_utils._analysis.links.graveyard_moves import GraveyardLink
from mtg_utils._analysis.links.impact import (
    Board,
    _unrated_trigger,
    as_a_label,
    card_per_use,
    counted_links,
    impact,
    plain_kill,
    side_share,
    sum_key,
    taken_beside,
    use_value,
    weighed_outcomes,
)
from mtg_utils._analysis.links.life import LifeLink
from mtg_utils._analysis.links.mana import (
    KINDS,
    TAPPED_ENTRY,
    ManaLink,
    card_mana_links,
)
from mtg_utils._analysis.links.outcomes import never
from mtg_utils._card_ir.crosswalk.reads import (
    GIVER_CHOSEN,
    GIVER_EACH,
    GIVER_OPPONENTS,
    GIVER_TARGET,
    UNDER_OWNER,
    UNDER_YOU,
    list_field,
    pt_mod_signs,
)
from mtg_utils._card_ir.trees import trees_for

if TYPE_CHECKING:  # pragma: no cover
    from collections.abc import Sequence

    from mtg_utils._analysis.links.deaths import Share
    from mtg_utils._card_ir.crosswalk import ConceptTree

#: Whose permanent a removal link can take: an opponent's, or either side's.
_NOT_ONLY_YOURS: frozenset[str] = frozenset({"theirs", "either"})


def removes(link: DeathLink) -> bool:
    """Whether a link is removal: it can make a permanent an opponent controls
    leave the battlefield (``whose``), by an effect and not as a cost you pay
    (``role``), and the permanent does not come straight back (``back``: a
    blink returns it within the same ability). An exile that lasts until the
    card leaves (Oblivion Ring) is removal while it lasts. An exile the same
    ability returns under YOUR control (``deaths.kept_by_you``: Housemeld,
    Vindictive Triumph), or only where you controlled it (Unyielding Gatekeeper),
    does not bring an opponent's permanent back to its controller: removal (the
    coordinator's G122 (3)). A link that takes only
    tokens the card itself made (``tokens_only``) is no removal, whoever
    controls them: "destroy all tokens created with this enchantment"
    (Tombstone Stairwell; CR 607.2c) removes nothing the card did not put
    there (the owner's ruling of 2026-12-13, "own-token cleanups out")."""
    return (
        link.whose in _NOT_ONLY_YOURS
        and link.role != "cost"
        and not link.tokens_only
        and (link.back != "blink" or kept_by_you(link))
    )


def removal_links(card: dict, share: Share | None = None) -> tuple[DeathLink, ...]:
    """The card's removal links (:func:`removes`), built for ``share``
    (``deaths.card_leave_links``)."""
    return tuple(link for link in card_leave_links(card, share) if removes(link))


def sweep_links(card: dict) -> tuple[DeathLink, ...]:
    """The removal links that reach every permanent their filter names."""
    return tuple(link for link in removal_links(card) if link.reach == "all")


def is_removal(card: dict) -> bool:
    return bool(removal_links(card))


def _lands_only(link: DeathLink) -> bool:
    """Whether a link takes lands and nothing else. Land destruction is
    removal by the label, and counts toward no template row (Dan's decision,
    2026-11-28): a deck's removal and board-wipe counts are not met by taking
    lands."""
    return bool(link.types) and set(link.types) <= {"Land"}


#: Damage to a planeswalker or a battle: a removal route by the rules (CR
#: 120.3c + 704.5i, 120.3h + 704.5v), and no sure removal of one (a Shock
#: rarely finishes a planeswalker).
_DAMAGE_TO_ANOTHER_PERMANENT: frozenset[str] = frozenset({"loyalty", "defense"})

#: The permanent types the impact number counts or the rows leave out.
_COUNTED_OR_LEFT_OUT: frozenset[str] = frozenset({"Creature", "Land"})


def _takes_noncreature(link: DeathLink) -> bool:
    """Whether a link takes outright a permanent that is no creature and no
    land: the removal the number does not count yet, counted toward a row by
    the label alone (Dan's decision, 2026-11-28) until boards of other
    permanents are measured. A link that can also name a creature counts
    ("Destroy target permanent" — Vindicate; Beast Within), as one that cannot
    does (Disenchant). Damage to a planeswalker or a battle is no sure removal
    of one, and a link the read cannot type (an "it" — Kudzu's land, Animate
    Dead's sacrifice) is no evidence of a noncreature permanent. Nor is a line
    the card gives a creature that takes only what that creature wears
    (Shackles of Treachery's "Whenever this creature deals damage, destroy
    target Equipment attached to it"; the coordinator's G800): it answers an
    Equipment on the one creature borrowed, where that creature deals damage."""
    worn = link.rider == "attached" and link.delivery.startswith("granted")
    return (
        bool(set(link.types) - _COUNTED_OR_LEFT_OUT)
        and link.route not in _DAMAGE_TO_ANOTHER_PERMANENT
        and not worn
    )


def sweeps(link: DeathLink) -> bool:
    """Whether a removal link is a sweep: it reaches every permanent its
    filter names, or makes every player it names sacrifice ("each opponent
    sacrifices a creature" takes one from each)."""
    return removes(link) and (link.reach == "all" or link.each_player)


def removes_for_the_row(link: DeathLink) -> bool:
    """Whether a removal link (:func:`removes`) is one the template's rows
    count: not a planeswalker's ultimate (``ultimate``, ``reads.is_ultimate``:
    the owner's rulings of 2026-12-13, "a planeswalker's ultimate is out of
    the board-wipe row", Liliana, Death's Majesty's [-7] "Destroy all
    non-Zombie creatures", and "ultimates are out of the removal row too",
    Gideon Blackblade's [-6] "Exile target nonland permanent"). The card stays
    in the label and its removal number (``impact.impact``), and its other
    abilities count toward the rows as before (Liliana of the Veil's [-2]
    "Target player sacrifices a creature.")."""
    return removes(link) and not link.ultimate


def sweeps_for_the_row(link: DeathLink) -> bool:
    """Whether a sweep (:func:`sweeps`) is one the board-wipe row and its
    search read: a removal link the rows count (:func:`removes_for_the_row`:
    no planeswalker's ultimate). Nor a rider on one object (``rider``,
    ``reads.sweep_rider``:
    the owner's ruling of 2026-12-13, "a same-name or attached-to-it rider
    makes no board wipe"): "Destroy target artifact and all other artifacts
    with the same name as that artifact" (Echoing Ruin) and "Destroy all
    Equipment attached to that creature" (Turn to Slag) are single-target
    removal by their main effect, and "Destroy all Auras attached to Hakim"
    and "all Curses attached to you" (Witchbane Orb) take what rides on one
    permanent or player. A sweep of a population with a rider beside it ("all
    creatures and all permanents attached to creatures" — End Hostilities)
    is no rider. Nor a sweep of one creature's combat (``one_combat``: the
    owner's rulings of 2026-12-13, "a sweep of one combat's creatures is in
    the label and not served as a board wipe", and 2026-12-14, "sweeps of all
    attackers stay board wipes"; the coordinator's G149 and G156: the one
    creature the card, a target, the trigger's object or an Equipment's
    creature): "Whenever this creature becomes blocked, it deals 1 damage to
    each creature blocking it" (Battle-Scarred Goblin), "Return all creatures
    blocking or blocked by target creature to their owner's hand" (Trial //
    Error), "Whenever equipped creature becomes blocked, it deals 2 damage to
    each creature blocking it" (Trailblazer's Torch); "Exile all attacking
    creatures target player controls" (Settle the Wreckage) stays a board
    wipe. Nor a sweep of a creature type the card's own text makes
    (``own_kind``, ``reads.made_creature_types``: the owner's decision of
    2026-12-14, "Cleanup, not a board wipe"): "When this creature leaves the
    battlefield, exile all Serf tokens" beside its own Serf tokens (Sengir
    Autocrat), "exile all Nightmares" beside the Nightmare it makes (Chainer,
    Dementia Master); "Destroy all Goblins" (Tivadar's Crusade) stays one."""
    return (
        sweeps(link)
        and removes_for_the_row(link)
        and not link.rider
        and not link.one_combat
        and not link.own_kind
    )


def sweeps_for_a_row(card: dict, board: Board) -> bool:
    """Whether a card counts toward the board-wipe row on ``board``, by its
    sweeps the row reads (:func:`sweeps_for_the_row`): a sweep
    that takes outright permanents that are no creatures, and can name no
    creature (all artifacts, all enchantments), counts by the label alone
    (:func:`_takes_noncreature`); a sweep that can name a creature counts
    where one use of its ability takes the board's line (``Board.wipe_line``)
    of the opponents' creatures or more, the arms of an exclusive outcome the
    number weighs taken together (``impact.use_value``: Myrkul's Edict's d20
    rows, its edict row among them; the owner's ruling of 2026-12-04, "the
    wipe row is judged per use of the ability"). "Destroy target nonland
    permanent and all other permanents with the same name" (Maelstrom Pulse)
    is a rider, counted by neither. A card of two halves or two faces is asked for each
    by itself, as the number reads it (``faces.reads``): Exude Toxin's X is the mana
    past its own {B}{B}, never past Scavenger Regent's four.
    The links are built for the opposing side's share (``impact.side_share``:
    the row counts the opponents' creatures)."""
    from mtg_utils._analysis.links import faces

    board = as_a_label(board)
    if apart := faces.reads(card, board):
        return any(sweeps_for_a_row(one.card, one.board) for one in apart)
    share = side_share("theirs")
    leaves = card_leave_links(card, share)
    labelled = [
        link
        for link in leaves
        if sweeps_for_the_row(link) and _takes_noncreature(link) and not link.creature
    ]
    if any(not _never_there(link, board.opponents, labelled) for link in labelled):
        return True
    links = counted_links(card, share=share)
    # a trigger the board has no rate for is the card's alternative, counted
    # under its main effect (``impact.sum_by_ability``): no wipe of its own
    # where the card has another removal link (Ugin's Binding's graveyard
    # trigger)
    main = [link for link in links if removes(link) and not _unrated_trigger(link)]

    def counts(link: DeathLink) -> bool:
        if main and (_unrated_trigger(link) or link.graveyard):
            return False
        if sweeps_for_the_row(link):
            return not (board.opponents == 1 and _one_per_opponent(link))
        # a removal arm of an exclusive outcome the number weighs is part of
        # the use its sweep arms are (Myrkul's Edict's edict row beside its
        # each-opponent rows)
        return removes(link) and bool(weighed_outcomes(link))

    # judged per use of the ability (the owner's ruling of 2026-12-04, "the
    # wipe row is judged per use of the ability"): its arms weighed together
    # (``impact.use_value``) before the line is asked; an ability with no
    # weighed outcome reads its best sweep, as each sweep was read alone
    uses: dict[tuple[str, str], list[DeathLink]] = {}
    for link in links:
        if counts(link):
            uses.setdefault(sum_key(link), []).append(link)
    return any(
        round(
            use_value(
                [(card_per_use(card, link, board, "theirs"), link) for link in items],
                board,
                beside=taken_beside(card, "theirs"),
                card=card,
            ),
            2,
        )
        >= board.wipe_line
        for items in uses.values()
        if any(sweeps_for_the_row(link) for link in items)
    )


def _one_per_opponent(link: DeathLink) -> bool:
    """Whether a sweep takes one creature of each opponent ("each opponent
    sacrifices a creature"): with one opponent it is removal, no board wipe
    (Dan's decision of 2026-11-30); with more it is a wipe where it reaches
    the line."""
    return (
        link.reach != "all"
        and link.each_player
        and link.amount == 1
        and link.mode_times == 1
        and not link.amount_x
    )


def creature_removals(card: dict, board: Board) -> float:
    """How many opposing creatures a card is expected to remove over a game
    it is seen in, as the removal row and its floor in events count it: the
    best of its removal links the rows count (:func:`removes_for_the_row`,
    ``impact.impact``), so a planeswalker's ultimate adds nothing. The card's
    removal number (``impact(card, board, "theirs")``, which the need pages
    read) is not this."""
    return impact(card, as_a_label(board), "theirs", accepts=removes_for_the_row)[0]


def takes_another_permanent(
    card: dict, share: Share | None = None, opponents: int | None = None
) -> bool:
    """Whether a removal link of the card the rows count
    (:func:`removes_for_the_row`: no planeswalker's ultimate) takes outright
    a permanent that is no creature and no land (:func:`_takes_noncreature`);
    on a board of ``opponents`` opponents, in no outcome the either/or rulings
    read as never coming there (:func:`_never_there`)."""
    labelled = [
        link
        for link in removal_links(card, share)
        if removes_for_the_row(link) and _takes_noncreature(link)
    ]
    return any(not _never_there(link, opponents, labelled) for link in labelled)


def _never_there(
    link: DeathLink, opponents: int | None, labelled: Sequence[DeathLink] = ()
) -> bool:
    """Whether ``link`` sits in an outcome read as never coming on a board of
    ``opponents`` opponents (``outcomes.never``, the test the numbers'
    weighing reads: the owner's ruling G64 of 2026-12-06, "A row's label
    follows the either/or rulings where they read an outcome as never
    happening": Coercive Portal's "If carnage gets more votes, sacrifice this
    artifact and destroy all nonland permanents. If homage gets more votes or
    the vote is tied, draw a card." against one opponent, whose vote the
    controller's ties at best, and against more, who outvote it). A vote each
    of whose outcomes holds a link of the same label (``labelled``, the
    card's links the row reads by that label) removes whichever comes, so its
    links count (the coordinator's ruling G76 of 2026-12-06). With no board
    (``None``), none."""
    return opponents is not None and any(
        never(
            one,
            opponents,
            {b.arm for other in labelled for b in other.branch if b.group == one.group},
        )
        for one in link.branch
    )


def removes_for_a_row(card: dict, board: Board) -> bool:
    """Whether a card counts toward the removal row on ``board``: it takes a
    permanent that is no creature (:func:`takes_another_permanent`), or its
    impact on opposing creatures reaches the board's line
    (``Board.removal_line``: half of what a plain kill spell takes in
    Commander, Dan's decision of 2026-12-01), each by the links the rows
    count (:func:`removes_for_the_row`): a planeswalker's ultimate makes no
    card count, and the line is judged on what the card's other links take.
    A blink is no removal, and a cost you pay is none."""
    # The card's share of a plain kill spell to two places: a kill under a
    # condition another player decides is half of a plain one (0.4996 of it
    # at three mana in Commander), and the line counts it. The links are the
    # opposing side's share's (``impact.side_share``). A creature put into its owner's
    # library counts whole here (the digest's G780): what comes back costs its owner
    # the draw, so such a card is the removal it was. A size nobody counted is no "no"
    # (``impact.as_a_label``): its figure is none, and the card still removes.
    share = side_share("theirs")
    taken = impact(
        card,
        as_a_label(board),
        "theirs",
        accepts=removes_for_the_row,
        tucks_whole=True,
    )[0]
    return takes_another_permanent(card, share, board.opponents) or (
        round(taken / plain_kill(board), 2) >= board.removal_fraction
    )


def is_sweep(card: dict) -> bool:
    return bool(sweep_links(card))


def makes_you_sacrifice(link: DeathLink) -> bool:
    """Whether a link is a sacrifice outlet: a sacrifice (CR 701.21a: "its
    controller moves it from the battlefield directly to its owner's
    graveyard") of another permanent of yours, chosen from what you control
    rather than only the tokens the card made (mobilize's, encore's), and of
    something other than lands alone (a land sacrifice is
    ``land_sacrifice_makers``'). The card sacrificing only itself (``self``,
    Sakura-Tribe Elder) is its own signal; another player's sacrifice
    (``theirs``, ``either`` — Diabolic Edict, Fleshbag Marauder) is an edict.

    Membership is the strict reading of the card's own text: an activation cost
    (Viscera Seer), a spell's additional or alternative cost (Bone Splinters,
    Flare of Cultivation; CR 601.2f, 118.9), a keyword's own sacrifice
    (exploit, emerge, devour, casualty), a sacrifice a trigger forces on you
    (Lord of the Pit's upkeep), the end-step sacrifice of a creature it lends
    you (Slave of Bolas), and a sacrifice in an ability the card hands out
    (Goldspan Dragon's Treasures) are all in. How much one matters is the
    impact number's question."""
    return (
        link.route == "sacrifice"
        and (link.whose == "yours" or link.lent)
        and not link.tokens_only
        and bool(link.types)
        and not _lands_only(link)
    )


def outlet_links(tree: ConceptTree) -> tuple[DeathLink, ...]:
    """One tree's sacrifice-outlet links (:func:`makes_you_sacrifice`) — the
    read the ``sacrifice_outlets`` lane emits on."""
    return tuple(link for link in leave_links(tree) if makes_you_sacrifice(link))


def card_outlet_links(card: dict) -> tuple[DeathLink, ...]:
    """The card's sacrifice-outlet links over every face
    (:func:`makes_you_sacrifice`)."""
    return tuple(link for link in card_leave_links(card) if makes_you_sacrifice(link))


def is_sacrifice_outlet(card: dict) -> bool:
    return bool(card_outlet_links(card))


#: Who can get what a mana link makes for it to count as the card's
#: controller's: you, every player (you among them — Mana Flare), or a player
#: the card picks or the controller of an object it names, who can be you
#: (Prismari Command's "target player creates a Treasure"; Wild Growth's
#: enchanted land). Only another player's (a gift of a Treasure, Generous
#: Plunderer's second Treasure) is not.
_CAN_BE_YOURS: frozenset[str] = frozenset({"yours", "each", "either"})


#: The mana family's kinds that make mana or a land available: every kind but a
#: land's own tapped entry (``mana.TAPPED_ENTRY``), which makes none (it is the
#: mana a tapped land drop costs, read by the mana number alone).
MANA_KINDS: frozenset[str] = frozenset(KINDS) - {TAPPED_ENTRY}


def makes_mana(link: ManaLink) -> bool:
    """Whether a mana link is in the mana family's label (Dan's definition,
    2026-11-28): the card's own text can put mana into its controller's pool
    (CR 106.3: a spell or ability "instructs a player to add that mana"), a
    token that does (a Treasure, CR 111.10a), a land onto its battlefield (CR
    305.4: a put is not a land play), or an extra land play beyond the one a
    turn (CR 305.2). Membership asks only whether it can: a filter that adds
    no more than it asks (Prophetic Prism, ``net`` 0), firebending's mana that
    lasts until end of combat (``lasts``), restricted mana and a land's own
    mana are all in, and the conditions a template row puts on them are that
    row's (net mana, main-phase mana, lands in the land row)."""
    return link.kind in MANA_KINDS and link.whose in _CAN_BE_YOURS


def ramp_links(card: dict) -> tuple[ManaLink, ...]:
    """The card's links in the mana family's label (:func:`makes_mana`)."""
    return tuple(link for link in card_mana_links(card) if makes_mana(link))


#: The routes that put a card at a player's disposal.
_GAINING_ROUTES: frozenset[str] = frozenset({"draw", "to_hand", "play", "token"})


def gains_cards(link: DrawLink) -> bool:
    """Whether a card link is in the card family's gaining label: by it the
    card's controller gains, or freely picks the player who gains, at least
    one card to hand or to play — a draw (CR 121.1), a move to hand (CR 121.5:
    a tutor, a dig, a graveyard return, an explore's land), a play from
    outside the hand (CR 601.3), or a token whose own ability draws or
    explores (a Clue, CR 111.10f; a Blood, 111.10g; a Map, 111.10s). The
    owner's decision of 2026-12-01: this is the sense a row counts ("yours
    only", ruling 2). A consolation for the controller of a permanent the
    same ability removes is not in it (:func:`gains_cards_by_own_target`).
    Membership asks only whether it can: a loot that discards as many as it
    draws, a cycling card, an impulse that lasts one turn, a counted or X
    amount, and an optional or conditional one are all in; what each is
    worth is the number's. An amount the parse says is none (a fixed 0) is
    out."""
    return (
        link.route in _GAINING_ROUTES
        and link.whose in CARDS_YOURS
        and (link.amount is None or link.amount > 0)
    )


def gains_cards_by_own_target(link: DrawLink) -> bool:
    """Whether a card link gains you cards only when you make the object it
    refers to your own: the player who gains is the controller or owner of an
    object the ability names (``whose: controller_of``), and that object can
    be yours (``target_side`` ``any`` or ``yours``) — a permanent the ability
    removes (Get Lost's Maps, Oblation's two cards; ``compensates``), your own
    damage source (Swans of Bryn Argoll), cards from your own graveyard
    (Lodestone Bauble). The owner's decision of 2026-12-01: kept apart from
    :func:`gains_cards`, which a row counts, so a deck that wants the tokens,
    or wants to remove its own permanent (its commander under Witness
    Protection), can still find the card. One whose object can only be an
    opponent's (King Solomon's Frogs, Deadly Cover-Up) is in neither."""
    return (
        link.route in _GAINING_ROUTES
        and link.whose == "controller_of"
        and link.target_side in ("any", "yours")
        and (link.amount is None or link.amount > 0)
    )


def own_target_gain_links(card: dict) -> tuple[DrawLink, ...]:
    """The card's links in :func:`gains_cards_by_own_target`."""
    return tuple(
        link for link in card_draw_links(card) if gains_cards_by_own_target(link)
    )


def gain_links(card: dict) -> tuple[DrawLink, ...]:
    """The card's links in the gaining label (:func:`gains_cards`), but the land a
    land returns to the hand (Arid Archway): a card the number counts, no draw a row
    or a lane asks for."""
    return tuple(
        link
        for link in card_draw_links(card)
        if gains_cards(link) and link.from_zone != BATTLEFIELD
    )


def selects_cards(link: DrawLink) -> bool:
    """Whether a card link is in the card family's selecting label (unchanged
    by the owner's decision of 2026-12-01): by it the
    card's controller can choose among cards with none gained — scry (CR
    701.22a), surveil (701.25a), look at and reorder (701.20e), clash
    (701.30a), a tutor to the top of the library or a card put on top (401.4).
    A draw that also filters (Brainstorm, a loot) is a gaining link that says
    how many cards it filters (``DrawLink.filters``), not a selecting one."""
    return link.route == "select" and link.whose in CARDS_YOURS


def select_links(card: dict) -> tuple[DrawLink, ...]:
    """The card's links in the selecting label (:func:`selects_cards`)."""
    return tuple(link for link in card_draw_links(card) if selects_cards(link))


#: Whose life a drain can take: only other players' ("each opponent", "target
#: opponent"), a player the card's controller picks ("target player", "any
#: target"), every player (Pestilence).
_DRAINED: frozenset[str] = frozenset({"theirs", "chosen", "each"})
#: Whose life gain is the card's controller's, or one they can make theirs:
#: the card family's sense of "yours" (``draws.YOURS``).
_GAINED: frozenset[str] = frozenset({"yours", "each", "chosen"})


def drains(link: LifeLink) -> bool:
    """Whether a life link is in the life family's draining label: by an
    effect, not a cost, an opponent, or any player the card's controller
    picks, loses life (CR 119.3) or is dealt damage (CR 120.3a). "Any target"
    is in (CR 115.4: it can name a player); a loss of the controller of an
    object the ability names is in only where that object can only be an
    opponent's (``LifeLink.target_side``: the coordinator's G163 on the
    amendment's odd offer 1), and of a player the parse gives no side is kept
    as a fact, out of it. An amount the parse says is none is out."""
    return (
        link.route in ("lose", "damage")
        and (
            link.whose in _DRAINED
            or (link.whose == "controller_of" and link.target_side == "opponents")
        )
        and (link.amount is None or link.amount > 0)
    )


def gains_life(link: LifeLink) -> bool:
    """Whether a life link is in the life family's gaining label: the card's
    controller gains life (CR 119.3), or freely picks the player who does,
    by an effect or a keyword (lifelink, CR 702.15b). An amount the parse
    says is none is out."""
    return (
        link.route == "gain"
        and link.whose in _GAINED
        and (link.amount is None or link.amount > 0)
    )


#: Whose spell or ability a counter can take that another player controls:
#: only another player's, or anyone's (a target spell can be an opponent's: the
#: coordinator's G176, "its controller aims it").
_COUNTERED_THEIRS: frozenset[str] = frozenset({"theirs", "any"})

#: Where a countered spell goes and comes back from: its owner's hand or
#: library, or suspended (CR 614.1a: "instead" replaces 701.6a's graveyard).
_COMES_BACK: frozenset[str] = frozenset(
    {"hand", "library_top", "library_bottom", "suspended"}
)

#: The keyword deliveries of ward's own counter (CR 702.21a).
_KEYWORD_DELIVERIES: frozenset[str] = frozenset({"keyword", "granted:keyword"})


def counters_a_spell(link: CounteringLink) -> bool:
    """Whether a counter link is in the counter family's spell label: by an
    effect (CR 701.6a: every counter is one), it can counter a spell another
    player controls (``what`` names a spell; ``whose`` theirs or any), as
    interaction: not a trigger on something becoming a target, nor ward
    (``targeting``: protection by countering, :func:`counters_what_targets`;
    the coordinator's G176). A counter of the card's own spell (a drawback:
    "If a player does, counter this spell") or only of your own is out, as is a
    counter the tree names nothing on the stack for."""
    return (
        "spell" in link.what and link.whose in _COUNTERED_THEIRS and not link.targeting
    )


def counters_hard(link: CounteringLink) -> bool:
    """Whether a counter link counters another player's spell outright and
    for good: in :func:`counters_a_spell`, with no "unless" (CR 118.12a: its
    controller's payment stops it), no card type or other narrowing the
    spell must meet, on the whole target or on any arm of it that names a
    spell (``arms``: Tale's End's legendary spell), no condition of its own
    (the terms record's ``conditional``), and a destination the spell does
    not come back from (no hand, library or suspension: Remand, Memory Lapse,
    Delay; the coordinator's G176)."""
    return (
        counters_a_spell(link)
        and not link.unless_cost
        and not link.types
        and not link.narrowed
        and all(not a.types and not a.narrowed for a in link.arms if "spell" in a.what)
        and not link.conditional
        and link.destination not in _COMES_BACK
    )


def counters_an_ability(link: CounteringLink) -> bool:
    """Whether a counter link can counter an activated or triggered ability
    another player controls (CR 113.9: only an effect that "specifically
    counter[s] abilities" can), as interaction: not a trigger on something
    becoming a target, nor ward (:func:`counters_what_targets`)."""
    return (
        bool({"activated", "triggered"} & set(link.what))
        and link.whose in _COUNTERED_THEIRS
        and not link.targeting
    )


def counters_what_targets(link: CounteringLink) -> bool:
    """Whether a counter link protects by countering: a printed trigger on a
    permanent or player of yours becoming the target of a spell or ability
    (``targeting``: Frost Titan, Kira, Great Glass-Spinner, Amulet of
    Safekeeping), countering it. Ward's own counter (``keyword``,
    ``granted:keyword``) is in no view (the coordinator's G176)."""
    return bool(link.targeting) and link.delivery not in _KEYWORD_DELIVERIES


def reanimates(link: EnterLink) -> bool:
    """Whether an enter link is in the enters family's reanimation label: a card
    other than this one, from a graveyard (yours or another player's), onto the
    battlefield under your control (CR 110.2a)."""
    return (
        "graveyard" in link.from_zone.split("+")
        and link.under == "you"
        and not link.itself
    )


def returns_itself(link: EnterLink) -> bool:
    """Whether an enter link puts the card itself back onto the battlefield from
    a graveyard or exile (a new object, CR 400.7: Bloodghast, Reassembling
    Skeleton), under your control: never one another player returns under theirs
    (Traveling Plague, CR 110.2a)."""
    return (
        link.itself
        and link.under == "you"
        and bool({"graveyard", "exile"} & set(link.from_zone.split("+")))
    )


def cheats_in(link: EnterLink) -> bool:
    """Whether an enter link puts a card other than this one from your hand onto
    the battlefield under your control without casting it (CR 601.2: Ghalta,
    Stampede Tyrant; Sneak Attack). A put from your library is
    :func:`puts_from_library` (the coordinator's G179)."""
    return (
        "hand" in link.from_zone.split("+")
        and link.zone_whose == "yours"
        and link.under == "you"
        and not link.itself
    )


def puts_from_library(link: EnterLink) -> bool:
    """Whether an enter link puts a card other than this one from your library
    onto the battlefield under your control, by a search, a dig or a reveal
    (Natural Order, Collected Company, Birthing Pod): it needs no card in hand
    (the coordinator's G179: a view of its own)."""
    return (
        "library" in link.from_zone.split("+")
        and link.zone_whose == "yours"
        and link.under == "you"
        and not link.itself
    )


def puts_their_own(link: EnterLink) -> bool:
    """Whether an enter link has another player put a card from their own hand or
    library onto the battlefield (Divine Gambit, Hunted Wumpus): theirs, under their
    control (CR 110.2a), a cost of yours (digest G743 (10)). No view of yours reads
    it."""
    return (
        link.under == "other"
        and link.zone_whose == "theirs"
        and link.from_zone in ("hand", "library")
        and not link.itself
    )


def each_player_puts(link: EnterLink) -> bool:
    """Whether an enter link has each player put cards onto the battlefield
    under their own control (``under`` ``each``: Living Death, Exhume, Show and
    Tell; CR 110.2a): you among them (the coordinator's G179: a view of its own, not
    :func:`reanimates`)."""
    return link.under == "each"


def returns_its_exile(link: EnterLink) -> bool:
    """Whether an enter link puts onto the battlefield under your control the
    cards the card's own exile took (``named_by`` ``linked``: CR 607.2a, and for
    a replacement's exile 607.2b and 614.14: Gisa, Glorious Resurrector; The
    Darkness Crystal; Underworld Sentinel). Their own view: the cards never
    reach a graveyard (the replacement exiles them instead, CR 614.1a), so they
    are no reanimation by :func:`reanimates`' zone."""
    return link.named_by == "linked" and link.under == "you"


def begins_in_play(link: EnterLink) -> bool:
    """Whether the card may begin the game on the battlefield (CR 103.6a: a
    leyline)."""
    return link.delivery == "begin_game"


#: Whose graveyard a link can take an opponent's cards from: an opponent's, a
#: player its controller picks, any graveyard, each player's, all of them.
_REACHES_THEIRS: frozenset[str] = frozenset(
    {"theirs", "target_player", "any", "each", "all"}
)


def hates_graveyards(link: GraveyardLink) -> bool:
    """Whether a graveyard link can remove an opponent's graveyard cards, by an
    effect (every link is one: a cost is the record's payment, no link): cards
    moved out of a graveyard an opponent's can be, or kept from one by a
    replacement (CR 614.6: Rest in Peace, Leyline of the Void); not another
    player's own price (``their_own_cost``: Web of Inertia)."""
    return link.zone_whose in _REACHES_THEIRS and not link.their_own_cost


def exiles_own_graveyard(link: GraveyardLink) -> bool:
    """Whether a graveyard link exiles cards from your own graveyard by an effect
    (Mizzix's Mastery, Necropotence's discarded card)."""
    return link.event == "leaves" and link.to == "exile" and link.zone_whose == "yours"


def refills_library(link: GraveyardLink) -> bool:
    """Whether a graveyard link can put your own graveyard's cards back into your
    library (``may_refill_yours``: Gaea's Blessing, Feldon's Cane, Emrakul, the
    Aeons Torn's shuffle)."""
    return link.event == "leaves" and link.may_refill_yours


#: What a cost link changes for spells or abilities other than the card's own.
_OTHERS: tuple[str, ...] = ("spells", "abilities", "ability:", "action:")

#: The directions that make a cost higher.
_RAISES: tuple[str, ...] = ("raise", "minimum")


def reduces_your_costs(link: CostLink) -> bool:
    """Whether a cost link lowers what your OTHER spells or abilities cost, yours
    alone, by a static while the card is out or an effect that can repeat (Ruby
    Medallion, Goblin Electromancer, Training Grounds; Hardened Berserker's
    attack). A change to every player's alike is :func:`reduces_everyones_costs`
    (the coordinator's G184)."""
    return (
        link.direction == "reduce"
        and link.whose == "yours"
        and link.what.startswith(_OTHERS)
        and (link.delivery == "static" or link.repeatable)
    )


def reduces_everyones_costs(link: CostLink) -> bool:
    """Whether a cost link lowers what every player's spells or abilities cost
    alike (``symmetric``: Helm of Awakening, Arcane Melee, Heartstone)."""
    return (
        link.direction == "reduce" and link.symmetric and link.what.startswith(_OTHERS)
    )


def discounts_itself(link: CostLink) -> bool:
    """Whether a cost link lowers the card's own spell or its own ability's
    activation (Blasphemous Act, affinity, undaunted, offering, emerge;
    Boseiju's channel)."""
    return link.direction == "reduce" and link.what in ("itself", "its_ability")


def taxes_opponents(link: CostLink) -> bool:
    """Whether a cost link raises what an opponent's spells or abilities cost, or
    sets a floor on them: theirs alone, every player's (Aura of Silence; Thalia,
    Guardian of Thraben; Trinisphere), or a casting permission's spells where the
    permitted player is an opponent (Elite Spellbinder; the coordinator's
    G184)."""
    return link.direction in _RAISES and (
        link.whose in ("theirs", "each")
        or (link.whose == "permitted" and link.permitted_side == "theirs")
    )


def taxes_you(link: CostLink) -> bool:
    """Whether a cost link raises what your own OTHER spells or abilities cost, a
    drawback (the Leeches; the coordinator's G184). A raise of the card's own
    spell (strive) is no tax on your other spells."""
    return (
        link.direction in _RAISES
        and link.whose == "yours"
        and link.what.startswith(_OTHERS)
    )


def pays_instead(link: CostLink) -> bool:
    """Whether a cost link lets part of a spell's total cost be paid by tapping or
    exiling things rather than mana (convoke, delve, improvise)."""
    return link.direction == "pay_instead"


def pays_off_your_sacrifice(wait: DeathWait) -> bool:
    """Whether a wait is a sacrifice payoff: it waits for a sacrifice, and one
    of yours can set it off (``yours``, ``self``, or any player's — Mayhem
    Devil). A trigger watching only an opponent's sacrifice (Malik, Grim
    Manipulator) rewards your edicts instead."""
    return wait.event in SACRIFICE_EVENTS and wait.whose != "theirs"


def sacrifice_payoff_waits(tree: ConceptTree) -> tuple[DeathWait, ...]:
    """One tree's sacrifice-payoff waits (:func:`pays_off_your_sacrifice`) — the
    read the ``sacrifice_payoffs`` lane emits on."""
    return tuple(wait for wait in death_waits(tree) if pays_off_your_sacrifice(wait))


def gives_up(link: DeathLink) -> bool:
    """Whether a link makes a player other than its controller, or each
    player, give up a permanent of their own that they pick or that the text
    names only by what it is (``DeathLink.giver``, ``reads.edict_giver``: CR
    701.21a, "A player can't sacrifice ... something that's a permanent they
    don't control"; CR 608.2d, the choices an effect offers are announced
    "while applying the effect"): by an effect and not a cost (``role``), and
    the permanent does not come straight back (``back``: a blink). A
    sacrifice, an exile, a return to hand or a tuck alike ("Target opponent
    exiles a creature they control" — Strategic Betrayal; "Each player
    returns a creature they control to its owner's hand" — Curfew). The
    permanent is not targeted (the player may be), so its hexproof does not
    stop it (CR 702.11b).

    Membership is the strict reading of the card's own text (Dan's decision of
    2026-11-28): a sacrifice the player may decline for a penalty, or that any
    player may make, is in ("each opponent may sacrifice a permanent of their
    choice ... For each opponent who doesn't" — Braids, Arisen Nightmare;
    "any player may sacrifice a land" — Argothian Wurm; the owner's decision
    of 2026-12-11, as "unless they pay" already is, CR 118.12a); how much one
    matters is the number's question."""
    return bool(link.giver) and link.role != "cost" and link.back != "blink"


def edicts(link: DeathLink) -> bool:
    """Whether a link is an edict: it gives up a permanent (:func:`gives_up`)
    by putting it into its owner's graveyard, a sacrifice (CR 701.21a: "its
    controller moves it from the battlefield directly to its owner's
    graveyard"). A forced exile, return to hand or tuck gives a permanent up
    and is no edict (the owner's decision of 2026-12-11: the
    ``edict_makers`` key is a forced sacrifice only). Every such link is
    removal (:func:`removes`), and an each-player one a sweep
    (:func:`sweeps`)."""
    return gives_up(link) and link.to == "graveyard"


def given_up_links(tree: ConceptTree) -> tuple[DeathLink, ...]:
    """One tree's links in :func:`gives_up`."""
    return tuple(link for link in leave_links(tree) if gives_up(link))


def card_given_up_links(card: dict) -> tuple[DeathLink, ...]:
    """The card's links in :func:`gives_up`, over every face."""
    return tuple(link for link in card_leave_links(card) if gives_up(link))


def edict_links(tree: ConceptTree) -> tuple[DeathLink, ...]:
    """One tree's edict links (:func:`edicts`) — the read the ``edict_makers``
    lane emits on (:func:`edict_idents`)."""
    return tuple(link for link in leave_links(tree) if edicts(link))


def card_edict_links(card: dict) -> tuple[DeathLink, ...]:
    """The card's edict links over every face (:func:`edicts`)."""
    return tuple(link for link in card_leave_links(card) if edicts(link))


#: A nontoken creature of yours dying (CR 700.4: "is put into a graveyard from
#: the battlefield"): the wait an edict has to feed to put a creature card into
#: your graveyard. Nontoken, as a token is no card (CR 108.2, 111.1).
_YOUR_CREATURE_CARD_DIES = DeathWait(
    "", "dies", "yours", another=False, types=("Creature",), tokens=False
)


def edicts_your_creature_card(link: DeathLink) -> bool:
    """Whether an edict (:func:`edicts`) can put a creature card of yours into
    your graveyard: the death family's own test (``deaths.feeds``) for a
    nontoken creature of yours dying. A sacrificed permanent goes to its
    owner's graveyard (CR 701.21a), so the permanent has to be one you can be
    made to give up (``whose`` yours or either: each player, or a targeted or
    chosen player who may be you, so "Target player sacrifices a creature"
    stays, aimable at yourself), it has to be able to be a creature (the
    link's ``creature`` fact: an edict of lands alone, or of artifacts or
    enchantments alone, reads none, ``reads.filter_can_name_creature`` over
    ``NONCREATURE_CORE_TYPES``; an artifact creature can be the artifact given
    up, CR 300.2, which the links do not read), and not only a token the card
    made. An edict only other players make (each opponent, a target opponent)
    fills their graveyards, not yours."""
    return edicts(link) and feeds(link, _YOUR_CREATURE_CARD_DIES)


def _your_card_sacrificed(types: tuple[str, ...]) -> DeathWait:
    """A nontoken permanent of yours of ``types`` sacrificed: the wait an
    edict has to feed to put a card of those types into your graveyard (CR
    701.21a, 404.1: a sacrificed permanent goes to its owner's graveyard).
    ``deaths.feeds`` asks of the link a sacrifice to the graveyard, a type
    ``deaths._types_meet`` finds among ``types``, not only tokens the card
    made, and ``whose`` yours or either."""
    return DeathWait(
        "", "sacrificed", "yours", another=False, types=types, tokens=False
    )


def edicts_your_card(link: DeathLink, types: Collection[str]) -> bool:
    """Whether an edict (:func:`edicts`) can put a card of yours of one of
    ``types`` (a graveyard-fill need's own card types: Ayara, Furnace Queen's
    "artifact or creature card") into your graveyard: a creature by
    :func:`edicts_your_creature_card` (the death family's ``creature`` test,
    so a need for creature cards alone reads exactly that), any other type by
    a sacrifice of a permanent of yours of that type (``deaths.feeds`` for
    :func:`_your_card_sacrificed`: "Target player sacrifices an enchantment"
    feeds a need that names enchantment cards, and no creature-only one)."""
    if "Creature" in types and edicts_your_creature_card(link):
        return True
    others = tuple(sorted(t for t in types if t != "Creature"))
    return bool(others) and edicts(link) and feeds(link, _your_card_sacrificed(others))


def card_own_edict_links(card: dict, types: Collection[str]) -> tuple[DeathLink, ...]:
    """The card's links in :func:`edicts_your_card` for ``types``, over every
    face, built on the controller's own share (``impact.side_share``: the
    permanent given up is yours)."""
    return tuple(
        link
        for link in card_leave_links(card, side_share("yours"))
        if edicts_your_card(link, types)
    )


#: The ``edict_makers`` scope of an edict link's giver: ``each`` where every
#: player, you among them, gives one up; ``opponents`` where another player
#: does, each opponent, a targeted player or one the controller picks.
_EDICT_SCOPES: dict[str, str] = {
    GIVER_EACH: "each",
    GIVER_OPPONENTS: "opponents",
    GIVER_TARGET: "opponents",
    GIVER_CHOSEN: "opponents",
}


def edict_idents(links: Sequence[DeathLink]) -> frozenset[tuple[str, str]]:
    """The ``edict_makers`` (scope, subject) pairs a card's edict links emit:
    the scope of each link's giver (:data:`_EDICT_SCOPES`), and the subject
    ``target`` where the player is one the ability targets (``opponents``:
    "Target player sacrifices a creature" — Diabolic Edict; CR 700.13: a
    spell or ability that targets an opponent commits a crime)."""
    out: set[tuple[str, str]] = set()
    for link in links:
        if not edicts(link):
            continue
        out.add((_EDICT_SCOPES[link.giver], ""))
        if link.giver == GIVER_TARGET:
            out.add(("opponents", "target"))
    return frozenset(out)


# The removal labels: one view per key the label replaces (ADR-0070, "the
# removal labels: two facts and a view per key"), each :func:`removes` and one
# condition on the link's facts. A key's lane is a thin emitter over its view
# once its slice lands (ADR-0070, "the removal lanes become labels, part one":
# ``exile_until_leaves``, ``exile_removal``, ``fight_makers``; "part two": the
# ``land_destruction`` subjects and ``bounce_tempo``); the other keys' lanes are
# still hand-written. One link is in at most one of :func:`removes_one`,
# :func:`exiles_one`, :func:`bounces`, :func:`fights` and :func:`shrinks`; an
# O-Ring exile of one permanent is also :func:`exiles_until_it_leaves`, and any
# of them that names a land is also land destruction (:func:`land_removal_kind`).
# A card holds every view one of its links is in.

#: The routes by which the ``removal`` key takes one permanent outright:
#: destroy (CR 701.8a), lethal damage (CR 704.5g) and damage to a battle (CR
#: 120.3h + 704.5v). Damage to a planeswalker (``loyalty``, CR 120.3c +
#: 704.5i) is not among them: damage that can only remove a planeswalker is
#: out of the key (the owner's decision of 2026-12-12), and damage that can
#: also remove a creature has a ``damage`` link of its own instruction.
_ONE_KILL_ROUTES: frozenset[str] = frozenset({"destroy", "damage", "defense"})


def _tucks(link: DeathLink) -> bool:
    """A move into its owner's library (a tuck: "Put target creature on the
    bottom of its owner's library" — Condemn)."""
    return link.route == "move" and link.to == "library"


def _hands_out_toughness(link: DeathLink) -> bool:
    """A toughness change an effect hands out as a static of its own (phase's
    ``GenericEffect``: "Target creature gets +3/-3 and loses all creature types
    until end of turn" — Nameless Inversion), not phase's ``Pump``, a -1/-1
    counter, a switch of power and toughness or a static of the card's own: the
    ``removal`` key's share of the shrink route (CR 704.5f), the rest the
    ``removal`` preset's ``toughness_debuff`` (:func:`shrinks`)."""
    return link.route == "shrink" and link.verb == "GenericEffect"


def _sacrifices_its_target(link: DeathLink) -> bool:
    """A sacrifice of the permanent the ability targets, which its controller
    must make ("Target creature's controller sacrifices it" — Sarkhan the Mad's
    [-2], Mercy Killing; CR 701.21a: a player sacrifices only a permanent they
    control): the permanent is a target (``targeted``), not one the sacrificing
    player picks (no ``giver``: "Target player sacrifices a creature" — Diabolic
    Edict — and "That player sacrifices one of them of their choice" —
    Incriminate — are the edict key's), and they cannot decline it
    (``certain``: "Its controller may sacrifice it" — Star Athlete — is their
    choice). The coordinator's G125 (4): such a sacrifice is removal of that
    permanent by strict membership."""
    return (
        link.route == "sacrifice" and link.targeted and not link.giver and link.certain
    )


def removes_one(link: DeathLink) -> bool:
    """The ``removal`` key's view: removal (:func:`removes`) of one permanent
    (``reach`` one), not of lands alone (land destruction has its own key,
    :func:`land_removal_kind`), by destroying it, damage to a creature or a
    battle (:data:`_ONE_KILL_ROUTES`), a tuck (:func:`_tucks`), a toughness
    change an effect hands out (:func:`_hands_out_toughness`) or a sacrifice
    of a target its controller must make (:func:`_sacrifices_its_target`), and
    not made by a planeswalker's ultimate (``ultimate``: the coordinator's G118,
    as Commander Brackets' mass land denial reads it). Damage that can only
    remove a planeswalker is out ("deals 1 damage to the player or
    planeswalker it's attacking" — Hellrider; the owner's decision of
    2026-12-12); an untargeted kill is in ("Whenever this creature deals
    combat damage to a creature, destroy that creature at end of combat" —
    Ohran Viper; the owner's decision of 2026-12-12). A kill of the creatures
    in ONE creature's combat (``one_combat``) is in whatever its reach: such a
    sweep is removal by the label and no board wipe (the owner's boundary (3)
    of 2026-12-13, :func:`sweeps_for_the_row`), and combat-tied kills are in
    the key (the owner's decision of 2026-12-12): "Destroy all creatures
    blocking or blocked by it" (Abu Ja'far), "Destroy all creatures that were
    blocked by that creature this turn" (Glyph of Doom). The creatures it
    removes are not its targets (CR 115.10a), so it gives no ``target``
    subject (:func:`removes_a_target`).

    Against :func:`removes`: no exile, return to hand, fight, sacrifice a
    player picks or may decline, other sweep, other shrink, land-only link or
    ultimate."""
    return (
        removes(link)
        and (link.reach == "one" or link.one_combat)
        and not _lands_only(link)
        and not link.ultimate
        and (
            kills_one_by_its_route(link)
            or _tucks(link)
            or _hands_out_toughness(link)
            or _sacrifices_its_target(link)
        )
    )


def kills_one_by_its_route(link: DeathLink) -> bool:
    """Whether a link's route takes one permanent outright as the ``removal``
    key counts it (:data:`_ONE_KILL_ROUTES`: destroying it, lethal damage,
    damage to a battle). Damage to a planeswalker (``loyalty``) is not such a
    route: damage that can only remove a planeswalker is out of the key (the
    owner's decision of 2026-12-12, :func:`removes_one`) and is no answer of
    the interaction job read (the coordinator's G140 (2),
    ``job_quality.removal``), while damage that can also remove a creature has
    a ``damage`` link of its own instruction."""
    return link.route in _ONE_KILL_ROUTES


def removes_its_aura_target(tree: ConceptTree, link: DeathLink) -> bool:
    """Whether ``link`` removes the object the card's own Aura spell targets as
    it is cast: the card has a printed enchant ability
    (``tree.card_enchant_filter``, CR 303.4a: "An Aura spell requires a target,
    which is defined by its enchant ability") and the link takes the object the
    card is attached to (``on_host``: Paroxysm's "destroy that creature"). CR
    115.1b: "Aura spells are always targeted ... An Aura permanent doesn't
    target anything; only the spell is targeted", so the link itself is not
    ``targeted``; the ``removal`` key's ``target`` subject reads it as the
    removal of a target (the coordinator's G132 (1)). Equipment and a card that
    only makes or becomes an Aura have no enchant ability of their own."""
    return tree.card_enchant_filter is not None and link.on_host


def removes_a_target(tree: ConceptTree, link: DeathLink) -> bool:
    """Whether ``link`` removes a target: the permanent is a target its
    controller chose (``targeted``: CR 115.1, 115.10a) or the object the card's
    own Aura spell targets (:func:`removes_its_aura_target`, CR 115.1b). The
    count of removal with no measured board reads removal that targets (the
    owner's decision of 2026-12-14, "targeted removal only"): the ``removal``
    key's ``target`` subject and the ``removal`` preset's toughness arm."""
    return link.targeted or removes_its_aura_target(tree, link)


def _picked(
    link: DeathLink, *, auras: Collection[str], shots: Collection[tuple]
) -> bool:
    """Whether a link that can take a permanent of either side takes the one its
    controller picks: a target (``targeted``, CR 115.1); the permanent an Aura is on
    (``on_host`` on a face of ``auras``), which its spell targeted (CR 115.1b: "Aura
    spells are always targeted"), whatever enchant ability the record holds; a
    permanent, or every one, of a player they pick (``giver`` target or chosen: "target
    player sacrifices a creature"; ``one_player``: "creatures target player controls get
    -1/-1"); or what the same instruction does to a target it already has (``shots``:
    "it deals 5 damage to it instead"; "and all other creatures with the same name",
    ``rider``)."""
    return (
        link.targeted
        or (link.on_host and link.card in auras)
        or link.giver in (GIVER_TARGET, GIVER_CHOSEN)
        or link.one_player
        or (
            not link.giver
            and (link.reach == "one" or bool(link.rider))
            and (link.ability, link.option) in shots
        )
    )


def _dies_of_its_deed(link: DeathLink) -> bool:
    """Whether the instruction takes, as it resolves, a target that can
    only be a creature of yours and cannot be picked to live: it is SACRIFICED ("Then
    sacrifice it"), dealt damage equal to its own power (``to_itself``) or exiled for
    good ("Exile target creature you control", no return). You pick which, and one goes
    with every use. A small fixed damage or -1/-1 counters you aim at one that lives. A
    creature gained for the turn goes later (``delayed``) and was never yours to
    lose."""
    if not (link.targeted and link.whose == "yours") or link.delivery == "delayed":
        return False
    if link.to == "exile":
        # one its owner may cast again (airbend) is not gone for good
        return link.route == "move" and not (link.returns or link.back or link.recast)
    return link.to == "graveyard" and (link.route == "sacrifice" or link.to_itself)


def _use(link: DeathLink) -> tuple[str, int, object]:
    """The one instruction list a link is an instruction of."""
    return (link.ability, link.unit_index, link.option)


def _uses_it_anyway(link: DeathLink) -> bool:
    """Whether the instruction comes with the card's own use: not an ability nobody has
    to use, and not one mode of a modal spell you can pass over for another."""
    return link.delivery != "activated" and own_choice(link.option) is None


def _need_not(link: DeathLink, *, buys: Collection[tuple] = ()) -> bool:
    """Whether its controller can do without giving up the permanent of theirs a link
    takes: a target they pick, but one that dies of what it does
    (:func:`_dies_of_its_deed`), unless it is an ability nobody has to use, or a mode
    you can pass over, that takes nothing of an opponent's (:func:`_uses_it_anyway`;
    ``buys``: the uses that do, :func:`_use`; with one you use it for that, and yours
    goes); an option, or a cost with another way
    (``avoidable``); a copy of a legendary creature they chose to copy (``route``
    legend, CR 704.5j; a copy of the card itself carries no ``narrowed``);
    a pump of the card's own they
    stop short of its toughness ("{U}: This creature gets +1/-1", CR 704.5f).

    None of these where an "if you do" or "when you do" of the same ability waits on
    the instruction (``paid_on_resolution``, CR 118.12, 603.12): it is paid as the
    ability resolves, and the payoff it buys is counted. Nor for exploit: it means
    "you may sacrifice a creature" (CR 702.110a), and its payoff comes only where the
    creature "exploits a creature", that is where you did (CR 702.110b). Nor where the
    card gives ITSELF up, aimed at nothing, as what follows an option that does a thing
    of its own (``follows_option``): the numbers count the option taken, and it brings
    the loss as often."""
    if link.paid_on_resolution or link.verb == "Exploit":
        return False
    if link.whose == "self" and link.follows_option and not link.targeted:
        return False
    if (
        _dies_of_its_deed(link)
        and not link.avoidable
        and (_uses_it_anyway(link) or _use(link) in buys)
    ):
        return False
    return (
        link.targeted
        or link.avoidable
        or (link.route == "legend" and bool(link.narrowed))
        or (
            link.verb == "Pump"
            and link.whose == "self"
            and link.delivery == "activated"
        )
    )


def taken_from_you(card: dict) -> Callable[[DeathLink], bool]:
    """Which of ``card``'s leave links take a permanent of yours WHATEVER YOU CHOOSE, in
    a use the numbers count: a LOSS. The others take one only where you aim it at your
    own or choose to give it up ("a loss you choose is not a loss": ADR-0070's amendment
    of 2026-12-21, by decision 129). The one place it is read.

    * A link on either side's permanents (``whose`` either) is a loss where nobody picks
      whose (:func:`_picked`): a sweep, an edict on each player. Such an effect takes
      yours with theirs, so an option to use it ("if it was kicked, each player
      sacrifices a creature") makes it no less a loss.
    * A link on your own (``whose`` yours or self) is a loss where you cannot do without
      it (:func:`_need_not`): what a use pays, the cost of an activation and an option
      an "if you do" or "when you do" waits on among them
      ("{1}, Sacrifice this creature: Destroy target artifact"), and what it does
      unasked ("sacrifice another creature")."""
    auras = {t.name for t in trees_for(dict(card)) if "Aura" in t.card_subtypes}
    shots = {
        (link.ability, link.option)
        for link in card_leave_links(card, side_share("yours"))
        if link.targeted and link.reach == "one"
    }

    buys = {
        _use(link)
        for link in card_leave_links(card, side_share("theirs"))
        if link.whose in ("theirs", "either")
    }

    def taken(link: DeathLink) -> bool:
        if link.whose == "theirs":
            return False
        if link.whose == "either":
            # two targets of different players ("Choose two target creatures controlled
            # by different players") take one of yours with theirs; with several
            # opponents both may be theirs (the part's name alone: HIGH there)
            return link.one_each or not _picked(link, auras=auras, shots=shots)
        return not _need_not(link, buys=buys)

    return taken


def switches_power_and_toughness(link: DeathLink) -> bool:
    """Whether a shrink link is a switch of power and toughness (phase's
    ``SwitchPT``; CR 613.4d: "Such effects take the value of power and apply
    it to the creature's toughness"): it kills only a creature with no power
    ("Switch target creature's power and toughness until end of turn" —
    Twisted Image). The ``removal`` preset's toughness arm does not count it
    (the owner's ruling of 2026-12-14, "Leave them out")."""
    return link.verb == "SwitchPT"


def buffs_at_a_toughness_cost(tree: ConceptTree, link: DeathLink) -> bool:
    """Whether a shrink link is a buff's drawback, read off the link's own unit
    (``unit_index``) and its static defs (``reads.pt_mod_signs``), not a
    shrink. The owner's ruling of 2026-12-14, "Leave them out": the
    ``removal`` preset's toughness arm counts neither.

    * A static's toughness reduction (``verb`` ``AddToughness``) where every
      static def of the unit that lowers toughness raises power too: "Enchanted
      creature gets +3/-3" (Boon of Emrakul), "+1/-1" (Guise of Fire). A "-2/-2"
      or a "-0/-2" is no buff. An effect's "+4/-4" (``Pump``: "Target creature
      gets +4/-4 until end of turn" — Auger Spree) is no static and is not
      read: the hand walk counted it, and the ruling names a static.
    * A link of an ability a static grants (``delivery`` ``granted:<kind>``,
      ``deaths._granted_links``) where every static def of the unit that grants
      an ability (``deaths._grants`` over its modifications, the walk the link
      was built by) raises power: "Enchanted creature gets +3/+3 and has 'At
      the beginning of your upkeep, put a -1/-1 counter on this creature.'"
      (Consuming Fervor). A granted shrink whose static raises no power stays
      a shrink."""
    if not 0 <= link.unit_index < len(tree.units):
        return False
    defs = list(tree.units[link.unit_index].static_defs())
    if link.verb == "AddToughness":
        signs = [s for s in map(pt_mod_signs, defs) if s[1] < 0]
        return bool(signs) and all(power > 0 for power, _ in signs)
    if link.delivery.startswith("granted:"):
        powers = [
            pt_mod_signs(sdef)[0]
            for sdef in defs
            if any(_grants(list_field(sdef, "modifications")))
        ]
        return bool(powers) and all(power > 0 for power in powers)
    return False


def a_shrink_left_out(tree: ConceptTree, link: DeathLink) -> bool:
    """Whether a link is a shrink (:func:`shrinks`) the owner's ruling of
    2026-12-14, "Leave them out", takes out: a switch of power and toughness
    (:func:`switches_power_and_toughness`) or a buff's drawback
    (:func:`buffs_at_a_toughness_cost`). The ``removal`` preset's toughness arm
    and the interaction job read (the coordinator's G140 (3),
    ``job_quality.removal``) count neither."""
    return shrinks(link) and (
        switches_power_and_toughness(link) or buffs_at_a_toughness_cost(tree, link)
    )


def commits_a_crime(tree: ConceptTree, link: DeathLink) -> bool:
    """Whether the card commits a crime by ``link`` (CR 700.13: "A player
    commits a crime as that player casts a spell, activates an ability, or
    puts a triggered ability on the stack and that spell or ability targets at
    least one opponent; at least one permanent, spell, or ability an opponent
    controls; and/or at least one card in an opponent's graveyard"): the
    ``crimes_matter`` page's read of a card's removal (the owner's decision of
    2026-12-14, "By the rule"). The link is removal (:func:`removes`: it can
    make a permanent an opponent controls leave, by an effect and not a cost,
    and the permanent does not come straight back) by any route the leave walk
    reads, and it is aimed by a target:

    * (i) the permanent that leaves is a target (``targeted``, CR 115.1,
      115.10a: "Destroy target creature" — Murder; a delayed kill of a creature
      the spell targeted — Berserk, the coordinator's G119 (1); "deals 5 damage
      to target player or planeswalker" — Lava Axe, damage that can only remove
      a planeswalker, CR 120.3c, out of the removal key by the owner's decision
      of 2026-12-12), or the object the card's own Aura spell targets as it is
      cast (:func:`removes_its_aura_target`, CR 115.1b: "Aura spells are always
      targeted"; the coordinator's G132 (1));
    * (ii) or the link's ability targets a player who can be an opponent
      (``targets_player``, ``reads.targets_a_player``: "Target opponent exiles
      a creature they control" — Strategic Betrayal; "Target player sacrifices
      a creature" — Diabolic Edict; a player targeted by the ability's
      reflexive trigger, the coordinator's G128 (1)).

    A link that can only take your own permanents is no removal, and a player
    target that can only be you is no ``targets_player``: neither is a crime
    (CR 700.13 names opponents). An untargeted kill is none ("Whenever this
    creature deals combat damage to a creature, destroy that creature at end of
    combat" — Ohran Viper; "Destroy all creatures" — Wrath of God). A
    planeswalker's ultimate is read as any other ability (``ultimate`` is not
    read): the rule makes a targeted one a crime, where the removal keys leave
    it out (the coordinator's G118)."""
    return removes(link) and (
        link.targeted or link.targets_player or removes_its_aura_target(tree, link)
    )


def crime_links(tree: ConceptTree) -> tuple[DeathLink, ...]:
    """One tree's leave links by which the card commits a crime
    (:func:`commits_a_crime`) — the read the ``crime_makers`` lane emits on."""
    return tuple(link for link in leave_links(tree) if commits_a_crime(tree, link))


def exiles_one(link: DeathLink) -> bool:
    """The ``exile_removal`` key's view: removal (:func:`removes`) by exiling
    one permanent (``reach`` one) that is not a land alone ("Exile target
    creature" — Swords to Plowshares), an exile that lasts until the card
    leaves included (Oblivion Ring: :func:`exiles_until_it_leaves` too), and
    not made by a planeswalker's ultimate (``ultimate``: the coordinator's G118
    takes ultimates out of the removal keys — Gideon Blackblade's [-6], "Exile
    target nonland permanent"). A blink is no removal (:func:`removes`)."""
    return (
        removes(link)
        and link.route == "move"
        and link.to == "exile"
        and link.reach == "one"
        and not _lands_only(link)
        and not link.ultimate
    )


def exiles_until_it_leaves(link: DeathLink) -> bool:
    """The ``exile_until_leaves`` key's view: removal (:func:`removes`) by an
    exile that lasts until the card leaves (``back`` ``until_leaves``: "exile
    another target nonland permanent until this enchantment leaves the
    battlefield" — Banishing Light; CR 610.3), of one permanent or of every
    one its filter names (Consulate Crackdown), not made by a planeswalker's
    ultimate (``ultimate``: the coordinator's G118 takes ultimates out of the
    removal keys; no such exile on the bulk today). An exile of your own
    permanents only is no removal (Glorious Protector)."""
    return (
        removes(link)
        and link.to == "exile"
        and link.back == "until_leaves"
        and not link.ultimate
    )


def bounces(link: DeathLink) -> bool:
    """The ``bounce_tempo`` key's view: removal (:func:`removes`) by a return
    to its owner's hand ("Return target creature to its owner's hand" —
    Unsummon), of one permanent or of every one its filter names (Evacuation:
    the key keeps its mass bounces until the board-wipe census, the
    coordinator's G118 and G120), not made by a planeswalker's ultimate
    (``ultimate``: the coordinator's G118 takes ultimates out of the removal
    keys; no such return on the bulk today)."""
    return (
        removes(link)
        and link.route == "move"
        and link.to == "hand"
        and not link.ultimate
    )


def fights(link: DeathLink) -> bool:
    """The ``fight_makers`` key's view: removal (:func:`removes`) by a fight
    (CR 701.14a: "Each of those creatures deals damage equal to its power to
    the other creature" — Prey Upon), not set up by a planeswalker's ultimate
    (``ultimate``: the coordinator's G118 takes ultimates out of the removal
    keys)."""
    return removes(link) and link.route == "fight" and not link.ultimate


#: The ``land_destruction`` subject of each way a removal link takes a land:
#: destroyed (CR 701.8a), or moved to exile, to its owner's hand or into a
#: library (CR 400.1).
_LAND_REMOVAL_KINDS: dict[tuple[str, str], str] = {
    ("destroy", "graveyard"): "destroy",
    # a destroy whose permanent is exiled instead (deaths' "exiled instead")
    ("destroy", "exile"): "destroy",
    ("move", "exile"): "exile",
    ("move", "hand"): "bounce",
    ("move", "library"): "tuck",
}


def land_removal_kind(link: DeathLink) -> str:
    """The ``land_destruction`` subject a removal link (:func:`removes`) that
    names a land (``Land`` among its types) emits: ``destroy`` ("Destroy
    target land" — Stone Rain), ``exile``, ``bounce`` or ``tuck``
    (:data:`_LAND_REMOVAL_KINDS`); ``""`` for any other link, and for one
    made by a planeswalker's ultimate (``ultimate``: the coordinator's G118
    takes ultimates out of the removal keys — Ajani Vengeant's [-7], "Destroy
    all lands target player controls"). A land sacrifice is the edict walk's
    (``land_destruction|you|sacrifice``), not this view's; a link that names
    "permanent" names no land here (Vindicate is no land destruction)."""
    if not removes(link) or "Land" not in link.types or link.ultimate:
        return ""
    return _LAND_REMOVAL_KINDS.get((link.route, link.to), "")


def removes_lands(link: DeathLink) -> bool:
    """Whether a link is in the ``land_destruction`` key's view, by any of its
    four subjects (:func:`land_removal_kind`)."""
    return bool(land_removal_kind(link))


def shrinks(link: DeathLink) -> bool:
    """The ``removal`` preset's ``toughness_debuff`` view: removal
    (:func:`removes`) by lowering toughness to 0 (CR 704.5f): a -N/-N ("Target
    creature gets -2/-2 until end of turn" — Disfigure), -1/-1 counters, a
    static -N toughness (an Aura's), a switch of power and toughness (CR
    613.4d), of one creature or of each its filter names; not the toughness
    change an effect hands out, the ``removal`` key's
    (:func:`_hands_out_toughness`)."""
    return removes(link) and link.route == "shrink" and not _hands_out_toughness(link)


# The board-wipe labels (ADR-0070, "the board-wipe labels: a view per key"):
# one view per board-wipe key, each a sweep the board-wipe row reads
# (:func:`sweeps_for_the_row`) and one condition more. Nothing reads them yet;
# the key slices switch each lane onto its view. ``keep_n_wrath`` has none:
# the links do not yet say how many creatures a "choose N, the rest go" keeps
# in every case, nor whose choice it is.


def sweeps_away(link: DeathLink) -> bool:
    """The ``mass_removal|you|`` key's view: a sweep the board-wipe row reads
    (:func:`sweeps_for_the_row`: removal that reaches every permanent its
    filter names or every player it names, no planeswalker's ultimate, no
    rider on one object, not one creature's combat) that reaches every
    permanent its filter names (``reach`` ``all``: the coordinator's G152,
    the each-player edicts stay out of the board-wipe keys: "Each player
    sacrifices two creatures of their choice" — Barter in Blood — is
    ``edict_makers``' and the row counts it by its own line, while "Each
    player sacrifices all permanents they control that are one or more
    colors" — All Is Dust — stays), and of the key's own sense, the
    design's (no ruling): not a return to hand (``mass_bounce``'s,
    :func:`bounces_en_masse`), not lands alone (land destruction's: Armageddon,
    :func:`_lands_only`), not damage to a battle alone (the ``defense`` route,
    CR 120.3h + 704.5v: no sure removal of one, as in the removal key) and
    not a continuous toughness change (``delivery`` ``static``:
    ``population_shrink``'s, :func:`shrinks_en_masse`). "Destroy all
    creatures" (Wrath of God), "Exile all nonland permanents" and "deals 2
    damage to each creature" are in."""
    return (
        sweeps_for_the_row(link)
        and link.reach == "all"
        and link.to != "hand"
        and not _lands_only(link)
        and link.route != "defense"
        and link.delivery != "static"
    )


def kills_en_masse(link: DeathLink) -> bool:
    """The ``mass_removal|you|creature`` subject's view: a sweep of the key
    (:func:`sweeps_away`) that can name a creature (``creature``) and puts
    what it takes into a graveyard (``to``): creatures die (CR 700.4, "dies"
    means put into a graveyard from the battlefield), so a death payoff is
    fed. "Destroy all creatures" is in; "Exile all creatures" is not."""
    return sweeps_away(link) and link.creature and link.to == "graveyard"


def bounces_en_masse(link: DeathLink) -> bool:
    """The ``mass_bounce|any|`` key's view: a return to hand (:func:`bounces`)
    that is a sweep the board-wipe row reads (:func:`sweeps_for_the_row`) and
    reaches every permanent its filter names (``reach`` ``all``: "Return all
    nonland permanents to their owners' hands" — Evacuation's creatures), not
    lands alone (:func:`_lands_only`: land destruction's)."""
    return (
        bounces(link)
        and sweeps_for_the_row(link)
        and link.reach == "all"
        and not _lands_only(link)
    )


def shrinks_en_masse(link: DeathLink) -> bool:
    """The ``population_shrink|any|`` key's view: a sweep the board-wipe row
    reads (:func:`sweeps_for_the_row`) that reaches every creature its filter
    names (``reach`` ``all``; no shrink on the bulk today reaches each player
    alone) by lowering toughness (the ``shrink`` route, CR
    704.5f: a creature with toughness 0 or less is put into its owner's
    graveyard), one-shot or continuous ("Creatures your opponents control get
    -1/-1" — a static's)."""
    return sweeps_for_the_row(link) and link.reach == "all" and link.route == "shrink"


#: Each view by the key it stands for (the census's and the key slices'
#: index): ``land_destruction`` by any of its four subjects, ``mass_removal``
#: by its plain subject (its ``creature`` subject is :func:`kills_en_masse`,
#: one link at a time, as a land subject is :func:`land_removal_kind`).
KEY_VIEWS: dict[str, Callable[[DeathLink], bool]] = {
    "removal": removes_one,
    "exile_removal": exiles_one,
    "exile_until_leaves": exiles_until_it_leaves,
    "bounce_tempo": bounces,
    "fight_makers": fights,
    "land_destruction": removes_lands,
    "toughness_debuff": shrinks,
    "mass_removal": sweeps_away,
    "mass_bounce": bounces_en_masse,
    "population_shrink": shrinks_en_masse,
}


def key_view_links(tree: ConceptTree, key: str) -> tuple[DeathLink, ...]:
    """One tree's links in the view of ``key`` (:data:`KEY_VIEWS`) — the read
    the key's lane will emit on."""
    view = KEY_VIEWS[key]
    return tuple(link for link in leave_links(tree) if view(link))


def card_key_view_links(
    card: dict, key: str, share: Share | None = None
) -> tuple[DeathLink, ...]:
    """The card's links in the view of ``key`` (:data:`KEY_VIEWS`), over every
    face, built for ``share`` (:func:`removal_links`)."""
    view = KEY_VIEWS[key]
    return tuple(link for link in removal_links(card, share) if view(link))


def land_removal_kinds(links: Sequence[DeathLink]) -> frozenset[str]:
    """The ``land_destruction`` subjects a card's links emit
    (:func:`land_removal_kind`)."""
    return frozenset(kind for link in links if (kind := land_removal_kind(link)))


# The blink labels (ADR-0070, "the blink labels: three facts and a view per
# key"): a blink is a permanent that leaves the battlefield and comes straight
# back (CR 400.7: a new object; CR 603.6a, 603.6c: it enters and leaves). No
# blink view is removal (:func:`removes` takes no ``back`` ``blink`` but an
# opponent's permanent returned under your control, ``deaths.kept_by_you``,
# which :func:`blinks` refuses, and one it never gets back, where only yours returns:
# that exile is a blink of yours AND removal of theirs), and none
# is in :data:`KEY_VIEWS`, whose per-card form reads the removal links alone
# (:func:`card_key_view_links`): :data:`BLINK_KEY_VIEWS` indexes them. The two
# blink keys' lanes emit on them (ADR-0070, "the blink lanes become labels").

#: Whose permanent a blink can return under its controller's own control: the
#: card itself or another permanent of its controller's (CR 110.2).
_YOUR_OWN: frozenset[str] = frozenset({"self", "yours"})

#: Whose permanent a blink maker can take: one of yours, or either side's.
_BLINK_CAN_TAKE_YOURS: frozenset[str] = frozenset({"yours", "either"})


def blinks(link: DeathLink) -> bool:
    """Whether a link is a blink: an exile the same ability returns from
    (``back`` ``blink``: CR 400.7) to the player it left, its owner's control
    (``under`` ``owner``, CR 610.3c) or, for a permanent of your own, yours
    ("Exile target creature you control, then return that card to the
    battlefield under your control" — Cloudshift); never an opponent's
    permanent returned under your control (Housemeld: the coordinator's G122
    (3)), one redistributed among the players (Thieves' Auction) or one
    returned under an opponent's control (Sol'Kanar the Tainted, whose
    ``back`` is ``""``: G124); not returned as another face (``transformed``:
    Kytheon, Hero of Akros, G122 (1)); by an effect, not a cost; not a
    planeswalker's ultimate (none on the bulk today). The test is G66's: the
    permanent comes back to its controller, so a blink is no removal."""
    return (
        link.back == "blink"
        and link.role != "cost"
        and not link.transformed
        and not link.ultimate
        and (
            link.under == UNDER_OWNER
            or (link.under == UNDER_YOU and link.whose in _YOUR_OWN)
        )
    )


def blinks_others(link: DeathLink) -> bool:
    """The maker view, ``blink_flicker|you|enabler``'s: a blink
    (:func:`blinks`), or an exile of your own permanents until the card leaves
    the battlefield (``back`` ``until_leaves``, ``whose`` ``yours``: "you may
    exile any number of non-Angel creatures you control until this creature
    leaves the battlefield" — Glorious Protector; CR 610.3; the owner's blink
    boundary (2) of 2026-12-13) by an effect and not a planeswalker's
    ultimate, that
    can take a permanent other than the card (the owner's boundary (1):
    Aetherling is no maker) and one of yours (``whose`` ``yours`` or
    ``either``: "exile another target permanent" — Flickerwisp; an
    opponent's only is no maker, Mystifying Maze: the coordinator's G122
    (2)). An Oblivion Ring exile that can take either side's permanent stays
    the removal family's (:func:`exiles_until_it_leaves`)."""
    delayed = (
        link.back == "until_leaves"
        and link.whose == "yours"
        and link.role != "cost"
        and not link.ultimate
    )
    return (blinks(link) or delayed) and link.whose in _BLINK_CAN_TAKE_YOURS


def blinks_itself(link: DeathLink) -> bool:
    """The self-blink view, ``self_blink|you|``'s: a blink (:func:`blinks`)
    of the card itself (``whose`` ``self``: "Exile this creature. Return it
    to the battlefield under its owner's control at the beginning of the next
    end step" — Aetherling). Never :func:`blinks_others`; a card with both
    kinds of link holds both views."""
    return blinks(link) and link.whose == "self"


#: Each blink view by the key it stands for (the census's and the key slices'
#: index), apart from :data:`KEY_VIEWS`.
BLINK_KEY_VIEWS: dict[str, Callable[[DeathLink], bool]] = {
    "blink_flicker": blinks_others,
    "self_blink": blinks_itself,
}


def _tree_blink_reads(tree: ConceptTree) -> tuple[DeathLink, ...]:
    """One tree's leave links as the card reads them for the blink views: a
    tree's own links do not know a back face's return front face up
    (``DeathLink.transformed``, turned over in ``deaths.card_leave_links``), so
    the back face of a transforming card (``deaths.is_back_face``, its phase
    record) is read as :func:`deaths.returned_front_face_up` reads it there,
    and the per-tree views give the card's answer (The Argent Etchings' "Exile
    this Saga, then return it to the battlefield (front face up)" is no
    blink)."""
    links = leave_links(tree)
    if not any(link.whose == "self" and link.returns for link in links):
        return links
    if not is_back_face(tree):
        return links
    return tuple(returned_front_face_up(link) for link in links)


def blink_links(tree: ConceptTree) -> tuple[DeathLink, ...]:
    """One tree's blinks (:func:`blinks`), a back face read as the card reads
    it (:func:`_tree_blink_reads`)."""
    return tuple(link for link in _tree_blink_reads(tree) if blinks(link))


def card_blink_links(card: dict, share: Share | None = None) -> tuple[DeathLink, ...]:
    """The card's blinks (:func:`blinks`), over every face, built for
    ``share`` (``deaths.card_leave_links``)."""
    return tuple(link for link in card_leave_links(card, share) if blinks(link))


def blink_key_view_links(tree: ConceptTree, key: str) -> tuple[DeathLink, ...]:
    """One tree's links in the blink view of ``key`` (:data:`BLINK_KEY_VIEWS`),
    a back face read as the card reads it (:func:`_tree_blink_reads`) — the
    read the key's lane emits on."""
    view = BLINK_KEY_VIEWS[key]
    return tuple(link for link in _tree_blink_reads(tree) if view(link))


def card_blink_key_view_links(
    card: dict, key: str, share: Share | None = None
) -> tuple[DeathLink, ...]:
    """The card's links in the blink view of ``key`` (:data:`BLINK_KEY_VIEWS`),
    over every face, built for ``share``."""
    view = BLINK_KEY_VIEWS[key]
    return tuple(link for link in card_leave_links(card, share) if view(link))
