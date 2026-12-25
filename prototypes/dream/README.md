# Dream banner prototype

Where the homepage's opening picture came from. The finished version is in the site on the `dev` branch, in `assets/js/dream/`. This branch keeps the drafts and the tools that painted it, and isn't meant to be merged.

## Looking at it

Open `index.html`, or the one in any version folder. No server is needed.

| Folder | What it was |
|---|---|
| here | The approved prototype, which the site was built from. The ghost arrives with the man and the shadow, and swirls out with the room. |
| `v1` | The first version: the header image repainted in brush strokes. |
| `v2` | The title first, then the room, the man and the ghost. Adds the shadow on the floor. |
| `v3` | Everything in color, including the man. |
| `v4` | The room in color, the man in black and white. |
| `v5` | Black and white again. The title comes out of the dark, and the picture fades as the page arrives. |
| `v6` | The room swirls away before the man and the ghost fade. |
| `v7` | Everything closes in from the edges and ends on his face. The approved black and white version. |
| `v8` | Color in the window and the pictures, with switches to compare them. The page starts slowly, then speeds up. |
| `v9` | The color is painted into the room's own strokes. |
| `v10` | The empty room stays a little longer. |
| `v11` | The ghost arrives with the man and the shadow, and stays solid at the end instead of swirling. |

The site differs from the approved prototype in a few ways. It has fewer strokes with a charcoal grain, its file is smaller, the room and the chair follow the original photo more closely, and on upright phones and tablets the ghost stands on the right.

## Painting it again

`tools/build.sh` paints the picture from `static/images/bg1.webp` and the original photo, `static/images/bg_old2.jpg`. It needs a Mac, with Swift and [uv](https://docs.astral.sh/uv/).

```bash
prototypes/dream/tools/build.sh /path/to/output
```

It writes two files. `strokes.js` is for the prototype. `strokes.bin` is in the format the site used at first. The site's current file is made from this painting and the photo by [`tools/fewer`](tools/fewer/README.md). Without a path, it replaces the files in this folder. It takes about two minutes.

The result looks the same each time but isn't identical, because the painter works on several threads at once. The painting that was approved is the `strokes.js` in this folder.

| Step | What it does |
|---|---|
| `mask.swift` | Finds the man in the picture |
| `plates.py`, `ghost.py` | Separate the man, the ghost and the room, and fill in the wall behind them |
| `outline.py` | Cleans up the edge of the man |
| `scene.py` | Extends the picture and sets what is near and far |
| `beast.py` | Makes the shadow |
| `paint.py`, `core.py`, `fit.py` | Paint each layer in strokes |
| `sky.py` | Paints the color in the window and the picture on the wall |
| `export.py` | Writes `strokes.js` |
| `pack.py`, `worth.py` | Drop the 15% of thin strokes that matter least, and write the first `strokes.bin` |

The current format of `strokes.bin` is described in `docs/front-end-notes.md` on the `dev` branch.
