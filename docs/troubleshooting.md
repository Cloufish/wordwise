# Problems and messages

[Documentation](README.md) ▸ Problems and messages

- [Why is a field blank?](#why-is-a-field-blank)
- [Something is wrong on a card](#something-is-wrong-on-a-card)
- [Messages of Wordwise](#messages-of-wordwise)
- [Messages of the services](#messages-of-the-services)
- [Empty a field in many notes](#empty-a-field-in-many-notes)
- [Frequencies from before version 0.4.0](#frequencies-from-before-version-040)
- [Report a problem](#report-a-problem)

## Why is a field blank?

Open the note and click <img alt="the Wordwise logo" src="images/icon.svg" width="18" align="top"> in the toolbar. If nothing
could be filled in, the message at the bottom says why. These are the usual reasons:

| Field | Reasons |
| --- | --- |
| Any | No profile covers the note type and deck, or the field is set to "(none)" in the profile. The word field is empty |
| Any but frequency and translation | A search in the last 30 days found nothing. The button in the editor searches again |
| Frequency | The word isn't in your list, or not in this form. The list was moved. See [Which lists work](fields.md#which-lists-work) |
| Image | No key, the hourly limit is reached, or the first meaning is too long or unusual to have a photo. Arabic needs a definition |
| Gender | The word isn't a noun, or the definition names another word type. English, Chinese, Japanese, Korean and Vietnamese have no gender |
| IPA | Wiktionary has none for this word |
| Irregular forms | The word is regular, one of the three fields already has content, or the language isn't [supported](fields.md#irregular-forms) |
| Pronunciation | No key, the daily limit is reached, or nobody has recorded the word on Forvo yet |
| Translation | No key, no **Sentence** field in the profile, or this month's characters are used up |

## Something is wrong on a card

**The image doesn't fit.** Make the first meaning in the definition more precise, delete the image, then click the Wordwise button again.
More about this under [Image](fields.md#image).

**The gender or the forms belong to another word.** Several words can have the same spelling. Add a definition that tells them apart, or
name the word type, such as "(n.)". Then empty the wrong field and click the button again.

**The frequency is wrong.** Check that the profile uses the list of the right language. High numbers for common words come from
[versions before 0.4.0](#frequencies-from-before-version-040).

**Another profile was used.** The one with the most specific deck wins, see [Several profiles](settings.md#several-profiles).

**The new cards come in another order.** [Check your deck options](sorting.md#check-your-deck-options).

You can always change a field by hand. Wordwise leaves it alone, unless you turn on [overwriting](filling.md#overwriting).

## Messages of Wordwise

Messages in the profile window are described [with the settings](settings.md#messages-in-the-profile-window).

| Message | What to do |
| --- | --- |
| No Wordwise profiles configured | Add a profile in **Tools ▸ Wordwise Settings…** |
| No Wordwise profile configured for note type … in this deck | Add a profile for this note type, or choose "(all decks)" in the one you have |
| This note type has no field named … | The field was renamed or removed. Edit the profile and choose the right one |
| Note type … no longer exists | The note type was renamed or deleted. Edit the profile and choose it again |
| The deck chosen for note type … no longer exists | Edit the profile and choose another deck |
| No Pexels or Pixabay API key configured | Add a key if you want [images](services.md#get-a-key). Everything else is filled anyway |
| None of your Wordwise profiles has a Frequency field | Sorting needs one. Choose it in the profile, together with a word list |
| nothing new (already filled or not found) | There was nothing to add. To renew a field, empty it first |
| there are no missing fields to fill | Below it, you see which blanks were left out and why |

## Messages of the services

These appear at the end of a fill, or after a click on the button in the editor. The numbers behind "HTTP" come from the website.

| Message | Meaning and what to do |
| --- | --- |
| network error reaching … | No internet connection, or the site is down. Try again later. If it's always the same site, check your firewall |
| Pexels search HTTP 401 or 403 | Pexels doesn't accept the key. Check it under **Service keys** |
| limit of 180 searches an hour reached | [Wordwise's limit](services.md#limits) for Pexels and for Pixabay. Try again after the time it names |
| Pixabay search HTTP 400: Invalid or missing API key | Pixabay doesn't accept the key. Check it under **Service keys** |
| … returned no results for this word | There is no photo for this search. A shorter or more common first meaning can help |
| freedictionaryapi.com or Wiktionary HTTP 429 | Too many requests. Run **Fill Missing Fields…** again in an hour |
| no dictionary entry found for … | Check the spelling and the language in the profile. The dictionary lists basic forms, such as *gehen*, not always *ging* |
| … isn't mainly a noun | The word gets no gender. If it is meant as a noun, start the definition with "(n.)" |
| Forvo has no pronunciation of … | Nobody has recorded it yet. You can ask for it on [Forvo](https://forvo.com/) |
| Wordwise's limit of 300 Forvo requests a day is reached | Continue after 22:00 UTC |
| Forvo HTTP 4… | Forvo refused the request, for example because of the key or its own limit. Its reason follows after the number |
| DeepL HTTP 403: the API key was not accepted | Check the key. It has to be for DeepL's API, not for the translator |
| DeepL HTTP 456: this month's characters are used up | Wait until your next month at DeepL starts |
| DeepL HTTP 429 or 529 | DeepL is busy. Try again later |
| DeepL HTTP 400 | Usually, DeepL doesn't know one of the languages. Check the code next to **Translation** |

## Empty a field in many notes

Wordwise only fills blanks, so empty a field if you want it filled again. For many notes at once:

1. Select the notes in the Browser.
2. Choose **Notes ▸ Find and Replace…**.
3. Under **Find**, enter `.+` and tick **Treat input as regular expression**. This stands for any content.
4. Leave **Replace With** empty.
5. Under **In**, choose the field. Keep **Selected notes only** ticked.
6. Click **OK**, then run **Tools ▸ Wordwise: Fill Missing Fields…**.

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/find-replace-dark.png">
    <img alt="Anki's window Find and Replace: Find is “.+”, Replace With is empty, In is Frequency. Selected notes only and Treat input as regular expression are ticked." src="images/find-replace-light.png" width="300">
  </picture>
</p>

This also removes what you entered in that field yourself. If you chose the wrong field, **Edit ▸ Undo** brings the content back.

## Frequencies from before version 0.4.0

Versions before 0.4.0 saved how often a word occurs, so a higher number meant a more common word. Now it is the word's rank. The old numbers
would put rare words first when you sort, so replace them:

1. In the Browser, search for `Frequency:_*` to list all notes with a frequency, and select those of your Wordwise profiles.
2. Empty the Frequency field as [described above](#empty-a-field-in-many-notes).
3. Run **Tools ▸ Wordwise: Fill Missing Fields…**.

Words that aren't in your list stay blank.

Those versions also left out some genders of words that have several. You can renew genders in the same way, with your Gender field under **In**.

## Report a problem

[Open an issue](https://github.com/Cloufish/wordwise/issues) and write:

- what you did, and what happened instead of what you expected
- the message, if there was one
- the word, its language and its definition, if it's about a single card
- the versions of Anki and Wordwise. **Help ▸ About ▸ Copy Debug Info** copies them, along with a list of your add-ons

**Leave out your keys.** Cut them out of screenshots and messages.
