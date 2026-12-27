# Wordwise

An Anki add-on for language learners. For each note, it can fill in:

1. A **frequency** field — the word's rank in an offline frequency list, e.g. `255` for the
   255th most common word.
2. An **Image** field — a photo fetched from [Pexels](https://www.pexels.com/api/)
   (falling back to [Pixabay](https://pixabay.com/api/docs/) if Pexels finds nothing)
   to help memorize the word.
3. A **Gender** field — the noun's grammatical gender, looked up live via
   [freedictionaryapi.com](https://freedictionaryapi.com/) (optional; works for any
   language that API covers, not just a fixed list).
4. A **Pronunciation** field — a native speaker's recording from
   [Forvo](https://forvo.com/), saved as an MP3 in your collection (optional; needs a
   paid Forvo API plan).

Field mapping is configurable per Note Type, so it works with any deck layout.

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
   - Gender lookup needs no key — freedictionaryapi.com is used as-is.
3. **Install the add-on.** Download `wordwise.ankiaddon` from the
   [latest release](https://github.com/Cloufish/wordwise/releases/latest) and open it
   with Anki (Tools ▸ Add-ons ▸ Install from file…), then restart Anki. For
   development, instead copy (or symlink) the `wordwise/` folder into your Anki
   `addons21` directory (find it via Anki: Tools ▸ Add-ons ▸ View Files), then restart Anki.
4. **Configure it.** Open the Wordwise settings dialog either via the main Anki
   window's **Tools ▸ Wordwise Settings…** menu item, or via **Tools ▸ Add-ons**
   → select "wordwise" in the list → **Config** button (both open the same dialog).
   - Paste your Pexels API key and (optionally) your Pixabay API key.
   - **Overwrite existing field content when fetching**: off by
     default (fetching only fills in blank fields). Turn it on to re-fetch and
     replace values that are already there — this applies globally, to both the
     editor button and the Browser bulk action.
   - Click **Add…** to create a profile: give it a name if you like (e.g. "German"),
     pick a Note Type, then the field that holds the word, the field frequency should be written to, the field the image should
     be written to, and the frequency list file from step 1.
   - Optional: **Image search field** lets you search for images using a different
     field than the word field — useful since Pexels/Pixabay tend to return better
     results for English queries. E.g. keep "Word" (German) for frequency lookup,
     but set Image search field to an "English" translation field so the image
     search uses the English word instead. Leave it as "(same as Word field)" to
     search with the same word used for frequency. If the field holds a whole
     dictionary entry, such as a VocabSieve definition, only its first meaning is
     used: with "1. house, building" and "2. home" on separate lines, the search is
     for "house, building".
   - Optional: **Gender field** + **Gender language** fetch the noun's grammatical
     gender by looking up the Word field via freedictionaryapi.com. Gender language
     is a free-text ISO 639-1/639-3 code (e.g. `de`, `fr`, `es`, `ja`, `ru`) — any
     language that API covers works, since the same lookup logic applies uniformly
     regardless of language. Leave Gender field as "(none — don't fetch gender)" to
     skip this entirely. The value written is the gender tag as reported by the
     dictionary — `masculine`, `feminine`, or `neuter` — joined with `/` for a word
     with more than one (e.g. German *See*: `masculine/feminine`). The dictionary
     doesn't list every gender, so one can be missing. A word that isn't a
     noun, or a language with no grammatical gender at all, simply won't find a
     gender tag; the field is left blank and a specific reason is reported rather
     than guessing.
   - Optional: **Pronunciation field** + **Pronunciation language** save the best-rated
     Forvo recording of the Word field and write a `[sound:…]` tag, which Anki plays on
     the card. The language is a Forvo code such as `de`
     ([full list](https://forvo.com/languages-codes/)).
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
  notes whose Note Type has a profile, shows how many have a blank Frequency, Image,
  Gender or Pronunciation field, and fills them once you confirm. It never changes existing values,
  even with overwrite turned on. Blank images and
  pronunciations are only counted if an API key for them is set. Words that aren't in
  your frequency list are left out, and so are searches that found nothing in the last
  30 days. The two ways below search for those again.
- **Automatically, once a day**: turn on **Fill missing fields automatically once a
  day, while Anki is open** in Wordwise Settings. It does the same as **Fill Missing
  Fields…** without asking, shortly after you open Anki and after its sync, or when a new
  day starts while Anki is open. You can keep reviewing: everything is looked up in the
  background and saved at once at the end, and a message says how many notes were filled.
  See [Notes](#notes) for its limits.

- **Single note**: while editing a note, click the **WW** button in the editor toolbar.
- **Multiple notes**: in the Browser, select the notes, then use
  **Notes ▸ Wordwise: Fetch Frequency, Image, Gender & Pronunciation**. A progress window shows
  which note is currently being processed (e.g. "note 12/50 — Rechnung") and can
  be cancelled partway through — already-processed notes keep their changes.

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
- Gender lookup needs no API key. It works for any language freedictionaryapi.com
  covers — including languages with no grammatical gender, which will simply
  never find a gender tag rather than reporting anything misleading.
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
