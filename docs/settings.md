# Settings

[Documentation](README.md) ▸ Settings

Open them with **Tools ▸ Wordwise Settings…**. Changes only count once you click **Save**. **Cancel** drops them
all, including profiles that you added or removed.

- [Profiles tab](#profiles-tab)
  - [The list of profiles](#the-list-of-profiles)
  - [Fill missing fields automatically once a day](#fill-missing-fields-automatically-once-a-day-while-anki-is-open)
  - [Then sort new cards by frequency](#then-sort-new-cards-by-frequency-most-common-words-first)
  - [Overwrite existing field content](#overwrite-existing-field-content-when-fetching)
- [Service keys tab](#service-keys-tab)
- [Profile window](#profile-window)
  - [Applies to](#applies-to)
  - [Fields to read](#fields-to-read)
  - [Fields to fill](#fields-to-fill)
  - [The example card](#the-example-card)
  - [Messages in the profile window](#messages-in-the-profile-window)
- [Several profiles](#several-profiles)
- [Where the settings are stored](#where-the-settings-are-stored)

## Profiles tab

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/settings-notice-dark.png">
    <img alt="The tab Profiles with a German, a Spanish and a Japanese profile. Below the list it says that translations stay blank until you add a DeepL key." src="images/settings-notice-light.png" width="560">
  </picture>
</p>

### The list of profiles

Each profile shows its name, its note type and deck, and what it fills. A profile without a name shows its
language instead.

The book cover has the color of the example word in that language: blue for masculine, red for feminine and
green for neuter. It is gold if the language has no gender, or if the profile doesn't fill one.

| Button | What it does |
| --- | --- |
| **Add…** | Opens the [profile window](#profile-window) for a new profile |
| **Edit…** | Opens the selected profile. A double-click on it does the same |
| **Remove** | Removes the selected profile. Your cards don't change |

If a profile needs a key that you haven't entered, a line below the buttons says what stays blank until you do.
**Go to service keys** takes you to the right place.

### Fill missing fields automatically once a day, while Anki is open

Off at first. When it's on, Wordwise fills new blanks once a day without asking.
[The daily fill](filling.md#the-daily-fill) describes when it runs and what it leaves for the next day.

### Then sort new cards by frequency, most common words first

Off at first, and only available together with the daily fill. It
[sorts your new cards](sorting.md#sort-after-each-daily-fill) after each daily fill.

When it's on, a red text reminds you to sync your other devices before you open Anki here. Otherwise, new cards you studied there
[can become new again](sorting.md#if-you-study-on-several-devices).

### Overwrite existing field content when fetching

Off at first, so Wordwise only fills blank fields. When it's on, the Wordwise button in the editor and
**Fetch All Fields** in the Browser also replace what is already there.
[Overwriting](filling.md#overwriting) describes what happens to each field.

**Fill Missing Fields…** and the daily fill never replace anything, whatever you choose here.

## Service keys tab

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/keys-dark.png">
    <img alt="The tab Service keys, with a box for each of Pexels, Pixabay, Forvo and DeepL. The entered keys are hidden behind dots." src="images/keys-light.png" width="560">
  </picture>
</p>

| Key | Needed for | Cost |
| --- | --- | --- |
| **Pexels** | [Images](fields.md#image) | Free, but [new keys are paused](services.md#pexels) |
| **Pixabay** | [Images](fields.md#image). One of these two keys is enough | Free |
| **Forvo** | [Pronunciation](fields.md#pronunciation) | Paid |
| **DeepL** | [Translation](fields.md#translation) | Free up to a limit |

Keys are hidden behind dots. **Show** makes one readable, for example to check what you pasted. You can leave out
any key. The fields that need it then stay blank.

[Services and keys](services.md#get-a-key) explains how to get each one.

## Profile window

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/profile-dark.png">
    <img alt="The profile window with the groups Applies to, Fields to read and Fields to fill, and the example card on the right" src="images/profile-light.png" width="760">
  </picture>
</p>

When you choose a note type, Wordwise matches fields that have the usual names, in capitals or not: Word,
Definition, Sentence, Frequency, Image, Gender, IPA, Irregular Forms 1 to 3, Pronunciation and Translation. Any other
names work as well, you just choose them yourself.

Each field can only be used once in a profile. "(none)" means that Wordwise doesn't use a field for this.

### Applies to

| Setting | What it does | At first |
| --- | --- | --- |
| **Profile name** | The name in the list and in messages. Optional | Empty |
| **Note Type** | The note type whose fields you choose below | The first one |
| **Deck and its sub-decks** | Limits the profile to one deck. "(all decks)" covers the whole collection. See [Several profiles](#several-profiles) | (all decks) |

### Fields to read

Wordwise reads these fields but never changes them.

| Setting | What it does | At first |
| --- | --- | --- |
| **Word** | The word to look up. Required | The field Word |
| **Language of the words** | Applies to everything the profile fills. Choose one from the list, or [type the code](languages.md#other-languages) of another | German |
| **Definition** | Optional, best in English. Makes the images fit better, and helps to pick the right dictionary entry | The field Definition |
| **Sentence** | The sentence to translate. Only needed for translations | The field Sentence |

**The word** can include an article or several forms. *der Hund* is looked up as *Hund*, and *beau, belle* as *beau*.
Anything in brackets is left out, such as the kana in 学校[がっこう]. Your card keeps the word as you wrote it.

**The definition** can have several lines and meanings.

- For [images](fields.md#image), its first meaning is searched in English. So if your definitions are in another
  language, set this to "(none)". The word itself is then searched in its own language.
- For [gender](fields.md#gender), [IPA](fields.md#ipa) and [irregular forms](fields.md#irregular-forms), it decides
  between words that are spelled the same. The German *See* is masculine with the definition "lake", and feminine with
  "sea".
- If it names the word type, such as "(n.)", "(v.)", "adj." or a line with "Noun", that is used too.

### Fields to fill

| Setting | What goes in | At first |
| --- | --- | --- |
| **Frequency** | The [rank](fields.md#frequency) of the word in your list | The field Frequency |
| **Frequency list** | The file with the words. Needed if you chose a Frequency field. **Browse…** picks it | Empty |
| **Image** | A [photo](fields.md#image) of what the word means. Required, see below | The field Image |
| **Gender** | [masculine, feminine or neuter](fields.md#gender) | The field Gender |
| **IPA** | The [pronunciation in phonetic script](fields.md#ipa) | The field IPA |
| **Irregular forms** | Up to three fields for [forms such as](fields.md#irregular-forms) *geht*, *ging* and *ist gegangen* | The fields Irregular Forms 1 to 3 |
| **Pronunciation** … **in** | A [recording](fields.md#pronunciation), and the language to ask Forvo for | The field Pronunciation, same as the words |
| **Translation** … **into** | The [translated sentence](fields.md#translation), and the language to translate into | The field Translation, English |

If your note type doesn't have the usual field, the setting starts at "(none)". Only **Word** and **Image** start at the
first field instead, because they are required.

- **Image** can't be "(none)", so your note type needs a field for it. If you don't want images, just don't enter a key
  for them. The field then stays blank.
- **in** only needs a change if Forvo uses another code for your language
  ([list of codes](https://forvo.com/languages-codes/)).
- **into** takes any language that DeepL knows. English is American and Portuguese is European, unless you choose
  Portuguese (Brazil) or type `en-gb` for British English. Chinese is simplified, unless you type `zh-hant`.
- A remark below the fields tells you if your language has no gender or irregular forms, or if the IPA field gets
  something extra.

### The example card

The card on the right shows what the profile will fill in, using a word in your language. It changes as you choose. The
gender, IPA and irregular forms are real answers of the dictionary, and the frequency comes from your own list. The
photo is only a drawing. Its caption says what will be searched for.

- **Point at a setting** to see its place on the card.
- **Click a part of the card** to go to its setting.
- **Point at a part of the card** to see the name of the field it goes into.

It's a preview only. Your own cards keep their design.

### Messages in the profile window

If something is missing, **OK** doesn't close the window. The message next to it says what to change, and that setting
is selected.

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/problem-dark.png">
    <img alt="The lower part of the profile window. A message next to OK says that the Image field and the Word field are both set to “Front”." src="images/problem-light.png" width="560">
  </picture>
</p>

| Message | What to do |
| --- | --- |
| Image field and Word field are both set to "Front" | Choose another field for one of them. You often see this if your note type has no fields called Word and Image, because both then start at the first one |
| Choose a frequency list, or set Frequency to (none) | Click **Browse…** and pick your [word list](languages.md#word-lists) |
| Choose the Sentence field to translate | Choose it under **Fields to read**, or set **Translation** to "(none)" |
| Choose a language to translate into | Pick one next to **Translation** |
| Another profile already covers this Note Type and deck | Cancel and edit that profile, or choose another deck |

The card can show a message too. "Can't read the frequency list" means that the file has moved or isn't a
[list that Wordwise understands](fields.md#which-lists-work). "No photo without a definition" appears for Arabic, because
the image sites can't search in it.

## Several profiles

Add a profile for each language you learn. If they share a note type, give each profile its own deck.

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/settings-dark.png">
    <img alt="The settings with a German, a Spanish and a Japanese profile. All use the same note type, each with its own deck." src="images/settings-light.png" width="480">
  </picture>
</p>

For each note, Wordwise uses one profile:

1. The note type has to match.
2. If several profiles fit, the one with the most specific deck is used. A profile for *Languages::German* wins over one
   for *Languages*.
3. A profile for "(all decks)" is used where no other one fits.
4. Notes that no profile covers are skipped.

Good to know:

- Cards in a filtered deck count as part of the deck they came from.
- You can rename or move decks. The profile keeps its deck.
- If you delete the deck, the profile shows "(deleted deck)" and is no longer used until you choose another one.
- If you rename a note type or one of its fields, edit the profile and choose it again.

## Where the settings are stored

The settings are in the add-on's own folder on your computer. They aren't synced, and all Anki profiles on the
computer share them. The keys are stored there as plain text, in the file `meta.json`, so don't pass that folder on.

Its subfolder `user_files` holds what Wordwise has to remember: searches that found nothing, how many requests it sent
to Pexels, Pixabay and Forvo, and the day of the last daily fill.

To open the folder, select Wordwise in **Tools ▸ Add-ons** and click **View Files**.
