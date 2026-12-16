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

import pytest

from mtg_utils import testkit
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
    "Sol Ring": ((2.834, 8.504), (3.206, 10.346)),
    "Mind Stone": ((1.110, 3.779), (1.316, 4.842)),
    "Llanowar Elves": ((0.901, 2.945), (0.990, 3.500)),
    "Rampant Growth": ((0.744, 2.899), (0.945, 4.151)),
    "Cultivate": ((0.627, 2.590), (0.836, 3.851)),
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
#: off ``data/tapped_land_price.json``): 0.893 / 1.432; in full 0.395 / 0.785, none
#: 2.167 / 2.817.
HART = {"limited": (0.893, 0.395, 2.167), "commander": (1.432, 0.785, 2.817)}


@pytest.mark.parametrize("board", ["limited", "commander"])
def test_the_asked_mana_counts_as_far_as_it_had_a_use(board):
    """The asked mana counts against the gain at the seam's use(t) on the turn it is
    paid: never in full, never nothing; the reading is stated."""
    (hand, full, none) = HART[board]
    got = mu.mana_with_a_use(_card("Burnished Hart"), im.BOARDS[board])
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
        ("Big Score", mu.TOKEN),
        ("Smothering Tithe", mu.TOKEN),
        ("Dark Ritual", mu.RITUAL),
        ("Lotus Petal", mu.RITUAL),
        ("Eldrazi Temple", mu.LAND_EXTRA),
        ("Beastcaller Savant", mu.RESTRICTED),
        ("Mana Flare", mu.SYMMETRIC),
        ("Exploration", mu.LAND_PLAY),
        ("Ancient Tomb", mu.LAND_EXTRA),
        ("Gaea's Cradle", mu.LAND_EXTRA),
        ("Azula, On the Hunt", mu.COMBAT),
        ("Lavinia, Foil to Conspiracy", mu.OPPONENT_TURN),
        ("Nissa, Worldwaker", mu.X_AMOUNT),
        ("Will Riker, First in the Field", mu.ONE_TURN),
        ("Simic Growth Chamber", mu.LAND_TAKEN),
        ("Lotus Field", mu.LAND_TAKEN),
        ("Crop Rotation", mu.SWAP),
        ("Knight of the Reliquary", mu.SWAP),
    ],
)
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
    ``deck-tune --values``)."""
    root = pathlib.Path(inspect.getfile(mu)).parents[2]
    readers = sorted(
        str(path.relative_to(root))
        for path in root.rglob("*.py")
        if path.name != "mana_use.py"
        and ("mana_use import" in (text := path.read_text()) or "mana_use as" in text)
    )
    assert readers == ["_analysis/links/families.py"]
