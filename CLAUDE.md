# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

"2 Bit Advent" (advent.teinum.no): a static, Norwegian-language page styled as the datasheet for an imaginary chip, ADV-2B, a 2-bit register whose two tealight outputs (Q1, Q0) count the Sundays of Advent in binary (00 = 1st … 11 = 4th). There is no build step, no package manager and no framework: plain HTML/CSS/vanilla JS, plus one PHP file for the server.

All user-facing copy, code comments and commit messages are in Norwegian (bokmål). Keep the dry datasheet humour described in the `VOICE/IDEA/PICTURE/COLOUR/LAYOUT` comment at the top of `index.html`.

## Commands

```bash
bash deploy/test_index.sh             # the only test: checks index.php picks the right share image for fixed dates (needs php)
ADVENT_TODAY=2026-12-13 php index.php # render the page as the server would on a given date (CLI only)
php -S localhost:8000                 # local preview through index.php; or just open index.html directly
bash og/render.sh                     # regenerate og-xx.png, og-00…og-11.png (1200x630) from og/og.html with headless Chrome (CHROME=… to override)
bash deploy/deploy-cpanel.sh          # dry run; needs the CPANEL_* env vars, normally only run by CI
```

In the browser, `index.html#juleaften` forces the Christmas Eve test mode.

## Architecture

- **`index.html`** — the whole page: inline CSS, an inline SVG circuit board (candles `#c0`/`#c1`), and one inline script at the bottom that computes the Advent Sundays for the current year, sets the register state, renders the truth table and draws the timing diagram (`#td`, redrawn on resize). Manual buttons (`[data-w]`) and clicking a candle override the clock; mode 0 follows the date.
- **`index.php`** — served first (`DirectoryIndex` in `.htaccess`). It reads `index.html` and rewrites only the `og:image`, `og:image:alt` and `og:description` meta tags so link previews show today's candle state. The HTML file's own og tags are just defaults.
- **`diy.html`** — standalone "build it yourself" application note (AN-01), served at `/diy` via a rewrite in `.htaccess` (open the file directly when previewing locally).
- **`og/og.html`** — the share-image template; the state is chosen by URL hash (`#xx`, `#00` … `#11`). The generated PNGs are committed.

### The date rule lives in two places

The Advent logic is implemented twice and must stay identical: in JS in `index.html` (`sundays()` and the `autoW` calculation) and in PHP in `index.php`. Rules: 4th Sunday is the last Sunday before 25 Dec; before the 1st Sunday the state is `xx` (undefined); from 25 Dec through 6 Jan the state stays `11` and the year counts as the previous one. Times are Europe/Oslo. When changing either, update the other and add cases to `deploy/test_index.sh`.

## Deployment

Every push to `main` deploys to production via `.github/workflows/deploy.yml`: run `test_index.sh`, then `deploy/deploy-cpanel.sh --deploy` (SSH + rsync to cPanel), then smoke-check the live site.

- The file list is hard-coded in `deploy-cpanel.sh` (both the existence check and the rsync loop). A new file that must be published has to be added there.
- The post-deploy check greps the live pages for `2 Bit Advent` (index) and `Bygg ADV-2B selv` (diy), and compares the served og image with `php index.php`. Changing those strings means updating the workflow too.
- Upload order is deliberate: images first, `.htaccess` last.
