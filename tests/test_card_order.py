import pytest
from helpers import FIELDS, make_note

from wordwise import card_order


def add(col, word, frequency="", deck=1):
    note = make_note(col, Word=word, Frequency=frequency)
    col.add_note(note, deck)
    return note


def plan(col, *profiles):
    return card_order.plan(col, {"profiles": list(profiles)})


def sort(col, *profiles):
    card_order.apply(col, plan(col, *profiles))


def queue(col, deck=None):
    """The words of the new cards, in the order Anki shows them."""
    where = f"and c.did = {deck}" if deck else ""
    fields = col.db.list(
        f"select n.flds from cards c join notes n on n.id = c.nid where c.type = 0 {where} order by c.due, c.id"
    )
    return [joined.split("\x1f")[0] for joined in fields]


def test_the_most_common_word_comes_first(col, profile):
    for word, frequency in (("rare", "9000"), ("common", "12"), ("medium", "300")):
        add(col, word, frequency)
    sort(col, profile)
    assert queue(col) == ["common", "medium", "rare"]


def test_sorting_never_needs_a_one_way_sync(col, profile):
    add(col, "rare", "9000")
    add(col, "common", "12")
    schema = col.db.scalar("select scm from col")
    sort(col, profile)
    assert queue(col) == ["common", "rare"]
    assert col.db.scalar("select scm from col") == schema


def test_words_without_a_frequency_go_last_in_their_old_order(col, profile):
    for word, frequency in (("b", ""), ("a", "<br>"), ("c", "unknown"), ("known", "5")):
        add(col, word, frequency)
    found = plan(col, profile)
    assert (found.card_count, found.without_frequency) == (4, 3)
    sort(col, profile)
    assert queue(col) == ["known", "b", "a", "c"]


def test_words_with_the_same_frequency_keep_their_order(col, profile):
    for word, frequency in (("z", "7"), ("a", "7"), ("first", "1")):
        add(col, word, frequency)
    sort(col, profile)
    assert queue(col) == ["first", "z", "a"]


@pytest.mark.parametrize(
    "value, number",
    [
        ("150", 150),
        ("<div>150</div>", 150),
        ("1,500", 1500),
        ("1.500", 1500),
        ("1 500", 1500),
        ("1&nbsp;500", 1500),
        ("1'234'567", 1234567),
        ("150/5000", 150),
        ("150 / 5,000", 150),
        ("150 5000", 150),
        ("#42", 42),
        ("3.5", 3),
        ("", None),
        ("rare", None),
    ],
)
def test_reads_the_number_in_a_field(value, number):
    assert card_order.read_number(value) == number


def test_leaves_studied_cards_and_filtered_decks_alone(col, profile):
    studied, filtered = add(col, "studied", "1"), add(col, "filtered", "2")
    add(col, "rare", "900")
    add(col, "common", "3")
    card = studied.cards()[0]
    card.type = card.queue = 2
    card.due, card.ivl = 77, 10
    col.update_card(card)
    deck = col.decks.get(col.decks.new_filtered("Filtered"))
    deck["terms"] = [["Word:filtered", 10, 0]]
    col.decks.save(deck)
    col.sched.rebuild_filtered_deck(deck["id"])
    before = [(c.due, c.odue) for c in studied.cards() + filtered.cards()]

    assert plan(col, profile).card_count == 2
    sort(col, profile)
    assert [(c.due, c.odue) for c in studied.cards() + filtered.cards()] == before
    assert queue(col, deck=1) == ["common", "rare"]


def test_suspended_new_cards_are_sorted_too(col, profile):
    rare, common = add(col, "rare", "900"), add(col, "common", "3")
    col.sched.suspend_cards([common.cards()[0].id])
    sort(col, profile)
    assert common.cards()[0].due < rare.cards()[0].due
    assert common.cards()[0].queue == -1


def test_cards_of_one_note_stay_together(col, profile):
    make_note(col)
    notetype = col.models.by_name("Test")
    template = col.models.new_template("Reverse")
    template["qfmt"] = "{{Word}}?"
    col.models.add_template(notetype, template)
    col.models.update_dict(notetype)
    rare, common = add(col, "rare", "900"), add(col, "common", "3")
    sort(col, profile)
    assert [c.due for c in common.cards()] == [0, 0]
    assert [c.due for c in rare.cards()] == [1, 1]


def test_only_touches_cards_of_a_profile_with_a_frequency_field(col, profile):
    german, other = col.decks.id("German"), col.decks.id("Other")
    for deck in (other, german):
        add(col, "rare", "900", deck)
        add(col, "common", "3", deck)
    sort(col, {**profile, "deck_id": german})
    assert queue(col, german) == ["common", "rare"]
    assert queue(col, other) == ["rare", "common"]
    assert plan(col, {**profile, "frequency_field": ""}).card_count == 0


def test_each_frequency_list_is_sorted_on_its_own(col, profile, tmp_path):
    """Ranks of different lists can't be compared, so neither language goes before the other."""
    german, french = col.decks.id("German"), col.decks.id("French")
    add(col, "g2", "90", german)
    add(col, "g1", "80", german)
    add(col, "f2", "7", french)
    add(col, "f1", "5", french)
    sort(
        col,
        {**profile, "deck_id": german},
        {**profile, "deck_id": french, "frequency_list_path": str(tmp_path / "fr.txt")},
    )
    assert col.db.list("select due from cards order by id") == [1, 0, 1, 0]


def test_nothing_to_do_once_sorted(col, profile):
    add(col, "rare", "900")
    add(col, "common", "3")
    assert plan(col, profile).queues
    sort(col, profile)
    assert plan(col, profile).queues == []
    add(col, "later", "50")
    assert plan(col, profile).queues


def test_one_undo_reverts_everything(col, profile, tmp_path):
    german, french = col.decks.id("German"), col.decks.id("French")
    for deck in (german, french):
        add(col, "rare", "900", deck)
        add(col, "common", "3", deck)
    before = col.db.all("select id, due from cards")
    sort(
        col,
        {**profile, "deck_id": german},
        {**profile, "deck_id": french, "frequency_list_path": str(tmp_path / "fr.txt")},
    )
    assert col.db.all("select id, due from cards") != before
    assert col.undo_status().undo == "Wordwise: Sort New Cards"
    col.undo()
    assert col.db.all("select id, due from cards") == before


def test_reports_values_that_differ_from_the_list(col, profile):
    """Before 0.4.0, Wordwise saved word counts, where a higher number is more common."""
    add(col, "und", "500")  # The first word of the list, so its rank is 1.
    add(col, "Haus", "2")
    add(col, "missing in list", "77")
    add(col, "haus")
    found = plan(col, profile)
    assert found.differing == 1
    assert found.example == ("und", 500, 1)


def test_reports_unusable_profiles(col, profile):
    add(col, "Haus", "1")
    found = plan(
        col,
        {**profile, "frequency_field": "Renamed"},
        {**profile, "note_type": "Deleted"},
        {**profile, "deck_id": 12345, "name": "Old"},
    )
    assert found.queues == []
    assert found.problems == [
        'Profile "Old": The deck chosen for note type "Test" no longer exists',
        'Note type "Test" has no field "Renamed"',
        'Note type "Deleted" no longer exists',
    ]


def set_options(col, deck, name, **options):
    config = col.decks.add_config(name)
    config.update(options)
    col.decks.update_config(config)
    deck = col.decks.get(deck)
    deck["conf"] = config["id"]
    col.decks.save(deck)


@pytest.mark.parametrize(
    "options, fits",
    [
        ({}, True),
        ({"newGatherPriority": 1, "newSortOrder": 1}, True),
        ({"newGatherPriority": 2}, False),
        ({"newGatherPriority": 3}, False),
        ({"newGatherPriority": 4}, False),
        ({"newSortOrder": 2}, False),
        ({"newSortOrder": 3}, False),
        ({"newSortOrder": 4}, False),
    ],
)
def test_finds_deck_options_that_show_another_order(col, profile, options, fits):
    deck = col.decks.id("German")
    set_options(col, deck, "Mine", **options)
    add(col, "Haus", "2", deck)
    assert plan(col, profile).other_order == ([] if fits else ["Mine"])


def test_gathering_deck_by_deck_only_matters_with_several_decks(col, profile):
    """The options of the deck you click apply to all of its sub-decks."""
    parent, one, two = (col.decks.id(name) for name in ("A::German", "A::German::1", "A::German::2"))
    set_options(col, parent, "Parent")
    profile["deck_id"] = parent
    add(col, "Haus", "2", one)
    assert plan(col, profile).other_order == []
    add(col, "und", "1", two)
    assert plan(col, profile).other_order == ["Parent"]
    set_options(col, parent, "By position", newGatherPriority=1)
    assert plan(col, profile).other_order == []


def test_ignores_options_of_decks_above_the_profile(col, profile):
    top, german = col.decks.id("Languages"), col.decks.id("Languages::German")
    set_options(col, top, "Random", newGatherPriority=4)
    add(col, "Haus", "2", german)
    assert plan(col, {**profile, "deck_id": german}).other_order == []
    assert plan(col, profile).other_order == ["Random"]


def test_field_order_does_not_matter(col, profile):
    """The frequency can be in any field, here the last one."""
    note = make_note(col, **{"Word": "rare", FIELDS[-1]: "900"})
    col.add_note(note, 1)
    note = make_note(col, **{"Word": "common", FIELDS[-1]: "3"})
    col.add_note(note, 1)
    sort(col, {**profile, "frequency_field": FIELDS[-1]})
    assert queue(col) == ["common", "rare"]


def test_a_deck_used_by_two_profiles_is_one_deck(col, profile):
    german = col.decks.id("German")
    make_note(col)
    other = col.models.copy(col.models.by_name("Test"))
    add(col, "Haus", "2", german)
    note = col.new_note(other)
    note["Word"], note["Frequency"] = "und", "1"
    col.add_note(note, german)
    found = plan(col, {**profile, "deck_id": german}, {**profile, "note_type": other["name"]})
    assert found.card_count == 2
    assert found.other_order == []


def test_anki_shows_the_cards_in_this_order(col, profile):
    if hasattr(col, "set_v3_scheduler"):
        col.set_v3_scheduler(True)
    german = col.decks.id("German")
    words = [f"w{number}" for number in range(30, 0, -1)]
    for word in words:
        add(col, word, word[1:], german)
    sort(col, profile)
    col.decks.set_current(german)
    shown = [
        col.get_card(queued.card.id).note()["Word"] for queued in col.sched.get_queued_cards(fetch_limit=100).cards
    ]
    assert shown == words[::-1][:20]  # Anki's default is 20 new cards a day.


def test_cards_studied_or_deleted_after_planning_are_left_alone(col, profile):
    studied, deleted = add(col, "studied", "900"), add(col, "deleted", "800")
    add(col, "rare", "700")
    add(col, "common", "3")
    planned = plan(col, profile)
    card = studied.cards()[0]
    card.type = card.queue = 2
    card.due, card.ivl = 77, 10
    col.update_card(card)
    col.remove_notes([deleted.id])
    card_order.apply(col, planned)
    assert studied.cards()[0].due == 77
    assert queue(col) == ["common", "rare"]
