<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/wordmark-dark.svg">
    <img alt="Wordwise" src="docs/images/wordmark-light.svg" width="400">
  </picture>
</h1>

<p align="center">Add a word, sentence, transcription, dictionary definition to Anki language learning Flashcard; Wordwise fills in the rest of the card.</p>

<p align="center">
  <a href="https://github.com/Cloufish/wordwise/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/Cloufish/wordwise?label=release&color=4b7296"></a>
  <a href="https://github.com/Cloufish/wordwise/actions/workflows/ci.yml"><img alt="Test results" src="https://github.com/Cloufish/wordwise/actions/workflows/ci.yml/badge.svg?branch=main"></a>
</p>

<p align="center">
  <img alt="Front and back of an Anki card for the German word “der Leuchtturm”. The back shows its gender, a picture of a lighthouse, the translated sentence and the plural." src="docs/images/card.png" width="720">
</p>

Wordwise is an add-on for [Anki](https://apps.ankiweb.net/) that does the slow part of making
vocabulary cards. It looks up each word and fills in the fields you choose, in the note types
you already have. The card above uses the [note type](#the-cards-in-the-pictures) from this
repository.

The **[documentation](docs/README.md)** describes every feature and setting, with pictures.

## What it fills in

| Field | Example | Source | API key |
| --- | --- | --- | --- |
| **Frequency** | `255`, for the 255th most common word | A word list on your computer | None |
| **Image** | A photo of what the word means | Pexels, then Pixabay | Free |
| **Gender** | `neuter` | Wiktionary | None |
| **IPA** | `[haʊ̯s]` | Wiktionary | None |
| **Irregular forms** | *geht, ging, ist gegangen* | Wiktionary | None |
| **Pronunciation** | A native speaker's recording | Forvo | Paid |
| **Translation** | Your example sentence in English, or another language | DeepL | Free |

All of these are optional, except that your note type needs a field for the image. Without a key,
that field just stays empty, and the settings tell you so.

Wordwise can also [put your new cards in order](#learn-the-most-common-words-first), so that you
learn the most common words first.

## Languages

Frequencies, images, IPA, recordings and translations work for all of these, but Arabic cards need a
definition for the image search. The rest depends on the language:

| Language | Gender | Irregular forms | Added to the IPA field |
| --- | --- | --- | --- |
| Dutch, French, German, Greek, Italian, Polish, Portuguese, Spanish | Yes | Yes | |
| Arabic | Yes | Yes | Vowel marks: كِتَاب |
| English, Korean | None | Yes | |
| Japanese | None | Yes | Kana: たべる |
| Chinese (Mandarin) | None | None | Pinyin: *xuéxí* |
| Vietnamese | None | None | |

For other languages, enter their code. They get everything except irregular forms, as far as the
sources cover them.

<p>
  <img alt="Example cards for Spanish “la luz” in red, Japanese “食べる” in gold, Dutch “het schip” in green and Arabic “كِتَاب” in blue, each with its reading, meaning, translated sentence and irregular forms" src="docs/images/examples.png" width="100%">
</p>

The settings show an example card like these for each language in the table.

## Get started

You need Anki 2.1.50 or newer on a computer.

1. **Install the add-on.** Download `wordwise.ankiaddon` from the
   [latest release](https://github.com/Cloufish/wordwise/releases/latest). In Anki, open
   **Tools ▸ Add-ons ▸ Install from file…**, choose the file, then restart Anki.
2. **Get a word list** for the Frequency field. There is [one for each language](docs/languages.md#word-lists),
   such as `de_50k.txt` for German.
3. **Get a key for images.** Sign up at [Pixabay](https://pixabay.com/) for free. Your key is in the first
   row under **Parameters** in its [API documentation](https://pixabay.com/api/docs/). Pexels works too, but
   has [paused new keys](docs/services.md#pexels).
4. **Tell Wordwise about your cards.** In **Tools ▸ Wordwise Settings…**, paste the key under
   **Service keys**. Then, under **Profiles**, click **Add…** and pick your note type. Fields with
   common names are already matched. Check them, and set the ones you don't want to "(none)". Then
   choose the **Language of the words**.

   The example card shows what Wordwise will fill in, and changes as you choose. Point at a field to
   see its place on the card, or click a part of the card to go to its field.

   <p>
     <picture>
       <source media="(prefers-color-scheme: dark)" srcset="docs/images/profile-dark.png">
       <img alt="The profile window: on the left the fields to read and to fill, on the right an example card for “der Leuchtturm” with these fields filled in" src="docs/images/profile-light.png" width="760">
     </picture>
   </p>

5. **Fill your cards.** Run **Tools ▸ Wordwise: Fill Missing Fields…**. It tells you what it found
   and asks before it changes anything.

You can skip steps 2 and 3 if you don't want frequencies or images. Translations and recordings need
their own keys, from [DeepL](docs/services.md#deepl) and [Forvo](docs/services.md#forvo).

[Install and set up](docs/setup.md) shows these steps in more detail, and how to update or remove Wordwise.

## Fill in cards

| When | How |
| --- | --- |
| While you add or edit a note | Click <img alt="the Wordwise logo" src="docs/images/icon.svg" width="18" align="top"> in the editor's toolbar |
| For the notes you select | In the Browser, **Notes ▸ Wordwise: Fetch All Fields** |
| For every note with blanks | **Tools ▸ Wordwise: Fill Missing Fields…** |
| Every day, without a click | In the settings, tick **Fill missing fields automatically once a day, while Anki is open** |

Wordwise only fills blank fields, unless you turn on **Overwrite existing field content when
fetching**. Even then, the last two ways never replace anything. **Edit ▸ Undo** reverts a whole
fill at once. More about each way: [Fill your cards](docs/filling.md).

## Use a profile for each language

If you learn several languages, add a profile for each and choose its deck. It also covers the deck's
sub-decks.

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/settings-dark.png">
    <img alt="The settings, with a German, a Spanish and a Japanese profile. Each has a small book cover and a line about what it fills." src="docs/images/settings-light.png" width="560">
  </picture>
</p>

The settings list what each profile fills. If a key is missing, they say which fields stay blank
until you add it.

## Learn the most common words first

**Tools ▸ Wordwise: Sort New Cards by Frequency…** puts your new cards in the order of their
Frequency field. Cards without a frequency go last, and cards you have already studied don't
change.

Cards you add later join the end of the queue. Run it again after adding some, or tick **Then sort
new cards by frequency, most common words first** in the settings to sort after each daily fill.

If your deck options show new cards in another order, Wordwise tells you
[which ones to change](docs/sorting.md#check-your-deck-options).

## Services, limits and privacy

| Service | Used for | What is sent | Limits |
| --- | --- | --- | --- |
| [freedictionaryapi.com](https://freedictionaryapi.com/) | Gender, IPA, irregular forms | The word | 1,000 requests an hour, set by the site |
| [Wiktionary](https://en.wiktionary.org/) | Chinese and Japanese: the main spelling and the kana | The word | None published; 1 or 2 pages a word |
| [Pexels](https://www.pexels.com/api/) | Images | The first meaning in the definition, or else the word | Wordwise stops at 180 searches an hour |
| [Pixabay](https://pixabay.com/api/docs/) | Images that Pexels doesn't have, or all images without a Pexels key | The same | Wordwise stops at 180 searches an hour |
| [DeepL](https://www.deepl.com/en/pro-api) | Translation | Your example sentence | 500,000 characters a month on the free plan |
| [Forvo](https://api.forvo.com/plans-and-pricing/) | Pronunciation | The word | Wordwise stops at 300 requests a day, about 150 words |

Wordwise only contacts a service if you have chosen a field for it and, where one is needed,
entered a key. Frequencies are looked up on your computer. Your keys are stored in the add-on's
settings there. On its free plan, DeepL
[may keep the texts it translates](https://www.deepl.com/en/pro-license).

## The cards in the pictures

<p>
  <img alt="The backs of three cards: “der Baum” in blue, “die Blume” in red and “das Buch” in green" src="docs/images/genders.png" width="720">
</p>

The covers show a word's gender: blue with trees for masculine, red with tulips for feminine,
green with leaves for neuter. To get this note type, download
[vocabulary-covers.apkg](_NOTE%20TEMPLATE/vocabulary-covers.apkg) and open it with Anki. It adds
the note type **Vocabulary Covers** and four example cards.

It works for all the languages above: it underlines the word in your sentence even when its form
differs, such as *gehen* in "Wir sind ins Kino gegangen", and shows Arabic from right to left.

Two things to know when you set it up in Wordwise: it has no Frequency field, and Forvo recordings belong
in `Pronunciation2`. [The note type in the pictures](docs/note-type.md) explains this, its fields, and how to
update it or change its look.

Wordwise doesn't need this note type. You can also
[color your own cards by gender](docs/note-type.md#color-your-own-cards-by-gender).

## Questions

**Does it work on my phone?**
Add-ons only run in Anki on a computer. Once filled in there, your cards sync to AnkiDroid and
AnkiMobile as usual.

**Why is a field still empty?**
The word may not be in your list or in the dictionary, or a search in the last 30 days found
nothing. Words that aren't nouns get no gender, and regular words get no irregular forms. To
search again now, open the note and click the Wordwise button.
[Problems and messages](docs/troubleshooting.md) lists the reasons for each field.

**My frequencies look wrong.**
Versions before 0.4.0 saved how often a word occurs instead of its rank. Here is
[how to replace the old numbers](docs/troubleshooting.md#frequencies-from-before-version-040).

If something else doesn't work, [open an issue](https://github.com/Cloufish/wordwise/issues), but leave
out your API keys.

## Development

```sh
pip install -r requirements-dev.txt
ruff check .
pytest
```

The [design notes](docs/design.md) explain the colors, typefaces and rules behind the settings and the
note type.

To try your changes, copy or symlink the `wordwise/` folder into Anki's `addons21` folder
(**Tools ▸ Add-ons ▸ View Files**) and restart Anki.

CI runs the checks on every pull request and every push to `main`, with the oldest supported Anki
and the latest one. To release, set `human_version` in `wordwise/manifest.json`, commit, then push
a matching tag such as `v0.8.0`. CI then publishes the add-on on GitHub.

AnkiWeb has no interface for automatic uploads, so that last step is manual. The summary of the tag's
CI run has the file, the link and the text to paste. The text comes from
[docs/ankiweb.md](docs/ankiweb.md).

## Credits

- Gender, IPA and irregular forms come from [Wiktionary](https://www.wiktionary.org/), under
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), mostly through
  freedictionaryapi.com.
- Photos are provided by [Pexels](https://www.pexels.com/) and [Pixabay](https://pixabay.com/), and
  pronunciations by [Forvo](https://forvo.com/).
- The word lists are [FrequencyWords](https://github.com/hermitdave/FrequencyWords) by Hermit Dave.
- The logo, the settings and the note type use [Grenze](https://fonts.google.com/specimen/Grenze) by Omnibus-Type.
  Their other typeface is a renamed part of
  [Gentium Book Plus](https://software.sil.org/gentium/) by SIL. Both are under the
  [SIL Open Font License](https://openfontlicense.org/).

If you share a deck, see [what to credit](docs/services.md#share-your-deck).
