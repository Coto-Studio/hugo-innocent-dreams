# Fewer strokes

Makes the site's `strokes.bin`: 65,000 strokes in about 380 KB, down from 91,000 in 583 KB. The man, the ghost and the shadow come from the approved painting. The room is drawn again to follow the original photo, with a chair that is turned like the man and open like the one he sat in.

An earlier version had 39,000 strokes in 230 KB, but the room lost too much of its detail. The commit before this one has the tools for it.

```bash
prototypes/dream/tools/build.sh /path/to/painting
prototypes/dream/tools/fewer/build.sh /path/to/working-files strokes.bin
```

The first command prints where its working files are, and the second one needs them. It takes about six minutes. `ROOM`, `MAN`, `GHOST` and `SHADOW` set the number of strokes in each layer.

## How it works

| Step | What it does |
|---|---|
| `behind.py`, `chair.py`, `depth.py` | Draw the chair in perspective, and set what is near and far |
| `room/design.py` | Sketches everything the man and the ghost hide, in tones and lines: the desk and what stands on it, the armchair, the rug and the floor follow the photo. The white coat on a chair behind him is where the photo shows a bright white cloth. |
| `room/texture.py` | Fills the sketch with charcoal texture taken from the drawing, matched by tone, direction and roughness |
| `room/compose.py` | Puts the chair in front |
| `room/paint.py` | Paints the room in about 76,000 strokes. Every later step aims for this picture. |
| `run.py` | Drops the strokes that matter least, a few at a time, and adjusts all the others after each cut. Adds a few where the picture is worst. |
| `engine.c`, `eng.py` | Draw strokes exactly like the page's shaders, and work out how each number in each stroke should change |
| `fit.py` | The scenes a stroke is judged in: at rest, from the side, arriving, swirling, closing, and with the ragged top that phones show |
| `dag.py` | Splits a layer into passes from big strokes to small ones, without putting a stroke on the wrong side of one it covers |
| `calm.py` | Takes odd colors out of strokes that are hidden at rest, because the swirl uncovers them |
| `quant.py`, `pack.py`, `write.py` | Round the numbers and write the file |

## What was tried

Quality is the error against the approved painting, in decibels. One decibel is worth about 11% of the strokes.

| Idea | Result |
|---|---|
| Adjusting all strokes together after each cut | The big win. A third of the strokes match the site's earlier file. |
| Judging only the picture at rest | Dark specks in the swirl and a rough ceiling on phones, from strokes that are usually hidden. Hence the scenes. |
| Sorting strokes by size | Saves about 10 bits per stroke, but costs 2 dB, because big strokes cover the small ones they should be under |
| Sorting in up to 8 passes | Keeps most of the saving and loses only 0.4 dB |
| Coarser numbers with more strokes | Worse. Finer numbers with fewer strokes give a better picture for the same size. |
| A depth map instead of a depth per stroke | Saves 4 of the room's 55 bits per stroke |
| Colors stored as the difference from a warm gray | Saves 1.2 bits per stroke |
| Zopfli instead of gzip | 7% smaller, and browsers read it the same way |
| Strokes that change brightness along their length | 20% fewer strokes for the same picture, but each one takes more bytes, so the file stays the same size. Not used, though the engine still supports it. |
| A decoder made for this file instead of gzip | About 15% smaller, for 70 more lines on the page. Not used. |
| Fitting five times longer | 0.4 dB |
| 35,400 strokes in 209 KB | The face still looks the same, but the room starts to lose fine grain |
| More strokes to get the charcoal look back | Not enough. The drawing's grain is about as strong in the dark parts as in the light ones, and strokes this size can't show it. The page now adds the grain to every stroke. |
| Filling the sketch with the nearest matching texture | Picks the smoothest bits of the drawing, so the result looks flat. The sketch needs the drawing's roughness first. |
