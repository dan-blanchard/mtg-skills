"""The pieces of ``_xmage.pieces``: each on a real card whose corrected record it must
equal, and what they refuse. The expressions are of our own writing: a class's name and
the order of its arguments. The cards come from the committed snapshot."""

from __future__ import annotations

import pytest
from _xmage_folder import LIBRARY_TEXTS, ability, folder, made, records, spell

from mtg_utils._xmage import compare, pieces, record
from mtg_utils._xmage.declared import Library
from mtg_utils._xmage.pieces import Unmapped
from mtg_utils._xmage.source import (
    card_key,
)

ENTERS = "EntersBattlefieldTriggeredAbility"
CREATURE = "TargetCreaturePermanent()"


@pytest.fixture(scope="module")
def library(tmp_path_factory):
    return Library(folder(tmp_path_factory.mktemp("xmage"), {}, LIBRARY_TEXTS))


def verdict(library, card: str, ability) -> tuple[str, list]:
    """How an ability compares with our record of the real card."""
    face = records(card).face(card_key(card.partition(" // ")[0]), 1)
    return compare.judge(ability, record.translate(library.resolved(ability)), face)


def destroy(target: str, *more: str):
    """ "Destroy target ..." with the filter it is made with."""
    return spell(
        f"DestroyTargetEffect({', '.join(more)})", aim=f"TargetPermanent({target})"
    )


def to_hand(target: str):
    """ "Return target ... card from your graveyard to your hand", as a spell."""
    return spell(
        "ReturnFromGraveyardToHandTargetEffect()",
        aim=f"TargetCardInYourGraveyard({target})",
    )


def digs(target: str):
    """The same as the permanent enters."""
    return made(
        f"{ENTERS}(new ReturnFromGraveyardToHandTargetEffect())",
        f"addTarget(new TargetCardInYourGraveyard({target}))",
    )


BASIC = ".add(SuperType.BASIC.getPredicate())"
TWICE_THE_HAND = spell(
    "GainLifeEffect(new MultipliedValue(CardsInControllerHandCount.ANY_SINGULAR, 2))"
)
EITHER = (
    ".add(Predicates.or("
    "CardType.ARTIFACT.getPredicate(), CardType.CREATURE.getPredicate()))"
)
WHILE = "Duration.WhileOnBattlefield"
ANOTHER = ".add(AnotherPredicate.instance)"
OPPONENTS = ".add(TargetController.OPPONENT.getControllerPredicate())"
YOURS = ".add(TargetController.YOU.getControllerPredicate())"
IS_AURA = ".add(SubType.AURA.getPredicate())"


def counted(which: str, lasts: str = "Duration.EndOfTurn") -> str:
    """ "This creature gets +1/+1 for each ..."."""
    size = f"new PermanentsOnBattlefieldCount(new {which})"
    return f"new BoostSourceEffect({size}, {size}, {lasts})"


X = "GetXValue.instance"
GAINS_TRAMPLE = "GainAbilityTargetEffect(TrampleAbility.getInstance())"
P1P1 = "CounterType.P1P1.createInstance()"
GROWS = f"new AddCountersSourceEffect({P1P1})"
DRAWS = "new DrawCardSourceControllerEffect(1)"
UNTIL_EOT = "Duration.EndOfTurn"
ELF = "new FilterControlledPermanent(SubType.ELF).add(AnotherPredicate.instance)"
#: A piece, a real card, and the card's ability as XMage puts it together.
HITS = "DealsCombatDamageToAPlayerTriggeredAbility"
A_BIRD = (
    "new PermanentsOnTheBattlefieldCondition("
    "new FilterControlledPermanent(SubType.BIRD))"
)
NO_UNTAPPED_LAND = (
    "new InvertCondition(new PermanentsOnTheBattlefieldCondition("
    "new FilterControlledLandPermanent().add(TappedPredicate.UNTAPPED)))"
)
UNLESS_PAID = "new CounterUnlessPaysEffect(new GenericManaCost"


def later(effect: str) -> str:
    """An effect that makes the delayed trigger ``effect``."""
    return f"CreateDelayedTriggeredAbilityEffect(new {effect})"


def among(first: str, *others: str, after: str = ""):
    """A spell that is a choice among ``first`` and the modes ``others``."""
    lines = [f"this.getSpellAbility().addMode(new Mode(new {e});" for e in others]
    text = f"this.getSpellAbility().addEffect(new {first});"
    return ability("\n".join([text, *lines, after]))


RAGE = spell(
    "BoostTargetEffect(2, 0)",
    "GainAbilityTargetEffect(HasteAbility.getInstance())",
    later(
        "WhenTargetDiesDelayedTriggeredAbility("
        "new CreateTokenEffect(new PaleSleuthToken()))"
    ),
    aim="TargetControlledCreaturePermanent()",
)
STEP_LATER = made(
    f"SimpleActivatedAbility(new BoostTargetEffect(2, 2, {UNTIL_EOT}), "
    "new GenericManaCost(3))",
    "addCost(new TapSourceCost())",
    "addTarget(new TargetControlledCreaturePermanent())",
    "addEffect(new "
    + later(
        "AtTheBeginOfNextEndStepDelayedTriggeredAbility(new ReturnToHandTargetEffect())"
    )
    + ")",
)
HIDES = made(
    f"SimpleStaticAbility(new CantBlockSourceEffect({WHILE}))",
    "addEffect(new CantBeBlockedSourceEffect())",
)
GROUNDED = made(
    "SimpleStaticAbility(new ConditionalRestrictionEffect("
    f"new CantAttackSourceEffect({WHILE}), new PermanentsOnTheBattlefieldCondition("
    "new FilterControlledPermanent(SubType.WOLF).add(AnotherPredicate.instance), "
    'ComparisonType.FEWER_THAN, 2), "unless you control two more"))'
)
ROWS = {
    "ConditionalOneShotEffect": (
        "Dazzling Denial",
        spell(
            f"ConditionalOneShotEffect({UNLESS_PAID}(4)), {UNLESS_PAID}(2)), "
            f'{A_BIRD}, "instead")',
            aim="TargetSpell()",
        ),
    ),
    "ConditionalContinuousEffect": (
        "Gaelicat",
        made(
            "SimpleStaticAbility(new ConditionalContinuousEffect("
            f"new BoostSourceEffect(2, 0, {WHILE}), "
            "new PermanentsOnTheBattlefieldCondition(new FilterArtifactPermanent(), "
            'ComparisonType.MORE_THAN, 1, true), "as long as you control two"))'
        ),
    ),
    "ConditionalRestrictionEffect": ("Chief Warg's Company", GROUNDED),
    "CantAttackSourceEffect": ("Chief Warg's Company", GROUNDED),
    "CantBlockSourceEffect": ("Marang River Prowler", HIDES),
    "CantBeBlockedSourceEffect": ("Marang River Prowler", HIDES),
    "InvertCondition": (
        "Fen Stalker",
        made(
            "SimpleStaticAbility(new ConditionalContinuousEffect("
            f"new GainAbilitySourceEffect(FearAbility.getInstance(), {WHILE}), "
            f'{NO_UNTAPPED_LAND}, "as long as you control no untapped lands"))'
        ),
    ),
    "AddContinuousEffectToGame": (
        "Might of the Meek",
        spell(
            GAINS_TRAMPLE,
            "ConditionalOneShotEffect(new AddContinuousEffectToGame("
            "new BoostTargetEffect(1, 0)), new PermanentsOnTheBattlefieldCondition("
            "new FilterControlledPermanent(SubType.MOUSE)))",
            "DrawCardSourceControllerEffect(1)",
            aim=CREATURE,
        ),
    ),
    "CreateDelayedTriggeredAbilityEffect": ("Felonious Rage", RAGE),
    "WhenTargetDiesDelayedTriggeredAbility": ("Felonious Rage", RAGE),
    "AtTheBeginOfNextEndStepDelayedTriggeredAbility": ("Dragon Mask", STEP_LATER),
    "AtTheBeginOfNextUpkeepDelayedTriggeredAbility": (
        "Blessed Wine",
        spell(
            "GainLifeEffect(1)",
            "CreateDelayedTriggeredAbilityEffect("
            f"new AtTheBeginOfNextUpkeepDelayedTriggeredAbility({DRAWS}), false)",
        ),
    ),
    "AtTheEndOfCombatDelayedTriggeredAbility": (
        "Scrappy Bruiser",
        made(
            "AttacksTriggeredAbility(new BoostTargetEffect(2, 0))",
            f"addEffect(new {GAINS_TRAMPLE})",
            "addEffect(new "
            + later(
                "AtTheEndOfCombatDelayedTriggeredAbility(new ReturnToHandTargetEffect())"
            )
            + ")",
            "addTarget(new TargetPermanent(0, 1, new FilterAttackingCreature()))",
        ),
    ),
    "GetEmblemEffect": (
        "Tezzeret, Artifice Master",
        made("LoyaltyAbility(new GetEmblemEffect(new SearchingEmblem()), -9)"),
    ),
    "Mode": (
        "Borrowed Grace",
        among(
            f"BoostControlledEffect(2, 0, {UNTIL_EOT})",
            f"BoostControlledEffect(0, 2, {UNTIL_EOT}))",
            after="this.getSpellAbility().getModes().setMinModes(1);"
            "this.getSpellAbility().getModes().setMaxModes(2);",
        ),
    ),
    "EntwineAbility": ("Gravedig", made('EntwineAbility("{2}")')),
    "EscapeAbility": ("Pharika's Spawn", made('EscapeAbility(this, "{5}{B}", 3)')),
    "MadnessAbility": (
        "Big Game Hunter",
        made('MadnessAbility(new ManaCostsImpl<>("{B}"))'),
    ),
    "AsEntersBattlefieldAbility": (
        "Blood Crypt",
        made(
            "AsEntersBattlefieldAbility(new TapSourceUnlessPaysEffect("
            'new PayLifeCost(2)), "you may pay 2 life")'
        ),
    ),
    "ChooseCreatureTypeEffect": (
        "Arcane Adaptation",
        made(
            "AsEntersBattlefieldAbility(new ChooseCreatureTypeEffect(Outcome.Neutral))"
        ),
    ),
    "ChooseColorEffect": (
        "Black Dragon Gate",
        made(
            'AsEntersBattlefieldAbility(new ChooseColorEffect(Outcome.Neutral, "Black"))'
        ),
    ),
    "PayLifeCost": (
        "Mana Confluence",
        made("AnyColorManaAbility()", "addCost(new PayLifeCost(1))"),
    ),
    "SacrificeTargetCost": (
        "Zuran Orb",
        made(
            "SimpleActivatedAbility(new GainLifeEffect(2), "
            "new SacrificeTargetCost(new FilterControlledLandPermanent()))"
        ),
    ),
    "DiscardCardCost": (
        "Noose Constrictor",
        made(
            f"SimpleActivatedAbility(new BoostSourceEffect(1, 1, {UNTIL_EOT}), "
            "new DiscardCardCost())"
        ),
    ),
    "MyTurnCondition": (
        "Vona, Butcher of Magan",
        made(
            "ActivateIfConditionActivatedAbility(new DestroyTargetEffect(), "
            "new TapSourceCost(), MyTurnCondition.instance)",
            "addCost(new PayLifeCost(7))",
            "addTarget(new TargetNonlandPermanent())",
        ),
    ),
    "PermanentsOnTheBattlefieldCondition": (
        "Dwynen's Elite",
        made(
            f"{ENTERS}(new CreateTokenEffect(new MossElfToken()))",
            f"withInterveningIf(new PermanentsOnTheBattlefieldCondition({ELF}))",
        ),
    ),
    "BeginningOfEndStepTriggeredAbility": (
        "Howlpack Alpha",
        made(
            "BeginningOfEndStepTriggeredAbility("
            "new CreateTokenEffect(new GrayWolfToken()))"
        ),
    ),
    "BeginningOfCombatTriggeredAbility": (
        "Ornery Tumblewagg",
        made(
            f"BeginningOfCombatTriggeredAbility(new AddCountersTargetEffect({P1P1}))",
            f"addTarget(new {CREATURE})",
        ),
    ),
    "DealsCombatDamageToAPlayerTriggeredAbility": (
        "Jin Sakai, Ghost of Tsushima",
        made(f"DealsCombatDamageToAPlayerTriggeredAbility({DRAWS})"),
    ),
    "SpellCastControllerTriggeredAbility": (
        "Beast Whisperer",
        made(
            f"SpellCastControllerTriggeredAbility({DRAWS}, "
            "new FilterCreatureSpell(), false)"
        ),
    ),
    "DiesCreatureTriggeredAbility": (
        "Ob Nixilis, Unshackled",
        made(f"DiesCreatureTriggeredAbility({GROWS}, false, true)"),
    ),
    "EntersBattlefieldControlledTriggeredAbility": (
        "Bishop of Wings",
        made(
            "EntersBattlefieldControlledTriggeredAbility(new GainLifeEffect(4), "
            "new FilterControlledPermanent(SubType.ANGEL))"
        ),
    ),
    "DrawNthCardTriggeredAbility": (
        "Jolrael, Mwonvuli Recluse",
        made(
            "DrawNthCardTriggeredAbility("
            "new CreateTokenEffect(new PlainCatToken()), false, 2)"
        ),
    ),
    "CastSourceTriggeredAbility": (
        "Wretched Gryff",
        made(f"CastSourceTriggeredAbility({DRAWS})"),
    ),
    "EntersBattlefieldAttachToTarget": (
        "Thunder Lasso",
        made("EntersBattlefieldAttachToTarget()"),
    ),
    "OrTriggeredAbility": (
        "Up the Beanstalk",
        made(
            f'OrTriggeredAbility(Zone.BATTLEFIELD, {DRAWS}, false, "When", '
            f"new {ENTERS}(null), new SpellCastControllerTriggeredAbility(null, "
            "new FilterSpell().add("
            "new ManaValuePredicate(ComparisonType.OR_GREATER, 5)), false))"
        ),
    ),
    "ActivateIfConditionActivatedAbility": (
        "Underhanded Designs",
        made(
            "ActivateIfConditionActivatedAbility(new DestroyTargetEffect(), "
            'new ManaCostsImpl<>("{1}{B}"), new PermanentsOnTheBattlefieldCondition('
            "new FilterControlledArtifactPermanent(), ComparisonType.MORE_THAN, 1))",
            "addCost(new SacrificeSourceCost())",
            f"addTarget(new {CREATURE})",
        ),
    ),
    "LimitedTimesPerTurnActivatedAbility": (
        "Blazing Rootwalla",
        made(
            "LimitedTimesPerTurnActivatedAbility(Zone.BATTLEFIELD, "
            f"new BoostSourceEffect(2, 0, {UNTIL_EOT}), "
            'new ManaCostsImpl<>("{R}"))'
        ),
    ),
    "AnyColorManaAbility": ("Armored Scrapgorger", made("AnyColorManaAbility()")),
    "AttacksEachCombatStaticAbility": (
        "Alpine Guide",
        made("AttacksEachCombatStaticAbility()"),
    ),
    "TargetAnyTargetAmount": (
        "Twin Bolt",
        spell("DamageMultiEffect()", aim="TargetAnyTargetAmount(2)"),
    ),
    "TargetCreaturePermanentAmount": (
        "Aerial Volley",
        spell(
            "DamageMultiEffect()",
            aim="TargetCreaturePermanentAmount(3, new FilterCreaturePermanent()"
            ".add(new AbilityPredicate(FlyingAbility.class)))",
        ),
    ),
    "SimpleEvasionAbility": (
        "Elder Spawn",
        made(
            "SimpleEvasionAbility(new CantBeBlockedByCreaturesSourceEffect("
            "new FilterCreaturePermanent().add(new ColorPredicate(ObjectColor.RED)), "
            "Duration.WhileOnBattlefield))"
        ),
    ),
    "GainAbilityAttachedEffect": (
        "Fireshrieker",
        made(
            "SimpleStaticAbility(new GainAbilityAttachedEffect(DoubleStrikeAbility.getInstance(), AttachmentType.EQUIPMENT))"
        ),
    ),
    "GainAbilityControlledEffect": (
        "Fervor",
        made(
            "SimpleStaticAbility(new GainAbilityControlledEffect(HasteAbility.getInstance(), Duration.WhileOnBattlefield, new FilterCreaturePermanent(), false))"
        ),
    ),
    "GainAbilityAllEffect": (
        "Concordant Crossroads",
        made(
            "SimpleStaticAbility(new GainAbilityAllEffect(HasteAbility.getInstance(), Duration.WhileOnBattlefield, new FilterCreaturePermanent()))"
        ),
    ),
    "AttachEffect": (
        "Cranial Plating",
        made(
            'SimpleActivatedAbility(new AttachEffect(Outcome.BoostCreature), new ManaCostsImpl<>("{B}{B}"))',
            "addTarget(new TargetControlledCreaturePermanent())",
        ),
    ),
    "BoostEnchantedEffect": (
        "Dead Weight",
        made(
            "SimpleStaticAbility(new BoostEnchantedEffect(-2, -2, Duration.WhileOnBattlefield))"
        ),
    ),
    "BoostEquippedEffect": (
        "Bone Saw",
        made("SimpleStaticAbility(new BoostEquippedEffect(1, 0))"),
    ),
    "AddCountersSourceEffect": (
        "Walking Ballista",
        made(
            "SimpleActivatedAbility(new AddCountersSourceEffect(CounterType.P1P1.createInstance(1)), new GenericManaCost(4))"
        ),
    ),
    "ReturnToHandTargetEffect": (
        "Unsummon",
        spell("ReturnToHandTargetEffect()", aim="TargetCreaturePermanent()"),
    ),
    "TapTargetEffect": (
        "Crippling Chill",
        spell(
            "TapTargetEffect()",
            "DontUntapInControllersNextUntapStepTargetEffect()",
            "DrawCardSourceControllerEffect(1)",
            aim="TargetCreaturePermanent()",
        ),
    ),
    "LoseLifeSourceControllerEffect": (
        "Infernal Grasp",
        spell(
            "DestroyTargetEffect()",
            "LoseLifeSourceControllerEffect(2)",
            aim="TargetCreaturePermanent()",
        ),
    ),
    "DamageAllEffect": (
        "Pyroclasm",
        spell("DamageAllEffect(2, new FilterCreaturePermanent())"),
    ),
    "DamageMultiEffect": (
        "Forked Bolt",
        spell("DamageMultiEffect()", aim="TargetAnyTargetAmount(2)"),
    ),
    "MillCardsControllerEffect": (
        "Perpetual Timepiece",
        made(
            "SimpleActivatedAbility(new MillCardsControllerEffect(2), new TapSourceCost())"
        ),
    ),
    "InvestigateEffect": (
        "Thraben Inspector",
        made("EntersBattlefieldTriggeredAbility(new InvestigateEffect(), false)"),
    ),
    "LookLibraryAndPickControllerEffect": (
        "Impulse",
        spell(
            "LookLibraryAndPickControllerEffect(4, 1, PutCards.HAND, PutCards.BOTTOM_ANY)"
        ),
    ),
    "CounterUnlessPaysEffect": (
        "Mana Leak",
        spell("CounterUnlessPaysEffect(new GenericManaCost(3))", aim="TargetSpell()"),
    ),
    "GainControlTargetEffect": (
        "Agent of Treachery",
        made(
            "EntersBattlefieldTriggeredAbility(new GainControlTargetEffect(Duration.Custom))",
            "addTarget(new TargetPermanent())",
        ),
    ),
    "SetBasePowerToughnessSourceEffect": (
        "Maro",
        made(
            "SimpleStaticAbility(Zone.ALL, new SetBasePowerToughnessSourceEffect(CardsInControllerHandCount.ANY))"
        ),
    ),
    "BecomesCreatureSourceEffect": (
        "Treetop Village",
        made(
            'SimpleActivatedAbility(new BecomesCreatureSourceEffect(new CreatureToken(3, 3, "a", SubType.APE).withColor("G").withAbility(TrampleAbility.getInstance()), CardType.LAND, Duration.EndOfTurn), new ManaCostsImpl<>("{1}{G}"))'
        ),
    ),
    "CantBeBlockedByCreaturesSourceEffect": (
        "Elder Spawn",
        made(
            "SimpleEvasionAbility(new CantBeBlockedByCreaturesSourceEffect(new FilterCreaturePermanent().add(new ColorPredicate(ObjectColor.RED)), Duration.WhileOnBattlefield))"
        ),
    ),
    "DontUntapInControllersNextUntapStepTargetEffect": (
        "Ajani Vengeant",
        made(
            "LoyaltyAbility(new DontUntapInControllersNextUntapStepTargetEffect(), 1)",
            "addTarget(new TargetPermanent())",
        ),
    ),
    "SpellCostReductionSourceEffect": (
        "Blasphemous Act",
        made(
            "SimpleStaticAbility(Zone.ALL, new SpellCostReductionSourceEffect(new PermanentsOnBattlefieldCount(new FilterCreaturePermanent())))"
        ),
    ),
    "SpellCostReductionForEachSourceEffect": (
        "Khalni Hydra",
        made(
            'SimpleStaticAbility(Zone.ALL, new SpellCostReductionForEachSourceEffect(new ManaCostsImpl<>("{G}"), new PermanentsOnBattlefieldCount(new FilterControlledCreaturePermanent().add(new ColorPredicate(ObjectColor.GREEN)))))'
        ),
    ),
    "SpellsCostReductionControllerEffect": (
        "Ruby Medallion",
        made(
            "SimpleStaticAbility(new SpellsCostReductionControllerEffect(new FilterCard().add(new ColorPredicate(ObjectColor.RED)), 1))"
        ),
    ),
    "CopyTargetStackObjectEffect": (
        "Twincast",
        spell(
            "CopyTargetStackObjectEffect()",
            aim="TargetSpell(new FilterSpell().add(Predicates.or(CardType.INSTANT.getPredicate(), CardType.SORCERY.getPredicate())))",
        ),
    ),
    "ExileTopXMayPlayUntilEffect": (
        "Light Up the Stage",
        spell("ExileTopXMayPlayUntilEffect(2, Duration.UntilEndOfYourNextTurn)"),
    ),
    "MaximumHandSizeControllerEffect": (
        "Reliquary Tower",
        made(
            "SimpleStaticAbility(new MaximumHandSizeControllerEffect(Integer.MAX_VALUE, Duration.WhileOnBattlefield, HandSizeModification.SET))"
        ),
    ),
    "GainAbilitySourceEffect": (
        "Vector Asp",
        made(
            'SimpleActivatedAbility(new GainAbilitySourceEffect(InfectAbility.getInstance(), Duration.EndOfTurn), new ManaCostsImpl<>("{B}"))'
        ),
    ),
    "ManaCostsImpl": (
        "Spectral Sailor",
        made(
            "SimpleActivatedAbility("
            'new DrawCardSourceControllerEffect(1), new ManaCostsImpl<>("{3}{U}"))'
        ),
    ),
    "GenericManaCost": (
        "Campfire",
        made(
            "SimpleActivatedAbility(new GainLifeEffect(2), new GenericManaCost(1))",
            "addCost(new TapSourceCost())",
        ),
    ),
    "TapSourceCost": (
        "Arcanis the Omnipotent",
        made(
            "SimpleActivatedAbility("
            "new DrawCardSourceControllerEffect(3), new TapSourceCost())"
        ),
    ),
    "SacrificeSourceCost": (
        "Commander's Sphere",
        made(
            "SimpleActivatedAbility("
            "new DrawCardSourceControllerEffect(1), new SacrificeSourceCost())"
        ),
    ),
    "TargetCreaturePermanent": (
        "Dragon's Prey",
        spell("DestroyTargetEffect()", aim=CREATURE),
    ),
    "TargetPermanent": (
        "Vindicate",
        spell("DestroyTargetEffect()", aim="TargetPermanent()"),
    ),
    "TargetAnyTarget": (
        "Lightning Bolt",
        spell("DamageTargetEffect(3)", aim="TargetAnyTarget()"),
    ),
    "DrawCardSourceControllerEffect": (
        "Divination",
        spell("DrawCardSourceControllerEffect(2)"),
    ),
    "GainLifeEffect": ("Sacred Nectar", spell("GainLifeEffect(4)")),
    "DamageTargetEffect": (
        "Death Spark",
        spell("DamageTargetEffect(1)", aim="TargetAnyTarget()"),
    ),
    "DestroyTargetEffect": (
        "Terror",
        spell(
            "DestroyTargetEffect(true)",
            aim="TargetPermanent(new FilterCreaturePermanent()"
            ".add(Predicates.not(CardType.ARTIFACT.getPredicate()))"
            ".add(Predicates.not(new ColorPredicate(ObjectColor.BLACK))))",
        ),
    ),
    "AddCountersTargetEffect": (
        "Blight Rot",
        spell(
            "AddCountersTargetEffect(CounterType.M1M1.createInstance(4))", aim=CREATURE
        ),
    ),
    "BoostTargetEffect": ("Infuriate", spell("BoostTargetEffect(3, 2)", aim=CREATURE)),
    "GainAbilityTargetEffect": (
        "Assault Strobe",
        spell(
            "GainAbilityTargetEffect("
            "DoubleStrikeAbility.getInstance(), Duration.EndOfTurn)",
            aim=CREATURE,
        ),
    ),
    "CreateTokenEffect": (
        "Bloodline Keeper // Lord of Lineage",
        made(
            "SimpleActivatedAbility("
            "new CreateTokenEffect(new NightBloodToken()), new TapSourceCost())"
        ),
    ),
    "BoostSourceEffect": (
        "Cave People",
        made(
            "AttacksTriggeredAbility("
            "new BoostSourceEffect(1, -2, Duration.EndOfTurn), false)"
        ),
    ),
    "FilterControlledEnchantmentPermanent": (
        "Slumbering Keepguard",
        made(
            f"SimpleActivatedAbility({counted('FilterControlledEnchantmentPermanent()')}, "
            'new ManaCostsImpl<>("{2}{W}"))'
        ),
    ),
    "BoostControlledEffect": (
        "Charge",
        spell("BoostControlledEffect(1, 1, Duration.EndOfTurn)"),
    ),
    ENTERS: ("Foot Ninjas", made(f"{ENTERS}(new GainLifeEffect(3))")),
    "AttacksTriggeredAbility": (
        "Teacher's Pest",
        made("AttacksTriggeredAbility(new GainLifeEffect(1))"),
    ),
    "SimpleActivatedAbility": (
        "Overgrown Arch",
        made(
            "SimpleActivatedAbility("
            "Zone.BATTLEFIELD, new GainLifeEffect(1), new TapSourceCost())"
        ),
    ),
    "LoyaltyAbility": (
        "Garruk Relentless // Garruk, the Veil-Cursed",
        made("LoyaltyAbility(new CreateTokenEffect(new GrayWolfToken()), 0)"),
    ),
    "SimpleStaticAbility": (
        "Sylvan Anthem",
        made(
            f"SimpleStaticAbility(new BoostControlledEffect(1, 1, {WHILE}, "
            "new FilterCreaturePermanent()"
            ".add(new ColorPredicate(ObjectColor.GREEN)), false))"
        ),
    ),
    "SagaAbility": (
        "History of Benalia",
        made(
            "SagaAbility(this)",
            "addChapterEffect(this, SagaChapter.CHAPTER_I, SagaChapter.CHAPTER_II, "
            "new CreateTokenEffect(new PaleKnightToken()))",
            "addChapterEffect(this, SagaChapter.CHAPTER_III, new BoostControlledEffect("
            "2, 1, Duration.EndOfTurn, new FilterControlledPermanent(SubType.KNIGHT)))",
        ),
    ),
    "DoIfCostPaid": (
        "Carefree Swinemaster",
        made(
            "AttacksTriggeredAbility(new DoIfCostPaid(new CreateTokenEffect("
            'new MudBoarToken(), 1, true, true), new ManaCostsImpl<>("{1}{G}")))'
        ),
    ),
    "GetXValue": ("Blaze", spell(f"DamageTargetEffect({X})", aim="TargetAnyTarget()")),
    "PermanentsOnBattlefieldCount": (
        "Peach Garden Oath",
        spell(
            "GainLifeEffect(new PermanentsOnBattlefieldCount("
            "new FilterControlledCreaturePermanent(), 2))"
        ),
    ),
    # -- filters
    "FilterArtifactOrEnchantmentPermanent": (
        "Disenchant",
        destroy("new FilterArtifactOrEnchantmentPermanent()"),
    ),
    "FilterArtifactPermanent": (
        "Oxidize",
        destroy("new FilterArtifactPermanent()", "true"),
    ),
    "FilterAttackingCreature": (
        "Goliath Truck",
        made(
            "AttacksTriggeredAbility(new AddCountersTargetEffect("
            "CounterType.P1P1.createInstance(2)))",
            f"addTarget(new TargetPermanent(new FilterAttackingCreature(){ANOTHER}))",
        ),
    ),
    "FilterControlledArtifactPermanent": (
        "Zabaz, the Glimmerwasp",
        made(
            "SimpleActivatedAbility("
            'new DestroyTargetEffect(), new ManaCostsImpl<>("{R}"))',
            "addTarget(new TargetPermanent(new FilterControlledArtifactPermanent()))",
        ),
    ),
    "FilterControlledCreaturePermanent": (
        "Tishana, Voice of Thunder",
        made(
            f"{ENTERS}(new DrawCardSourceControllerEffect("
            "new PermanentsOnBattlefieldCount(new FilterControlledCreaturePermanent())))"
        ),
    ),
    "FilterControlledLandPermanent": (
        "Nissa, Voice of Zendikar",
        made(
            "LoyaltyAbility(new GainLifeEffect("
            "new PermanentsOnBattlefieldCount(new FilterControlledLandPermanent())), -7)",
            "addEffect(new DrawCardSourceControllerEffect("
            "new PermanentsOnBattlefieldCount(new FilterControlledLandPermanent())))",
        ),
    ),
    "FilterControlledPermanent": (
        "Beorn the Fierce",
        made(
            f"SimpleStaticAbility(new BoostControlledEffect(2, 2, {WHILE}, "
            "new FilterControlledPermanent(SubType.BEAR), true))"
        ),
    ),
    "FilterCreatureOrPlaneswalkerPermanent": (
        "Annie Joins Up",
        made(
            f"{ENTERS}(new DamageTargetEffect(5))",
            "addTarget(new TargetPermanent("
            f"new FilterCreatureOrPlaneswalkerPermanent(){OPPONENTS}))",
        ),
    ),
    "FilterCreaturePermanent": (
        "Hex",
        spell(
            "DestroyTargetEffect()",
            aim="TargetPermanent(6, new FilterCreaturePermanent())",
        ),
    ),
    "FilterEnchantmentPermanent": (
        "Peace and Quiet",
        spell(
            "DestroyTargetEffect()",
            aim="TargetPermanent(2, new FilterEnchantmentPermanent())",
        ),
    ),
    "FilterLandPermanent": ("Stone Rain", destroy("new FilterLandPermanent()")),
    "FilterNonlandPermanent": (
        "Meteor Golem",
        made(
            f"{ENTERS}(new DestroyTargetEffect())",
            f"addTarget(new TargetPermanent(new FilterNonlandPermanent(){OPPONENTS}))",
        ),
    ),
    "FilterOpponentsCreaturePermanent": (
        "Spring-Loaded Sawblades",
        made(
            f"{ENTERS}(new DamageTargetEffect(5))",
            "addTarget(new TargetPermanent(new FilterOpponentsCreaturePermanent()"
            ".add(TappedPredicate.TAPPED)))",
        ),
    ),
    "FilterPermanent": (
        "Acid Web Spider",
        made(
            f"{ENTERS}(new DestroyTargetEffect(), true)",
            "addTarget(new TargetPermanent(new FilterPermanent(SubType.EQUIPMENT)))",
        ),
    ),
    "FilterPlaneswalkerPermanent": (
        "Jace's Projection",
        made(
            "SimpleActivatedAbility(new AddCountersTargetEffect("
            "CounterType.LOYALTY.createInstance()), "
            'new ManaCostsImpl<>("{3}{U}"))',
            "addTarget(new TargetPermanent(new FilterPlaneswalkerPermanent(SubType.JACE)))",
        ),
    ),
    # -- what narrows a filter
    "AnotherPredicate": (
        "The Scorpion God",
        made(
            "SimpleActivatedAbility(new AddCountersTargetEffect("
            "CounterType.M1M1.createInstance()), "
            'new ManaCostsImpl<>("{1}{B}{R}"))',
            f"addTarget(new TargetPermanent(new FilterCreaturePermanent(){ANOTHER}))",
        ),
    ),
    "TappedPredicate.TAPPED": (
        "Assassinate",
        destroy("new FilterCreaturePermanent().add(TappedPredicate.TAPPED)"),
    ),
    "TappedPredicate.UNTAPPED": (
        "Asphyxiate",
        destroy("new FilterCreaturePermanent().add(TappedPredicate.UNTAPPED)"),
    ),
    "AttackingPredicate": (
        "Fervent Champion",
        made(
            "AttacksTriggeredAbility(new BoostTargetEffect(1, 0))",
            "addTarget(new TargetPermanent(new FilterControlledPermanent(SubType.KNIGHT)"
            f".add(AttackingPredicate.instance){ANOTHER}))",
        ),
    ),
    "ColorPredicate": (
        "Dark Betrayal",
        destroy(
            "new FilterCreaturePermanent().add(new ColorPredicate(ObjectColor.BLACK))"
        ),
    ),
    "AbilityPredicate": (
        "Plummet",
        destroy(
            "new FilterCreaturePermanent()"
            ".add(new AbilityPredicate(FlyingAbility.class))"
        ),
    ),
    "PowerPredicate": (
        "Cruel Cut",
        destroy(
            "new FilterCreaturePermanent()"
            ".add(new PowerPredicate(ComparisonType.FEWER_THAN, 3))"
        ),
    ),
    "ManaValuePredicate": (
        "Smother",
        spell(
            "DestroyTargetEffect(true)",
            aim="TargetPermanent(new FilterCreaturePermanent()"
            ".add(new ManaValuePredicate(ComparisonType.FEWER_THAN, 4)))",
        ),
    ),
    "NamePredicate": (
        "Cleric of the Forward Order",
        made(
            f"{ENTERS}(new GainLifeEffect(new PermanentsOnBattlefieldCount("
            "new FilterCreaturePermanent()"
            f'.add(new NamePredicate("Cleric of the Forward Order")){YOURS}, 2)))'
        ),
    ),
    # -- counted numbers
    "SourcePermanentPowerValue.NOT_NEGATIVE": (
        "Leafkin Avenger",
        made(
            "SimpleActivatedAbility("
            "new DamageTargetEffect(SourcePermanentPowerValue.NOT_NEGATIVE), "
            'new ManaCostsImpl<>("{7}{R}"))',
            "addTarget(new TargetPlayerOrPlaneswalker())",
        ),
    ),
    "CardsInControllerHandCount.ANY": (
        "Master the Way",
        spell(
            "DrawCardSourceControllerEffect(1)",
            "DamageTargetEffect(CardsInControllerHandCount.ANY)",
            aim="TargetAnyTarget()",
        ),
    ),
    "CardsInControllerHandCount.ANY_SINGULAR": ("Gerrard's Wisdom", TWICE_THE_HAND),
    "MultipliedValue": ("Gerrard's Wisdom", TWICE_THE_HAND),
    "ControllerGainedLifeCount": (
        "Gumdrop Poisoner",
        made(
            f"{ENTERS}(new BoostTargetEffect("
            "new SignInversionDynamicValue(ControllerGainedLifeCount.instance), "
            "new SignInversionDynamicValue(ControllerGainedLifeCount.instance)))",
            "addTarget(new TargetCreaturePermanent(0, 1))",
        ),
    ),
    "SignInversionDynamicValue": (
        "Death Wind",
        spell(
            f"BoostTargetEffect(new SignInversionDynamicValue({X}), "
            f"new SignInversionDynamicValue({X}))",
            aim=CREATURE,
        ),
    ),
    # -- targets, and what is done to them
    "TargetControlledCreaturePermanent": (
        "Finch Formation",
        made(
            f"{ENTERS}(new GainAbilityTargetEffect(FlyingAbility.getInstance()))",
            "addTarget(new TargetControlledCreaturePermanent())",
        ),
    ),
    "TargetAttackingCreature": (
        "Fierce Retribution",
        spell("DestroyTargetEffect()", aim="TargetAttackingCreature()"),
    ),
    "TargetNonlandPermanent": (
        "Drag to the Roots",
        spell("DestroyTargetEffect()", aim="TargetNonlandPermanent()"),
    ),
    "TargetCreatureOrPlaneswalker": (
        "Assassin's Ink",
        spell("DestroyTargetEffect()", aim="TargetCreatureOrPlaneswalker()"),
    ),
    "TargetPlayerOrPlaneswalker": (
        "Lava Axe",
        spell("DamageTargetEffect(5)", aim="TargetPlayerOrPlaneswalker()"),
    ),
    "TargetPlayer": ("Mind Rot", spell("DiscardTargetEffect(2)", aim="TargetPlayer()")),
    "DiscardTargetEffect": (
        "Hymn to Tourach",
        spell("DiscardTargetEffect(2, true)", aim="TargetPlayer()"),
    ),
    "DrawCardTargetEffect": (
        "Ancestral Recall",
        spell("DrawCardTargetEffect(3)", aim="TargetPlayer()"),
    ),
    "MillCardsTargetEffect": (
        "Glimpse the Unthinkable",
        spell("MillCardsTargetEffect(10)", aim="TargetPlayer()"),
    ),
    "TargetOpponent": (
        "Bump in the Night",
        spell("LoseLifeTargetEffect(3)", aim="TargetOpponent()"),
    ),
    "LoseLifeTargetEffect": (
        "Sign in Blood",
        spell(
            "DrawCardTargetEffect(2)", "LoseLifeTargetEffect(2)", aim="TargetPlayer()"
        ),
    ),
    "ExileTargetEffect": ("Deadly Rollick", spell("ExileTargetEffect()", aim=CREATURE)),
    "TargetCardInGraveyard": (
        "Afterthought Sentry",
        made(
            "AttacksTriggeredAbility(new ExileTargetEffect())",
            "addTarget(new TargetCardInGraveyard(0, 1))",
        ),
    ),
    "CounterTargetEffect": (
        "Brush Off",
        spell("CounterTargetEffect()", aim="TargetSpell()"),
    ),
    "TargetSpell": ("Brush Off", spell("CounterTargetEffect()", aim="TargetSpell()")),
    "FilterCreatureSpell": (
        "Essence Scatter",
        spell("CounterTargetEffect()", aim="TargetSpell(new FilterCreatureSpell())"),
    ),
    "FilterSpell": (
        "Fierce Guardianship",
        spell(
            "CounterTargetEffect()",
            aim="TargetSpell(new FilterSpell()"
            ".add(Predicates.not(CardType.CREATURE.getPredicate())))",
        ),
    ),
    "SecondTargetPointer": (
        "Trap Essence",
        spell(
            "CounterTargetEffect()",
            "AddCountersTargetEffect(CounterType.P1P1.createInstance(2))"
            ".setTargetPointer(new SecondTargetPointer())",
            aim="TargetSpell(new FilterCreatureSpell()), "
            "new TargetCreaturePermanent(0, 1)",
        ),
    ),
    # -- what is looked for in a library
    "TargetCardInLibrary": (
        "Rampant Growth",
        spell(
            "SearchLibraryPutInPlayEffect("
            f"new TargetCardInLibrary(new FilterLandCard(){BASIC}), true)"
        ),
    ),
    "SearchLibraryPutInPlayEffect": (
        "Wood Elves",
        made(
            f"{ENTERS}(new SearchLibraryPutInPlayEffect(new TargetCardInLibrary("
            "new FilterCard().add(SubType.FOREST.getPredicate())), false))"
        ),
    ),
    "SearchLibraryPutInHandEffect": (
        "Fabricate",
        spell(
            "SearchLibraryPutInHandEffect("
            "new TargetCardInLibrary(new FilterArtifactCard()), true)"
        ),
    ),
    "FilterBasicCard": (
        "Ambitious Farmhand",
        made(
            f"{ENTERS}(new SearchLibraryPutInHandEffect(new TargetCardInLibrary("
            "new FilterBasicCard(SubType.PLAINS)), true), true)"
        ),
    ),
    "TargetCardInYourGraveyard": ("Regrowth", to_hand("")),
    "ReturnFromGraveyardToHandTargetEffect": ("Regrowth", to_hand("")),
    "ReturnFromGraveyardToBattlefieldTargetEffect": (
        "Breath of Life",
        spell(
            "ReturnFromGraveyardToBattlefieldTargetEffect()",
            aim="TargetCardInYourGraveyard(new FilterCreatureCard())",
        ),
    ),
    "FilterCreatureCard": ("Raise Dead", to_hand("new FilterCreatureCard()")),
    "FilterLandCard": ("Life from the Loam", to_hand("0, 3, new FilterLandCard()")),
    "FilterArtifactCard": (
        "Tezzeret, Master of the Bridge",
        made(
            "LoyaltyAbility(new ReturnFromGraveyardToHandTargetEffect(), -3)",
            "addTarget(new TargetCardInYourGraveyard(new FilterArtifactCard()))",
        ),
    ),
    "FilterCard": ("Interceptor Mechan", digs(f"new FilterCard(){EITHER}")),
    "FilterInstantOrSorceryCard": (
        "Archaeomancer",
        digs("new FilterInstantOrSorceryCard()"),
    ),
    "FilterNonlandCard": (
        "Warden of the Eye",
        digs(
            "new FilterNonlandCard()"
            ".add(Predicates.not(CardType.CREATURE.getPredicate()))"
        ),
    ),
    "FilterPermanentCard": ("Elvish Regrower", digs("new FilterPermanentCard()")),
}


@pytest.mark.parametrize("piece", ROWS)
def test_a_piece_says_what_our_record_of_a_real_card_says(library, piece):
    card, ability = ROWS[piece]
    assert piece in compare.pieces_of(ability)
    # the third chapter of the Saga that proves them is a boost of "Knights"
    how = compare.BUT_CREATURE if piece == "SagaAbility" else "same"
    assert verdict(library, card, ability) == (how, [])


def test_every_piece_has_its_card_or_says_it_has_none():
    assert set(ROWS) | pieces.UNPROVEN == set(pieces.PIECES)
    assert not set(ROWS) & pieces.UNPROVEN


@pytest.mark.parametrize(
    ("card", "ability"),
    [
        (  # the three lands of an entwine cost
            "Betrayal of Flesh",
            made(
                "EntwineAbility(new SacrificeTargetCost(3, new FilterLandPermanent()))"
            ),
        ),
        (  # and what happens where it is not paid
            "Pippin's Bravery",
            spell(
                "DoIfCostPaid(new BoostTargetEffect(4, 4), new BoostTargetEffect(2, 2), "
                "new SacrificeTargetCost(new FilterControlledPermanent(SubType.FOOD)))",
                aim=CREATURE,
            ),
        ),
        (  # only what is there itself is given up
            "Impaler Shrike",
            made(
                "DealsCombatDamageToAPlayerTriggeredAbility(new DoIfCostPaid("
                "new DrawCardSourceControllerEffect(3), new SacrificeSourceCost()), "
                "false)"
            ),
        ),
        (
            "Arrogant Poet",
            made(
                "AttacksTriggeredAbility(new DoIfCostPaid(new GainAbilitySourceEffect("
                f"FlyingAbility.getInstance(), {UNTIL_EOT}), new PayLifeCost(2)), false)"
            ),
        ),
        (
            "Academy Raider",
            made(f"{HITS}(new DoIfCostPaid({DRAWS}, new DiscardCardCost()), false)"),
        ),
        (  # what is so is asked of one instruction alone
            "Rapier Wit",
            spell(
                "TapTargetEffect()",
                "ConditionalOneShotEffect(new AddCountersTargetEffect("
                "CounterType.STUN.createInstance()), MyTurnCondition.instance)",
                "DrawCardSourceControllerEffect(1)",
                aim=CREATURE,
            ),
        ),
        (  # each mode has the target it says itself
            "Blue Elemental Blast",
            ability(
                "this.getSpellAbility().addEffect(new CounterTargetEffect());"
                "this.getSpellAbility().addTarget(new TargetSpell(new FilterSpell()"
                ".add(new ColorPredicate(ObjectColor.RED))));"
                "this.getSpellAbility().addMode(new Mode(new DestroyTargetEffect())"
                ".addTarget(new TargetPermanent(new FilterPermanent()"
                ".add(new ColorPredicate(ObjectColor.RED)))));"
            ),
        ),
        (  # and so have those of an activated ability
            "Breya, Etherium Shaper",
            made(
                "SimpleActivatedAbility(new DamageTargetEffect(3), "
                "new GenericManaCost(2))",
                "addCost(new SacrificeTargetCost(2, new FilterArtifactPermanent()))",
                "addTarget(new TargetPlayerOrPlaneswalker())",
                f"addMode(new Mode(new BoostTargetEffect(-4, -4, {UNTIL_EOT}))"
                ".addTarget(new TargetCreaturePermanent()))",
                "addMode(new Mode(new GainLifeEffect(5)))",
            ),
        ),
        (  # the damaged player is handed to the effect as its target
            "Banshee of the Dread Choir",
            made(
                "DealsCombatDamageToAPlayerTriggeredAbility("
                "new DiscardTargetEffect(1), false, true)"
            ),
        ),
        (  # eight or more, in a trigger's own condition
            "Kyoshi Warrior Exemplars",
            made(
                f"AttacksTriggeredAbility(new BoostControlledEffect(2, 2, {UNTIL_EOT}))",
                "withInterveningIf(new PermanentsOnTheBattlefieldCondition("
                "new FilterControlledLandPermanent(), ComparisonType.MORE_THAN, 7))",
            ),
        ),
        (
            "Adelbert Steiner",
            made(
                "SimpleStaticAbility("
                f"{counted('FilterControlledPermanent(SubType.EQUIPMENT)', WHILE)})"
            ),
        ),
        (  # its zone is said in our record, and in XMage's by the count's name
            "Squirrel Mob",
            made(
                "SimpleStaticAbility("
                f"{counted(f'FilterPermanent(SubType.SQUIRREL){ANOTHER}', WHILE)})"
            ),
        ),
        (  # an Aura is an enchantment, said or not
            "Herald of Amity",
            made(
                "AttacksTriggeredAbility("
                + counted(f"FilterEnchantmentPermanent(){IS_AURA}{YOURS}")
                + ", false)"
            ),
        ),
        (  # what attacks is a creature, said or not
            "Duskborne Skymarcher",
            made(
                "SimpleActivatedAbility(new BoostTargetEffect(1, 1), "
                'new ManaCostsImpl<>("{W}"))',
                "addCost(new TapSourceCost())",
                "addTarget(new TargetPermanent(new FilterAttackingCreature()"
                ".add(SubType.VAMPIRE.getPredicate())))",
            ),
        ),
        (
            "Fowl Strike",
            spell(
                "DestroyTargetEffect()",
                aim="TargetPermanent(StaticFilters.FILTER_FLIER)",
            ),
        ),
        (
            "Dark Betrayal",
            spell(
                "DestroyTargetEffect()",
                aim="TargetPermanent(new FilterCreaturePermanent()"
                ".add(new ColorPredicate(ObjectColor.BLACK)))",
            ),
        ),
        (
            "Acidic Slime",
            made(
                f"{ENTERS}(new DestroyTargetEffect(), false)",
                "addTarget(new TargetPermanent(new FilterPermanent().add(Predicates.or("
                "CardType.ARTIFACT.getPredicate(), CardType.ENCHANTMENT.getPredicate(), "
                "CardType.LAND.getPredicate()))))",
            ),
        ),
        (
            "Meteor Golem",
            made(
                f"{ENTERS}(new DestroyTargetEffect())",
                "addTarget(new TargetPermanent(new FilterNonlandPermanent()"
                ".add(TargetController.OPPONENT.getControllerPredicate())))",
            ),
        ),
        (
            "Goliath Truck",
            made(
                "AttacksTriggeredAbility(new AddCountersTargetEffect("
                "CounterType.P1P1.createInstance(2)))",
                "addTarget(new TargetPermanent("
                "new FilterAttackingCreature().add(AnotherPredicate.instance)))",
            ),
        ),
        (
            "Felidar Savior",
            made(
                f"{ENTERS}(new AddCountersTargetEffect("
                "CounterType.P1P1.createInstance(), Outcome.BoostCreature))",
                "addTarget(new TargetPermanent(0, 2, new FilterControlledPermanent()"
                ".add(CardType.CREATURE.getPredicate()).add(AnotherPredicate.instance)))",
            ),
        ),
        (
            "Beorn the Fierce",
            made(
                f"SimpleStaticAbility(new BoostControlledEffect(2, 2, {WHILE}, "
                "new FilterControlledPermanent(SubType.BEAR), true))"
            ),
        ),
        (
            "Heightened Reflexes",
            spell(
                "BoostTargetEffect(1, 0, Duration.EndOfTurn)",
                "AddCountersTargetEffect(CounterType.FIRST_STRIKE.createInstance())"
                '.setText("it")',
                aim=CREATURE,
            ),
        ),
        (
            "Hymn to Tourach",
            spell("DiscardTargetEffect(2, true)", aim="TargetPlayer()"),
        ),
        (  # cards of a kind that are permanents too
            "Bladewing the Risen",
            made(
                f"{ENTERS}(new ReturnFromGraveyardToBattlefieldTargetEffect(), true)",
                "addTarget(new TargetCardInYourGraveyard("
                "new FilterPermanentCard(SubType.DRAGON)))",
            ),
        ),
        (  # one instruction of ours for both players
            "Loran of the Third Path",
            made(
                "SimpleActivatedAbility("
                "new DrawCardSourceControllerEffect(1), new TapSourceCost())",
                "addEffect(new DrawCardTargetEffect(1))",
                "addTarget(new TargetOpponent())",
            ),
        ),
        (
            "Hero's Demise",
            destroy(
                "new FilterCreaturePermanent().add(SuperType.LEGENDARY.getPredicate())"
            ),
        ),
        (
            "Despark",
            spell(
                "ExileTargetEffect()",
                aim="TargetPermanent(new FilterPermanent()"
                ".add(new ManaValuePredicate(ComparisonType.MORE_THAN, 3)))",
            ),
        ),
        (  # a counter on a player is an instruction of another name
            "Mirelurk Queen",
            made(
                f"{ENTERS}(new AddCountersTargetEffect("
                "CounterType.RAD.createInstance(2)))",
                "addTarget(new TargetPlayer())",
            ),
        ),
        (  # up to two
            "Archaeomancer's Map",
            made(
                f"{ENTERS}(new SearchLibraryPutInHandEffect(new TargetCardInLibrary("
                "0, 2, new FilterBasicCard(SubType.PLAINS)), true))"
            ),
        ),
        (  # any number, which is a constant of Java's
            "Gathering Throng",
            made(
                f"{ENTERS}(new SearchLibraryPutInHandEffect(new TargetCardInLibrary("
                "0, Integer.MAX_VALUE, new FilterCard()"
                '.add(new NamePredicate("Gathering Throng"))), true), true)'
            ),
        ),
        (
            "Awaken the Bear",
            spell("BoostTargetEffect(3, 3)", GAINS_TRAMPLE, aim=CREATURE),
        ),
    ],
    ids=lambda x: x if isinstance(x, str) else "",
)
def test_filters_counts_and_a_second_effect_on_the_same_target(library, card, ability):
    assert verdict(library, card, ability) == ("same", [])


# -- what is refused, each beside a neighbour that is read -----------------------------------


DRAW = "new DrawCardSourceControllerEffect(1)"
CHAPTERS = (
    f"addChapterEffect(this, SagaChapter.CHAPTER_I, SagaChapter.CHAPTER_II, {DRAW})"
)
A_LAND = "CardType.LAND.getPredicate()"
FLYING = "FlyingAbility.class"
ON_LAND = (
    "new GainAbilityAttachedEffect(ShroudAbility.getInstance(), AttachmentType.AURA"
)
BLOCKED = "new CantBeBlockedByCreaturesSourceEffect(new FilterCreaturePermanent().add("
HAND_SIZE = "new MaximumHandSizeControllerEffect(4, "
CASTS = f"SpellCastControllerTriggeredAbility({DRAW}, false)"
ATTACKS = "new AttacksTriggeredAbility("
TAPS = "new TapSourceCost()"
MINE = "MyTurnCondition.instance"
NOT_SO = (
    "new InvertCondition(new PermanentsOnTheBattlefieldCondition("
    "new FilterCreaturePermanent(), ComparisonType."
)
GIVES_UP = "new SacrificeTargetCost(new FilterCreaturePermanent()"
WHILE_MINE = f"new ConditionalContinuousEffect(new BoostSourceEffect(1, 1, {WHILE}), "
GROWS_MORE = f"new BoostSourceEffect(2, 2, {WHILE})"
DEEP = "new ConditionalContinuousEffect("
NEXT_END = "AtTheBeginOfNextEndStepDelayedTriggeredAbility("
BACK_LATER = later(f"{NEXT_END}new ReturnToHandTargetEffect())")
REFUSED = {
    "a keyword for what is on a land": (
        made(f"SimpleStaticAbility({ON_LAND}))"),
        made(
            f'SimpleStaticAbility({ON_LAND}, Duration.WhileOnBattlefield, "x", "land"))'
        ),
        "GainAbilityAttachedEffect on land",
    ),
    "blocked by all but a kind": (
        made(
            f"SimpleEvasionAbility({BLOCKED}CardType.ARTIFACT.getPredicate()), {WHILE}))"
        ),
        made(
            f"SimpleEvasionAbility({BLOCKED}"
            f"Predicates.not(CardType.ARTIFACT.getPredicate())), {WHILE}))"
        ),
        "CantBeBlockedByCreaturesSourceEffect: by all but",
    ),
    "a step of a player nobody knows": (
        made(
            f"BeginningOfEndStepTriggeredAbility(TargetController.ANY, {DRAW}, false)"
        ),
        made(
            "BeginningOfEndStepTriggeredAbility("
            f"TargetController.ENCHANTED, {DRAW}, false)"
        ),
        "the step of TargetController.ENCHANTED",
    ),
    "a trigger in a zone nobody knows": (
        made(
            "SpellCastControllerTriggeredAbility(Zone.GRAVEYARD, "
            f"{DRAW}, new FilterSpell(), false, SetTargetPointer.NONE)"
        ),
        made(
            "SpellCastControllerTriggeredAbility(Zone.EXILED, "
            f"{DRAW}, new FilterSpell(), false, SetTargetPointer.NONE)"
        ),
        "SpellCastControllerTriggeredAbility in Zone.EXILED",
    ),
    "a limit that is not once": (
        made(f"{CASTS}", "setTriggersLimitEachTurn(1)"),
        made(f"{CASTS}", "setTriggersLimitEachTurn(2)"),
        "SpellCastControllerTriggeredAbility.setTriggersLimitEachTurn otherwise",
    ),
    "a limit beside another": (
        made(f"{CASTS}", "setTriggersLimitEachTurn(1)"),
        made(f"DrawNthCardTriggeredAbility({DRAW})", "setTriggersLimitEachTurn(1)"),
        "DrawNthCardTriggeredAbility: two constraints",
    ),
    "a turn beside another": (
        made(f"{CASTS}", "withTriggerCondition(MyTurnCondition.instance)"),
        made(
            f"BeginningOfCombatTriggeredAbility({DRAW})",
            "withTriggerCondition(MyTurnCondition.instance)",
        ),
        "two: constraint",
    ),
    "what the event hands over beside a target": (
        made(f"{HITS}(new DiscardTargetEffect(1), false, true)"),
        made(
            f"{HITS}(new DiscardTargetEffect(1), false, true)",
            "addTarget(new TargetPlayer())",
        ),
        "a target no effect takes",
    ),
    "a trigger in an or with an effect": (
        made(
            f"OrTriggeredAbility(Zone.ALL, {DRAW}, new {ENTERS}(null), {ATTACKS}null))"
        ),
        made(
            f"OrTriggeredAbility(Zone.ALL, {DRAW}, new {ENTERS}(null), {ATTACKS}{DRAW}))"
        ),
        "OrTriggeredAbility: an effect of AttacksTriggeredAbility",
    ),
    "an activation only if a number is otherwise": (
        made(f"ActivateIfConditionActivatedAbility({DRAW}, {TAPS}, {MINE})"),
        made(
            f"ActivateIfConditionActivatedAbility({DRAW}, {TAPS}, "
            f"new InvertCondition({MINE}))"
        ),
        "activation only: InvertCondition",
    ),
    "the other way round of exactly a number": (
        made(f"{ENTERS}({DRAW})", f"withInterveningIf({NOT_SO}MORE_THAN, 2)))"),
        made(f"{ENTERS}({DRAW})", f"withInterveningIf({NOT_SO}EQUAL_TO, 2)))"),
        "InvertCondition: exactly 2",
    ),
    "a cost that is what another player controls": (
        made(f"SimpleActivatedAbility({DRAW}, {GIVES_UP}))"),
        made(f"SimpleActivatedAbility({DRAW}, {GIVES_UP}{OPPONENTS}))"),
        "SacrificeTargetCost otherwise",
    ),
    "a hand's size for a time": (
        made(f"SimpleStaticAbility({HAND_SIZE}{WHILE}, HandSizeModification.SET))"),
        made(
            f"SimpleStaticAbility({HAND_SIZE}Duration.EndOfTurn, HandSizeModification.SET))"
        ),
        "Duration.EndOfTurn",
    ),
    "a divided number counted as the spell is cast": (
        spell("DamageMultiEffect()", aim="TargetAnyTargetAmount(GetXValue.instance)"),
        spell(
            "DamageMultiEffect()",
            aim="TargetAnyTargetAmount(CardsInControllerHandCount.ANY)",
        ),
        "TargetAnyTargetAmount: a counted number",
    ),
    "a counter's number said twice": (
        spell("AddCountersSourceEffect(CounterType.P1P1.createInstance(), 2)"),
        spell("AddCountersSourceEffect(CounterType.P1P1.createInstance(2), 3)"),
        "AddCountersSourceEffect: two numbers",
    ),
    "a boost without a duration": (
        made(
            "AttacksTriggeredAbility(new BoostSourceEffect(1, 1, Duration.EndOfTurn))"
        ),
        made("AttacksTriggeredAbility(new BoostSourceEffect(1, 1))"),
        "BoostSourceEffect without its duration",
    ),
    "a boost that stands, on a target": (
        spell("BoostTargetEffect(1, 1)", aim=CREATURE),
        spell(f"BoostTargetEffect(1, 1, {WHILE})", aim=CREATURE),
        "Duration.WhileOnBattlefield",
    ),
    "a keyword gained by a card": (
        spell(GAINS_TRAMPLE, aim=CREATURE),
        spell(
            "GainAbilityTargetEffect("
            'TrampleAbility.getInstance(), Duration.EndOfTurn, "it has", true)',
            aim=CREATURE,
        ),
        "argument true",
    ),
    "a power compared in no known way": (
        destroy(
            "new FilterPermanent().add(new PowerPredicate(ComparisonType.EQUAL_TO, 2))"
        ),
        destroy(
            "new FilterPermanent().add(new PowerPredicate(ComparisonType.NONE, 2))"
        ),
        "PowerPredicate otherwise",
    ),
    "no name": (
        destroy('new FilterPermanent().add(new NamePredicate("Glum"))'),
        destroy("new FilterPermanent().add(new NamePredicate())"),
        "NamePredicate otherwise",
    ),
    "a card looked for with no filter of ours": (
        spell("SearchLibraryPutInHandEffect(new TargetCardInLibrary(), false)"),
        spell("SearchLibraryPutInHandEffect(new TargetCardInHand(), false)"),
        "TargetCardInHand",
    ),
    "a card in YOUR graveyard that an opponent controls": (
        to_hand("new FilterPermanentCard()"),
        to_hand(
            "new FilterPermanentCard().add(TargetController.OPPONENT"
            ".getControllerPredicate())"
        ),
        "TargetCardInYourGraveyard: two filters",
    ),
    "a player of a kind": (
        spell("LoseLifeTargetEffect(1)", aim="TargetPlayer(0, 1)"),
        spell("LoseLifeTargetEffect(1)", aim="TargetPlayer(new FilterPlayer())"),
        "argument FilterPlayer",
    ),
    "no number": (
        spell("GainLifeEffect(4)"),
        spell("GainLifeEffect()"),
        "GainLifeEffect without its argument",
    ),
    "no number to draw": (
        spell("DrawCardSourceControllerEffect(1)"),
        spell("DrawCardSourceControllerEffect()"),
        "DrawCardSourceControllerEffect without its argument",
    ),
    "no number of damage": (
        spell("DamageTargetEffect(1)", aim=CREATURE),
        spell("DamageTargetEffect()", aim=CREATURE),
        "DamageTargetEffect without its argument",
    ),
    "one size of a boost": (
        spell("BoostTargetEffect(1, 1)", aim=CREATURE),
        spell("BoostTargetEffect(1)", aim=CREATURE),
        "BoostTargetEffect without its argument",
    ),
    "no token": (
        spell("CreateTokenEffect(new GrayWolfToken())"),
        spell("CreateTokenEffect()"),
        "CreateTokenEffect without its token",
    ),
    "a call on a token": (
        spell("CreateTokenEffect(new GrayWolfToken())"),
        spell(
            "CreateTokenEffect("
            "new GrayWolfToken().withAbility(FlyingAbility.getInstance()))"
        ),
        "GrayWolfToken.withAbility",
    ),
    "a call on a predicate": (
        destroy("new FilterPermanent().add(TappedPredicate.TAPPED)"),
        destroy("new FilterPermanent().add(TappedPredicate.TAPPED.negate())"),
        "TappedPredicate.TAPPED.negate",
    ),
    "not this, nor that": (
        destroy(f"new FilterPermanent().add(Predicates.not({A_LAND}))"),
        destroy(f"new FilterPermanent().add(Predicates.not({A_LAND}, {A_LAND}))"),
        "Predicates.not",
    ),
    "a kind with an argument": (
        destroy(f"new FilterPermanent().add({A_LAND})"),
        destroy("new FilterPermanent().add(CardType.LAND.getPredicate(5))"),
        "CardType.LAND.getPredicate",
    ),
    "no keyword": (
        destroy(f"new FilterPermanent().add(new AbilityPredicate({FLYING}))"),
        destroy("new FilterPermanent().add(new AbilityPredicate())"),
        "AbilityPredicate without its argument",
    ),
    "two keywords": (
        destroy(f"new FilterPermanent().add(new AbilityPredicate({FLYING}))"),
        destroy(f"new FilterPermanent().add(new AbilityPredicate({FLYING}, 2))"),
        "argument 2",
    ),
    "no colour": (
        destroy("new FilterPermanent().add(new ColorPredicate(ObjectColor.RED))"),
        destroy("new FilterPermanent().add(new ColorPredicate())"),
        "ColorPredicate without its argument",
    ),
    "an argument more": (
        spell("GainLifeEffect(4)"),
        spell("GainLifeEffect(4, 5)"),
        "argument 5",
    ),
    "a counted number": (
        spell("GainLifeEffect(4)"),
        spell("GainLifeEffect(GlumCount.instance)"),
        "GlumCount",
    ),
    "a call": (
        spell('GainLifeEffect(4).setText("gain")'),
        spell("GainLifeEffect(4).setValue(3)"),
        "GainLifeEffect.setValue",
    ),
    "a duration": (
        spell("BoostTargetEffect(1, 1, Duration.EndOfTurn)", aim=CREATURE),
        spell("BoostTargetEffect(1, 1, Duration.EndOfGame)", aim=CREATURE),
        "Duration.EndOfGame",
    ),
    "a piece": (
        made(f"{ENTERS}({DRAW})"),
        made("GlumTriggeredAbility(new DrawCardSourceControllerEffect(1))"),
        "GlumTriggeredAbility",
    ),
    "a call on the ability": (
        made(f"{ENTERS}({DRAW}, true)", "setAbilityWord(AbilityWord.GLUM)"),
        made(f"{ENTERS}({DRAW}, true)", "setDoOnlyOnceEachTurn(true)"),
        f"{ENTERS}.setDoOnlyOnceEachTurn",
    ),
    "a condition": (
        made(f"{ENTERS}({DRAW})"),
        made(f"{ENTERS}({DRAW})", "withInterveningIf(GlumCondition.instance)"),
        "GlumCondition",
    ),
    "a number in a cost's place": (
        made(f"SimpleActivatedAbility({DRAW}, new TapSourceCost())"),
        made(
            f"SimpleActivatedAbility({DRAW}, "
            "new PermanentsOnBattlefieldCount(new FilterPermanent()))"
        ),
        "PermanentsOnBattlefieldCount is no cost",
    ),
    "a filter in a number's place": (
        spell(
            "GainLifeEffect(new PermanentsOnBattlefieldCount(new FilterPermanent()))"
        ),
        spell("GainLifeEffect(new FilterPermanent())"),
        "FilterPermanent is no amount",
    ),
    "what happens only where nobody pays": (
        spell(
            "DoIfCostPaid(new GainLifeEffect(1), new GainLifeEffect(2), "
            "new GenericManaCost(1))"
        ),
        spell("DoIfCostPaid(null, new GainLifeEffect(2), new GenericManaCost(1))"),
        "DoIfCostPaid only where it is not paid",
    ),
    "a payment that is a tap": (
        spell("DoIfCostPaid(new GainLifeEffect(1), new SacrificeSourceCost())"),
        spell("DoIfCostPaid(new GainLifeEffect(1), new TapSourceCost())"),
        "DoIfCostPaid: a tap",
    ),
    "what holds while it is not so": (
        made(f"SimpleStaticAbility({WHILE_MINE}{MINE}))"),
        made(f"SimpleStaticAbility({WHILE_MINE}{GROWS_MORE}, {MINE}))"),
        "ConditionalContinuousEffect with an otherwise",
    ),
    "two conditions of one rule": (
        made(f"SimpleStaticAbility({WHILE_MINE}{MINE}))"),
        made(f"SimpleStaticAbility({DEEP}{WHILE_MINE}{MINE}), {MINE}))"),
        "ConditionalContinuousEffect: two conditions",
    ),
    "a restriction for a time": (
        made("SimpleStaticAbility(new CantBlockSourceEffect())"),
        made(f"SimpleStaticAbility(new CantBlockSourceEffect({UNTIL_EOT}))"),
        "CantBlockSourceEffect for Duration.EndOfTurn",
    ),
    "a delayed trigger of a step nobody knows": (
        spell(later(f"{NEXT_END}{DRAW}, TargetController.YOU)")),
        spell(later(f"{NEXT_END}{DRAW}, TargetController.OPPONENT)")),
        "AtTheBeginOfNextEndStepDelayedTriggeredAbility of OPPONENT",
    ),
    "a delayed trigger that is not handed the target": (
        made(
            f"SimpleActivatedAbility(new {BACK_LATER}, {TAPS})",
            f"addTarget(new {CREATURE})",
        ),
        made(
            f"SimpleActivatedAbility(new {BACK_LATER[:-1]}, false), {TAPS})",
            f"addTarget(new {CREATURE})",
        ),
        "CreateDelayedTriggeredAbilityEffect: no target",
    ),
    "an emblem of a class nobody has": (
        made("LoyaltyAbility(new GetEmblemEffect(new SearchingEmblem()), -9)"),
        made("LoyaltyAbility(new GetEmblemEffect(new NoEmblem()), -9)"),
        "emblem NoEmblem",
    ),
    "another cost to escape": (
        made('EscapeAbility(this, "{R}", 3)'),
        made('EscapeAbility(this, "{R}", 3, new PayLifeCost(2))'),
        "EscapeAbility for more",
    ),
    "a madness that costs life": (
        made('MadnessAbility(new ManaCostsImpl<>("{B}"))'),
        made("MadnessAbility(new PayLifeCost(2))"),
        "MadnessAbility otherwise",
    ),
    "a Saga told another last chapter": (
        made("SagaAbility(this, SagaChapter.CHAPTER_II)", CHAPTERS),
        made("SagaAbility(this, SagaChapter.CHAPTER_IV)", CHAPTERS),
        "SagaAbility: last chapter",
    ),
    "a Saga read ahead": (
        made("SagaAbility(this, SagaChapter.CHAPTER_II)", CHAPTERS),
        made("SagaAbility(this, SagaChapter.CHAPTER_II, true)", CHAPTERS),
        "argument true",
    ),
    "a chapter of no effect": (
        made("SagaAbility(this, SagaChapter.CHAPTER_II)", CHAPTERS),
        made(
            "SagaAbility(this, SagaChapter.CHAPTER_II)",
            "addChapterEffect(this, SagaChapter.CHAPTER_II)",
        ),
        "SagaAbility.addChapterEffect",
    ),
    "a mana symbol": (
        made(f'SimpleActivatedAbility({DRAW}, new ManaCostsImpl<>("{{X}}{{U/P}}"))'),
        made(f'SimpleActivatedAbility({DRAW}, new ManaCostsImpl<>("{{Y}}{{U}}"))'),
        "mana symbol {Y}",
    ),
    "a cost in words": (
        made(f'SimpleActivatedAbility({DRAW}, new ManaCostsImpl<>("{{2}}"))'),
        made(f'SimpleActivatedAbility({DRAW}, new ManaCostsImpl<>("two"))'),
        "mana cost 'two'",
    ),
    "a zone": (
        made(f"SimpleActivatedAbility(Zone.BATTLEFIELD, {DRAW}, new TapSourceCost())"),
        made(f"SimpleActivatedAbility(Zone.HAND, {DRAW}, new TapSourceCost())"),
        "SimpleActivatedAbility in Zone.HAND",
    ),
    "a predicate": (
        spell("DestroyTargetEffect()", aim="TargetPermanent(new FilterPermanent())"),
        spell(
            "DestroyTargetEffect()",
            aim="TargetPermanent(new FilterPermanent().add(new GlumPredicate()))",
        ),
        "GlumPredicate",
    ),
    "a filter": (
        spell("DestroyTargetEffect()", aim="TargetPermanent(new FilterPermanent())"),
        spell("DestroyTargetEffect()", aim="TargetPermanent(new FilterGlum())"),
        "FilterGlum",
    ),
    "a second target": (
        spell("DestroyTargetEffect()", aim=CREATURE),
        spell("DestroyTargetEffect()", aim=f"{CREATURE}, new {CREATURE}"),
        "a target no effect takes",
    ),
    "a target of no effect": (
        spell("GainLifeEffect(4)", "DestroyTargetEffect()", aim=CREATURE),
        spell("GainLifeEffect(4)", aim=CREATURE),
        "a target no effect takes",
    ),
    "an effect with no target": (
        spell("DamageTargetEffect(1)", aim="TargetAnyTarget()"),
        spell("DamageTargetEffect(1)"),
        "an effect on a target, and no target",
    ),
    "a flag beside a target's numbers": (
        spell(
            "DestroyTargetEffect()", aim="TargetPermanent(1, 1, new FilterPermanent())"
        ),
        spell(
            "DestroyTargetEffect()",
            aim="TargetPermanent(0, 1, new FilterPermanent(), true)",
        ),
        "argument true",
    ),
    "a loyalty cost of X": (
        made(f"LoyaltyAbility({DRAW}, -2)"),
        made(f"LoyaltyAbility({DRAW})"),
        "LoyaltyAbility of X",
    ),
    "a token not read whole": (
        spell("CreateTokenEffect(new GrayWolfToken(), 2, true)"),
        spell("CreateTokenEffect(new GrayWolfToken(7))"),
        "token GrayWolfToken: 0 constructors with 1 arguments",
    ),
    "a part not read": (
        spell("GainLifeEffect(4)"),
        spell("GainLifeEffect(night ? 4 : 2)"),
        "UNREAD night ? 4 : 2",
    ),
    "an effect in a static ability's place": (
        made(f"SimpleStaticAbility(new BoostControlledEffect(1, 1, {WHILE}))"),
        made(f"SimpleStaticAbility({DRAW})"),
        "DrawCardSourceControllerEffect is no static",
    ),
}


@pytest.mark.parametrize("what", REFUSED)
def test_what_is_refused_by_name(library, what):
    read, refused, why = REFUSED[what]
    assert not any(one.holes for one in record.translate(library.resolved(read)))
    resolved = library.resolved(refused)
    with pytest.raises(Unmapped) as missing:
        record.translate(resolved)
    assert str(missing.value).startswith(why)
    holes = [hole for one in record.draft(resolved) for hole in one.holes]
    assert [hole.why for hole in holes] == [str(missing.value)]
    assert all("HOLE" in hole.form() for hole in holes)


def test_what_is_paid_to_enter_untapped_is_life_alone(library):
    other = "new TapSourceUnlessPaysEffect(new SacrificeSourceCost())"
    resolved = library.resolved(made(f"AsEntersBattlefieldAbility({other})"))
    with pytest.raises(Unmapped, match="TapSourceUnlessPaysEffect for Sacrifice"):
        record.translate(resolved)


def test_a_statement_nobody_read_about_an_ability_refuses_it(library):
    ability = made(f"{ENTERS}({DRAW})")
    record.translate(library.resolved(ability))
    ability.node.calls.append(("UNREAD", []))
    with pytest.raises(Unmapped, match="UNREAD: a statement about Enters"):
        record.translate(library.resolved(ability))


def test_a_draft_keeps_what_is_known_around_a_hole(library):
    """Two holes, and the instruction between them in our form."""
    ability = spell("GlumEffect(2)", "GainLifeEffect(4)", "WanEffect()")
    (made_of,) = record.draft(library.resolved(ability))
    kinds = [link["effect"].get("type", "HOLE") for link in made_of.links]
    assert kinds == ["HOLE", "GainLife", "HOLE"]
    assert made_of.links[0]["effect"] == {"HOLE": "GlumEffect(2)", "why": "GlumEffect"}
    assert [hole.why for hole in made_of.holes] == ["GlumEffect", "WanEffect"]


def test_a_draft_names_the_target_a_hole_may_take(library):
    ability = spell("GlumTargetEffect()", aim=CREATURE)
    (made_of,) = record.draft(library.resolved(ability))
    assert [hole.why for hole in made_of.holes] == ["GlumTargetEffect"]
    assert made_of.head == {
        "TARGETS": [{"type": "Typed", "type_filters": ["Creature"]}]
    }


def test_a_draft_says_it_does_not_know_the_kind_of_an_ability(library):
    ability = made(f"GlumTriggeredAbility({DRAW})")
    (made_of,) = record.draft(library.resolved(ability))
    assert made_of.kind == "unknown"
    assert [link["effect"]["type"] for link in made_of.links] == ["Draw"]


# -- the form by the place -------------------------------------------------------------------


def test_your_turn_is_said_otherwise_in_each_place(library, also):
    """In an instruction, as a trigger's own condition and in a static ability; "not"
    passes it on."""

    def condition(x):
        return {"condition": pieces.use(x.args[1], pieces.Condition).form}

    def static(x):
        said = pieces.use(x.args[0], pieces.Static).definition
        return pieces.Static(said | condition(x))

    def unless(x):
        so = pieces.use(x.args[0], pieces.Condition).form
        return pieces.Condition({"type": "Not", "condition": so})

    also("GlumStaticEffect", static)
    also("GlumNotCondition", unless)
    also(
        "GlumIfEffect",
        lambda x: pieces.Effect(None, inner=x.args[:1], on_inner=condition(x)),
    )
    grows = f"new BoostSourceEffect(1, 1, {WHILE})"
    for turn in (
        "MyTurnCondition.instance",
        "new GlumNotCondition(MyTurnCondition.instance)",
    ):
        inside = spell(f"GlumIfEffect(new GainLifeEffect(1), {turn})")
        event = made(f"{ENTERS}(new GainLifeEffect(1))", f"withInterveningIf({turn})")
        holds = made(f"SimpleStaticAbility(new GlumStaticEffect({grows}, {turn}))")
        said = [
            made_of(library, inside)[0].links[0]["condition"],
            made_of(library, event)[0].head["condition"],
            made_of(library, holds)[0].head["condition"],
        ]
        assert [one.get("condition", one) for one in said] == [
            {"type": "IsYourTurn"},
            {"type": "DuringPlayersTurn", "player": {"type": "Controller"}},
            {"type": "DuringYourTurn"},
        ]
        assert {one["type"] == "Not" for one in said} == {"Not" in turn}


PAYS_X = 'new ManaCostsImpl<>("{X}{R}")'


def test_x_is_said_otherwise_in_each_place(library):
    """In a spell, as the size of a boost, where the permanent was cast for it, where
    the trigger itself asks for it, and among what is changed with a keyword."""

    def link(ability, at=0):
        return made_of(library, ability)[0].links[at]

    variable = {"type": "Ref", "qty": {"type": "Variable", "name": "X"}}
    paid = {"type": "Ref", "qty": {"type": "CostXPaid"}}
    gains = f"new GainLifeEffect({X})"
    assert link(spell(gains[4:]))["effect"]["amount"] == variable
    assert link(made(f"{ENTERS}({gains})"))["effect"]["amount"] == paid
    asked = made(f"{ENTERS}(new DoIfCostPaid({gains}, {PAYS_X}))")
    assert link(asked, 1)["effect"]["amount"] == variable
    boost = f"BoostTargetEffect({X}, 0)"
    grown = link(spell(boost, aim=CREATURE))["effect"]
    assert grown["power"] == {"type": "Variable", "value": "X"}
    both = link(spell(boost, GAINS_TRAMPLE, aim=CREATURE))["effect"]
    (held,) = both["static_abilities"]
    assert held["modifications"][0] == {"type": "AddDynamicPower", "value": paid}


# -- the walk: what one effect or one ability holds of others ----------------------------------


@pytest.fixture
def also(monkeypatch):
    """Put a piece of our own making beside the real ones."""

    def register(name: str, function, *reads: str) -> None:
        monkeypatch.setitem(pieces.PIECES, name, function)
        monkeypatch.setitem(pieces.READS, name, frozenset(reads))

    return register


def made_of(library, ability) -> list[record.Record]:
    return record.translate(library.resolved(ability))


TWO_TARGETS = f"{CREATURE}, new TargetAnyTarget()"


def effects_of(library, ability) -> list[dict]:
    (one,) = made_of(library, ability)
    return [link["effect"] for link in one.links]


@pytest.mark.parametrize(
    ("whose", "under"),
    [("TargetCardInYourGraveyard", None), ("TargetCardInGraveyard", "You")],
)
def test_a_card_out_of_any_graveyard_comes_under_your_control(library, whose, under):
    """Said where it may be another player's (Ashiok, Sculptor of Fears), and not where
    it is your own."""
    back = "ReturnFromGraveyardToBattlefieldTargetEffect()"
    aim = f"{whose}(new FilterCreatureCard())"
    (moved,) = effects_of(library, spell(back, aim=aim))
    assert moved["origin"] == "Graveyard"
    assert moved.get("enters_under") == under


def test_a_player_and_a_permanent_are_named_again_each_in_its_way(library):
    player = spell(
        "DrawCardTargetEffect(1)", "LoseLifeTargetEffect(1)", aim="TargetPlayer()"
    )
    _draws, loses = effects_of(library, player)
    assert loses["target"] == {"type": "DeclaredPlayer", "group": 2147483648}
    creature = spell("DamageTargetEffect(1)", "DestroyTargetEffect()", aim=CREATURE)
    _hurts, destroys = effects_of(library, creature)
    assert destroys["target"] == {"type": "ParentTarget"}


def test_up_to_one_card_is_one_where_a_library_is_searched(library):
    """Nobody has to find a card of a kind (CR 701.23b); "up to two" is not two."""
    counts = [
        effects_of(
            library,
            spell(f"SearchLibraryPutInHandEffect(new TargetCardInLibrary({n}), true)"),
        )[0]["count"]
        for n in ("", "0, 1", "0, 2", "2, 2")
    ]
    one, two = ({"type": "Fixed", "value": n} for n in (1, 2))
    assert counts == [one, one, {"type": "UpTo", "max": two}, two]


def test_a_kind_asked_for_twice_is_one(library):
    """Bishop of Rebirth: a creature card, and that it is a creature."""
    twice = "new FilterCreaturePermanent().add(CardType.CREATURE.getPredicate())"
    (destroys,) = effects_of(library, destroy(twice))
    assert destroys["target"]["type_filters"] == ["Creature"]


def test_a_supertype_that_is_not_wanted(library):
    """ "Nonsnow creature" (Chill to the Bone) has a form of its own."""
    not_snow = ".add(Predicates.not(SuperType.SNOW.getPredicate()))"
    (one,) = made_of(library, destroy(f"new FilterCreaturePermanent(){not_snow}"))
    assert one.links[0]["effect"]["target"] == {
        "type": "Typed",
        "type_filters": ["Creature"],
        "properties": [{"type": "NotSupertype", "value": "Snow"}],
    }


def test_you_may_search_is_said_of_the_search_alone(library):
    """What the search finds is put there and the library shuffled, or none of it."""
    search = "SearchLibraryPutInPlayEffect(new TargetCardInLibrary(), false, false"
    for may in ("false", "true"):
        (one,) = made_of(library, spell(f"{search}, {may})"))
        kinds = [link["effect"]["type"] for link in one.links]
        assert kinds == ["SearchLibrary", "ChangeZone", "Shuffle"]
        asked = [bool(link.get("optional")) for link in one.links]
        assert asked == [may == "true", False, False]


def test_two_changes_of_the_same_things_are_one_instruction(library):
    """ "Gets +3/+3 and gains trample": a draft has the one record phase has of it."""
    (one,) = made_of(
        library, spell("BoostTargetEffect(3, 3)", GAINS_TRAMPLE, aim=CREATURE)
    )
    ours = records("Awaken the Bear").face(card_key("Awaken the Bear"), 1)
    (spelled,) = ours["abilities"]
    assert len(one.links) == 1
    form = record.phase_form(one)
    assert compare.normal(form["effect"]) == compare.normal(spelled["effect"])
    assert form["duration"] == spelled["duration"]


@pytest.mark.parametrize(
    ("effects", "aim"),
    [
        (("BoostTargetEffect(3, 3)", "GainLifeEffect(1)", GAINS_TRAMPLE), CREATURE),
        (
            (
                "BoostTargetEffect(3, 3)",
                f"{GAINS_TRAMPLE}.setTargetPointer(new GlumPointer())",
            ),
            f"{CREATURE}, new {CREATURE}",
        ),
        (("BoostControlledEffect(3, 3, Duration.EndOfTurn)", GAINS_TRAMPLE), CREATURE),
    ],
    ids=["another between them", "another target", "other creatures"],
)
def test_two_changes_of_other_things_stay_two(library, also, effects, aim):
    also("GlumPointer", lambda _x: pieces.Pointer(1))
    (one,) = made_of(library, spell(*effects, aim=aim))
    assert len(one.links) == len(effects)


def test_two_changes_inside_an_effect_are_one_as_well(library):
    """ "You may pay {1}. If you do, ... gets +1/+1 and gains trample"."""
    ability = spell(
        "DoIfCostPaid(new BoostTargetEffect(1, 1), new GenericManaCost(1))"
        f".addEffect(new {GAINS_TRAMPLE})",
        aim=CREATURE,
    )
    (one,) = made_of(library, ability)
    _pays, changes = one.links
    (held,) = changes["effect"]["static_abilities"]
    assert [part["type"] for part in held["modifications"]] == [
        "AddPower",
        "AddToughness",
        "AddKeyword",
    ]


def test_an_effect_may_act_on_the_second_target(library, also):
    also("GlumPointer", lambda _x: pieces.Pointer(1))
    second = ".setTargetPointer(new GlumPointer())"
    ability = spell(
        "DestroyTargetEffect()",
        f"DamageTargetEffect(2){second}",
        f"AddCountersTargetEffect(CounterType.P1P1.createInstance()){second}",
        aim=TWO_TARGETS,
    )
    (one,) = made_of(library, ability)
    assert [link["effect"]["target"]["type"] for link in one.links] == [
        "Typed",
        "Any",
        "ParentTarget",
    ]
    unknown = spell(
        "DestroyTargetEffect().setTargetPointer(new WanPointer())", aim=CREATURE
    )
    with pytest.raises(Unmapped, match="WanPointer"):
        made_of(library, unknown)


def test_what_a_wrapper_is_pointed_at_its_inner_effects_act_on(library, also):
    """XMage hands the wrapper's pointer on, over one of their own (Jilt)."""
    also("GlumPointer", lambda _x: pieces.Pointer(1))
    also("WanPointer", lambda _x: pieces.Pointer(0))
    second = ".setTargetPointer(new GlumPointer())"
    pays = (
        "DoIfCostPaid(new DamageTargetEffect(2){own}, new GenericManaCost(1))"
        ".addEffect(new AddCountersTargetEffect(CounterType.P1P1.createInstance()))"
    )
    for own in ("", ".setTargetPointer(new WanPointer())"):
        ability = spell(
            "DestroyTargetEffect()", pays.format(own=own) + second, aim=TWO_TARGETS
        )
        (one,) = made_of(library, ability)
        assert [link["effect"].get("target") for link in one.links[2:]] == [
            {"type": "Any"},
            {"type": "ParentTarget"},
        ]


def test_a_pointer_on_an_effect_that_acts_on_no_target_is_a_hole(library, also):
    also("GlumPointer", lambda _x: pieces.Pointer(0))
    gains = "GainLifeEffect(2).setTargetPointer(new GlumPointer())"
    ability = spell("DestroyTargetEffect()", gains, aim=CREATURE)
    with pytest.raises(Unmapped, match="setTargetPointer on no target"):
        made_of(library, ability)


def test_what_is_inside_an_effect_may_aim_at_the_same_target(library):
    """And an effect behind it is carried out whether or not the payment was."""
    ability = spell(
        "DestroyTargetEffect()",
        "DoIfCostPaid(new DamageTargetEffect(2), new GenericManaCost(1))"
        ".addEffect(new GainLifeEffect(3))",
        "GainLifeEffect(4)",
        aim=CREATURE,
    )
    (one,) = made_of(library, ability)
    assert [link["effect"]["type"] for link in one.links] == [
        "Destroy",
        "PayCost",
        "DealDamage",
        "GainLife",
        "GainLife",
    ]
    _destroy, pays, damage, gains, last = one.links
    assert pays["optional"] is True
    assert damage["effect"]["target"] == {"type": "ParentTarget"}
    assert damage["condition"]["signal"] == "OptionalEffectPerformed"
    assert not {"condition", "sub_link"} & gains.keys()
    assert last["sub_link"] == "SequentialSibling"


def test_a_hole_inside_an_effect_is_named_where_it_stands(library):
    ability = spell("DoIfCostPaid(new GlumEffect(), new GenericManaCost(1))")
    (one,) = record.draft(library.resolved(ability))
    assert one.links[0]["effect"]["type"] == "PayCost"
    assert one.links[1]["effect"]["HOLE"] == "GlumEffect()"
    assert [hole.why for hole in one.holes] == ["GlumEffect"]


def test_an_effect_that_only_says_something_of_another(library, also):
    """A condition, no instruction; and one condition on another is refused."""
    so = {"condition": {"type": "Glum"}}
    also("GlumIfEffect", lambda x: pieces.Effect(None, inner=x.args, on_inner=so))
    gains = "new GainLifeEffect(1)"
    (one,) = made_of(library, spell(f"GlumIfEffect({gains}, {gains})", gains[4:]))
    assert [link.get("condition") for link in one.links] == [
        {"type": "Glum"},
        None,
        None,
    ]
    assert [link.get("sub_link") for link in one.links] == [
        None,
        None,
        "SequentialSibling",
    ]
    twice = spell(f"GlumIfEffect(new GlumIfEffect({gains}))")
    with pytest.raises(Unmapped, match="two conditions"):
        made_of(library, twice)


# invariant: the walk could do it before; the manual now says so, and this holds it
def test_instead_is_an_effect_inside_with_a_condition_of_its_own(library, also):
    """XMage has one class for both; ours are two instructions (Burst Lightning)."""
    kicked = {"condition": {"type": "AdditionalCostPaidInstead"}}
    also(
        "GlumKickedEffect",
        lambda x: pieces.Effect(
            None,
            inner=[x.args[1], pieces.Effect(None, inner=x.args[:1], on_inner=kicked)],
        ),
    )
    effect = "GlumKickedEffect(new DamageTargetEffect(4), new DamageTargetEffect(2))"
    ability = spell(effect, aim="TargetAnyTarget()")
    assert verdict(library, "Burst Lightning", ability) == ("same", [])


def test_otherwise_stands_where_phase_has_it(library, also):
    """On the instruction whose condition it is (Giant Opportunity), and it acts on the
    same target."""
    so = {"condition": {"type": "Glum"}}
    also(
        "GlumElseEffect",
        lambda x: pieces.Effect(
            None, inner=x.args[:1], on_inner=so, otherwise=x.args[1:]
        ),
    )
    ability = spell(
        "GlumElseEffect(new DamageTargetEffect(4), new DamageTargetEffect(2), "
        "new GainLifeEffect(1))",
        aim=CREATURE,
    )
    (one,) = made_of(library, ability)
    (link,) = one.links
    other = link["else_ability"]
    assert other["effect"]["target"] == {"type": "ParentTarget"}
    assert other["sub_ability"]["effect"]["type"] == "GainLife"
    face = records("Giant Opportunity").face("giantopportunity", 1)
    ours = compare.links_of(face["abilities"][0])[1]
    assert other.keys() == {"kind", "effect", "sub_ability"}
    assert {"kind", "effect"} <= ours["else_ability"].keys()
    assert ours["condition"]["type"] == "EffectOutcome"


def test_an_instruction_may_hold_the_ability_it_makes(library, also):
    also(
        "GlumDelayEffect",
        lambda x: pieces.Effect({"type": "Glum"}, inner=x.args, within="effect"),
    )
    ability = spell("GlumDelayEffect(new GainLifeEffect(1), new GainLifeEffect(2))")
    (one,) = made_of(library, ability)
    (link,) = one.links
    body = link["effect"]["effect"]
    assert (body["kind"], body["effect"]["amount"]["value"]) == ("Spell", 1)
    assert body["sub_ability"]["effect"]["amount"]["value"] == 2


def test_an_emblem_holds_whole_abilities_each_in_the_list_of_its_kind(library):
    (searches,) = effects_of(
        library, made("LoyaltyAbility(new GetEmblemEffect(new SearchingEmblem()), -9)")
    )
    (trigger,) = searches["triggers"]
    assert trigger["trigger_zones"] == ["Command"]
    assert trigger["execute"]["effect"]["type"] == "SearchLibrary"
    (drills,) = effects_of(
        library, made("LoyaltyAbility(new GetEmblemEffect(new DrillingEmblem()), -9)")
    )
    assert set(drills) == {"type", "statics"}
    (static,) = drills["statics"]
    assert static["active_zones"] == ["Command"]
    assert static["modifications"] == growth(1)


def growth(by: int) -> list[dict]:
    return [{"type": "AddPower", "value": by}, {"type": "AddToughness", "value": by}]


def test_each_mode_has_its_own_instructions_and_how_many_are_chosen(library):
    two = among(
        f"BoostControlledEffect(2, 0, {UNTIL_EOT})",
        "GainLifeEffect(2)).addEffect(new DrawCardSourceControllerEffect(1))",
        "GainLifeEffect(3))",
        after="this.getSpellAbility().getModes().setMinModes(0);"
        "this.getSpellAbility().getModes().setMaxModes(2);",
    )
    (one,) = made_of(library, two)
    (link,) = one.links
    how_many = {"min_choices": 0, "max_choices": 2, "mode_count": 3}
    assert link["modal"] == how_many | {"chooser": {"type": "Controller"}}
    first, second, third = link["mode_abilities"]
    assert first["effect"]["type"] == "PumpAll"
    assert second["sub_ability"]["effect"]["type"] == "Draw"
    assert third["effect"]["amount"] == {"type": "Fixed", "value": 3}


def test_how_many_modes_are_chosen_of_none_is_a_hole(library):
    alone = among(
        "GainLifeEffect(2)",
        after="this.getSpellAbility().getModes().setMaxModes(2);",
    )
    with pytest.raises(Unmapped, match="a choice, and no mode"):
        record.translate(library.resolved(alone))


def test_a_hole_inside_a_mode_is_named(library):
    odd = among("GainLifeEffect(2)", "GlumEffect())")
    (one,) = record.draft(library.resolved(odd))
    assert [hole.why for hole in one.holes] == ["GlumEffect"]


def test_what_is_so_hangs_on_the_change_made_for_a_time(library):
    effect = (
        "ConditionalContinuousEffect("
        f"new BoostSourceEffect(1, 1, {UNTIL_EOT}), {MINE}, null)"
    )
    (one,) = made_of(library, spell(effect))
    (link,) = one.links
    assert link["effect"]["type"] == "Pump"
    assert link["condition"] == {"type": "IsYourTurn"}


def test_an_ability_of_several_static_effects(library):
    """Two that change the same things are one definition, another is one more."""
    others = "new FilterCreaturePermanent(SubType.ELF)"
    ability = made(
        f"SimpleStaticAbility(new BoostControlledEffect(1, 0, {WHILE}))",
        f"addEffect(new BoostControlledEffect(0, 2, {WHILE}))",
        f"addEffect(new BoostControlledEffect(0, 3, {WHILE}, {others}))",
    )
    both, other = made_of(library, ability)
    sizes = [part["value"] for part in both.head["modifications"]]
    assert sizes == [1, 0, 0, 2]
    assert [part["value"] for part in other.head["modifications"]] == [0, 3]


# invariant: its table ROWS grew, not what it asks
def test_a_saga_is_a_trigger_a_chapter_and_how_it_enters(library):
    _card, ability = ROWS["SagaAbility"]
    made_up = made_of(library, ability)
    assert [one.kind for one in made_up] == ["replacements", *["triggers"] * 3]
    assert [one.head.get("saga_chapter") for one in made_up] == [None, 1, 2, 3]
    forms = [record.phase_form(one) for one in made_up]
    assert all(form["execute"]["effect"]["type"] for form in forms)


def test_an_unproven_piece_is_left_out_where_proof_is_asked(library, monkeypatch):
    monkeypatch.setattr(pieces, "UNPROVEN", {"GainLifeEffect"})
    resolved = library.resolved(spell("GainLifeEffect(4)"))
    assert record.translate(resolved)[0].links
    with pytest.raises(Unmapped, match=r"GainLifeEffect \(unproven\)"):
        record.translate(resolved, proven=True)


def test_a_piece_is_registered_once():
    with pytest.raises(ValueError, match="two pieces"):
        pieces.piece("GainLifeEffect")(dict)


def test_a_mana_symbol_has_the_name_phase_gives_it():
    from mtg_utils._xmage.pieces.values import mana_symbol

    symbols = ("G", "C", "S", "X", "W/U", "2/R", "G/P")
    assert [mana_symbol(one) for one in symbols] == [
        "Green",
        "Colorless",
        "Snow",
        "X",
        "WhiteBlue",
        "TwoRed",
        "PhyrexianGreen",
    ]


def test_a_counter_of_two_sizes_is_written_as_printed():
    from mtg_utils._xmage.pieces.values import counter_name

    assert [counter_name(k) for k in ("P1P1", "P1P2", "M0M1", "FIRST_STRIKE")] == [
        "P1P1",
        "+1/+2",
        "-0/-1",
        "first strike",
    ]


# -- what a wrapper holds is never lost without a word ---------------------------------

A_WOLF = (
    "new PermanentsOnTheBattlefieldCondition("
    "new FilterControlledPermanent(SubType.WOLF))"
)
NO_ATTACK = f"new CantAttackSourceEffect({WHILE})"
GROW = f"new BoostSourceEffect(1, 1, {WHILE})"


@pytest.mark.parametrize(
    "ability",
    [
        spell(f"ConditionalOneShotEffect(null, new GainLifeEffect(1), {MINE})"),
        made(f"SimpleStaticAbility(new {DEEP[4:]}null, {GROW}, {MINE}))"),
        made(
            "SimpleStaticAbility(new ConditionalRestrictionEffect("
            f"{WHILE}, null, {NO_ATTACK}, {A_WOLF}))"
        ),
    ],
    ids=["once", "while", "restriction"],
)
def test_only_where_it_is_not_so_is_never_read_as_where_it_is(library, ability):
    resolved = library.resolved(ability)
    with pytest.raises(Unmapped, match="only where it is not so"):
        record.translate(resolved)
    (hole,) = [hole for one in record.draft(resolved) for hole in one.holes]
    assert hole.why.endswith("only where it is not so")


ATTACKS_OPEN = f"{ATTACKS}null)"


def either(*events: str, may: str = "false", zone: str = "Zone.ALL, ") -> str:
    return f"OrTriggeredAbility({zone}{DRAW}, {may}, {', '.join(events)})"


ENTERS_OPEN = f"new {ENTERS}(null)"


@pytest.mark.parametrize(
    ("inner", "why"),
    [
        (f"{ATTACKS_OPEN}.withTriggerCondition({MINE})", "withTriggerCondition"),
        (f"{ATTACKS_OPEN}.withInterveningIf({MINE})", "withInterveningIf"),
        (f"{ATTACKS_OPEN}.addEffect({DRAWS})", "addEffect"),
        (f"{ATTACKS_OPEN}.addTarget(new TargetPlayer())", "addTarget"),
    ],
)
def test_what_a_trigger_of_an_or_says_beside_its_event_is_refused(library, inner, why):
    resolved = library.resolved(made(either(ENTERS_OPEN, inner)))
    with pytest.raises(Unmapped) as missing:
        record.translate(resolved)
    assert str(missing.value).startswith(f"OrTriggeredAbility: {why} of Attacks")


def test_a_limit_on_an_or_is_each_trigger_s(library):
    ability = made(either(ENTERS_OPEN, ATTACKS_OPEN), "setTriggersLimitEachTurn(1)")
    heads = [one.head["constraint"] for one in made_of(library, ability)]
    assert heads == [{"type": "OncePerTurn"}] * 2


# invariant: the outer "may" is each trigger's and the inner one nobody's (XMage never
# asks for it), and an "or" needs two of them and a zone
def test_an_or_is_two_triggers_in_a_zone(library):
    for inner in (ATTACKS_OPEN, f"{ATTACKS}null, true)"):
        for may in ("true", "false"):
            heads = made_of(library, made(either(ENTERS_OPEN, inner, may=may)))
            assert [one.head["optional"] for one in heads] == [may == "true"] * 2
    for other in (either(ENTERS_OPEN), either(ENTERS_OPEN, ATTACKS_OPEN, zone="")):
        with pytest.raises(Unmapped, match="OrTriggeredAbility otherwise"):
            made_of(library, made(other))


@pytest.mark.parametrize(
    ("words", "kind"),
    [
        ('null, "permanent"', "Permanent"),
        ('"x", "permanent"', "Permanent"),
        ('"x", null', "Creature"),
        ('"x", "creature"', "Creature"),
    ],
)
def test_what_a_thing_is_on_is_read_by_its_place(library, words, kind):
    ability = made(f"SimpleStaticAbility({ON_LAND}, {WHILE}, {words}))")
    (one,) = made_of(library, ability)
    assert one.head["affected"]["type_filters"] == [kind]


def test_a_draft_passes_a_hole_through_what_the_trigger_is_asked(library):
    ability = made(f"{ENTERS}({DRAW})", "withTriggerCondition(new GlumCondition())")
    (one,) = record.draft(library.resolved(ability))
    (hole,) = one.holes
    assert hole.why == "GlumCondition"
    assert one.head["condition"]["HOLE"] == "GlumCondition()"


@pytest.mark.parametrize(
    ("args", "retarget"),
    [
        ("", "MayChooseNewTargets"),
        ("false, false, true", "MayChooseNewTargets"),
        ("false, false, false", "KeepOriginalTargets"),
    ],
)
def test_a_copy_keeps_its_targets_where_no_new_ones_are_said(library, args, retarget):
    ability = spell(f"CopyTargetStackObjectEffect({args})", aim="TargetSpell()")
    (effect,) = effects_of(library, ability)
    assert effect["retarget"] == {"type": retarget}


# invariant: "has to" is no "may"
def test_what_has_to_be_paid_is_no_may(library):
    paid_ = "new GainLifeEffect(1), new GenericManaCost(1)"
    (may,) = made_of(library, spell(f"DoIfCostPaid({paid_})"))
    (has_to,) = made_of(library, spell(f"DoIfCostPaid({paid_}, false)"))
    assert may.links[0]["optional"] is True
    assert "optional" not in has_to.links[0]


# invariant: "two or fewer" the other way round is "three or more"
def test_or_fewer_the_other_way_round(library):
    wolves = A_WOLF[:-1] + ", ComparisonType.FEWER_THAN, 3)"
    ability = made(
        f"{ENTERS}({DRAW})", f"withInterveningIf(new InvertCondition({wolves}))"
    )
    (one,) = made_of(library, ability)
    asked = one.head["condition"]
    assert (asked["comparator"], asked["rhs"]["value"]) == ("GE", 3)


def test_a_saga_with_a_chapter_not_told_is_refused(library):
    three = "SagaChapter.CHAPTER_III"
    chapters = [
        f"addChapterEffect(this, SagaChapter.CHAPTER_I, {DRAW})",
        f"addChapterEffect(this, {three}, {DRAW})",
    ]
    with pytest.raises(Unmapped, match="chapter gap"):
        made_of(library, made("SagaAbility(this)", *chapters))
