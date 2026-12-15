# Between Poems & Programming

Katherine Liang’s literary collections, music, and computing pages. The site uses static HTML, CSS, and JavaScript. Python 3.10 or later builds the pages with its standard library.

## Preview locally

```sh
python3 build.py
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Use an empty output directory for each build, or pass `--output path/to/new-directory`. Local builds omit public canonical URLs and request that search engines skip them. The server binds to the loopback interface.

## Edit the site

| Location | Purpose |
| --- | --- |
| `routes.json` | Route paths, page titles, navigation, search descriptions, and social images |
| `document.html` | Shared header, navigation, footer, and head metadata |
| `content/` | Authored HTML, organized by collection |
| `assets/styles/` | Shared styles in `mockup.css` and `site.css`. The Sui edition and letter layouts live in `sui-edition.css` and `letters.css`. |
| `assets/scripts/site.js` | Shelf filters, preface disclosure, language preferences, annotations, opt-in video, and letter return behavior |
| `assets/portraits/` | Approved signed portraits and their smaller responsive variants |
| `assets/fonts/` | Traditional Chinese serif subset and license |
| `preview.js` | Browser navigation for the standalone review file |

In content files use `{{route:letters}}` for an internal URL and `{{asset}}portraits/example.webp` for an asset. The build writes relative URLs for each page depth, so the same source works from a user site or a project subdirectory. A fragment can follow a route token.

The generator wraps each content fragment with `document.html` and writes an `index.html` at its configured route. Page links, fragments, and images are available directly in the HTML. JavaScript adds interaction. The optional standalone file is generated from the same contents and assets with `python3 build.py --preview ../Between-Poems-and-Programming-Preview.html`.

### Publish a letter

1. Copy an approved article in `content/letters/`. Give its heading and article distinct IDs and reuse the stationery and ornament classes.
2. Add the route to `routes.json` with `"parent": "letters"` and add an entry to the curated index in `content/letters/collection.html`. Omit sequence numbers and dates. Match both return links to that entry’s fragment, such as `{{route:letters}}#letter-card-example`.
3. Put an approved illustration in `assets/media/`. Set its pixel dimensions and meaningful alternative text. Rebuild and open the new URL directly.
4. To publish an approved manuscript, place the final PDF and accessible supporting material under `assets/media/`. Add an expandable `details` block and link to the PDF. For unpublished review, keep the files outside the repository and use the review option below.

When someone opens a letter from the index, `site.js` saves the selected card and its position in the current tab’s `sessionStorage`. The two return links restore that position. Direct visits and browsers with storage disabled use the corresponding card fragment.

### Add literary works and references

1. Add a work under `content/sui/`, create its route with `"parent": "sui"`, and link to it from `content/sui/collection.html`.
2. Reuse `sui-volume-card` for uniform cards. Link to the reader and video with separate fragment links when a work is published. A forthcoming card needs just one project link.
3. Keep corresponding Chinese, English, and modern Chinese text together in a `passage`. Mark Chinese prose and quotations with `lang="zh-Hant"`. The preface likewise has one source for each paragraph in `preface-pair` rows. The single-language and Both views display those same paragraphs. The two controls save separate preferences in `localStorage`.
4. Give each annotation aside a unique ID. Connect its references with matching `href`, `data-note`, and `aria-controls`. Preserve quoted text and attribution in the aside and update the corresponding source list at the bottom of the reader. Test from both language columns.
5. Give a published video a high-resolution local poster and an external watch URL. The poster’s `data-video-id` tells the shared script which YouTube embed to load on activation. Use `yue-film-credit` beneath the player for separate creative and music credits.
6. Use distinct stable IDs if adding a second full reader and update the selectors in `site.js` and the reader-specific stylesheet rules to share the reader controls.

### Replace a portrait

Keep the approved attribution and embedded signature. Export a full-size WebP and a smaller variant, update the source URLs, `srcset`, `sizes`, dimensions, and alt text together. Cards use 16:9 frames and `object-fit: cover`; preview the intended crop before changing an asset that appears on multiple pages. The reader’s opening portrait uses its original aspect ratio.

The bundled font covers the characters in this edition. When adding Traditional Chinese text, the platform fonts handle characters outside the subset. To refresh the subset, use the Noto Serif CJK TC Regular face under the included license and subset it to the site’s combined Chinese character inventory.

### Private manuscript review

The first public build excludes the mathematical manuscript. To review it alongside the second letter, keep an external folder with `companion.html`, the original PDF, and the two PNGs. The companion markup uses `{{private}}/filename` to refer to each file. Run `python3 build.py --output ../private-review --manuscript ../private-manuscript`, or add `--preview ../review.html` for a single review file. The standalone preview embeds the supplied manuscript and is suitable for private review only.

## GitHub Pages

After approving the preview, open [KatherineLiang100/katherineliang100.github.io](https://github.com/KatherineLiang100/katherineliang100.github.io). The current repository deploys from a source archive. On its **Code** tab, use **Add file → Upload files** to replace `Between-Poems-and-Programming-Repository.zip` with the updated source archive of the same name. Commit the archive to the default branch. Under **Actions → Deploy GitHub Pages**, run the workflow on that branch and wait for it to succeed.

The source archive also includes the equivalent GitHub Actions workflow for a checkout that keeps the source files directly at the repository root. Both workflows build with `build.py` and deploy only its output. After the workflow succeeds, open the collection, reader and video anchors, and several letters directly on the HTTPS site.

### Maintain the Yue pronunciation aid

The default build includes the pronunciation selector when `content/pronunciation/yue.json` is marked `verified` and its `unresolved` list is empty. Run `python3 build.py --preview ../yue-pronunciation-preview.html --zhuyin-review` for a standalone review copy that can also show draft data. The command refuses to combine the draft flag with a public site URL.

The JSON is the only source of contextual pronunciations. Each entry pairs a base character with its reviewed Zhuyin syllable, or a null for punctuation. Edit that file to correct a reading, and update the appropriate passage whenever its Classical Chinese text changes. Set the verification status only after reviewing new readings in context. The reader checks the stored base text against the page before enabling the controls.

During the build, `pinyin.py` converts each distinct Zhuyin syllable to Hanyu Pinyin. It applies standard syllable spelling, tone-mark placement, and neutral-tone rules, preserving each Taiwanese Mandarin reading. It uses no character lookup or tone-sandhi rules. The same ruby elements then display either notation in the browser, and Off restores the original text nodes. The dictionary reference is Taiwan’s published [《重編國語辭典修訂本》](https://dict.revised.moe.edu.tw/search.jsp?md=1).

### Private Umami analytics

Add the public website ID from **Websites → Edit → Tracking code** in Umami Cloud to
`analytics.json`. Keep Umami's public sharing disabled. Use the Hobby plan and
leave the script URL at the official Cloud address. The site does not use an
analytics API key. An empty ID disables analytics. The build inserts the loader
only for the configured production URL. Private previews and the 404 page do
not load Umami.

To exclude your own browser, open the homepage with `?analytics=off` once in
each browser or profile you use. This saves Umami’s browser-local opt-out. To
re-enable collection for that profile, open the homepage with `?analytics=on`.
The site also respects Global Privacy Control and Do Not Track signals.

Use the private website dashboard for Visitors, Views, Visit duration, Countries,
Referrers, and Pages. Use the active visitors count for recent activity.
Visitors are session estimates. A single-page visit can contribute little or
no measured duration.

Use **Events** for the reading and music interactions below. Filter by page to
compare works. Events are limited to one of each kind per page load, except that
opening different historical notes can contribute multiple opens. The note ID
is only used for local deduplication.

- `reader-language-*` and `preface-language-*` record reading mode usage.
- `pronunciation-*` records reader notation. The reader records a saved setting
  when its controls first come into view, and records subsequent selections.
- `annotations-enabled`, `annotations-disabled`, and
  `historical-annotation-opened` record use of the annotation controls.
- `music-*` records visits to the film section, music-page link clicks, opening
  the embedded player, and external YouTube link clicks. The site does not observe
  playback or completion inside YouTube's embedded player.
- `reading-progress-25`, `reading-progress-50`, `reading-progress-75`, and
  `reading-progress-100` estimate how far a reader scrolls into the Prince of Yue
  text or an individual letter. They measure scroll depth, not whether text was
  read. Initial URL jumps do not generate earlier milestones.

The loader sends public page paths and titles, external referrer origins, and
fixed event names. It omits query strings, URL fragments, freeform content,
precise location, and custom visitor identifiers. Umami uses request metadata
for approximate visitor counts and countries. The site does not load Umami
session replay or error tracking. The current Hobby plan retains analytics for
six months, so export the data periodically if you need a longer record.
