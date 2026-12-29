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

## What it fills in

| Field | Example | Source | API key |
| --- | --- | --- | --- |
| **Frequency** | `301`, for the 301st most common word | A word list on your computer | None |
| **Image** | A photo of what the word means | Pexels, then Pixabay | Free |
| **Gender** | `neuter` | Wiktionary | None |
| **IPA** | `[haʊ̯s]` | Wiktionary | None |
| **Irregular forms** | *geht, ging, ist gegangen* | Wiktionary | None |
| **Pronunciation** | A native speaker's recording | Forvo | Paid |
| **Translation** | Your example sentence in English, or another language | DeepL | Free |

All of these are optional, except that your note type needs a field for the image. Without a key,
that field just stays empty. Irregular forms work for German, French, Spanish and English. The
other fields work for any language that their source covers.

Wordwise can also [put your new cards in order](#learn-the-most-common-words-first), so that you
learn the most common words first.

## Get started

You need Anki 2.1.50 or newer on a computer.

1. **Install the add-on.** Download `wordwise.ankiaddon` from the
   [latest release](https://github.com/Cloufish/wordwise/releases/latest). In Anki, open
   **Tools ▸ Add-ons ▸ Install from file…**, choose the file, then restart Anki.
2. **Get a word list** for the Frequency field. Open your language's folder in
   [FrequencyWords](https://github.com/hermitdave/FrequencyWords/tree/master/content/2018) and
   download the file that ends in `_50k.txt`, such as `de_50k.txt` for German.
3. **Get a key for images.** Sign up for a free [Pexels API key](https://www.pexels.com/api/).
4. **Tell Wordwise about your cards.** In **Tools ▸ Wordwise Settings…**, paste the key, click
   **Add…** and pick your note type. Fields with common names are already matched. Check them, and
   set the ones you don't want to "(none)". Under **Language of the words**, enter a code such as
   `de`, `fr` or `ja`.

   <img alt="The profile window, with a note type, the fields to read and the fields to fill" src="docs/images/profile.png">

5. **Fill your cards.** Run **Tools ▸ Wordwise: Fill Missing Fields…**. It tells you what it found
   and asks before it changes anything.

You can skip steps 2 and 3 if you don't want frequencies or images. Translations and recordings need
their own keys, from [DeepL](https://www.deepl.com/en/pro-api) and
[Forvo](https://api.forvo.com/plans-and-pricing/).

## Fill in cards

| When | How |
| --- | --- |
| While you add or edit a note | Click <img alt="the Wordwise logo" src="docs/images/icon.svg" width="18" align="top"> in the editor's toolbar |
| For the notes you select | In the Browser, **Notes ▸ Wordwise: Fetch All Fields** |
| For every note with blanks | **Tools ▸ Wordwise: Fill Missing Fields…** |
| Every day, without a click | In the settings, tick **Fill missing fields automatically once a day, while Anki is open** |

Wordwise only fills blank fields, unless you turn on **Overwrite existing field content when
fetching**. Even then, the last two ways never replace anything. **Edit ▸ Undo** reverts a whole
fill at once.

## Learn the most common words first

**Tools ▸ Wordwise: Sort New Cards by Frequency…** puts your new cards in the order of their
Frequency field. Cards without a frequency go last, and cards you have already studied don't
change.

Cards you add later join the end of the queue. Run it again after adding some, or tick **Then sort
new cards by frequency, most common words first** in the settings to sort after each daily fill.

If your deck options show new cards in another order, Wordwise tells you which ones to change.

## Services, limits and privacy

| Service | Used for | What is sent | Limits |
| --- | --- | --- | --- |
| [freedictionaryapi.com](https://freedictionaryapi.com/) | Gender, IPA, irregular forms | The word | 1,000 requests an hour, set by the site |
| [Pexels](https://www.pexels.com/api/) | Images | The first meaning in the definition, or else the word | Wordwise stops at 180 searches an hour |
| [Pixabay](https://pixabay.com/api/docs/) (optional) | Images that Pexels doesn't have | The same | 100 searches a minute, set by the site |
| [DeepL](https://www.deepl.com/en/pro-api) | Translation | Your example sentence | 500,000 characters a month on the free plan |
| [Forvo](https://api.forvo.com/plans-and-pricing/) | Pronunciation | The word | Wordwise stops at 300 requests a day, about 150 words |

Wordwise only contacts a service if you have chosen a field for it and, where one is needed,
entered a key. Frequencies are looked up on your computer. Your keys are stored in the add-on's
settings there. On its free plan, DeepL
[may keep the texts it translates](https://www.deepl.com/en/pro-license).

## The cards in the pictures

<img alt="The backs of three cards: “der Baum” in blue, “die Blume” in red and “das Buch” in green" src="docs/images/genders.png" width="720">

The covers show a word's gender: blue with trees for masculine, red with tulips for feminine,
green with leaves for neuter. To get this note type, download
[vocabulary-covers.apkg](_NOTE%20TEMPLATE/vocabulary-covers.apkg) and open it with Anki. It adds
the note type **Vocabulary Covers** and four example cards.

Two things to know when you set it up in Wordwise:

- It has no Frequency field. If you want one, add it in **Tools ▸ Manage Note Types ▸ Fields…**.
- For Forvo recordings, choose the field `Pronunciation2`. `Pronunciation` is for a recording of
  the sentence.

Wordwise doesn't need this note type. To color your own cards by gender, see the
[guide](docs/guide.md#color-your-own-cards-by-gender).

## Questions

**Does it work on my phone?**
Add-ons only run in Anki on a computer. Once filled in there, your cards sync to AnkiDroid and
AnkiMobile as usual.

**Why is a field still empty?**
The word may not be in your list or in the dictionary, or a search in the last 30 days found
nothing. Words that aren't nouns get no gender, and regular words get no irregular forms. To
search again now, open the note and click the Wordwise button.

**Can I use different settings for each language?**
Yes. Add a profile for each deck. It also covers the deck's sub-decks.

**My frequencies look wrong.**
Versions before 0.4.0 saved how often a word occurs instead of its rank. Here is
[how to replace the old numbers](docs/guide.md#replace-frequencies-from-before-version-040).

The [guide](docs/guide.md) explains every setting and limit in detail. If something doesn't work,
[open an issue](https://github.com/Cloufish/wordwise/issues), but leave out your API keys.

## Development

```sh
pip install -r requirements-dev.txt
ruff check .
pytest
```

To try your changes, copy or symlink the `wordwise/` folder into Anki's `addons21` folder
(**Tools ▸ Add-ons ▸ View Files**) and restart Anki.

CI runs the checks on every pull request and every push to `main`, with the oldest supported Anki
and the latest one. To release, set `human_version` in `wordwise/manifest.json`, commit, then push
a matching tag such as `v0.8.0`. CI then publishes the add-on.

## Credits

- Gender, IPA and irregular forms come from [Wiktionary](https://www.wiktionary.org/), under
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), through freedictionaryapi.com.
- Photos are provided by [Pexels](https://www.pexels.com/) and [Pixabay](https://pixabay.com/), and
  pronunciations by [Forvo](https://forvo.com/).
- The word lists are [FrequencyWords](https://github.com/hermitdave/FrequencyWords) by Hermit Dave.
- The logo's lettering is [Grenze](https://fonts.google.com/specimen/Grenze) by Omnibus-Type, under
  the [SIL Open Font License](https://openfontlicense.org/).

If you share a deck, see [what to credit](docs/guide.md#share-your-deck).
