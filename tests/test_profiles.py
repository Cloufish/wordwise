import pytest
from helpers import make_note

from wordwise import profiles, scan

GERMAN = "Language Learning::German::GERMAN Sentence Mining"


@pytest.fixture
def decks(col):
    names = (GERMAN, f"{GERMAN}::Games::The Witcher", f"{GERMAN} Extra", "Language Learning::French")
    return {name: col.decks.id(name) for name in names}


def scoped(profile, deck_id, language):
    return {**profile, "deck_id": deck_id, "gender_language": language}


def add(col, deck_id, **values):
    note = make_note(col, **{"Word": "Haus", **values})
    col.add_note(note, deck_id)
    return note


def language(col, all_profiles, note):
    found = profiles.ProfileFinder(col, all_profiles).for_note(note)
    return found and found["gender_language"]


def test_deck_profile_covers_only_the_deck_and_its_subdecks(col, profile, decks):
    ps = [scoped(profile, decks[GERMAN], "de")]
    got = {name: language(col, ps, add(col, did)) for name, did in decks.items()}
    assert got == {
        GERMAN: "de",
        f"{GERMAN}::Games::The Witcher": "de",
        f"{GERMAN} Extra": None,
        "Language Learning::French": None,
    }


def test_most_specific_deck_wins_and_all_decks_is_the_fallback(col, profile, decks):
    ps = [
        scoped(profile, None, "any"),
        scoped(profile, decks[GERMAN], "de"),
        scoped(profile, decks[f"{GERMAN}::Games::The Witcher"], "pl"),
    ]
    for order in (ps, ps[::-1]):
        assert language(col, order, add(col, decks["Language Learning::French"])) == "any"
        assert language(col, order, add(col, decks[GERMAN])) == "de"
        assert language(col, order, add(col, decks[f"{GERMAN}::Games::The Witcher"])) == "pl"


def test_profile_saved_before_decks_existed_covers_all_decks(col, profile, decks):
    assert "deck_id" not in profile
    assert language(col, [profile], add(col, decks[GERMAN])) == "de"


def test_other_note_types_do_not_match(col, profile, decks):
    ps = [{**scoped(profile, decks[GERMAN], "de"), "note_type": "Other"}]
    assert language(col, ps, add(col, decks[GERMAN])) is None


def test_card_in_filtered_deck_counts_as_its_home_deck(col, profile, decks):
    note = add(col, decks[GERMAN])
    filtered = col.decks.new_filtered("Cram")
    col.sched.rebuild_filtered_deck(filtered)
    assert note.cards()[0].did == filtered
    assert language(col, [scoped(profile, decks[GERMAN], "de")], note) == "de"


def test_note_still_being_added_uses_the_chosen_deck(col, profile, decks):
    finder = profiles.ProfileFinder(col, [scoped(profile, decks[GERMAN], "de")])
    note = make_note(col, Word="Haus")
    assert finder.for_note(note, decks[f"{GERMAN}::Games::The Witcher"])
    assert finder.for_note(note, decks["Language Learning::French"]) is None
    assert finder.for_note(note) is None


def test_deleted_deck_disables_the_profile_and_is_reported(col, profile, decks):
    ps = [scoped(profile, 12345, "de")]
    assert language(col, ps, add(col, decks[GERMAN])) is None
    assert len(profiles.ProfileFinder(col, ps).problems) == 1


def test_renamed_deck_still_matches(col, profile, decks):
    note = add(col, decks[GERMAN])
    col.decks.rename(col.decks.get(decks[GERMAN]), "Deutsch")
    assert language(col, [scoped(profile, decks[GERMAN], "de")], note) == "de"


def test_scan_respects_decks(col, profile, decks):
    ps = [scoped(profile, decks[GERMAN], "de"), {**scoped(profile, decks["Language Learning::French"], "fr"), "gender_field": ""}]
    full = {"Frequency": "1", "Image": "x"}
    german = add(col, decks[f"{GERMAN}::Games::The Witcher"], **full)
    add(col, decks["Language Learning::French"], **full)  # gender is off in this profile
    add(col, decks[f"{GERMAN} Extra"], **full)  # no profile covers it
    cfg = {"pexels_api_key": "k", "pixabay_api_key": "", "profiles": ps}
    assert scan.find_incomplete_notes(col, cfg).note_ids == [german.id]


def test_duplicate_scope(profile):
    a = scoped(profile, 5, "de")
    assert profiles.same_scope(a, scoped(profile, 5, "fr"))
    assert not profiles.same_scope(a, scoped(profile, None, "de"))
    assert profiles.same_scope(profile, scoped(profile, None, "de"))
