# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Hugo static site for the book "Waking From Innocent Dreams" by Nelson/Roberto. The site uses a custom theme (hugo-theme-massively) and is deployed via Docker with Traefik reverse proxy and environment-specific configurations.

## Build and Development Commands

### Local Development
```bash
# Start Hugo development server (includes drafts, accessible on network)
hugo server -D --bind 0.0.0.0

# Start with specific environment
hugo server -D --bind 0.0.0.0 --environment main
hugo server -D --bind 0.0.0.0 --environment dev
```

**Note:** Run the dev server as a background task using `run_in_background: true`.

```bash
# Build site for specific environment
hugo --minify --environment main
hugo --minify --environment dev
```

### Docker Build
```bash
# Build Docker image (uses main environment by default)
docker build -t hugo-innocent-dreams .

# Build with specific environment
docker build --build-arg ENVIRONMENT=dev -t hugo-innocent-dreams:dev .
```

### Deployment
The project uses GitHub Actions for CI/CD:
- Pushes to `main` or `dev` branches trigger automated builds
- Workflow file: `.github/workflows/cs-hugo-build-and-deploy.yaml`
- Uses Coto Studio reusable workflows for Docker build and stack deployment
- Requires 1Password service account token for secrets management

Docker stack deployment template (`docker-stack-op.yaml.tpl`) uses 1Password template syntax (`{{ op://... }}`). The rendered file `docker-stack-op.yaml` is git-ignored.

## Verification

Run the gate before every commit:

```bash
bun run check
```

It lints the JavaScript, then tests the site built with the `main` and `dev` settings:
- `tests/site.test.js` fails on a build error, a new Hugo warning, a broken internal link, asset or anchor, or an ID used twice on a page.
- `tests/dream*.test.js` check the homepage's WebGL picture and its fallbacks. The browser tests draw in software, so they take a few seconds each.
- `tests/forms.test.js` and `tests/modals.test.js` use the forms and modals in headless Chrome. `tests/browser-site.js` fakes submit-form.com and Botpoison and blocks every other outside request, so nothing real is sent. Never test the forms against the real services.

A fresh clone needs `git submodule update --init` and `bun install` first. The gate also needs Bun 1.5+, Hugo, Go (for Hugo modules), Dart Sass and Google Chrome.

Pushes to `main` and `dev` run the same gate through the shared `bun-check-v1.yml` workflow, and nothing deploys if it fails. It uses the Hugo version pinned in the `Dockerfile` and the Dart Sass in that image. To update Hugo, change the tag there.

Known violations are recorded in `eslint-suppressions.json` and `tests/site-baseline.json`, and known bugs as `test.failing`. Fix new findings instead of recording them. When you fix a recorded one, remove its entry or its `.failing`.

## Architecture

### Multi-Environment Configuration
Hugo configuration is split across environments:
- `config/_default/` - Base configuration for all environments
- `config/main/` - Production environment (wakingfrominnocentdreams.com)
- `config/dev/` - Development/staging environment (beta.wakingfrominnocentdreams.com)
- Environment is specified via `--environment` flag or `ENVIRONMENT` build arg

### Custom Form System
The site implements a data-driven form builder:
- Forms defined in YAML: `data/forms/*.yaml`
- Rendered via shortcode: `layouts/shortcodes/form-builder.html`
- Usage in content: `{{< form-builder data="early-reader" >}}`
- Form fields support: text, textarea, checkbox, radio, select, star rating
- Integrated with submit-form.com for handling submissions
- Bot protection via BotPoison (keys in form YAML files)

Form YAML structure:
```yaml
formID: [submit-form.com ID]
botpoisonKey: [BotPoison public key]
submitText: [Button text]
fields:
  - id: field-name
    type: text|textarea|checkbox|radio|select|starrating|label
    labelText: Label
    # ... other field-specific properties
```

### Homepage Dream
The homepage opens with a scroll-driven WebGL picture: `assets/js/dream/`, `assets/scss/layout/_dream.scss`, `layouts/partials/header/intro.html` and `assets/dream/strokes.bin`. Read "The dream" in `docs/front-end-notes.md` before changing any of them, because the CSS height, the scene times and the file format depend on each other.

### Custom Components
Reusable partials in `layouts/partials/components/`:
- `form-newsletter-sign-up.html` - Newsletter signup with honeypot bot protection
- `page-header.html` - Standardized page headers

### Shortcodes
Available in `layouts/shortcodes/`:
- `form-builder.html` - Data-driven form generator (see above)
- `form-newsletter.html` - Simple newsletter form
- `box.html`, `button.html`, `button-group.html` - UI components
- `modal.html` - Modal dialog component
- `image.html` - Picture from `assets/` that enlarges when clicked

### Content Structure
- `content/_index.md` - Homepage
- `content/news/` - News/blog posts
- `content/blurb/` - Short content snippets
- `content/workshop/` - Workshop-related content
- `content/feedback/` - Feedback pages
- Static pages: `early-reader.md`, `spread-the-word.md`, `thank-you.md`, `success.md`

### Archetypes
Content templates in `archetypes/`:
- `default.md` - Standard page template
- `news.md` - News/blog post template
- `blurb.md` - Blurb template

### Internationalization
- i18n strings in `i18n/`
- Language configs in `config/_default/languages.toml`
- Content localized via `data/[lang]/` structure

### Theme
Uses custom fork of hugo-theme-massively as git submodule:
- Location: `themes/hugo-theme-massively`
- Repository: https://github.com/dewittn/hugo-theme-massively.git
- Theme modifications should be made in the submodule repository

### SCSS Architecture
Styles are in `assets/scss/` using Sass modules (`@use`):

```
assets/scss/
├── main.scss           # Entry point, imports all modules
├── libs/               # Core utilities
│   ├── _vars.scss      # Design tokens (colors, sizes, fonts)
│   ├── _functions.scss # Sass helper functions
│   ├── _mixins.scss    # Reusable mixins
│   ├── _breakpoints.scss # Responsive breakpoint system
│   └── _vendor.scss    # Only for _fixed-grid.scss; use unprefixed CSS elsewhere
├── base/               # Foundation styles
│   ├── _typography.scss # Font sizes, headings, text styles
│   └── _page.scss      # Base page styles
├── components/         # UI components (button, form, image, etc.)
└── layout/             # Page structure (header, footer, nav, dream)
```

Key design tokens in `_vars.scss`:
- `$size: (wrapper: 64rem, padding: 2rem, element-margin: 2rem)`
- `$font: (family: "Libre Caslon Text", family-heading: "Libre Caslon Display")`
- `$palette`: Color definitions with `invert` and `alt` variants

Breakpoint usage: `@include breakpoints.breakpoint("<=medium")`

## Hugo Modules
The project uses Hugo modules:
- `github.com/Coto-Studio/botpoison-js` - Spam protection for the forms
- Run `hugo mod get` to update modules to their latest versions. The deploy build does this too

## Important Files

### Configuration
- `config/_default/params.toml` - Site metadata, Open Graph, theme settings
- `config/_default/config.toml` - Base Hugo configuration
- `config/_default/menu.toml` - Site navigation
- `config/_default/markup.toml` - Markdown rendering settings

### Deployment
- `Dockerfile` - Multi-stage build (Hugo build + static web server)
- `docker-stack-op.yaml.tpl` - Docker Swarm stack template with 1Password integration
- `.dockerignore` - Files excluded from Docker context
- `httpd.conf` - Static web server configuration

### Git
- `.gitmodules` - Theme submodule configuration
- Theme has local modifications and is modified (see git status)

## Visual Testing

Use `playwright-cli` to verify changes that affect the visual appearance of the site. Start the dev server, then screenshot the affected pages.

**Always test:**
- SCSS/CSS changes
- Layout or template changes (partials, shortcodes, base templates)
- Component changes (forms, buttons, modals, navigation)
- Substantial content changes that could alter page layout (new paragraphs, restructured sections, added/removed content blocks)

**No need to test:**
- Minor copy edits (fixing a typo, changing "Join Here" to "Subscribe Here")
- Metadata changes (front matter, config values not affecting layout)
- Data-only changes that don't affect rendering

## Development Notes

### Working with Forms
When adding/editing forms:
1. Create or modify YAML in `data/forms/[form-name].yaml`
2. Reference in content: `{{< form-builder data="[form-name]" >}}`
3. BotPoison key and submit-form.com ID required for functionality
4. Honeypot checkbox included in newsletter component for bot detection

### Environment-Specific Changes
- Always test changes in both `main` and `dev` environments
- Base URL differs between environments (see `config/main/config.toml` vs `config/dev/config.toml`)
- Docker image tags correspond to git branches (main/dev)

### Traefik Configuration
Docker stack includes Traefik labels for:
- HTTP to HTTPS redirect
- Let's Encrypt TLS certificates (certresolver: le-http)
- WWW redirect (main environment only)
- Load balancing across 2 replicas (main environment)
- Separate routing for main and dev environments

### Theme Modifications
The theme is a git submodule with local changes:
- Check theme status before making site-wide layout changes
- Theme overrides can be placed in root `layouts/` directory
- Submodule currently shows as modified in git status

### Comments
Don't write comments in code, templates or config. Record quirks and workarounds in `docs/front-end-notes.md`, and read it before changing styles or scripts. Section markers, license headers and author credits stay.

### SCSS Conventions
- **IMPORTANT**: All CSS comes from SCSS files in `assets/scss/`. Do not create or edit `.css` files directly - they are generated by Hugo during build.
- Use native CSS properties (no vendor prefixes needed for modern browsers)
- Access design tokens via functions: `palette(fg)`, `font(family)`, `size(padding)`, `duration(transition)`
- Use `clamp()` for responsive typography: `font-size: clamp(min, preferred, max)`
- Breakpoint names: `xlarge`, `large`, `medium`, `small`, `xsmall`, `xxsmall`
