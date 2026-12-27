# Extra lookup sources for Audiothecary

Two lookup sources that [Audiothecary](https://github.com/Rinkerbel/Audiothecary) does not come with:

| File | Site | What it has |
| --- | --- | --- |
| [yenpress.py](yenpress.py) | [Yen Press](https://yenpress.com) | The audiobooks of Yen Audio. No lengths or chapter names |
| [sevenseas.py](sevenseas.py) | [Seven Seas](https://sevenseasentertainment.com) | The audiobooks of Seven Seas Siren. No chapter names |

They read the public pages of these publishers, for a book that you look up. Titles, dates and names are the same everywhere, but
descriptions and covers belong to the publishers. Please look at the terms of a site before you use its source.

This project does not belong to these publishers and is not approved by them. Do you work for one of them and want something
changed or removed? Please open an issue.

## Install

1. Download the file that you want.
2. In Audiothecary, click the piece of a puzzle, and then **Open sources folder**. Put the file there.
3. Click **Check again**.

The app asks you before it takes a newer version from here. To stop using a source, turn it off in the same window, or delete
its file.

## Change one

[How to write a source](https://github.com/Rinkerbel/Audiothecary/blob/main/sources/README.md) is in the repository of the app. Raise
`version` with every change, because everyone who has the source is then asked to update.

## License

[GNU General Public License](LICENSE), version 3 or later. That is about these files, and not about what the sites show.
