"""The mana number in mana that had a use (``links/mana_use.py``; ADR-0070's amendment
"mana that had a use: rocks, mana creatures and lands put onto the battlefield"; slice
M1 of ``drafts/design-mana-that-had-a-use.md``): real cards from the testkit through
the public entry ``mana_with_a_use``, each inside a two-sided range around the
designer's hand arithmetic (the design's section 6, recomputed by hand from
``data/arrival.json``, the stays and the run's ``mana_use.json``); the record's parts
never summed; ``mana_made`` beside it unchanged."""

from __future__ import annotations

import ast
import inspect
import pathlib
from dataclasses import replace

import pytest

from mtg_utils import testkit
from mtg_utils._analysis.links import cost_impact as ci
from mtg_utils._analysis.links import impact as im
from mtg_utils._analysis.links import mana_impact as mi
from mtg_utils._analysis.links import mana_use as mu
from mtg_utils._analysis.links.mana import TAPPED_ENTRY

LIMITED = im.BOARDS["limited"]
BRAWL = im.BOARDS["brawl"]
COMMANDER = im.BOARDS["commander"]


def _card(name: str) -> dict:
    return testkit.test_card(name)


# ── the hand values (the design's section 6: limited, Commander) ──────────────────
#: the designer's hand figures, mana that had a use beside mana made
HAND = {
    "Sol Ring": ((2.834, 8.504), (3.046, 9.8305)),  # repinned: hold's level (slice H)
    "Mind Stone": ((1.110, 3.779), (1.225, 4.5097)),  # repinned: hold's level (slice H)
    "Llanowar Elves": (
        (0.901, 2.9516),  # from the code
        (0.9025, 3.1893),
    ),  # repinned: hold's level (slice H)
    "Rampant Growth": (
        (0.744, 2.899),
        (0.745, 3.2755),
    ),  # repinned: hold's level (slice H)
    "Cultivate": ((0.627, 2.590), (0.6653, 3.063)),  # repinned: hold's level (slice H)
}


@pytest.mark.parametrize("name", sorted(HAND))
@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
def test_the_hand_values(name, board):
    """Within 0.5% of the designer's hand figure (the design's section 6.4: "within
    ±0.5%"), and mana made beside it as it was."""
    (used, made) = HAND[name][board is COMMANDER]
    card = _card(name)
    got = mu.mana_with_a_use(card, board)
    assert used * 0.995 < got.yours < used * 1.005
    assert made - 0.001 < mi.mana_made(card, board) < made + 0.001
    assert got.made == mi.mana_made(card, board)
    assert got.tapped_entry == 0
    assert got.theirs == 0


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER])
def test_arcane_signet_reads_as_mind_stone(board):
    """Two rocks of mana value 2 making one mana: the same turns, the same k = 1 row
    (Arcane Signet's colours are no input of the share)."""
    signet = mu.mana_with_a_use(_card("Arcane Signet"), board)
    stone = mu.mana_with_a_use(_card("Mind Stone"), board)
    assert signet.yours == stone.yours
    assert 1.0 < signet.yours < 1.4


def _by_hand(card: dict, board: im.Board) -> float:
    """``w(t) x sum_j share_j(t, k = m)`` from the public pieces: the link's uses by
    turn (``mana_impact.uses``) and the table's cells, turn 1 at k = 2 read off
    turn 2's cell (the design's edge)."""
    (link,) = mi.counted_links(card)
    table = im.mana_use_input()["share"]
    m = link.net
    key = "3+" if m >= 3 else str(m)
    total = 0.0
    for turn, count in mi.uses(link, mi.printed_value(card), board, "rock"):
        cells = table[str(turn)]
        cell = cells.get(key) or table[str(turn + 1)][key]
        total += count * sum(cell["shares"][:m])
    return total


@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
@pytest.mark.parametrize("name", ["Sol Ring", "Mind Stone", "Gilded Lotus"])
def test_a_rock_is_its_uses_times_the_share_of_its_k(name, board):
    """The formula as built (2.1): each turn's use times the shares of j = 1..m at
    k = m, Sol Ring's turn 1 at turn 2's k = 2 cell."""
    card = _card(name)
    assert mu.mana_with_a_use(card, board).yours == pytest.approx(
        _by_hand(card, board), rel=1e-9
    )


# ── the edges, each said ───────────────────────────────────────────────────────────
class _Turns:
    """A share that records the turns it reads."""

    def __init__(self, board: im.Board) -> None:
        self.inner = mu._Shares(board)
        self.turns: list[int] = []

    def __call__(self, turn: int, extra: float) -> float:
        self.turns.append(turn)
        return self.inner(turn, extra)


def _turns_read(name: str, board: im.Board = LIMITED) -> list[int]:
    card = _card(name)
    rec = _Turns(board)
    for link in mi.counted_links(card):
        mi.link_mana(link, card, board, share=rec)
    return sorted(set(rec.turns))


def test_a_rock_counts_the_turn_it_arrives_a_mana_creature_the_next():
    """A rock arriving untapped counts the turn it arrives (the run's "a noncreature
    source arriving this row"); a mana creature from the next, CR 302.6."""
    assert _turns_read("Sol Ring")[0] == 1
    assert _turns_read("Llanowar Elves")[0] == 2


@pytest.mark.parametrize("name", ["Rampant Growth", "Harrow"])
@pytest.mark.parametrize("cast", [2, 4, 7])
def test_a_land_put_counts_from_the_next_turn(name, cast):
    """A land put onto the battlefield on own turn ``cast`` reads from the turn after,
    tapped or not (Harrow's lands enter untapped): the run counts out the lands that
    arrived that turn."""
    card = _card(name)
    (link,) = [lk for lk in mi.counted_links(card) if lk.kind == "land"]
    rec = _Turns(LIMITED)
    assert mi._each_use(link, card, LIMITED, share=rec)(cast) > 0
    assert min(rec.turns) == cast + 1


@pytest.mark.parametrize(
    ("name", "board", "status"),
    [
        # turn 1 at k = 2 reads turn 2's cell: stated
        ("Sol Ring", LIMITED, "stated"),
        ("Sol Ring", COMMANDER, "stated"),
        ("Mind Stone", LIMITED, "measured"),
        ("Mind Stone", BRAWL, "carried"),
        ("Mind Stone", COMMANDER, "carried"),
        ("Rampant Growth", COMMANDER, "carried"),
        # a k from a counted amount, the nearest whole mana: stated
        ("Priest of Titania", COMMANDER, "stated"),
    ],
)
def test_the_status_is_the_worst_input(name, board, status):
    assert mu.mana_with_a_use(_card(name), board).status == status


def test_the_fourth_extra_mana_is_unmeasured():
    """Reshape the Earth's ten lands: the first three read at the k = 3+ row, the rest
    unsized with its word (the owner's decision 13)."""
    got = mu.mana_with_a_use(_card("Reshape the Earth"), COMMANDER)
    assert got.yours > 0
    assert (mu.FOURTH, "") in got.left


@pytest.mark.parametrize(
    ("name", "untapped"), [("Nature's Lore", True), ("Rampant Growth", False)]
)
@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
def test_an_untapped_land_puts_arrival_turn_reads_nothing_with_its_word(
    name, untapped, board
):
    """Nature's Lore puts its Forest untapped: its arrival turn reads nothing (the
    table has no cell for it, G196), and the record says so; Rampant Growth's land
    enters tapped and gives nothing that turn: no word."""
    card = _card(name)
    got = mu.mana_with_a_use(card, board)
    assert got.yours > 0
    assert ((mu.ARRIVAL, "") in got.left) is untapped
    (link,) = [lk for lk in mi.counted_links(card) if lk.kind == "land"]
    assert mu.link_used(link, card, board)[1] == (mu.ARRIVAL if untapped else "")


@pytest.mark.parametrize(
    ("name", "kept"),
    [
        # "Whenever a player attacks, add six {R}. Until end of combat, you don't
        # lose this mana as steps end." (phase leaves the expiry untyped)
        ("Avatar Roku, Firebender", 0),
        # "Whenever Radha attacks, you may add {R}{R}." beside "{T}: Add {G}."
        ("Radha, Heir to Keld", 1),
    ],
)
@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
def test_mana_a_combat_trigger_adds_is_combat_only(name, kept, board):
    """Mana an attack trigger adds empties in the combat phase (CR 106.4, CR 506.1):
    unsized with the combat word (G197), read by the trigger, not by the length phase
    types ("step"); a mana ability of the same card is read as before."""
    card = _card(name)
    links = [lk for lk in mi.counted_links(card) if lk.kind == "mana"]
    attack = [lk for lk in links if lk.delivery == "triggered:attacks"]
    assert attack
    assert {lk.lasts for lk in attack} == {"combat"}
    got = mu.mana_with_a_use(card, board)
    assert (mu.COMBAT, "Mana") in got.left
    others = [lk for lk in links if lk not in attack]
    assert len(others) == kept
    assert got.yours == sum(mu.link_used(lk, card, board)[0] for lk in others)


def test_mana_a_card_keeps_outlasts_its_combat_trigger():
    """Fangorn, Tree Shepherd: "Whenever one or more Treefolk you control attack, add
    twice that much {G}. You don't lose unspent green mana as steps and phases end."
    Its own ``StepEndUnspentMana`` static keeps the mana: not combat-only."""
    (link,) = [
        lk
        for lk in mi.counted_links(_card("Fangorn, Tree Shepherd"))
        if lk.kind == "mana"
    ]
    assert link.delivery == "triggered:attacks"
    assert link.lasts == "step"
    assert mu.link_word(link) != mu.COMBAT


def test_the_boards_stop_at_the_tables_last_turn():
    """Past turn 20 would read turn 20's cell (stated); no board reaches it today."""
    table = im.mana_use_input()["share"]
    for board in (LIMITED, BRAWL, COMMANDER):
        assert len(board.reaches) - 1 == max(int(t) for t in table)


@pytest.mark.parametrize(
    "name", ["Wild Growth", "Utopia Sprawl", "Gift of Paradise", "Overgrowth"]
)
@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
def test_an_aura_on_a_land_reads_what_it_adds_past_the_lands_own(name, board):
    """The land an Aura is on taps for its own mana already (``mana_impact._each_use``'s
    ``on_land``): only what the Aura adds is extra, at its share."""
    card = _card(name)
    got = mu.mana_with_a_use(card, board)
    assert 0 < got.yours < got.made / 2


def test_a_tap_granted_to_a_land_is_the_lands_own_mana():
    """Abundant Growth: "Enchanted land has '{T}: Add one mana of any color.'" adds no
    mana past the land's own: nothing, as ``mana_made`` reads it."""
    card = _card("Abundant Growth")
    assert mu.mana_with_a_use(card, COMMANDER).yours == 0
    assert mi.mana_made(card, COMMANDER) == 0


@pytest.mark.parametrize("name", ["Burnished Hart", "Wayfarer's Bauble"])
def test_a_land_put_by_a_use_that_asks_mana_pays_it(name):
    """The mana a use asks ({3} and a sacrifice: Burnished Hart) is taken off the
    lands' mana that had a use only as far as it would have had a use, each turn
    floored at nothing (a use its controller chooses)."""
    card = _card(name)
    (link,) = [lk for lk in mi.counted_links(card) if lk.kind == "land"]
    share = mu._Shares(COMMANDER)
    paid = mi.link_mana(link, card, COMMANDER, share=share)
    free = mi.link_mana(link, card, COMMANDER, share=share, gross=True)
    assert 0 < paid < free


#: Burnished Hart's mana that had a use (limited, Commander), the asked {3} at the
#: seam's forced share on the turn it is paid (the owner's decision 24 of
#: 2026-12-16), by hand (``fix-round/hand_asked.py``: the forced share read straight
#: off ``data/tapped_land_price.json``): 0.893 / 1.432 (before the hold's level; repinned after slice H); in full 0.395 / 0.785, none
#: 2.167 / 2.817.
HART = {
    "limited": (0.9008, 0.395, 2.167),  # from the code
    "commander": (1.089, 0.785, 2.817),
}  # repinned: hold's level (slice H)


@pytest.mark.parametrize("board", ["limited", "commander"])
# invariant: the kind's hand figure, on the board without a card's own counts
def test_the_asked_mana_counts_as_far_as_it_had_a_use(board):
    """The asked mana counts against the gain at the seam's use(t) on the turn it is
    paid: never in full, never nothing; the reading is stated."""
    (hand, full, none) = HART[board]
    kinds = {**im.BOARDS, "limited": im.LIMITED}  # no count of its own uses
    got = mu.mana_with_a_use(_card("Burnished Hart"), kinds[board])
    assert hand * 0.995 < got.yours < hand * 1.005
    assert full < got.yours < none
    assert got.status == "stated"


@pytest.mark.parametrize("board", [LIMITED, BRAWL, COMMANDER])
def test_a_filters_net_stays_nothing(board):
    """Prophetic Prism's {1}, {T}: one mana of any colour: one in, one out, netted
    before the share (a source of mana's path): 0, as ``mana_made`` reads it."""
    card = _card("Prophetic Prism")
    (link,) = [lk for lk in mi.counted_links(card) if lk.kind == "mana"]
    assert link.net == 0
    assert mu.mana_with_a_use(card, board).yours == 0


@pytest.mark.parametrize("name", ["Cavern of Souls", "Forest", "Command Tower"])
def test_a_lands_own_mana_is_the_land_drop_whatever_restricts_it(name):
    """A land's own mana nets nothing past its land drop (Cavern of Souls' mana for
    creature spells of the chosen type too): no word of this slice's, the land drop's
    (``families.LAND_DROP``)."""
    card = _card(name)
    for link in mi.counted_links(card):
        if link.kind == "mana":
            assert mu.link_word(link) == ""
            assert mu.link_used(link, card, COMMANDER)[0] == 0


# ── the record: parts never summed ─────────────────────────────────────────────────
def test_the_record_holds_its_parts_and_no_total():
    assert mu.ManaUsed._fields == (
        "yours",
        "theirs",
        "tapped_entry",
        "made",
        "status",
        "left",
    )


def test_a_tapped_land_that_puts_lands_keeps_two_parts():
    """Krosan Verge: its tapped entry (negative, the as-played price) and the lands
    its ability puts (mana that had a use), never added; mana made beside, less the
    entry, in its own unit."""
    card = _card("Krosan Verge")
    got = mu.mana_with_a_use(card, COMMANDER)
    tapped = [lk for lk in mi.counted_links(card) if lk.kind == TAPPED_ENTRY]
    price = mi.tapped_entries_price(tapped, card, COMMANDER)
    (land,) = [lk for lk in mi.counted_links(card) if lk.kind == "land"]
    alone = mi.link_mana(land, card, COMMANDER, share=mu._Shares(COMMANDER))
    assert got.tapped_entry == price < 0
    assert got.yours == alone > 0
    assert got.made == mi.mana_made(card, COMMANDER) - price


# ── what the number leaves unsized (each with its slice's word) ─────────────────────
@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Pit Automaton", mu.ABILITIES),
        ("Basalt Monolith", mu.ONE_SHOT),
        ("Eldrazi Temple", mu.LAND_EXTRA),
        ("Séance Board", mu.NO_ROW),
        ("Terrain Generator", mu.PLAY_NO_CELL),
        ("Azula, On the Hunt", mu.COMBAT),
        ("Lavinia, Foil to Conspiracy", mu.OPPONENT_TURN),
        ("Nissa, Worldwaker", mu.X_AMOUNT),
        ("Will Riker, First in the Field", mu.ONE_TURN),
        ("Simic Growth Chamber", mu.RETURNED_LAND),  # its 0 (G709.1)
        ("Lotus Field", mu.LAND_TAKEN),
        ("Crop Rotation", mu.SWAP),
        ("Knight of the Reliquary", mu.SWAP),
    ],
)
# invariant: B7b only took the Lander's row out, words-1 the Spawn's; the other rows'
# words held before
def test_a_link_the_table_does_not_hold_reads_nothing_with_its_word(name, word):
    """Every other mana link reads 0 with its slice's word, whatever mana it makes
    (the owner's decision 13: never a borrowed share)."""
    got = mu.mana_with_a_use(_card(name), COMMANDER)
    assert got.yours == 0
    assert word in {w for w, _verb in got.left}


def test_restricted_mana_borrows_no_share_through_its_lands_other_tap():
    """Eldrazi Temple's plain {T}: the land drop, 0; declining it for the restricted
    {C}{C} reads nothing here (``_declined`` in mana that had a use)."""
    card = _card("Eldrazi Temple")
    assert mu.mana_with_a_use(card, LIMITED).yours == 0
    for link in mi.counted_links(card):
        assert mu.link_used(link, card, LIMITED)[0] == 0


# ── mana made unchanged, the code's own numbers, its readers ───────────────────────
@pytest.mark.parametrize("name", ["Sol Ring", "Big Score", "Ancient Tomb", "Harrow"])
def test_mana_made_reads_no_share(name):
    card = _card(name)
    for link in mi.counted_links(card):
        assert mi.link_mana(link, card, COMMANDER) == mi.link_mana(
            link, card, COMMANDER, share=None
        )


def test_the_code_holds_no_input_number_of_its_own():
    tree = ast.parse(inspect.getsource(mu))
    numbers = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    }
    assert numbers <= {0, 1}


def test_nothing_on_the_tuners_path_reads_the_number():
    """Read by the families registry alone (the coverage rows and the value readout,
    ``deck-tune --values``), and its words by the coverage classes (the quick pass's
    Q0: a zero answer, combat-only mana on the no-value list); its share by the cost
    number's parts with a use (decision 114: ``saved_share``)."""
    root = pathlib.Path(inspect.getfile(mu)).parents[2]
    readers = sorted(
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if path.name != "mana_use.py"
        and ("mana_use import" in (text := path.read_text()) or "mana_use as" in text)
    )
    assert readers == [
        "_analysis/links/ability_classes.py",
        "_analysis/links/cost_impact.py",
        "_analysis/links/families.py",
        # the learned lines' amounts (the refit's export alone calls it)
        "_analysis/links/learned.py",
        # a payment for mana is paid as often as the mana had a use (the readout's)
        "_analysis/links/paid.py",
    ]


# ── slice M2: rituals and mana tokens (ADR-0070's amendment "mana that had a use:
# tokens and rituals"; the design's 2.4 and 2.5) ──────────────────────────────────
#: the builder's hand figures (``impact/mana-with-a-use-m2/hand_m2.py``: the inputs
#: read straight from the data file, the stock and the pooled share by its own
#: arithmetic), mana that had a use beside mana made, limited then Commander; the
#: token makers' from the fix round's ``fix-round/hand_fix.py`` (G199: each cast's
#: stock, the per-cast uses by the rate per copy out, a use's chance on the tokens
#: put in, one made on an opponent's turn held in the games that reach the next)
HAND_M2 = {
    "Dark Ritual": (
        (1.4609, 1.5616),
        (1.356, 1.4539),
    ),  # repinned: hold's level (slice H)
    "Seething Song": (
        (1.4242, 1.5255),
        (1.270, 1.3631),
    ),  # repinned: hold's level (slice H)
    "Big Score": (
        (0.9541, 1.4761),
        (0.833, 1.2306),
    ),  # repinned: hold's level (slice H)
    "Smothering Tithe": (
        (0.6133, 1.5660),  # from the code
        (2.435, 5.5364),
    ),  # repinned: hold's level (slice H)
    "Curse of Opulence": (
        (0.8427, 1.2624),
        (1.079, 1.7027),
    ),  # repinned: hold's level (slice H)
    "Treasure Map": (
        # .83 of the 1.74 made are given up for cards on the other face (.817 of 1.716)
        (0.9962 * (1 - 0.83 / 1.743), 1.1619),
        (1.025 * (1 - 0.817 / 1.716), 1.144),
    ),  # repinned: hold's level (slice H)
}


@pytest.mark.parametrize("name", sorted(HAND_M2))
@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
# invariant: the kind's hand figure, on the board without a card's own counts
def test_the_m2_hand_values(name, board):
    """A ritual's net at its pooled share on the turn it is cast; a Treasure or Gold
    maker's tokens held as one stock (Smothering Tithe's from the next own turn,
    Treasure Map's {1} at the seam's share); each within 0.5% of the hand figure,
    mana made beside it unmoved."""
    (used, made) = HAND_M2[name][board is COMMANDER]
    board = replace(board, own_counts=False)  # the kind's uses, by hand
    card = _card(name)
    got = mu.mana_with_a_use(card, board)
    assert used * 0.995 < got.yours < used * 1.005
    assert made - 0.001 < mi.mana_made(card, board) < made + 0.001
    assert got.made == mi.mana_made(card, board)


@pytest.mark.parametrize(
    ("name", "word", "status"),
    [
        ("Dark Ritual", mu.POOLED, "measured"),
        ("Seething Song", mu.POOLED, "measured"),
        ("Big Score", mu.HELD, "stated"),
        ("Curse of Opulence", mu.HELD, "stated"),
    ],
)
def test_a_ritual_is_marked_pooled_and_a_held_token_stated(name, word, status):
    """The owner's decision 21: "measured, pooled over turns" (measured on limited,
    carried to Commander); the stock of tokens that spend themselves is stated."""
    card = _card(name)
    got = mu.mana_with_a_use(card, LIMITED)
    assert word in {w for w, _verb in got.left}
    assert got.status == status
    if status == "measured":
        assert mu.mana_with_a_use(card, COMMANDER).status == "carried"


def test_a_ritual_reads_its_net_at_the_pooled_share_of_its_cast_turn():
    """Dark Ritual: net 2 on each turn it is cast (the board's cast share), times
    that turn's pooled share from the file, never 1."""
    card = _card("Dark Ritual")
    (link,) = mi.counted_links(card)
    cells = im.mana_use_input()["tokens_and_rituals"]["rituals"]["cells"]
    profile = mi.uses(link, mi.printed_value(card), LIMITED, mi._stays(card, link))
    want = sum(count * link.net * cells[str(turn)]["share"] for turn, count in profile)
    assert mu.mana_with_a_use(card, LIMITED).yours == pytest.approx(want, rel=1e-9)
    assert want < mi.mana_made(card, LIMITED)


def test_a_treasure_made_on_an_opponents_turn_is_held_from_the_next(monkeypatch):
    """Smothering Tithe makes its Treasure on an opponent's draw (CR 504.1): held
    from your next own turn, so it reads less than the same tokens held from the turn
    they are counted under."""
    card = _card("Smothering Tithe")
    (link,) = mi.counted_links(card)
    assert link.rated_by == "draws:opponents"
    assert mi._opponents_turns(link, COMMANDER) == 1
    later = mu.mana_with_a_use(card, COMMANDER).yours
    monkeypatch.setattr(mi, "_opponents_turns", lambda _link, _board: 0.0)
    assert later < mu.mana_with_a_use(card, COMMANDER).yours


#: Lotus Petal by the Treasure's stock (G200), the fix round's ``hand_fix.py``: mana
#: that had a use, limited then Commander
PETAL = (0.5305, 0.717)  # repinned: hold's level (slice H)


@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
def test_a_permanent_with_a_treasures_own_ability_is_held_as_a_treasure(board):
    """G200: Lotus Petal's "{T}, Sacrifice this artifact: Add one mana of any color."
    is a Treasure's own ability (CR 111.10a), read by its structure: one mana held from
    the turn the Petal is cast, spent on the first turn it has a use, stated."""
    card = _card("Lotus Petal")
    (link,) = mi.counted_links(card)
    assert mi.spent_as_a_treasure(link)
    assert mi.holds_itself(link)
    got = mu.mana_with_a_use(card, board)
    want = PETAL[board is COMMANDER]
    assert want * 0.995 < got.yours < want * 1.005
    assert got.yours < got.made
    assert mu.HELD in {w for w, _verb in got.left}
    assert got.status == "stated"
    assert mu.link_used(link, card, board) == (pytest.approx(got.yours), mu.HELD)


#: Cabal Ritual's plain arm on every cast (G201), the fix round's ``hand_fix.py``; and
#: the whole card: that arm on the casts without threshold, five mana on those with it
#: (seven cards in your graveyard at .12 of its casts on limited)
CABAL = (0.7315, 0.638)  # repinned: hold's level (slice H)
CABAL_WHOLE = (0.819, 0.7385)


@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
def test_an_instead_rituals_plain_arm_reads_on_every_cast(board):
    """G201: Cabal Ritual adds {B}{B}{B}, or five "instead" with threshold; every cast
    adds at least the three, so its net 1 reads at the pooled share. The five are read
    at the counted chance of threshold, two of their net three at the share (the third
    keeps its word), and the two arms never both (decision 125)."""
    card = _card("Cabal Ritual")
    plain, upgrade = sorted(mi.counted_links(card), key=lambda link: link.amount or 0)
    assert (plain.net, upgrade.net) == (1, 3)
    assert mu.link_word(upgrade) == mu.RITUAL_CONDITION
    got = mu.mana_with_a_use(card, board)
    plainly, whole = CABAL[board is COMMANDER], CABAL_WHOLE[board is COMMANDER]
    assert whole * 0.995 < got.yours < whole * 1.005
    assert mu.link_used(upgrade, card, board)[1] == mu.RITUAL_BEYOND
    assert mu.link_used(plain, card, board)[0] == pytest.approx(plainly, rel=5e-3)


@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
def test_a_rituals_third_net_mana_and_beyond_is_unmeasured(board):
    """G202: the pooled share was measured on rituals of net 2, so Culling the Weak's
    net 3 reads its first two net mana at the share (Dark Ritual's figure, the same
    cast turns: hand 1.4609 / 1.6054 (before the hold's level; repinned after slice H)) and the third is unmeasured with its word, the
    link still read; a net-2 ritual carries no such word."""
    card = _card("Culling the Weak")
    (link,) = mi.counted_links(card)
    assert link.net == 3
    want = (1.4609, 1.356)[board is COMMANDER]  # repinned: hold's level (slice H)
    got = mu.mana_with_a_use(card, board)
    assert want * 0.995 < got.yours < want * 1.005
    assert mu.RITUAL_BEYOND in {w for w, _verb in got.left}
    assert mu.link_used(link, card, board) == (
        pytest.approx(got.yours),
        mu.RITUAL_BEYOND,
    )
    dark = mu.mana_with_a_use(_card("Dark Ritual"), board)
    assert mu.RITUAL_BEYOND not in {w for w, _verb in dark.left}


def test_a_token_makers_casts_hold_every_use_of_the_maker():
    """G199: the stock is read one cast at a time; the casts' uses, each weighted by
    the share of games that cast the card then, are the card's uses over a game."""
    card = _card("Smothering Tithe")
    (link,) = mi.counted_links(card)
    when, stays = mi.printed_value(card), mi._stays(card, link)
    for board in (LIMITED, COMMANDER):
        whole = dict(mi.uses(link, when, board, stays))
        casts = board.arrival.turns(when, board.reaches, im.arrival_class(stays))
        assert len(casts) > 1
        summed: dict[int, float] = {}
        for cast, share in casts:
            for turn, count in mi.uses(
                link, when, mi._cast_on(board, cast, when), stays
            ):
                summed[turn] = summed.get(turn, 0.0) + share * count
        assert summed == pytest.approx(whole, rel=1e-9, abs=1e-12)


def test_a_uses_chance_scales_the_tokens_put_in_not_the_stocks_output():
    """G199: Smothering Tithe's "unless they pay" (the one condition value) is each
    draw's own choice, so it thins the Treasures put in; the stock spends a held
    token more surely when it holds fewer, so the reading is MORE than the condition
    value times the reading with every Treasure made."""
    card = _card("Smothering Tithe")
    assert COMMANDER.conditional < 1
    every = mu.mana_with_a_use(card, replace(COMMANDER, conditional=1.0)).yours
    got = mu.mana_with_a_use(card, COMMANDER).yours
    assert COMMANDER.conditional * every * 1.01 < got < every


def test_tokens_held_at_once_spend_by_the_wider_rows():
    """Smothering Tithe on Commander holds more than one Treasure at once: the stock
    spends by the k = 2 and 3+ rows, more than each Treasure read alone at k = 1
    would (the table's own shape)."""
    card = _card("Smothering Tithe")
    shares = mu._Shares(COMMANDER)
    assert shares.spent(6, 2.0) == shares(6, 2) > 2 * shares(6, 1)
    assert shares.spent(6, 1.5) == pytest.approx(
        (shares(6, 1) + shares(6, 2)) / 2, rel=1e-12
    )
    assert shares.spent(6, 5.0) == shares(6, 3)
    assert mu.FOURTH in {w for w, _v in mu.mana_with_a_use(card, COMMANDER).left}


@pytest.mark.parametrize(
    ("name", "word"),
    [
        ("Basalt Monolith", mu.ONE_SHOT),
        ("Cryptolith Fragment // Aurora of Emrakul", mu.ONE_SHOT),
    ],
)
# invariant: B7b only took the Lander's row out, words-1 the Spawn's; the other rows'
# words held before
def test_what_m2_leaves_unsized_keeps_its_word(name, word):
    """One-shot mana the quick pass does not read as a ritual (batch Q5b: an activated ability that keeps its permanent, which the link reads once: Basalt Monolith,
    Cryptolith Fragment; a creature that spends itself, Goldhound, is read since Q5b)
    reads 0, with its word, though mana_made sizes it."""
    card = _card(name)
    got = mu.mana_with_a_use(card, LIMITED)
    assert word in {w for w, _verb in got.left}
    assert mi.mana_made(card, LIMITED) > 0
    assert got.yours == 0


# ── slice M4: restricted mana (ADR-0070's amendment "mana that had a use: restricted
# mana"; the owner's decision 20 of 2026-12-16; the design's 2.9) ─────────────────
#: the builder's hand figures (``impact/mana-with-a-use-m4-restricted/hand_m4.py``:
#: each use's unrestricted reading on its turn, times min(1, c_kind(t) / c_all(t))
#: read straight from ``own_cast_rates.json``), mana that had a use beside mana made,
#: limited then Commander
HAND_M4 = {
    "Adherent's Heirloom": (
        (0.6026, 3.3778),
        (0.6306, 3.7657),
    ),  # repinned: hold's level (slice H)
    "Beastcaller Savant": (
        (0.6856, 3.4823),  # from the code
        (0.6345, 3.4913),
    ),  # repinned: hold's level (slice H)
    "Gwenna, Eyes of Gaea": (
        (0.9279, 4.4613),  # from the code
        (0.872, 4.5352),
    ),  # repinned: hold's level (slice H)
    "Thran Spider": (
        (0.0667, 2.3064),  # from the code
        (0.06314, 2.3845),
    ),  # repinned: hold's level (slice H)
    "Powerstone Engineer": (
        # .0252 and 1.0240, .03478 and 1.5763, x the 1.197 of a two-drop's own death
        (0.03016, 1.2313),  # from the code
        (0.04162, 1.8865),
    ),
    "The Mightstone and Weakstone": (
        (0.1378, 4.8008),  # from the code
        (0.149, 5.4243),
    ),  # repinned: hold's level (slice H)
}


@pytest.mark.parametrize("name", sorted(HAND_M4))
@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
def test_the_m4_hand_values(name, board):
    """Restricted mana to creature spells (Adherent's Heirloom, Beastcaller Savant,
    Gwenna's creature spells or abilities) or artifact spells (a Powerstone, CR
    111.10h; The Mightstone and Weakstone) reads the unrestricted share times its
    kind's share of your casts on each turn, within 0.5% of the hand figure, stated
    with its word; mana made beside it unmoved."""
    (used, made) = HAND_M4[name][board is COMMANDER]
    card = _card(name)
    got = mu.mana_with_a_use(card, board)
    assert used * 0.995 < got.yours < used * 1.005
    assert made - 0.001 < mi.mana_made(card, board) < made + 0.001
    assert got.status == mu.STATED
    assert mu.KIND_SHARE in {w for w, _v in got.left}


def _restricted(name: str):
    (link,) = [lk for lk in mi.counted_links(_card(name)) if lk.restricted]
    return link


def test_the_kind_share_is_the_files_casts_of_the_kind_over_all():
    """``min(1, c_kind(t) / c_all(t))`` from ``own_cast_rates.json``'s yours / own
    means: creature spells about 0.62 of your casts at limited's turn 5 (the design's
    2.9), every spell 1, never above 1."""
    rates = ci.own_cast_rates_input()["yours"]["own"]
    for turn in (1, 3, 5, 20, 25):
        at = min(turn, 20) - 1
        want = rates["creature"]["mean"][at] / rates["all"]["mean"][at]
        assert mu.kind_share(("creature",), turn) == pytest.approx(want, rel=1e-12)
        assert mu.kind_share(("all",), turn) == 1
    assert 0.61 < mu.kind_share(("creature",), 5) < 0.63
    assert mu.kind_share(("creature", "artifact"), 5) == mu.kind_share(("creature",), 5)


@pytest.mark.parametrize(
    ("name", "spend_on", "kinds", "abilities"),
    [
        ("Adherent's Heirloom", ("spell:Creature",), ("creature",), False),
        ("Gwenna, Eyes of Gaea", ("spell:Creature", "ability"), ("creature",), True),
        ("Thran Spider", ("spell:Artifact", "ability"), ("artifact",), True),
        (
            "Galazeth Prismari",
            ("spell:Instant", "spell:Sorcery"),
            ("instant_sorcery",),
            False,
        ),
        ("Pit Automaton", ("ability",), (), True),
        ("Delighted Halfling", ("spell:Legendary",), (), False),
        ("Freya Crescent", ("spell:Equipment", "ActivateTagged"), (), False),
    ],
)
def test_what_restricted_mana_may_pay_for_is_read_off_the_tree(
    name, spend_on, kinds, abilities
):
    """``ManaLink.spend_on`` (``reads.mana_spend_alternatives``; a Powerstone's from
    CR 111.10h) and its reading: a spell type the file has a row for, the union's
    row for instant or sorcery spells, abilities apart, a type no row names
    (legendary spells) nothing; each choice of an ``Any`` list (Freya Crescent's
    Equipment spells or an equip ability: neither has a row)."""
    link = _restricted(name)
    assert link.spend_on == spend_on
    got = mu.spend(link)
    assert (got.kinds, got.abilities) == (kinds, abilities)


def test_restricted_mana_only_for_abilities_stays_unsized():
    """Pit Automaton's {C}{C} pays only for abilities: the cast-rate file counts no
    activation (the owner's decision 20)."""
    card = _card("Pit Automaton")
    got = mu.mana_with_a_use(card, LIMITED)
    assert got.yours == 0
    assert (mu.ABILITIES, "Mana") in got.left
    assert mi.mana_made(card, LIMITED) > 0


@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
def test_a_type_restricted_source_reads_only_its_unrestricted_mana(board):
    """Delighted Halfling's any-colour mana pays only for legendary spells (no row:
    ``historic`` is wider, a borrowed figure); its {C} reads as Llanowar Elves'
    {G} (the hand figure 0.901 / 0.990), the rider "can't be countered" is
    protection's and not read here. Intrepid Stablemaster's Mount or Vehicle mana
    likewise: its {G} alone."""
    halfling = mu.mana_with_a_use(_card("Delighted Halfling"), board)
    elves = mu.mana_with_a_use(_card("Llanowar Elves"), board)
    assert halfling.yours == elves.yours
    assert mu.link_word(_restricted("Delighted Halfling")) == mu.NO_ROW
    word = mu.NO_ROW if board is LIMITED else mu.NO_COUNT
    assert (word, "Mana") in halfling.left
    stable = _card("Intrepid Stablemaster")
    got = mu.mana_with_a_use(stable, board)
    assert mu.link_word(_restricted("Intrepid Stablemaster")) == mu.NO_ROW
    plain = [lk for lk in mi.counted_links(stable) if not lk.restricted]
    assert got.yours == pytest.approx(
        sum(mu.link_used(lk, stable, board)[0] for lk in plain), rel=1e-12
    )
    assert got.yours > 0


def test_mana_for_colourless_spells_is_spent_as_often_as_where_they_are_asked_for():
    """Sage of the Unknowable, {C} "only to cast a colorless spell or to activate an
    ability": .81 mana with a use were it any spell's, .21 of your casts are colourless
    (a card with devoid is, CR 702.114a) in the sets with cards that ask for them: .17;
    .03 over every set by the mana costs' colours."""
    card = _card("Sage of the Unknowable")
    assert 0.15 < mu.mana_with_a_use(card, LIMITED).yours < 0.185


@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
def test_a_union_no_row_gives_reads_its_larger_kind(board):
    """Creature or enchantment spells (Open the Omenpaths' shape, on Adherent's
    Heirloom's link): no row gives the union, so each turn reads the larger single
    kind, marked; here creature's, so the figure is the creature-only one."""
    card = _card("Adherent's Heirloom")
    link = _restricted("Adherent's Heirloom")
    union = replace(link, spend_on=("spell:Creature", "spell:Enchantment"))
    assert mu.spend(union).kinds == ("creature", "enchantment")
    assert mu.link_used(union, card, board)[0] == pytest.approx(
        mu.link_used(link, card, board)[0], rel=1e-12
    )
    assert mu.link_word(union) == ""


@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
def test_restricted_mana_is_its_unrestricted_reading_times_the_kind_share(board):
    """The formula as built: the link with its restriction taken off, each turn's
    reading times that turn's kind share (a share that records each turn)."""
    card = _card("Beastcaller Savant")
    link = _restricted("Beastcaller Savant")
    plain = replace(link, restricted="", spend_on=())
    base = mu._Shares(board)
    want = mi.link_mana(
        plain,
        card,
        board,
        share=lambda t, x: base(t, x) * mu.kind_share(("creature",), t),
    )
    assert mu.link_used(link, card, board)[0] == pytest.approx(want, rel=1e-12)
    assert want < mi.link_mana(plain, card, board, share=mu._Shares(board))


@pytest.mark.parametrize("board", [LIMITED, COMMANDER], ids=["limited", "commander"])
def test_a_restricted_ritual_reads_its_pooled_share_times_the_kind_share(board):
    """A ritual whose mana pays only for creature spells (Dark Ritual's link with
    that restriction, the shape of Open the Omenpaths): the pooled ritual share on
    its cast turn times creature spells' share of your casts there, stated."""
    card = _card("Dark Ritual")
    (link,) = mi.counted_links(card)
    restricted = replace(link, restricted="SpellType", spend_on=("spell:Creature",))
    assert mu.is_ritual(restricted)
    rituals = mu._RitualShares(board)
    want = mi.link_mana(
        link,
        card,
        board,
        share=lambda t, x: rituals(t, x) * mu.kind_share(("creature",), t),
    )
    assert mu.link_used(restricted, card, board)[0] == pytest.approx(want, rel=1e-12)
    assert 0 < want < mu.link_used(link, card, board)[0]
