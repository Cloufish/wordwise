# Design notes

For anyone who changes how Wordwise looks: the settings, the note type, the logo or the pictures.

## The idea

A word is a book, and its cover shows the word's gender. The note type started this with patterned
covers, the logo is a W made of four of them, and the settings continue it.

The settings have one job: to answer "what will Wordwise put on my cards?" That is why the profile
window shows an example card. It is the only decorated part. Everything around it uses Anki's own
controls, so it fits every Anki version and both themes.

## Colors

Each cover has a color and a pattern, so that color is never the only sign. The band on the card also
names the gender.

| Cover | Used for | Pattern | Light | Dark |
| --- | --- | --- | --- | --- |
| Gold | The front of a card. In the settings, also words without a gender | Petals | `#c9922e` | `#664716` |
| Blue | Masculine | Trees | `#3e5c76` | `#273c4e` |
| Red | Feminine | Tulips | `#9c3d54` | `#622535` |
| Green | Neuter | Leaves | `#5b7553` | `#384a32` |
| Brown | The back of a card without a gender, only in the note type | Petals | `#6b625c` | `#403b37` |

The card is `#fcfbf9` with `#262220` text, or `#23201e` with `#ece7e0` in the dark theme.

- Blue, red and green always mean a gender. Don't use them for anything else on a card or a profile.
  The exceptions are the logo and the four books in an empty profile list.
- Problems and warnings are written in a red of their own, `#b3261e`, or `#ff8585` in the dark theme.
- Gold is too light for text on the light card. Use `#8a5f12` there, and no white text on gold.
- Text in the settings has a contrast of at least 5 to 1. Keep it above 4.5 to 1.

The cover colors and patterns are in two places, which have to match:
[3-styling.txt](../_NOTE%20TEMPLATE/3-styling.txt) for the note type and
[covers.py](../wordwise/covers.py) for the settings.

## Typefaces

| Typeface | Used for |
| --- | --- |
| Grenze, semi-bold | The word, its irregular forms and the names of profiles |
| Gentium Book Plus | All other text on a card, because it covers phonetic script and Greek |
| The computer's own | Chinese, Japanese, Korean and Arabic, which have too many letters to include |
| Anki's | Labels, buttons and messages |

The files in [wordwise/fonts](../wordwise/fonts) are parts of Grenze and Gentium Book Plus with only the
letters that are needed. They are named "Vocab …", because the license of Gentium doesn't allow changed
versions to keep its name. The license has to stay next to them.

## The example card

- **It must not promise more than Wordwise does.** It reads the example the way a real note is read,
  and leaves out fields that stay blank in the chosen language.
- **The answers are real.** The IPA, genders and irregular forms in
  [examples.py](../wordwise/examples.py) are what the dictionary answered. The frequency comes from the
  list the person chose.
- **Every language in the list has an example.** A test checks this. For codes that are typed in, the
  card names the kind of content instead.
- **The photo is a drawing,** because a real one needs a search. Its caption says what is searched for.
- **Fields and card point at each other.** Pointing at a field marks its place on the card, and a click
  on the card goes to the field.
- On a low screen the form scrolls and the drawing gets smaller.

## Windows and words

- Profiles come first. Keys are on a tab of their own, because you enter them once.
- Problems are explained in the window, next to the buttons, and the field to change gets the focus.
- A message says what stays blank and what to do about it: "Images stay blank until you add a Pixabay
  key."
- The remark under the fields only appears for languages it applies to.
- Labels use the words people see in Anki, such as Note Type and deck, in plain sentences.

## Before you change something

- Look at both themes, and at Arabic, Japanese and Greek. They show problems first.
- Try the oldest supported Anki as well. Version 2.1.50 exists with Qt 5 and Qt 6.
- If a window changes, take new pictures of it for `docs/images`. Each one is there twice, as
  `…-light.png` and `…-dark.png`, at twice the size of the window.
- To mark a button in a picture, use an orange outline (`#e8590c`), because no cover has that color.
