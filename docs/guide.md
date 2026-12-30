# Wordwise guide

Every setting and limit in detail. For an introduction, see the [README](../README.md).

- [Profiles](#profiles)
- [Fields to read](#fields-to-read)
- [Fields to fill](#fields-to-fill)
- [Lists for Japanese, Korean and Vietnamese](#lists-for-japanese-korean-and-vietnamese)
- [Filling](#filling)
- [Sorting new cards](#sorting-new-cards)
- [Limits of the services](#limits-of-the-services)
- [Replace frequencies from before version 0.4.0](#replace-frequencies-from-before-version-040)
- [Color your own cards by gender](#color-your-own-cards-by-gender)
- [Share your deck](#share-your-deck)

## Profiles

A profile tells Wordwise which fields of a note type to read and which to fill. Add one in
**Tools ▸ Wordwise Settings…**. The **Config** button in **Tools ▸ Add-ons** opens the same window.

The example card beside the form shows what the profile will do. It uses a word in the language you
choose, and its frequency comes from the list you choose. Point at a field in the form to see its
place on the card, or click a part of the card to go to its field. Your own cards keep their design.

**Deck** limits the whole profile, including its languages, to one deck and its sub-decks. You can
have several profiles for the same note type, for example one per language:

- If several profiles fit a note, the one with the most specific deck is used.
- A profile for "(all decks)" is used where no other one fits.
- Notes that no profile covers are skipped.

Renaming or moving a deck doesn't break its profile.

## Fields to read

**Word** can include an article or several forms. *der Hund* is looked up as *Hund*, and
*beau, belle* as *beau*. Anything in brackets is left out, such as the kana in 学校[がっこう], and so are
Arabic vowel marks. The card itself doesn't change.

**Language of the words** applies to all fields. Choose one from the list, or type the code of another
language (ISO 639-1 or 639-3), such as `sv` for Swedish.

- **Portuguese** is there twice, for Portugal and Brazil, because the pronunciation differs.
- **Chinese** is Mandarin. You can use simplified or traditional characters.
- **Japanese** words can be in kanji or kana. If several words share a kana spelling, the definition
  decides, or else the first one in the dictionary is used.

**Definition** is optional and improves two things:

- **Images** are searched with its first meaning instead of the word, because Pexels and Pixabay
  know English best. For Arabic you need a definition, since neither site can search in Arabic. With "1. house, building" and "2. home" on separate lines, the search is for
  "house, building".
- **The dictionary entry** is chosen by it if a word has several. *See* is masculine with the
  definition "lake", and feminine with "sea". If the definition names the word type, such as "(n.)",
  "(v.)" or a line with "Noun", that is used too.

**Sentence** is only needed for translations.

## Fields to fill

**Frequency** is the word's position in your list, so 1 is the most common word. The list can be:

- a text file with a word and a number on each line, such as those from
  [FrequencyWords](https://github.com/hermitdave/FrequencyWords)
- a `.json` file with an array of words, the most common first: `["Ich", "ist", "ich"]`

Capitals matter if the list has them, because *Weg* (path) and *weg* (gone) are different words. A
word that isn't listed with the same capitals gets the best rank among its other spellings. A word
that isn't in the list stays blank.

**Image** comes from Pexels. If that finds nothing, fails or has no key, Pixabay is asked. Images are
saved in Anki's media folder, so they sync and work offline.

**Gender** is `masculine`, `feminine` or `neuter`, joined with `/` if a word has more than one. Only
nouns get one. If the definition doesn't name a word type, a word counts as a noun if that is its
main use in the dictionary. So French *manger* gets no gender.

**IPA** is the pronunciation in phonetic script. Not every word has one in Wiktionary. Three languages
also get a spelling that is easier to read:

| Language | Example |
| --- | --- |
| Chinese: pinyin | xuéxí [ɕy̯ɛ³⁵ ɕi³⁵] |
| Japanese: kana, if the word has kanji | がっこう [ɡa̠k̚ko̞ː] |
| Arabic: vowel marks | كِتَاب [ki.taːb] |

**Irregular forms** are only filled in for words that break the rules:

- **Verbs** get their key forms:

  | Language | Forms | Example |
  | --- | --- | --- |
  | Arabic | present, verbal noun | كَتَبَ: يَكْتُبُ, كِتَابَة |
  | Dutch | present (*hij*), past, participle | *gaan: gaat, ging, gegaan* |
  | English | past, participle | *go: went, gone* |
  | French | present (*je*), participle, future | *prendre: prends, pris, prendrai* |
  | German | present (*er*), past, perfect | *gehen: geht, ging, ist gegangen* |
  | Greek | past, future | *βλέπω: είδα, θα δω* |
  | Italian | present (*io*), participle, past historic | *andare: vado, è andato, andai* |
  | Japanese | polite, *te* form, negative | 食べる: 食べます, 食べて, 食べない |
  | Korean | present, past, *-(으)니* form | 춥다: 추워요, 추웠어요, 추우니 |
  | Polish | *ja*, *on*, past (*on*) | *iść: idę, idzie, szedł* |
  | Portuguese | present (*eu*), past, participle | *fazer: faço, fiz, feito* |
  | Spanish | present (*yo*), past, participle | *tener: tengo, tuve, tenido* |

  Words like "ist", "est" or "è" mark verbs that form the perfect with *sein*, *être* or *essere*.
- **Nouns** get an irregular plural, such as *chevaux*, *mice* or *uova*. In Arabic, Dutch, German,
  Greek and Polish, plurals follow no single rule, so they are filled in unless they are the same as
  the singular.
- **Adjectives and adverbs** get the forms that are irregular, such as *besser, am besten*,
  *belle, beaux, bel* or *lepszy*.

Verbs in Arabic, Greek, Japanese and Polish always get their forms, because the dictionary doesn't say
which are regular. Chinese and Vietnamese words don't change their form.

The three fields are filled in together, and only if all of them are blank. If you choose fewer, the
last one gets the remaining forms.

**Pronunciation** is the best-rated Forvo recording of the word, saved as an MP3 file. If Forvo uses
another code for the language than the one above, enter it next to the field
([list of codes](https://forvo.com/languages-codes/)).

**Translation** needs the Sentence field and a language to translate into. It also works for cards that
only have a sentence.

## Lists for Japanese, Korean and Vietnamese

The FrequencyWords lists were counted by a program that splits subtitles into words. In three
languages, the result differs from what is on your cards:

- **Japanese** verbs are cut into pieces, so 食べる isn't listed. There is also no `_50k` file, only
  `ja_full.txt`.
- **Korean** words are listed as they occur in a sentence, so dictionary forms such as 먹다 rank far
  too low.
- **Vietnamese** is split into syllables, so words of two or more, such as *trường học*, aren't listed.

A list of dictionary forms works better there. Save it as a `.json` file with the most common word
first: `["する", "言う", "ある"]`.

## Filling

**Fill Missing Fields…** checks every note that a profile covers and shows how many blanks it found
before it starts. It leaves out:

- images, pronunciations and translations without an API key
- words that aren't in your frequency list
- searches that found nothing in the last 30 days
- genders of words that aren't nouns, and irregular forms of regular words

To search for these again, use the Wordwise button in the editor or **Fetch All Fields** in the
Browser.

You can cancel a fill partway. Notes that are already done keep their changes. **Edit ▸ Undo** reverts
a whole fill at once. If something else changes your collection meanwhile, such as another add-on, it
can take more than one undo.

### The daily fill

It does the same as **Fill Missing Fields…** without asking, shortly after you open Anki and its sync
has finished, or when a new day starts while Anki is open.

- You can keep reviewing. Everything is looked up in the background and saved at once at the end.
- It fills up to 500 notes a day, newest first. If you have many blanks, run **Fill Missing Fields…**
  once first.
- It doesn't wait for Pexels. Images over the hourly limit are left for the next day.
- Your own edits made meanwhile are kept.
- While the Browser or another Anki window is active, it waits to save until you are back in the main
  window.
- If you close Anki or start a fill yourself, it saves what it has found so far. Without internet, it
  tries again after 30 minutes.

Add-ons only run while Anki is open. To fill cards on days when you don't open it, let your system
start Anki at a set time, for example with Windows Task Scheduler.

## Sorting new cards

**Tools ▸ Wordwise: Sort New Cards by Frequency…** covers the new cards of every profile with a
Frequency field, including suspended cards. The lowest number comes first. Cards that are in a
filtered deck at the time are left out, and cards without a number go last in their old order.

Ranks from different lists can't be compared, so cards with different lists are sorted separately.

**Deck options.** Anki only follows this order if the options of the deck you study allow it. If they
don't, Wordwise tells you to set:

- **New card gather order** to *Ascending position*
- **New card sort order** to *Order gathered*

**After the daily fill.** You can let Wordwise sort after each daily fill. Sort from the menu once
before you turn this on, because only that warns you beforehand about numbers that don't fit your list,
and tells you about deck options. The automatic sorting waits while you review, since Anki would
replace the card on the screen. It runs when you leave the review or close Anki.

**Reviews.** Sorting never touches review dates, because moving them works against Anki's spacing. To
work through a backlog of reviews by frequency, use a
[filtered deck](https://docs.ankiweb.net/filtered-decks.html). Search for `is:due Frequency:_` to get
words with a one-digit rank, then `is:due Frequency:__` for two digits, and so on.

## Limits of the services

If a limit is reached during a fill, the other fields are still filled. Run **Fill Missing Fields…**
later to continue.

- **Pexels** allows 200 searches an hour. Wordwise stays at 180, and at about one a second, so that your
  key doesn't get blocked. A fill with more images does everything else first, then waits. You can
  cancel the wait. If Pexels refuses a request, Wordwise fetches no more images in that run.
- **Forvo** allows 500 requests a day on its Non-Profit plan. Wordwise stops at 300. Finding a
  recording and downloading it are one request each, so that is about 150 words. The count starts
  again at 22:00 UTC, and is kept separately on each computer.
- **freedictionaryapi.com** allows 1,000 requests an hour. One request covers the gender, IPA and
  irregular forms of a word. Words with several spellings can need more.
- **Wiktionary** is only asked about Chinese and Japanese words, for the spelling that has the full
  entry and for the kana.
- **DeepL** translates 500,000 characters a month on its free plan. Keys of paid plans work too, but
  DeepL charges for what they translate.

## Replace frequencies from before version 0.4.0

Versions before 0.4.0 saved how often a word occurs, so a higher number meant a more common word. Now
it is the word's rank. The old numbers would put rare words first when you sort, so replace them:

1. In the Browser, select the notes of your Wordwise profiles. To list all notes with a frequency,
   search for `Frequency:_*`.
2. Open **Notes ▸ Find and Replace…**.
3. Under **Find**, enter `.+` and tick **Treat input as regular expression**.
4. Leave **Replace With** empty, choose your Frequency field under **In**, and keep **Selected notes
   only** ticked. Click **OK**.
5. Run **Tools ▸ Wordwise: Fill Missing Fields…**.

This also removes numbers that you entered yourself. Words that aren't in your list stay blank.

Those versions also left out some genders of words that have several. You can replace genders in the
same way, with your Gender field under **In**.

## Color your own cards by gender

In **Tools ▸ Manage Note Types ▸ Cards…**, wrap the content of your template in a `div`:

```html
<div class="gender-{{Gender}}">
  …your card…
</div>
```

Then add the colors under **Styling**:

```css
.gender-masculine { background-color: #3e5c76; color: white; }
.gender-feminine  { background-color: #9c3d54; color: white; }
.gender-neuter    { background-color: #5b7553; color: white; }
```

If your Gender field has another name, use that in the first line. Words without a gender, or with
several, keep your usual colors.

## Share your deck

If you share a deck that Wordwise filled:

- **Gender, IPA and irregular forms** come from Wiktionary under
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Credit Wiktionary.
- **Recordings** come from Forvo. Check its [license](https://forvo.com/license/) and credit
  "Pronunciations by Forvo". The speaker's username is part of each file's name.
- **Photos** come from Pexels and Pixabay. Check their terms before you share many of them.
