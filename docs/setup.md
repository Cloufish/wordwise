# Install and set up

[Documentation](README.md) ▸ Install and set up

You need Anki 2.1.50 or newer on a computer. Add-ons don't run on phones, but the filled cards sync to
AnkiDroid and AnkiMobile as usual.

- [1. Install the add-on](#1-install-the-add-on)
- [2. Get a word list](#2-get-a-word-list)
- [3. Get a key for images](#3-get-a-key-for-images)
- [4. Add a profile](#4-add-a-profile)
- [5. Fill your cards](#5-fill-your-cards)
- [Update](#update)
- [Use it on a second computer](#use-it-on-a-second-computer)
- [Remove it](#remove-it)

## 1. Install the add-on

1. Download `wordwise.ankiaddon` from the
   [latest release](https://github.com/Cloufish/wordwise/releases/latest).
2. In Anki, open **Tools ▸ Add-ons** and click **Install from file…**.
3. Choose the file, then restart Anki.

The **Tools** menu now has three new entries that start with "Wordwise".

## 2. Get a word list

The Frequency field needs a list of words, the most common first. Skip this step if you don't want
frequencies.

1. Find your language under [Word lists](languages.md#word-lists) and open its link.
2. Click the download icon at the top right of the file (**Download raw file**).
3. Keep the file in a place where it can stay, for example your Documents folder. Wordwise reads it from
   there, so don't move it afterwards.

## 3. Get a key for images

Images come from Pexels or Pixabay, and one free key is enough. Skip this step if you don't want images.

> [!NOTE]
> Pexels has paused new keys, and [its API page](https://www.pexels.com/api/) doesn't say until when (as
> of December 2026). Get a key from Pixabay instead. If you already have a Pexels key, it keeps working.

1. Create a free account on [Pixabay](https://pixabay.com/) and log in.
2. Open its [API documentation](https://pixabay.com/api/docs/). Under **Search Images ▸ Parameters**, the
   first row shows your key.
3. In Anki, open **Tools ▸ Wordwise Settings…**, go to the tab **Service keys** and paste it next to
   **Pixabay**.

Translations and recordings need keys of their own. You can add those now or later, see
[Services and keys](services.md#get-a-key). Gender, IPA, irregular forms and frequencies need none.

## 4. Add a profile

A profile tells Wordwise which fields to read and which to fill.

1. In **Tools ▸ Wordwise Settings…**, stay on the tab **Profiles** and click **Add…**.

   <p>
     <picture>
       <source media="(prefers-color-scheme: dark)" srcset="images/settings-empty-dark.png">
       <img alt="The settings before the first profile. The list says “No profiles yet”, with the button Add below it." src="images/settings-empty-light.png" width="480">
     </picture>
   </p>

2. Choose your **Note Type**. Fields with common names, such as Word, Definition or Image, are matched at
   once.
3. Choose the **Language of the words**.
4. Check the other fields. Set those that Wordwise should leave alone to "(none)".
5. If you chose a **Frequency** field, click **Browse…** and pick your word list.
6. Look at the example card. It shows what Wordwise will fill in with these settings.
7. Click **OK**, then **Save**. Nothing is stored before you click **Save**.

<p>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="images/profile-dark.png">
    <img alt="The profile window. On the left are the note type, the fields to read and the fields to fill. On the right, an example card for “der Leuchtturm” shows the result." src="images/profile-light.png" width="760">
  </picture>
</p>

If you see a message next to **OK**, a setting needs a change first. See
[Messages in the profile window](settings.md#messages-in-the-profile-window). Every setting is described
under [Profile window](settings.md#profile-window).

**If your note type has no field for something,** such as Gender, add one in **Tools ▸ Manage Note Types ▸
Fields…** before you make the profile. To show it on your cards, add it to the template too, under
**Cards…**.

## 5. Fill your cards

Try one note first:

1. Click **Add** in Anki's main window, then enter a word and its definition.
2. Click <img alt="the Wordwise logo" src="images/icon.svg" width="18" align="top"> in the toolbar and wait
   a few seconds.

If the result is what you want, run **Tools ▸ Wordwise: Fill Missing Fields…** for all your cards. It
shows what it found and asks before it changes anything. [Fill your cards](filling.md) describes this and
the other ways.

## Update

Download the new `wordwise.ankiaddon` and install it in the same way, then restart Anki. Your profiles, keys
and other settings stay.

If you got Wordwise from AnkiWeb, Anki finds updates itself, or when you click **Check for Updates** in
**Tools ▸ Add-ons**.

> [!IMPORTANT]
> Don't install the copies from GitHub and AnkiWeb together, because Anki would run both. To switch, write
> down your settings, delete the old copy, then install the other one.

## Use it on a second computer

Anki doesn't sync add-ons or their settings. Install Wordwise there as well, copy your word list, and add your
profiles and keys again. The filled fields, images and recordings do sync, so you only need this if you want
to fill cards there too.

## Remove it

Select Wordwise in **Tools ▸ Add-ons** and click **Delete**. This also removes its settings and keys.
Everything it filled in stays on your cards.
