# Fill your cards

[Documentation](README.md) ▸ Fill your cards

| When | How | Asks first | Can overwrite |
| --- | --- | --- | --- |
| While you add or edit a note | [The button in the editor](#one-note-in-the-editor) | No | If you turn it on |
| For notes you choose | [Fetch All Fields in the Browser](#selected-notes-in-the-browser) | No | If you turn it on |
| For every note with blanks | [Fill Missing Fields…](#fill-missing-fields) | Yes | Never |
| Every day | [The daily fill](#the-daily-fill) | No | Never |

All four need a [profile](settings.md#profile-window) for the note type and deck.

- [One note in the editor](#one-note-in-the-editor)
- [Selected notes in the Browser](#selected-notes-in-the-browser)
- [Fill Missing Fields](#fill-missing-fields)
- [While it runs](#while-it-runs)
- [The daily fill](#the-daily-fill)
- [Overwriting](#overwriting)
- [Undo](#undo)

## One note in the editor

Enter the word, and the definition or sentence if your profile uses them. Then click
<img alt="the Wordwise logo" src="images/icon.svg" width="18" align="top"> in the toolbar:

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/editor-dark.png">
    <img alt="The Add window twice. On the left, only Word and Definition are filled in, and the Wordwise button is marked. On the right, after a click on it, there is also a picture of a lighthouse, the frequency 14870, the gender masculine and the IPA." src="images/editor-light.png" width="720">
  </picture>
</p>

- The button is in every editor: when you add a note, in the Browser, and when you edit a card during a review.
- A short message at the bottom says what was filled in, or why something failed.
- For a new note, the profile depends on the deck you chose at the top of the window. The note itself isn't added until you
  click **Add**.
- Words that weren't found before are searched again.

## Selected notes in the Browser

Select one or more notes in the Browser, then choose **Notes ▸ Wordwise: Fetch All Fields**. It starts at once.

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/browser-dark.png">
    <img alt="The Browser with all notes selected and the menu Notes open. The last entry, Wordwise: Fetch All Fields, is marked." src="images/browser-light.png" width="640">
  </picture>
</p>

This is the way to try only a few notes, or to search again for something that wasn't found in the last 30 days. Notes without
a profile are skipped.

## Fill Missing Fields

**Tools ▸ Wordwise: Fill Missing Fields…** checks every note that a profile covers. Then it shows what it found and asks
whether to fill it in:

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/fill-ask-dark.png">
    <img alt="Wordwise found 12 notes with missing fields. It lists the blanks for each field, the recordings to look up, the characters to translate and the blanks it leaves out, then asks whether to fill them now." src="images/fill-ask-light.png" width="500">
  </picture>
</p>

- The upper part counts the blanks for each field. A field is also blank if it only has empty lines or spaces.
- Then you see what this costs you at Forvo and DeepL, and how long images take if there are more than Wordwise may
  fetch in an hour.
- **Blank fields left out** are those where searching makes no sense now:
  - words that aren't in your frequency list
  - searches that found nothing in the last 30 days
- **Not scanned** lists profiles with a problem, for example because a field was renamed.

Some blanks aren't counted at all: images, recordings and translations without a key, genders of words that aren't nouns, and
irregular forms of regular words.

> [!TIP]
> After you add a key or change a definition, just run it again. Wordwise then looks for the image and the dictionary entry
> again, even if it found nothing before.

## While it runs

A window shows the progress. Wordwise fetches one note after the other, so a large collection takes a while.

**To stop,** press <kbd>Esc</kbd> or close that window. Notes that are already done keep their new content, and you can
continue later with **Fill Missing Fields…**.

If there are more images than Wordwise may fetch in an hour, everything else is done first. Then Wordwise waits until it may fetch
the remaining images. You can stop that as well, see [Limits](services.md#limits).

At the end, a summary shows what was filled in:

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/fill-summary-dark.png">
    <img alt="The summary counts for each field how many were set and how many weren't found. At the end, it names the last problem: Forvo has no pronunciation of “Zimmerpflanze”." src="images/fill-summary-light.png" width="500">
  </picture>
</p>

- **Not found** means that the source doesn't have the word, or that a request failed. The last problem is explained below the
  numbers. [Problems and messages](troubleshooting.md#messages-of-the-services) says what to do about each.
- For irregular forms, the second number also counts regular words, so it's often high.
- **Skipped** counts notes without a word or without a profile.

## The daily fill

Tick **Fill missing fields automatically once a day, while Anki is open** in the [settings](settings.md#profiles-tab). Wordwise
then does the same as **Fill Missing Fields…**, but without asking.

**When it runs:** shortly after you open Anki, once syncing has finished. If Anki stays open overnight, it runs again after
midnight.

**While it runs,** you can keep reviewing. Wordwise looks everything up in the background and saves it all at the end.

- If you use the Browser or another Anki window, it waits to save until you are back in the main window.
- What you edit in the meantime is kept.
- If you close Anki or start a fill yourself, it saves what it has found so far.
- Without internet, it tries again after 30 minutes.

**When it's done,** a message such as "Wordwise filled 12 notes." appears for a few seconds. If there was nothing to fill and no
problem, you see nothing.

**What it leaves for the next day:**

- It fills up to 500 notes a day, the newest first. If you have more blanks, run **Fill Missing Fields…** once.
- It doesn't wait for the hourly limit of Pexels or Pixabay. The images that are left come the next day.

Wordwise can also [sort your new cards](sorting.md#sort-after-each-daily-fill) after each daily fill.

> [!NOTE]
> Add-ons only run while Anki is open. To fill cards on days when you don't open it, let your system start Anki at a set time,
> for example with Windows Task Scheduler.

## Overwriting

Normally, Wordwise only fills blank fields. If you tick **Overwrite existing field content when fetching** in the
[settings](settings.md#profiles-tab), the button in the editor and **Fetch All Fields** replace existing content too:

| Wordwise finds | The field |
| --- | --- |
| Something | Gets the new content |
| Nothing, or the request fails | Keeps what it had |
| No gender for the word, because it isn't a noun | **Gender** is emptied, the others keep what they had |

If your definition already names another word type, such as "(v.)", Wordwise doesn't look for a gender at all and leaves the field
as it is.

Overwriting replaces content you entered yourself as well. So turn it on for the notes you want to renew, then off again.

**To renew only one field,** leave overwriting off and empty that field instead. For many notes, select them in the Browser and use
**Notes ▸ Find and Replace…** as [described here](troubleshooting.md#empty-a-field-in-many-notes). Then run
**Fill Missing Fields…**.

## Undo

**Edit ▸ Undo** in Anki's main window reverts a whole fill at once, however many notes it changed. This works for the daily fill
too.

Anki undoes the last thing first. If you reviewed or edited cards after the fill, those steps come before it. If something else changed
your collection during the fill, such as another add-on, it can take more than one undo.
