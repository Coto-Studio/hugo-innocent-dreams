# Front-end notes

Why some of the front-end code is the way it is. The code has no comments, so quirks and workarounds are recorded here.

## Styles

- **Colors are defined twice** in `assets/scss/libs/_vars.scss`: as CSS custom properties and in the Sass `$palette` map that `palette()` reads. Change both.
- **`_vendor.scss` is still used.** `assets/scss/noscript.scss` calls its `vendor()` mixin, and the build fails without the file. Everything else uses unprefixed CSS.
- **Homepage background** (`assets/scss/layout/_wrapper.scss`): up to the `large` breakpoint, inset shadows fade all four edges. Above it, a mask fades the sides, because a pseudo-element left visible edges. The bottom shadow is smaller there, so the people in the image stay visible in short windows. The slow pulse animates opacity, not the mask position.
- **Declarations go before nested rules.** The Dart Sass in the deploy image is older than a current local one, and warns when a declaration follows a nested rule.
- **Bluesky icon** (`assets/scss/components/_share-modal.scss`): FontAwesome 4 has no Bluesky icon, so the letter B in the heading font stands in for it. It needs `!important` to override `.icon`.
- **Star rating** (`assets/scss/components/_stars.scss`): the styling needs a radio input before the first star, selected by default, even when "no rating" isn't an option. `.rating-group` is `inline-flex` so that whitespace in the HTML doesn't add gaps.
- **SVGs in CSS** go through `svg-url()` in `assets/scss/libs/_mixins.scss`, which encodes them for old browsers. It comes from [codepen.io/jakob-e/pen/YXXBrp](https://codepen.io/jakob-e/pen/YXXBrp).
- **Dart Sass is required.** `layouts/partials/head/css.html` sets it as the transpiler, because Hugo's built-in one doesn't support `@use`.

## Scripts

- **Phone menu** (`assets/js/main.js`): while the menu is open, the theme cancels the next tap outside it. Anything in the menu that opens a modal has to close the menu first.
- **Homepage intro** (`assets/js/main.js`): the script controls the opacity of the intro, menu and main content as the reader scrolls, so it turns off their CSS transitions.
- **Parallax** (`assets/js/main.js`) is off on high-density screens, where it scrolls poorly, and on phones, Internet Explorer and Edge.
- **Workarounds for retired browsers** (`assets/js/main.js`): the `ie-intro-fix` handler sets the intro height for Internet Explorer, and the `wp` check turns off menu transitions on Windows Phone. Neither does anything now, because the scripts use syntax those browsers can't read, so both can be removed.
- **Sharing** (`assets/js/share.js`): the Share buttons are connected before the script checks for the system share sheet, so a failure there can't stop the modal from opening. Closing the share sheet without sharing raises an error, which is ignored. When the clipboard API is missing or refused, copying falls back to `document.execCommand`.

## Settings

- **`shareURL`** in `config/_default/params.toml` is the address used in share links. Without it, they use the site's `baseURL`.
