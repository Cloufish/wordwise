# Languages

[Documentation](README.md) ▸ Languages

Choose the language of your words in the [profile window](settings.md#fields-to-read). It applies to everything the profile
fills in.

- [What works in which language](#what-works-in-which-language)
- [Notes on some languages](#notes-on-some-languages)
- [Other languages](#other-languages)
- [Word lists](#word-lists)

## What works in which language

Frequencies, images, IPA, recordings and translations work for all of these. The rest depends on the language:

| Language | Code | Gender | Irregular forms | Added to the IPA field |
| --- | --- | --- | --- | --- |
| Arabic | `ar` | Yes | Yes | Vowel marks: كِتَاب |
| Chinese (Mandarin) | `zh` | None | None | Pinyin: *xuéxí* |
| Dutch | `nl` | Yes | Yes | |
| English | `en` | None | Yes | |
| French | `fr` | Yes | Yes | |
| German | `de` | Yes | Yes | |
| Greek | `el` | Yes | Yes | |
| Italian | `it` | Yes | Yes | |
| Japanese | `ja` | None | Yes | Kana: たべる |
| Korean | `ko` | None | Yes | |
| Polish | `pl` | Yes | Yes | |
| Portuguese (Brazil) | `pt-br` | Yes | Yes | |
| Portuguese (Portugal) | `pt` | Yes | Yes | |
| Spanish | `es` | Yes | Yes | |
| Vietnamese | `vi` | None | None | |

"None" means that the language doesn't have it, so the field stays blank.
[Irregular forms](fields.md#irregular-forms) lists the forms you get in each language.

<p>
  <img alt="Example cards for Spanish “la luz” in red, Japanese “食べる” in gold, Dutch “het schip” in green and Arabic “كِتَاب” in blue, each with its reading, meaning, translated sentence and irregular forms" src="images/examples.png" width="100%">
</p>

## Notes on some languages

- **Arabic:** Choose a **Definition** field in English, because the image sites can't search in Arabic. You can write words with or
  without vowel marks.
- **Chinese** is Mandarin. You can use simplified or traditional characters.
- **Japanese:** Words can be in kanji or kana, also with furigana such as 学校[がっこう]. If several words share a kana spelling, the
  definition decides, or else the first one in the dictionary is used.
- **Portuguese** is there twice because the pronunciation differs. Forvo doesn't tell the two apart, so a recording can be from
  either country.
- **Vietnamese:** You can include a classifier. If *con mèo* isn't in the dictionary, *mèo* is looked up.
- **Dutch, English, French, German, Greek, Italian, Portuguese, Spanish:** You can include the article, such as *la luz*. For verbs,
  "to" and reflexive words such as *sich* or *se* are fine too.
- **Polish:** *się* after a verb is fine.

## Other languages

Type the code of the language into the box instead of choosing one, for example `sv` for Swedish. These are the codes of
[ISO 639](https://en.wikipedia.org/wiki/List_of_ISO_639_language_codes), with two or three letters.

You get everything that the sources have for this language, with two differences:

- There are no irregular forms, because Wordwise doesn't know the rules. Set those fields to "(none)".
- For images, choose a **Definition** field in English. Without it, the image sites take the word for English.

## Word lists

[FrequencyWords](https://github.com/hermitdave/FrequencyWords) has lists for many languages, made from film subtitles. Open the link, then
click the download icon at the top right (**Download raw file**).

| Language | List |
| --- | --- |
| Arabic | [ar_50k.txt](https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/ar/ar_50k.txt) |
| Chinese, simplified | [zh_cn_50k.txt](https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/zh_cn/zh_cn_50k.txt) |
| Chinese, traditional | [zh_tw_50k.txt](https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/zh_tw/zh_tw_50k.txt) |
| Dutch | [nl_50k.txt](https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/nl/nl_50k.txt) |
| English | [en_50k.txt](https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/en/en_50k.txt) |
| French | [fr_50k.txt](https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/fr/fr_50k.txt) |
| German | [de_50k.txt](https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/de/de_50k.txt) |
| Greek | [el_50k.txt](https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/el/el_50k.txt) |
| Italian | [it_50k.txt](https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/it/it_50k.txt) |
| Polish | [pl_50k.txt](https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/pl/pl_50k.txt) |
| Portuguese (Brazil) | [pt_br_50k.txt](https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/pt_br/pt_br_50k.txt) |
| Portuguese (Portugal) | [pt_50k.txt](https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/pt/pt_50k.txt) |
| Spanish | [es_50k.txt](https://github.com/hermitdave/FrequencyWords/blob/master/content/2018/es/es_50k.txt) |
| Japanese, Korean, Vietnamese | See below |
| Any other | Its folder in [this overview](https://github.com/hermitdave/FrequencyWords/tree/master/content/2018), the file that ends in `_50k.txt` |

A list of your own works too, see [Which lists work](fields.md#which-lists-work).

### Japanese, Korean and Vietnamese

A program split the subtitles into words. In these three languages, the result differs from what is on your cards:

- **Japanese** verbs are cut into pieces, so 食べる isn't listed. There is also no `_50k` file, only `ja_full.txt`.
- **Korean** words are listed as they occur in a sentence, so dictionary forms such as 먹다 rank far too low.
- **Vietnamese** is split into syllables, so words of two or more, such as *trường học*, aren't listed.

A list of dictionary forms works better there. Save it as a `.json` file with the most common word first:

```json
["する", "言う", "ある"]
```
