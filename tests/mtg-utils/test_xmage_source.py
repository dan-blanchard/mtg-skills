"""``_xmage.source``: a card file as text. Every text here is of our own making: invented
cards made of invented classes, in the shape XMage writes its files."""

from __future__ import annotations

import pytest

from mtg_utils._xmage.java import (
    UNREAD,
    Unread,
    show,
)
from mtg_utils._xmage.source import (
    Ability,
    NothingReadError,
    card_key,
    home,
    nodes,
    pieces_of,
    read_card,
)


def card(statements: str, *, fields: str = "", more: str = ""):
    """``read_card`` on an invented card whose constructor holds ``statements``."""
    return read_card(
        f"""
package invented;
/** @author nobody */
public final class GlumLantern extends CardImpl {{
    {fields}
    public GlumLantern(UUID ownerId, CardSetInfo setInfo) {{
        super(ownerId, setInfo, new CardType[]{{CardType.CREATURE}}, "{{1}}{{G}}");
        this.subtype.add(SubType.PLANT);
        this.power = new MageInt(2);
        {statements}
    }}

    private GlumLantern(final GlumLantern card) {{
        super(card);
    }}

    @Override
    public GlumLantern copy() {{
        return new GlumLantern(this);
    }}
}}
{more}
""",
        "GlumLantern",
    )


def trees(read) -> list[str]:
    return [show(ability) for ability in read.abilities]


def test_a_comment_stands_over_its_ability():
    read = card(
        """
        // Glow
        this.addAbility(GlowAbility.getInstance());

        // When Glum Lantern enters,
        // draw a card.
        this.addAbility(new EntersAbility(new DrawEffect(1), false)); // not this one
        this.addAbility(new QuietAbility());
        """
    )
    assert trees(read) == [
        "GlowAbility",
        "EntersAbility(DrawEffect(1), false)",
        "QuietAbility()",
    ]
    assert [a.text for a in read.abilities][:2] == [
        ["Glow"],
        ["When Glum Lantern enters,", "draw a card."],
    ]
    assert read.left == []


def test_a_variable_keeps_what_is_added_to_it():
    read = card(
        """
        // {1}, {T}: Destroy target weed.
        Ability ability = new PaidAbility(new DestroyEffect(), new TapCost());
        ability.addCost(new ManaCost<>("{1}" + "{G}"));
        // It may regrow.
        ability.addTarget(new WeedTarget(filter));
        this.addAbility(ability);
        """,
        fields="""
    private static final Filter filter = new Filter("weed");
    static { filter.add(SubType.WEED.getPredicate()); }
        """,
    )
    assert trees(read) == [
        (
            "PaidAbility(DestroyEffect(), TapCost())"
            ".addCost(ManaCost('{1}{G}'))"
            ".addTarget(WeedTarget(Filter('weed').add(SubType.WEED.getPredicate())))"
        )
    ]
    assert read.abilities[0].text == [
        "{1}, {T}: Destroy target weed.",
        "It may regrow.",
    ]


def test_a_copy_and_a_question_leave_the_first_alone():
    read = card(
        """
        Filter two = filter.copy();
        two.add(new TappedPredicate());
        this.addAbility(new OneAbility(filter, filter.getMessage()));
        this.addAbility(new TwoAbility(two));
        """,
        fields='private static final Filter filter = new Filter("weed");',
    )
    assert trees(read) == [
        "OneAbility(Filter('weed'), Filter('weed').getMessage())",
        "TwoAbility(Filter('weed').add(TappedPredicate()))",
    ]


def test_both_faces_and_the_spell():
    read = card(
        """
        // Draw two cards.
        this.getSpellAbility().addEffect(new DrawEffect(2));
        this.getSpellAbility().addTarget(new WeedTarget(1, 2));
        // Lose 1 life.
        this.getRightHalfCard().getSpellAbility().addEffect(new LoseEffect(-1));
        // Glow
        this.getLeftHalfCard().addAbility(GlowAbility.getInstance());
        // Rest
        this.getRightHalfCard().addAbility(new RestAbility(), new RestWatcher());
        this.getRightHalfCard().setPT(1, 1);
        this.finalizeOmen();
        """
    )
    assert [(a.face, show(a), a.text) for a in read.abilities] == [
        (
            1,
            "SPELL +addEffect:DrawEffect(2) +addTarget:WeedTarget(1, 2)",
            ["Draw two cards."],
        ),
        (2, "SPELL +addEffect:LoseEffect(-1)", ["Lose 1 life."]),
        (1, "GlowAbility", ["Glow"]),
        (2, "RestAbility()", ["Rest"]),
    ]
    assert read.left == []


def test_what_is_read_of_casts_sums_and_constants():
    read = card(
        """
        this.addAbility((Ability) new AAbility(Integer.MAX_VALUE, +1, 1 + 2));
        this.addAbility(new BAbility("the top " + count + " cards", new int[]{1, 2}));
        this.addAbility(new CAbility(CountValue.instance, Kinds.Inner.DEEP));
        """
    )
    assert trees(read) == [
        "AAbility(Integer.MAX_VALUE, 1, 3)",
        "BAbility('the top count cards', int[](1, 2))",
        "CAbility(CountValue, Kinds.Inner.DEEP)",
    ]


@pytest.mark.parametrize(
    "argument",
    [
        "new Effect() { void apply() { } }",
        "ability -> { ability.addEffect(new DrawEffect(1)); }",
        "(game, source) -> game.isNight()",
        "night ? new DrawEffect(1) : new DrawEffect(2)",
        "count * 2",
        "'x'",
        '"draw " + (night ? "one" : "two")',
    ],
)
def test_an_expression_it_does_not_know_is_said(argument):
    read = card(f"this.addAbility(new OddAbility({argument}));")
    assert [n.name for n in nodes(read.abilities[0])] == ["OddAbility", UNREAD]
    assert UNREAD in pieces_of(read.abilities[0])
    (unread,) = [n for n in nodes(read.abilities[0]) if isinstance(n, Unread)]
    assert str(unread.args[0]).split()


def test_a_statement_it_does_not_know_marks_what_it_names():
    read = card(
        """
        Ability ability = new PaidAbility(new DestroyEffect());
        for (Effect effect : ability.getEffects()) {
            effect.setDuration(Duration.Forever);
        }
        this.addAbility(ability);
        this.addAbility(new QuietAbility());
        if (night) {
            this.getSpellAbility().addEffect(new DrawEffect(1));
        } else {
            this.addAbility(new NightAbility());
        }
        // Glow
        this.addAbility(GlowAbility.getInstance());
        """
    )
    marked = {show(a): UNREAD in pieces_of(a) for a in read.abilities}
    assert marked == {
        "PaidAbility(DestroyEffect()).UNREAD()": True,
        "QuietAbility()": False,
        "SPELL +UNREAD:None": True,
        "GlowAbility": False,
    }
    assert [line.split()[0] for line in read.left] == ["for", "if", "else"]


def test_a_statement_about_a_part_of_an_ability_marks_the_ability():
    """ "Spend only red mana on X" (Crimson Hellkite)."""
    read = card(
        """
        Ability ability = new PaidAbility(new DestroyEffect());
        VariableCost cost = ability.getManaCostsToPay().getVariableCosts().get(0);
        if (cost instanceof VariableManaCost) { cost.setColorFilter(filterRed); }
        this.addAbility(ability);
        this.getSpellAbility().addEffect(new DrawEffect(1));
        """
    )
    marked = [UNREAD in pieces_of(one) for one in read.abilities]
    assert marked == [True, False]


def test_a_number_and_a_text_it_does_not_know_any_more():
    """Changed in a statement nobody reads, they are not what they were; before it they
    are."""
    read = card(
        """
        int count = 2;
        String words = "two";
        this.addAbility(new OneAbility(count, words));
        if (night) { count = 5; words = "five"; }
        this.addAbility(new OtherAbility(count, words));
        """
    )
    assert show(read.abilities[0]) == "OneAbility(2, 'two')"
    assert UNREAD not in pieces_of(read.abilities[0])
    later = read.abilities[1]
    assert [isinstance(arg, Unread) for arg in later.node.args] == [True, True]
    assert UNREAD in pieces_of(later)


def test_a_field_statement_it_does_not_know_is_left():
    read = card(
        "this.addAbility(new QuietAbility());",
        fields="static { Helper.fill(filter); } static final int SIZE = 2;",
    )
    assert [line.split()[0] for line in read.left] == ["Helper"]
    assert trees(read) == ["QuietAbility()"]


def test_without_braces_all_that_is_left_may_not_run():
    read = card(
        """
        this.addAbility(new QuietAbility());
        if (night)
            this.addAbility(new NightAbility());
        this.addAbility(new LateAbility());
        """
    )
    assert trees(read) == ["QuietAbility()"]
    assert [line.split()[0] for line in read.left] == ["if"]


def test_a_bracket_that_never_closes_is_no_shorter_card():
    with pytest.raises(ValueError, match="never closes"):
        read_card("class Glum { Glum() { this.add(new A(1;  } }", "Glum")


def test_an_unknown_call_on_the_card_is_left():
    read = card("this.doSomething(new DrawEffect(1)); Helper.build(this);")
    assert read.abilities == []
    assert [line.split()[0] for line in read.left] == ["this", "Helper"]


def test_an_ability_that_names_itself_ends():
    read = card(
        """
        Ability ability = new PaidAbility(new DestroyEffect());
        ability.addEffect(new AgainEffect(ability));
        this.addAbility(ability);
        """
    )
    assert trees(read) == [
        "PaidAbility(DestroyEffect()).addEffect(AgainEffect(PaidAbility<itself>))"
    ]
    assert pieces_of(read.abilities[0]) == {
        "PaidAbility",
        "DestroyEffect",
        "AgainEffect",
    }


def test_the_classes_a_file_declares_for_itself():
    read = card(
        "this.addAbility(new EntersAbility(new GlumLanternEffect()));",
        more="class GlumLanternEffect extends OneShotEffect { GlumLanternEffect() {} }",
    )
    assert read.own == {"GlumLanternEffect"}
    assert "GlumLanternEffect" in pieces_of(read.abilities[0])


def test_a_text_without_the_class_says_so():
    read = read_card("package invented;", "GlumLantern")
    assert (read.abilities, read.left) == ([], ["no constructor"])


def test_the_key_of_a_name():
    assert card_key("Æther-Lit Glûm, the 2nd") == "aetherlitglumthe2nd"


def test_no_folder_is_said(monkeypatch, tmp_path):
    monkeypatch.setenv("MTG_SKILLS_XMAGE", str(tmp_path))
    with pytest.raises(NothingReadError, match="NOTHING was compared"):
        home()


def test_an_ability_shows_as_one_line():
    assert repr(Ability(1, None)) == "SPELL"
