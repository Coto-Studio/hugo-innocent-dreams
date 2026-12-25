# Front-end notes

Why some of the front-end code is the way it is. The code has no comments, so quirks and workarounds are recorded here.

## Styles

- **Colors are defined twice** in `assets/scss/libs/_vars.scss`: as CSS custom properties and in the Sass `$palette` map that `palette()` reads. Change both.
- **`_vendor.scss` is still used.** `assets/scss/libs/_fixed-grid.scss` calls its `vendor()` mixin, and the build fails without the file. Everything else uses unprefixed CSS.
- **Page background** (`assets/scss/layout/_wrapper.scss`), on every page except the homepage: up to the `large` breakpoint, inset shadows fade all four edges. Above it, a mask fades the sides, because a pseudo-element left visible edges. The bottom shadow is smaller there, so the people in the image stay visible in short windows. The slow pulse animates opacity, not the mask position.
- **Declarations go before nested rules.** The Dart Sass in the deploy image is older than a current local one, and warns when a declaration follows a nested rule.
- **Bluesky icon** (`assets/scss/components/_share-modal.scss`): FontAwesome 4 has no Bluesky icon, so the letter B in the heading font stands in for it. It needs `!important` to override `.icon`.
- **Star rating** (`assets/scss/components/_stars.scss`): the styling needs a radio input before the first star, selected by default, even when "no rating" isn't an option. `.rating-group` is `inline-flex` so that whitespace in the HTML doesn't add gaps.
- **SVGs in CSS** go through `svg-url()` in `assets/scss/libs/_mixins.scss`, which encodes them for old browsers. It comes from [codepen.io/jakob-e/pen/YXXBrp](https://codepen.io/jakob-e/pen/YXXBrp).
- **Dart Sass is required.** `layouts/partials/head/css.html` sets it as the transpiler, because Hugo's built-in one doesn't support `@use`.

## Scripts

- **jQuery doesn't update itself.** It is one file in the theme, `assets/js/jquery.min.js`, and `hugo mod get` doesn't touch it. The phone menu, the Menu button's background and the parallax use it. To update it, replace that file with the new release in the theme's repository, then commit the new theme version here. `tests/menu.test.js` and `tests/parallax.test.js` cover everything that uses it.
- **Phone menu** (`assets/js/main.js`): while the menu is open, the theme cancels the next tap outside it. Anything in the menu that opens a modal has to close the menu first.
- **Parallax** (`assets/js/main.js`) is off on the homepage, which has the dream instead, on high-density screens, where it scrolls poorly, and on phones, Internet Explorer and Edge.
- **Workarounds for retired browsers** (`assets/js/main.js`): the `wp` check turns off menu transitions on Windows Phone. It does nothing now, because the scripts use syntax that browser can't read, so it can be removed.
- **Sharing** (`assets/js/share.js`): the Share buttons are connected before the script checks for the system share sheet, so a failure there can't stop the modal from opening. Closing the share sheet without sharing raises an error, which is ignored. When the clipboard API is missing or refused, copying falls back to `document.execCommand`.

## Pictures

- **The `image` shortcode** makes small WebP copies for the page and a large one for the pop-up, from a picture in `assets/`. The large one is downloaded only when it is opened. The small copies are sized for `left` and `right` pictures, so a full-width one needs a new `sizes` value.
- **Save pictures in sRGB before adding them.** Hugo drops the color profile when it resizes, so a wide-color photo from a phone comes out dull.
- **The pop-up is a browser popover** and uses no script. `_enlarge.scss` hides it while it is closed, because `_reset.scss` overrides the browser's own rule for that. In browsers without popovers the picture just doesn't enlarge.
- **The X doesn't take focus when the pop-up opens**, because Safari then draws a focus box around it after a tap.

## The dream (homepage)

The homepage opens with a picture painted in WebGL from about 65,000 brush strokes. The reader's scrolling moves it from the title, to the empty room, to the man with his ghost and shadow, to a swirl that closes in on his face. The code is in `assets/js/dream/`, the styles in `assets/scss/layout/_dream.scss` and the markup in `layouts/partials/header/intro.html`.

### Timing

- **Scene times are in screens scrolled**, in `SCENES` in `story.js`. `ENTRANCE` and `TOUR` are in seconds. The tour is what the arrow plays.
- **`461svh` in `_dream.scss` goes with those times.** `#wrapper` overlaps the dream by one screen, so the page appears after 2.61 screens and arrives at 3.61. The close ends at 3.14. If a scene moves, check that the page still arrives on black.
- **Everything uses `svh`**, so the picture doesn't jump when a phone's address bar hides.
- **The page starts slowly and then speeds up.** The script sets `--late`, and the children of `#wrapper` are moved by it. The Menu button is left out, because `translate` on it would fight its fixed position. Moving `#wrapper` itself would do the same.
- **The ghost changes sides.** On wide screens he stands behind the man, on the left. On upright phones and tablets that side is too narrow, so `UPRIGHT_GHOST` in `story.js` puts him on the right, in front of the man's face.
- **The dream sits outside `#wrapper`**, whose `overflow: hidden` would stop it from staying in place while the reader scrolls.

### When it stays still

Without scripts, WebGL 2 or `DecompressionStream`, or when the strokes can't be loaded, the section is one screen tall and shows `bg1.webp` behind the title. The same happens when the browser would have to draw without a graphics chip. A small script in the markup adds `is-awake`, so the still picture doesn't flash first, and `stayStill()` removes it.

With reduced motion, the picture still fades in and out with scrolling, but nothing drifts or swirls, and the arrow goes straight to the page.

### Speed

- A frame is drawn only when something changes.
- The canvas has at most 2 pixels per CSS pixel and 6 million in all. After 8 frames in a row slower than 45 ms, it drops to three quarters of its resolution, and again until it is below half.
- **The charcoal grain is part of every stroke.** `weaveGrain()` in `painting.js` makes a small noise texture, and `stroke.frag.glsl` reads it twice: once fixed to the paper (`TOOTH`) and once along the stroke (`HAIRS`). `CRUMBLE` breaks up the edges. The strengths were set so that the fine detail measures the same as in `bg1.webp`. Without it, the dark parts look smooth and wet.
- The veil adds a softer paper grain once over the whole picture. It only darkens, so it hardly shows in the dark parts. `GRAIN_LIFT` in `stroke.vert.glsl` makes up for the light it takes away.
- **`longest` in `stroke.vert.glsl` limits how far the swirl can stretch a stroke**, and the limit tightens as the swirl winds up. Without it, long strokes stick out around his head as spikes.

### The strokes file

- **`assets/dream/strokes.bin` is already gzipped**, and the script unzips it, because the web server doesn't compress anything.
- **Its layout**: four 32-bit counts (room, shadow, ghost, man), a depth map for each of those layers, then 12 planes with one byte per stroke: size, four bytes of position, angle, length, bend, brightness, red, blue and depth. `unpack()` in `painting.js` reads it, and `LEVELS` there says how many steps each value has.
- **Order matters.** Later strokes cover earlier ones. Each layer is painted in up to eight passes, and each pass goes from big strokes to small ones. Strokes of one size run in rows 64 steps tall, and a position is stored as the distance from the stroke before. It starts again from zero whenever the size changes.
- **Positions have a step that grows with the size**, from half a scene pixel to 8. `stepOf()` has to match the packer's `step_of`.
- **Depth comes from the map**, one value for every 64 scene pixels, and a stroke only stores how far it is from that. The chair is in front of the wall it covers, so its strokes do.
- **Red and blue are stored as the difference from a warm gray** of the same brightness (`LEAN`).
- **A stroke's size also decides when it arrives.** Swapping small strokes for bigger ones makes a layer appear sooner. The shadow's strokes kept their sizes for that reason, so that it still fades in with the man.
- **The colors of the window and the picture on the wall are in the room's strokes.** No layer goes over them.
- **What the man and the ghost hide was drawn by hand.** The furniture, the frames and the window light follow the photo `bg_old2.jpg`, and the texture comes from `bg1.webp`. Through the left opening of his chair, the photo shows a bright white cloth with soft folds. It is drawn as a white coat over the back of a wooden chair. The shape of that chair, the end of the couch, the rug and the lower floor are made up.
- **Hidden strokes still need plain colors.** The swirl uncovers strokes that nobody sees in the finished picture, so an odd color there shows up beside his face at the end.
- **The tools that painted it are on the `dream-prototype` branch**, in `prototypes/dream/`, with the approved prototype and its earlier versions. `tools/fewer/` there made this file from the approved painting, and its README says how.

## Settings

- **Every deploy gets the newest add-ons.** `hugo mod get` in the `Dockerfile` installs the latest release of each one, so that security fixes arrive without a commit. The tests use the versions in `go.mod`, so run `hugo mod get` before `bun run check` to test what will be deployed.
- **File names include a fingerprint** for the CSS, the scripts and the strokes file. The web server sends no cache headers, so without it a browser could keep an old script and use it with a new strokes file.
- **`shareURL`** in `config/_default/params.toml` is the address used in share links. Without it, they use the site's `baseURL`.
