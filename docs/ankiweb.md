**Wordwise fills in your vocabulary cards.** You add a word. Wordwise looks up the rest and puts it into the fields you choose, in the note types you already have.

![Front and back of a card for the German word "der Leuchtturm", with its gender, a picture, the plural and the translated sentence](https://raw.githubusercontent.com/Cloufish/wordwise/main/docs/images/card.png)

## What it fills in

- **Frequency**: the word's rank in a word list that you download, such as 301
- **Image**: a photo of what the word means, from Pexels or Pixabay
- **Gender**, **IPA** and **irregular forms**, from Wiktionary
- **Pronunciation**: a native speaker's recording, from Forvo
- **Translation** of your example sentence, from DeepL

You choose which of these you want. Gender, IPA, irregular forms and frequency need no account. Images and translations need a free API key, and recordings need a paid one.

## Languages

Arabic, Chinese (Mandarin), Dutch, English, French, German, Greek, Italian, Japanese, Korean, Polish, Portuguese, Spanish and Vietnamese. Chinese also gets pinyin, Japanese kana and Arabic its vowel marks. Other languages work too, except for irregular forms.

## How to use it

1. Open **Tools > Wordwise Settings…**, click **Add…**, then choose your note type, its fields and the language. An example card shows what Wordwise will fill in.
2. Run **Tools > Wordwise: Fill Missing Fields…**. It shows how many blanks it found and asks before it changes anything.

You can also click the Wordwise button while you add a note, select notes in the Browser, or let it fill new blanks once a day. It can put your new cards in order too, most common words first.

Existing content is only replaced if you turn that on, and **Edit > Undo** reverts a whole fill.

## Privacy

Wordwise sends the word, its first meaning or your example sentence to the services above, and only for the fields you chose. Your API keys stay on your computer.

## Good to know

- You need Anki 2.1.50 or newer on a computer. The filled cards sync to your phone.
- If you installed Wordwise from GitHub before, write down your settings and delete that copy under **Tools > Add-ons** first. Otherwise Anki runs both.
- [Setup with pictures](https://github.com/Cloufish/wordwise/blob/main/docs/setup.md), and the [documentation](https://github.com/Cloufish/wordwise/blob/main/docs/README.md) of every feature and setting.
- Something doesn't work? [Open an issue](https://github.com/Cloufish/wordwise/issues), but leave out your API keys.
