# Sort new cards

[Documentation](README.md) ▸ Sort new cards

**Tools ▸ Wordwise: Sort New Cards by Frequency…** puts your new cards in the order of their Frequency field, so that you
learn the most common words first.

- [Sort them](#sort-them)
- [What it sorts](#what-it-sorts)
- [Check your deck options](#check-your-deck-options)
- [Sort after each daily fill](#sort-after-each-daily-fill)
- [If you study on several devices](#if-you-study-on-several-devices)
- [Reviews](#reviews)

## Sort them

You need a profile with a [Frequency field](fields.md#frequency), and cards where it is filled in.

1. Choose **Tools ▸ Wordwise: Sort New Cards by Frequency…**. Wordwise shows how many cards it will sort:

   <p>
     <picture>
       <source media="(prefers-color-scheme: dark)" srcset="images/sort-ask-dark.png">
       <img alt="Wordwise found 12 new cards to sort. One has no frequency, so it goes last. The buttons are Yes and No." src="images/sort-ask-light.png" width="500">
     </picture>
   </p>

2. Click **Yes**.
3. If a message about deck options appears, [change them](#check-your-deck-options) once.

Cards you add later join the end of the queue. Run it again after adding some, or let Wordwise
[sort after each daily fill](#sort-after-each-daily-fill). **Edit ▸ Undo** brings back the old order.

## What it sorts

- **Included** are the new cards of every profile with a Frequency field, also suspended ones.
- **Cards you have already studied** don't change.
- **Cards without a number** go last and keep their old order.
- **Cards in a filtered deck** are left out until they return to their own deck.
- **Several cards of one note** stay together.
- **Profiles with different word lists** are sorted separately, because their ranks can't be compared.

Only the number in the field counts, wherever it came from. Numbers you entered yourself work too, also with thousands
separators, such as `1,500`. If the field has several numbers, the first one is used.

If numbers on your cards differ from your word list, Wordwise tells you how many and gives an example. This happens if you
changed the list, or if the numbers are from a [version before 0.4.0](troubleshooting.md#frequencies-from-before-version-040).

## Check your deck options

Anki only follows this order if the options of the deck you study allow it. If they don't, Wordwise tells you which options to
change:

1. In Anki's main window, click the gear next to the deck you study, then **Options**.
2. Scroll to **Display Order**.
3. Set **New card gather order** to *Ascending position*.
4. Set **New card sort order** to *Order gathered*.
5. Click **Save**.

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/deck-options-dark.png">
    <img alt="The section Display Order in Anki's deck options, with New card gather order set to Ascending position and New card sort order set to Order gathered" src="images/deck-options-light.png" width="520">
  </picture>
</p>

Anki uses the options of the deck you click, also for its sub-decks.

## Sort after each daily fill

Tick **Then sort new cards by frequency, most common words first** in the [settings](settings.md#profiles-tab). It belongs to the
[daily fill](filling.md#the-daily-fill), so that has to be on as well.

- Sort from the menu once before you turn this on. Only that way, Wordwise warns you about wrong numbers beforehand and tells you
  about deck options.
- It waits while you review, because Anki would otherwise replace the card on your screen. It sorts when you leave the review or
  close Anki.
- "Wordwise sorted your new cards by frequency." tells you that it's done. If your cards were already in order, you see nothing.

## If you study on several devices

> [!WARNING]
> Sync all your devices before you sort. Otherwise, new cards that you studied on another device can become new again.

If a card was changed on two devices, Anki keeps the later change. Sorting changes your new cards, so it can replace what you
studied on your phone in the meantime. The reviews stay in the card's history, but the card starts over.

- **After studying on your phone,** sync it there. Then open Anki on the computer. If it's already open, click **Sync**.
- **If you sort after each daily fill,** do this every time. The fill starts shortly after you open Anki, once syncing has
  finished, and sorting follows. If you have turned off automatic syncing in Anki's preferences, sort from the menu instead.

Sorting never needs a one-way sync. Anki asks for that after other changes, for example when you add a field to a note type.

## Reviews

Sorting never touches review dates, because moving them works against Anki's spacing.

To work through a backlog of reviews by frequency, use a
[filtered deck](https://docs.ankiweb.net/manual/filtered-decks). Search for `is:due Frequency:_` to get the words with a one-digit
rank, then `is:due Frequency:__` for two digits, and so on. If your field has another name, use that instead of `Frequency`.
