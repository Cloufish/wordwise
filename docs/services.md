# Services and keys

[Documentation](README.md) ▸ Services and keys

Wordwise only contacts a service if you have chosen a field for it and, where one is needed, entered a key.

| Service | Used for | What is sent | Key |
| --- | --- | --- | --- |
| [freedictionaryapi.com](https://freedictionaryapi.com/) | Gender, IPA and irregular forms, from Wiktionary | The word | None |
| [Wiktionary](https://en.wiktionary.org/) | Chinese and Japanese: the main spelling and the kana | The word | None |
| [Pexels](https://www.pexels.com/) | Images | The first meaning in the definition, or else the word | Free, [paused](#pexels) |
| [Pixabay](https://pixabay.com/) | Images that Pexels doesn't have, or all images without a Pexels key | The same | Free |
| [Forvo](https://forvo.com/) | Recordings | The word | Paid |
| [DeepL](https://www.deepl.com/) | Translations | Your example sentence | Free up to a limit |

Frequencies are looked up on your computer.

- [Get a key](#get-a-key)
- [Limits](#limits)
- [Privacy](#privacy)
- [Share your deck](#share-your-deck)

## Get a key

A key is a code that lets a program use a website for you. Copy it from the site, then paste it in
**Tools ▸ Wordwise Settings… ▸ Service keys** and click **Save**. Treat it like a password: don't post it in an issue or a
screenshot.

### Pixabay

1. Create a free account on [Pixabay](https://pixabay.com/) and log in.
2. Open its [API documentation](https://pixabay.com/api/docs/).
3. Under **Search Images ▸ Parameters**, the first row shows your key.

### Pexels

Pexels has paused new keys, and [its API page](https://www.pexels.com/api/) doesn't say until when (as of December 2026). A key
you already have keeps working. Without one, use Pixabay, which is enough on its own.

With keys for both, Pexels is asked first, and Pixabay when Pexels finds nothing.

### DeepL

1. On [DeepL's page for the API](https://www.deepl.com/en/pro-api), choose the free plan and sign up. An account for DeepL's translator
   isn't enough. If you have one, log out and create another for the API.
2. Open [API Keys & Limits](https://www.deepl.com/your-account/keys) in your account.
3. Create a key and copy it at once, because DeepL doesn't show the full key again.

Keys of paid plans work too, but DeepL charges for what they translate. Wordwise recognizes free keys by their ending, `:fx`.

### Forvo

1. Choose a plan on [Forvo's page for the API](https://api.forvo.com/plans-and-pricing/). The smallest one is called Non-Profit. It cost 2 US
   dollars a month in December 2026.
2. Your key is in your account there.

## Limits

If a limit is reached during a fill, the other fields are still filled. Run **Fill Missing Fields…** later to continue.

| Service | Its limit | What Wordwise does |
| --- | --- | --- |
| Pexels | 200 searches an hour, 20,000 a month | Stops at 180 an hour and sends at most one a second |
| Pixabay | 100 searches a minute, no mass downloads | Stops at 180 an hour and sends at most one a second |
| Forvo | 500 requests a day on the Non-Profit plan | Stops at 300 a day, about 150 words |
| DeepL | 500,000 characters a month on the free plan | Shows the number of characters before a fill |
| freedictionaryapi.com | 1,000 requests an hour | Stops when the site says that there were too many |

- **Images:** The limit of the site that is asked first counts: Pexels if you have a key for it, or else Pixabay. A fill with more
  images does everything else first, then waits for the next hour. You can cancel the wait. If that site refuses a request, for example
  because the key is wrong, Wordwise fetches no more images in that run, so that your key doesn't get blocked.
- **The button in the editor** doesn't wait. If Pexels' limit is reached, it asks Pixabay instead, if you have a key.
- **Pixabay** asks not to send many automated searches. If you only have a Pixabay key and thousands of cards without images, don't fill
  them all at once. Select a part of them in the Browser and use **Fetch All Fields**.
- **Forvo:** Finding a recording and downloading it are one request each. The count starts again at 22:00 UTC and is kept separately on each
  computer.
- **freedictionaryapi.com:** One request covers the gender, IPA and irregular forms of a word. Words with several spellings can need more.

## Privacy

- **What leaves your computer** is only what the first table shows. Wordwise sends no other fields, no review data and nothing about
  you. As with any website, the services see your internet address, and your key tells them which account it is.
- **DeepL** [may keep the texts it translates](https://www.deepl.com/en/pro-license) on its free plan. So don't translate sentences
  that contain anything private.
- **Your keys** are stored on your computer, [in the add-on's folder](settings.md#where-the-settings-are-stored).

## Share your deck

If you share a deck that Wordwise filled:

- **Gender, IPA and irregular forms** come from Wiktionary under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Credit
  Wiktionary.
- **Recordings** come from Forvo. Check its [license](https://forvo.com/license/) and credit "Pronunciations by Forvo". The speaker's
  username is part of each file's name.
- **Photos** come from Pexels and Pixabay. Check the terms of [Pexels](https://www.pexels.com/license/) and
  [Pixabay](https://pixabay.com/service/license-summary/) before you share many of them.

Your keys and settings are never part of a shared deck.
