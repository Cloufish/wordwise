# The note type in the pictures

[Documentation](README.md) ▸ The note type in the pictures

Wordwise works with any note type. The one in the pictures is called **Vocabulary Covers** and comes from this repository. Its covers show
the gender of a word: blue with trees for masculine, red with tulips for feminine and green with leaves for neuter.

<p>
  <img alt="The backs of three cards: “der Baum” in blue, “die Blume” in red and “das Buch” in green" src="images/genders.png" width="720">
</p>

- [Get it](#get-it)
- [Set it up in Wordwise](#set-it-up-in-wordwise)
- [Its fields](#its-fields)
- [What it does on its own](#what-it-does-on-its-own)
- [Change its look](#change-its-look)
- [Update it](#update-it)
- [Color your own cards by gender](#color-your-own-cards-by-gender)

## Get it

Download [vocabulary-covers.apkg](../_NOTE%20TEMPLATE/vocabulary-covers.apkg) and open it with Anki. It adds the note type and a small deck
with four example cards. You can delete that deck, the note type stays.

## Set it up in Wordwise

Add a [profile](settings.md#profile-window) and choose the note type **Vocabulary Covers**. Its fields are matched at once. Two things need
your attention:

- **Frequency:** The note type has no field for it. If you want one, add it first in **Tools ▸ Manage Note Types ▸ Fields…**. It doesn't
  appear on the card, but Wordwise can [sort by it](sorting.md).
- **Pronunciation:** For Forvo recordings, choose the field `Pronunciation2`. `Pronunciation` is meant for a recording of the sentence.

## Its fields

| Field | What it's for | Filled by |
| --- | --- | --- |
| Sentence | An example sentence, on the front | You |
| Word | The word, on the front | You |
| Pronunciation | A recording of the sentence, on the front | You |
| IPA | Phonetic script, on the front | Wordwise |
| Pronunciation2 | A recording of the word, on the front | Wordwise |
| Definition | The meaning | You |
| Definition#2 | A second meaning, if you need one | You |
| Gender | Decides the color and pattern of the back | Wordwise |
| Image | A picture of the meaning | Wordwise |
| Translation | The sentence in your language | Wordwise |
| Irregular Forms 1 to 3 | Plural, past and other forms | Wordwise |

Blank fields don't leave a gap on the card. You need either a word or a sentence, the rest is optional.

## What it does on its own

- **It underlines the word in the sentence,** also if its form differs, such as *gehen* in "Wir sind ins Kino gegangen". The irregular forms
  help with that. To mark something else, make it bold or underlined in the sentence.
- **It puts numbered meanings on lines of their own,** if the definition has several.
- **It makes very long words smaller,** so that they fit on one line.
- **It picks a fitting typeface** for Chinese, Japanese, Korean and Arabic, and shows Arabic from right to left.
- **It follows Anki's dark theme.**

## Change its look

Open **Tools ▸ Manage Note Types**, select **Vocabulary Covers**, click **Cards…** and go to **Styling**. The parts you may want to change
are at the top:

- **Text size:** `--size`, once for computers and once for phones. Everything else grows with it.
- **Colors:** `--masculine`, `--feminine`, `--neuter` and so on. They are there twice, because the dark theme has its own.

## Update it

Open the new `vocabulary-covers.apkg`, as before. If you have added fields, Anki leaves your note type as it is and adds a second one,
**Vocabulary Covers+**. Then copy the three texts from [_NOTE TEMPLATE](../_NOTE%20TEMPLATE) into yours, under
**Tools ▸ Manage Note Types ▸ Cards…**.

## Color your own cards by gender

This works with every note type that has a field for the gender. In **Tools ▸ Manage Note Types ▸ Cards…**, wrap the content of your
template in a `div`:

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

If your field has another name than Gender, use that in the first line. Words without a gender, or with several, keep your usual colors.
