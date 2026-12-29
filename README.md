# Wordwise

An Anki add-on for language learners. For each note, it can fill in:

1. A **frequency** field — the word's rank in an offline frequency list, e.g. `255` for the
   255th most common word.
2. An **Image** field — a photo fetched from [Pexels](https://www.pexels.com/api/)
   (falling back to [Pixabay](https://pixabay.com/api/docs/) if Pexels finds nothing)
   to help memorize the word.
3. A **Gender** field — a noun's grammatical gender.
4. An **IPA** field — the pronunciation in phonetic script, e.g. `[haʊ̯s]`.
5. Up to three **Irregular forms** fields — e.g. `geht`, `ging` and `ist gegangen`, or
   `Häuser` (German, French, Spanish and English).
6. A **Translation** field — your example sentence translated by
   [DeepL](https://www.deepl.com/) (needs a DeepL API key).
7. A **Pronunciation** field — a native speaker's recording from
   [Forvo](https://forvo.com/), saved as an MP3 in your collection (needs a paid Forvo
   API plan).

Gender, IPA and irregular forms come from [freedictionaryapi.com](https://freedictionaryapi.com/),
which is based on Wiktionary and needs no key.

It can also **sort your new cards** by frequency, so you learn the most common words first.

Field mapping is configurable per Note Type, so it works with any deck layout. Every
field except the word and the image is optional.

## Setup

1. **Get a frequency list.** Download the list for your target language from
   [hermitdave/FrequencyWords](https://github.com/hermitdave/FrequencyWords)
   (e.g. `content/2018/en/en_50k.txt` for English) and save it somewhere on disk.
   A `.json` file works too, if it is an array of words with the most common first:
   `["Ich", "ist", "ich", …]`.
2. **Get image API keys.**
   - **Pexels** (primary): sign up for a free key at https://www.pexels.com/api/.
   - **Pixabay** (fallback, optional but recommended): sign up for a free key at
     https://pixabay.com/api/docs/ (the key is shown right on that docs page once
     logged in). Used automatically when Pexels finds nothing for a word.
   - **Forvo** (optional, for pronunciations): subscribe at
     https://api.forvo.com/plans-and-pricing/. The Non-Profit plan covers individual,
     non-commercial use with Anki.
   - **DeepL** (optional, for translating sentences): create a key at
     https://www.deepl.com/pro-api. The free plan covers 500,000 characters a month. Keys of
     paid plans work too, but DeepL charges for what they translate.
3. **Install the add-on.** Download `wordwise.ankiaddon` from the
   [latest release](https://github.com/Cloufish/wordwise/releases/latest) and open it
   with Anki (Tools ▸ Add-ons ▸ Install from file…), then restart Anki. For
   development, instead copy (or symlink) the `wordwise/` folder into your Anki
   `addons21` directory (find it via Anki: Tools ▸ Add-ons ▸ View Files), then restart Anki.
4. **Configure it.** Open the Wordwise settings dialog either via the main Anki
   window's **Tools ▸ Wordwise Settings…** menu item, or via **Tools ▸ Add-ons**
   → select "wordwise" in the list → **Config** button (both open the same dialog).
   - Paste your API keys.
   - **Overwrite existing field content when fetching**: off by
     default (fetching only fills in blank fields). Turn it on to re-fetch and
     replace values that are already there — this applies globally, to both the
     editor button and the Browser bulk action.
   - Click **Add…** to create a profile, and pick a Note Type. Fields with the usual names,
     such as "Word", "Gender" or "Irregular Forms 1", are suggested. Set what you don't
     need to "(none)".
   - **Language of the words** is an ISO 639-1/639-3 code (e.g. `de`, `fr`, `es`, `ja`).
     It applies to gender, IPA, irregular forms and the sentence.
   - **Word** can include an article or several forms: *der Hund* is looked up as *Hund*,
     and *beau, belle* as *beau*. The card itself isn't changed.
   - **Definition** (optional) improves two things. Images are searched with its first
     meaning instead of the word, since Pexels/Pixabay return better results in English:
     with "1. house, building" and "2. home" on separate lines, the search is for "house,
     building". It also picks the right dictionary entry for a word that has several. *See*
     with the definition "lake" is masculine, and with "sea" feminine.
     If the definition names the word type, such as "(n.)", "(v.)" or a line with "Noun",
     that is used as well, but it doesn't have to.
   - **Gender** is only filled in for nouns: `masculine`, `feminine` or `neuter`, joined with
     `/` if a word has more than one. Without a word type in the definition, a word counts as
     a noun if that is its main use in the dictionary, so French *manger* gets none.
   - **Irregular forms** are filled in only for words that break the rules:
     - Verbs get their key forms. German: *geht, ging, ist gegangen*; French: *prends, pris,
       prendrai*; Spanish: *tengo, tuve, tenido*; English: *went, gone*. "ist" or "est" marks
       verbs that form the perfect with *sein* or *être*.
     - Nouns get an irregular plural, such as *chevaux* or *mice*. German plurals follow no
       single rule, so they are always filled in unless they are the same as the singular.
     - Adjectives and adverbs get the forms that are irregular: *besser, am besten*, or
       *belle, beaux, bel*.

     The three fields are filled in together, and only if all of them are blank. If you
     choose fewer fields, the last one gets the remaining forms.
   - **Translation** needs the **Sentence** field and a language to translate into, e.g. `en`.
     It also works for cards that only have a sentence.
   - **Pronunciation** saves the best-rated Forvo recording of the word and writes a
     `[sound:…]` tag, which Anki plays on the card. Its language is a Forvo code such as `de`
     ([full list](https://forvo.com/languages-codes/)), if it differs from the language of the
     words.
   - **Deck** limits the whole profile, including its languages, to one deck and its
     sub-decks. Leave it as "(all decks)" to cover every deck. You can add several
     profiles for the same Note Type, e.g. one per language: the one with the most
     specific deck wins, and an "(all decks)" profile is the fallback. Notes no profile
     covers are skipped. Renaming or moving a deck doesn't break its profile.

   To color a card's background by gender, add the code below to the card template.
   Words with several genders keep the default color.
   ```html
   {{#Gender}}<div class="card {{Gender}}">{{/Gender}}
   ...your existing card content...
   </div>
   ```
   and to its CSS:
   ```css
.card {
  --bg-main-color: #f4f1de;
  --bg-title-color: #e07a5f;
	--bg-box-color: #8f5d5d;
	
	--targetLang-color: #9b2f40;
	--targetLang-font: sans-serif;
	--nativeLang-color: #3D405B;
	--nativeLang-font: sans-serif;

  --border-main-color: #8f5d5d;
  --border-box-color: #8f5d5d;

  --text-main-color: #eee5e9;
  --text-title-color: #ffffff;
  --text-box-color: #eee5e9;

  --alt-color: #9c5561;

  font-family: sans-serif,Menlo, Monaco;
  font-size: 1rem;
  background-color: var(--bg-main-color);
  color: var(--text-main-color);
  margin: 8px;

  --border-main-color: #4f4944;
  background-color: #6b625c; /* warm neutral gray — deliberately desaturated */
}



.card.masculine {
  --border-main-color: #2f4759;
  background-color: #3e5c76; /* muted slate blue — masculine */
}
.card.feminine {
  --border-main-color: #7a2e40;
  background-color: #9c3d54; /* muted berry red — feminine */
}
.card.neuter {
  --border-main-color: #445a3f;
  background-color: #5b7553; /* muted sage green — neuter */
}
   ```

## Usage

- **Every note with blanks**: **Tools ▸ Wordwise: Fill Missing Fields…** scans all
  notes whose Note Type has a profile, shows how many have blank fields, and fills them
  once you confirm. It never changes existing values, even with overwrite turned on. Blank
  images, pronunciations and translations are only counted if an API key for them is set.
  Words that aren't in your frequency list are left out, and so are searches that found
  nothing in the last 30 days. Genders of words that aren't nouns and irregular forms of
  regular words are left out for good. The two ways below search for all of these again.
- **Automatically, once a day**: turn on **Fill missing fields automatically once a
  day, while Anki is open** in Wordwise Settings. It does the same as **Fill Missing
  Fields…** without asking, shortly after you open Anki and after its sync, or when a new
  day starts while Anki is open. You can keep reviewing: everything is looked up in the
  background and saved at once at the end, and a message says how many notes were filled.
  See [Notes](#notes) for its limits.

  Also turn on **Then sort new cards by frequency** to run the sorting described below after
  each daily fill, without asking.

- **Single note**: while editing a note, click the **WW** button in the editor toolbar.
- **Multiple notes**: in the Browser, select the notes, then use
  **Notes ▸ Wordwise: Fetch All Fields**. A progress window shows
  which note is currently being processed (e.g. "note 12/50 — Rechnung") and can
  be cancelled partway through — already-processed notes keep their changes.
- **Most common words first**: **Tools ▸ Wordwise: Sort New Cards by Frequency…** puts new
  cards in the order of their Frequency field, once you confirm. Cards without a number in
  that field go last, in their old order. Cards you have already studied don't change. Cards
  you add later join the end, so run it again after adding some, or let the daily fill do it.

  Anki's deck options also affect the order. If yours don't follow the sorted one, Wordwise says
  so. In the options of the deck you study, set **New card gather order** to *Ascending position*
  and **New card sort order** to *Order gathered*.

**Edit ▸ Undo** reverts a whole bulk fetch at once. If something else changes your
collection while it runs, such as another add-on, it can take more than one undo.

Otherwise, by default, fields that already have content are left untouched — fetching only
fills in blanks. Enable **Overwrite existing field content** in
Wordwise Settings to always re-fetch and replace instead.

## Notes

- Frequency lookup is fully offline; if a word isn't in your list file, the frequency
  field is left blank. Capitals matter if the list has them: *Weg* (path) and *weg*
  (gone) can have different ranks. A word that isn't listed with the same capitals
  gets the best rank among its other spellings. Ranks from different lists can't be
  compared.
- Versions before 0.4.0 saved the word's count instead of its rank, and only some of its
  genders. To replace those values, select the notes in the Browser and empty the field
  with **Notes ▸ Find and Replace…** (find `.+` as a regular expression, replace with
  nothing, and pick that field under "In"), then run **Fill Missing Fields…**.
- Sorting covers the new cards of every profile with a Frequency field, including suspended ones,
  but not cards that are in a filtered deck at the time. Cards whose profiles use different
  frequency lists are sorted separately. The lowest number comes first, so replace word counts
  from before 0.4.0 before you sort. Wordwise tells you if a card's number differs from your list.
- Before you turn on the sorting after the daily fill, run it once from the menu, because only
  that tells you about unsuitable numbers and deck options in advance. The automatic one waits
  while you review, since Anki would replace the card on the screen. It then runs when you leave
  the review or close Anki.
- Sorting doesn't touch review dates, because moving them works against Anki's spacing. To work
  through a backlog of reviews by frequency, use a filtered deck, for example with the search
  `is:due Frequency:_` for words with a one-digit rank, then `Frequency:__`, and so on.
- Image search requires network access and at least one of the two API keys.
  Pexels is tried first; Pixabay is only used if Pexels finds nothing (missing
  key, no results, or a request error) — the fetch report shows both providers'
  error reasons when neither finds anything. Per both providers' terms, images
  are downloaded and stored in Anki's media folder rather than hotlinked — which
  the add-on already does by design (`images.save_to_media`). Wordwise stays
  below the providers' limits, so that your keys don't get blocked: at most 180 Pexels
  searches in any 60 minutes (the limit is 200) and about one search per second. A bulk
  fetch with more images than that fills in everything else first, then waits for the
  remaining images. You can cancel the wait and run **Fill Missing Fields…** later.
  If Pexels refuses a request, no more images are fetched in that run.
- The automatic fill handles up to 500 notes a day, newest first, within the same Pexels
  and Forvo limits. It doesn't wait for Pexels: images over the hourly limit are left for
  the next day. If you have many blank fields, run **Fill Missing Fields…** once first.
  Your own edits made during the fill are kept. While the Browser or another Anki window
  is active, saving waits until you are back in the main window. If you close Anki or
  start a fill yourself, what was found so far is saved; without internet it tries again
  after 30 minutes. Add-ons only run while Anki is open. To run it on days you don't open
  Anki, let your system start Anki at a set time, e.g. with Windows Task Scheduler.
- Wordwise makes at most 300 Forvo requests a day, below the Non-Profit plan's 500.
  Looking up a word and downloading its recording count as one request each, so that
  is about 150 words. The count resets at 22:00 UTC, like Forvo's, and is kept per
  computer. When the limit is reached or Forvo refuses a request during a
  bulk fetch, the other fields are still filled; run **Fill Missing Fields…** later to
  continue. The speaker's username is part of the saved file's name. If you share a
  deck with these recordings, check Forvo's [license](https://forvo.com/license/) and
  credit "Pronunciations by Forvo".
- freedictionaryapi.com allows 1,000 requests an hour. One request covers the gender, IPA and
  irregular forms of a word. If the limit is reached during a bulk fetch, the other fields
  are still filled; run **Fill Missing Fields…** an hour later to continue. Its data comes
  from Wiktionary under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), so
  credit Wiktionary if you share a deck with it. Not every word has an IPA or gender there.
- For translations, your sentences are sent to DeepL. According to its
  [terms](https://www.deepl.com/en/pro-license), it may keep texts sent with a free plan. When
  the monthly characters are used up, the other fields are still filled.
# wordwise

## Development

```sh
pip install -r requirements-dev.txt
ruff check .
pytest
```

CI runs these on every push to `main` and every pull request, and attaches a built
`wordwise.ankiaddon` to the run. To release, set `human_version` in
`wordwise/manifest.json`, commit, then push a matching tag:

```sh
git tag v0.2.0
git push origin v0.2.0
```
