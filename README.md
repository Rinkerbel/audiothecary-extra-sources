# Extra lookup sources for Audiothecary

Lookup sources that [Audiothecary](https://github.com/Rinkerbel/Audiothecary) does not come with. Each file lets the app look up
books on one site:

| File | Site | What it has |
| --- | --- | --- |
| [sevenseas.py](sevenseas.py) | [Seven Seas](https://sevenseasentertainment.com) | The audiobooks of Seven Seas Siren |
| [yenpress.py](yenpress.py) | [Yen Press](https://yenpress.com) | The audiobooks of Yen Audio |

This project is not owned or approved by any of these sites.

## Install

1. Download the file that you want.
2. In Audiothecary, click the piece of a puzzle, and then **Open sources folder**. Put the file there.
3. Click **Check again**.

The app asks you before it takes a newer version from here. To stop using a source, turn it off in the same window, or delete
its file.

## Add or change one

[How to write a source](https://github.com/Rinkerbel/Audiothecary/blob/main/sources/README.md) is in the repository of the app. Add a
new one to the table above. Raise `version` with every change, because everyone who has the source is then asked to update.

The tests are in `tests`. They need the code of the app in a folder `audiothecary` next to this one, and what it needs to run:
`python -m pytest -q`.

## License

[GNU General Public License](LICENSE), version 3 or later.
