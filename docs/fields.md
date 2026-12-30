# What Wordwise fills in

[Documentation](README.md) ▸ What Wordwise fills in

You choose the fields in the [profile window](settings.md#fields-to-fill). All of them are optional, except that your note type
needs a field for the image. Without a key, that field just stays blank.

| Field | Example | Source | Key |
| --- | --- | --- | --- |
| [Frequency](#frequency) | `255` | A word list on your computer | None |
| [Image](#image) | A photo of what the word means | Pexels, then Pixabay | Free |
| [Gender](#gender) | `neuter` | Wiktionary | None |
| [IPA](#ipa) | `[haʊ̯s]` | Wiktionary | None |
| [Irregular forms](#irregular-forms) | *geht, ging, ist gegangen* | Wiktionary | None |
| [Pronunciation](#pronunciation) | A native speaker's recording | Forvo | Paid |
| [Translation](#translation) | Your example sentence in English, or another language | DeepL | Free |

These are the results on a card with the [note type from this repository](note-type.md):

<p>
  <img alt="Front and back of a card for the German word “der Leuchtturm”. The back shows its gender, a picture of a lighthouse, the translated sentence and the plural." src="images/card.png" width="720">
</p>

If a field stays blank although you chose it, see [Why is a field blank?](troubleshooting.md#why-is-a-field-blank)

## Frequency

The word's place in your word list, so 1 is the most common word. In the German list from FrequencyWords, *Haus* gets
255 and *Leuchtturm* 14870. A word that isn't in the list stays blank.

You need this field if you want to [sort your new cards](sorting.md).

### Which lists work

| File | Content | Example |
| --- | --- | --- |
| Text file | One word per line, then a space or tab, then a number | `haus 70976` |
| `.json` file | An array of words | `["ich", "sie", "das"]` |

In both, the most common word has to come first. Only the order counts, not the numbers, but a text file needs a number on
each line. Text files from [FrequencyWords](https://github.com/hermitdave/FrequencyWords) work as they are. There is
[a list for each language](languages.md#word-lists).

If you make a list yourself:

- Save it as UTF-8. That is the usual encoding, but Excel's "Unicode Text" is a different one.
- From a spreadsheet, export tab-separated values and let the file name end in `.txt`. Lists separated by commas don't work.
- Use a `.json` file if some entries have more than one word, such as *trường học*. In a text file, only the first word of
  a line counts.

You can change the file at any time. The next lookup uses the new version, but numbers that are already on your cards
stay.

### Capitals

Capitals matter if the list has them, because the German *Weg* (path) and *weg* (gone) are different words. A word that
isn't listed with the same capitals gets the best rank among its other spellings. The FrequencyWords lists only have small
letters, so there both words get the same number.

## Image

The first photo in landscape format that Pexels finds. If Pexels finds nothing, fails or has no key, Wordwise asks Pixabay.
The image is saved in Anki's media folder, so it syncs and works offline.

**What it searches for:**

| Your note | Search | Language of the search |
| --- | --- | --- |
| Has a definition | The first meaning | English |
| Has no definition | The word | The language of the words |

The first meaning ends at a semicolon or a line break. Numbers, headings and labels in brackets before it are left out. So with
"1. (countable) house, building; home" and "2. family" on two lines, the search is for "house, building".

- **Arabic** needs a definition, because neither site can search in Arabic.
- **Languages that aren't in the list** should have one too. Without it, the sites take the word for English.
- **Definitions in another language than English** give poor images. Set **Definition** to "(none)" in the profile then.

**If an image doesn't fit,** make the first meaning more precise, for example "bank of a river" instead of "bank". Then
delete the image from the field and click the Wordwise button again. You can also paste an image of your own. Wordwise
leaves it alone, unless you turn on [overwriting](filling.md#overwriting).

## Gender

`masculine`, `feminine` or `neuter`. If a word has several, they are joined with a slash, such as `masculine/neuter`.

Only nouns get a gender. The definition decides if it names the word type. Otherwise, a word counts as a noun if that is its
main use in the dictionary. So the French *manger* gets none, although *le manger* exists.

If there are several nouns with the same spelling, the one that fits your definition best is used. *See* is masculine with
the definition "lake", and feminine with "sea".

You can [color your cards by gender](note-type.md#color-your-own-cards-by-gender).

## IPA

The pronunciation in phonetic script, such as `[haʊ̯s]`. IPA is the International Phonetic Alphabet, which most
dictionaries use. Not every word has one in Wiktionary.

Three languages also get a spelling that is easier to read:

| Language | Added | Example |
| --- | --- | --- |
| Chinese | Pinyin | xuéxí [ɕy̯ɛ³⁵ ɕi³⁵] |
| Japanese | Kana, if the word has kanji | がっこう [ɡa̠k̚ko̞ː] |
| Arabic | Vowel marks | كِتَاب [ki.taːb] |

For Portuguese, you get the pronunciation of Portugal or Brazil, depending on the language you chose.

## Irregular forms

Forms that you can't guess from the rules, so that you can learn them with the word. Regular words get none.

There is room for three forms. If you choose one or two fields in the profile, the last one gets the remaining forms:

| For *gehen*, if you chose | First field | Second field | Third field |
| --- | --- | --- | --- |
| three fields | *geht* | *ging* | *ist gegangen* |
| two fields | *geht* | *ging, ist gegangen* | |
| one field | *geht, ging, ist gegangen* | | |

The fields are filled in together, and only if all of them are blank.

### Verbs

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

- Words like "ist", "est" or "è" mark verbs that form the perfect with *sein*, *être* or *essere*.
- Verbs in Arabic, Greek, Japanese and Polish always get their forms, because the dictionary doesn't say which are
  regular.
- Korean adjectives change like verbs, so they get the same forms.

### Nouns

Nouns get an irregular plural, such as *chevaux*, *mice* or *uova*. In Arabic, Dutch, German, Greek and Polish, plurals
follow no single rule. There they are filled in unless they are the same as the singular.

### Adjectives and adverbs

These get the forms that are irregular, such as *besser, am besten*, *belle, beaux, bel* or *lepszy*.

### Languages without them

Chinese and Vietnamese words don't change their form. For languages that aren't in the table above, Wordwise doesn't know the
rules, so the fields stay blank.

## Pronunciation

The best-rated Forvo recording of the word, saved as an MP3 file in Anki's media folder. Anki plays it like any other sound
on a card, also offline. The speaker's username is part of the file's name.

This needs a [Forvo key](services.md#forvo), which isn't free. Wordwise fetches about 150 recordings a day at most.

## Translation

Your example sentence in the language you choose, translated by DeepL. This needs a [DeepL key](services.md#deepl) and a
**Sentence** field in the profile. Formatting and sounds in the sentence are left out.

It also works for cards that have a sentence but no word.
