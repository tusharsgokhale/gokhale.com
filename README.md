# गोखले वंशावळी: site for gokhale.com

This is a static website: plain HTML, JavaScript and JSON files. It needs no database or server code, so any web host can serve it (cPanel/FTP hosting, Netlify, Cloudflare Pages, GitHub Pages and so on).

## What's in this folder

| Path | What it is | Upload? |
|---|---|---|
| `index.html` | Master page: every घराणे as a card, plus a search over every name in every घराणे | Yes |
| `tree.html` | Clickable tree for one घराणे. `tree.html#48` opens घराणे 48, and `tree.html#48:v1-moro` opens a specific person | Yes |
| `assets/` | d3.js 7.8.5, served from your own domain (BSD licence included) | Yes |
| `data/` | **Generated** public data: `index.json`, `search.json`, `gharane/<n>/data.json` and photos | Yes |
| `source/gharane/<n>/` | **Full** transcribed data for each घराणे, with photos. This is the master copy you edit | **No** |
| `gallery.html` | Every photo from the book in one grid, with a Restored / Original switch and a link to each person's tree. Reads `data/photos.json` | Yes |
| `correct.html` | "Suggest a correction" form, linked from every person in the trees and every page footer. Same private Google Sheet | Yes |
| `feedback.html` | "Share your feedback" form, linked from the article *The story behind this site* and the home page. Same private Google Sheet, Feedback tab | Yes |
| `join.html` | "Join the team" volunteer form. Answers go to a private Google Sheet; setup in `tools/join-form/README.md` | Yes |
| `map.html` | Map of where the families lived: a decade slider, and every place with its count of people | Yes |
| `source/map/` | Gazetteer (`places.tsv`), each घराणे's home village (`families.tsv`) and the list of place names not yet placed (`unresolved.tsv`) | **No** |
| `tools/restore_photos.py` | Makes the restored copy of every photo in `source/gharane/<n>/photos/enhanced/` (straighten, descreen, enlarge, face cleanup, colour). Originals are never changed | **No** |
| `families/`, `articles/` | **Generated** plain HTML for search engines: one page per घराणे (`families/48/`) and per article (`articles/gokhale-name/`) | Yes |
| `favicon.ico`, `apple-touch-icon.png`, `site.webmanifest`, `assets/favicon.svg`, `assets/*icon*.png` | Site icon (गो in marigold on the site blue). `assets/favicon.svg` is the master; after editing it run `python3 tools/build_icons.py` to remake the PNG and ICO files | Yes |
| `assets/updated.js` | Fills the "शेवटचे अद्यतन · Last updated" line in every footer from the date GitHub Pages last deployed the page, so it never needs editing by hand | Yes |
| `sitemap.xml`, `robots.txt` | **Generated** list of every page for Google and Bing, and crawler rules | Yes |
| `tools/build_site.py` | Turns `source/` into `data/` (and runs `build_map.py` for `data/map.json` and `build_seo.py` for the search-engine pages) | **No** |

## Build

```
python3 tools/build_site.py                # full mode (default): everything from the book
python3 tools/build_site.py --mode public  # optional: hide addresses and exact birth dates of possibly-living people
```

The site is published in **full mode** (Tushar's choice, 27 Nov 2026). **Public mode** is kept as an option: it keeps each person's name, relationships, education, work and history. It hides the address and the exact birth date (it keeps the year) of anyone marked ★ in the book who was born in 1926 or later, or whose birth year isn't known. To change that rule, edit `CUTOFF_YEAR` and `PRIVATE_FIELDS` at the top of the script.

The build also checks every घराणे for broken parent and child links, and it stops if it finds one.

## Deploy to gokhale.com

Upload `index.html`, `tree.html`, `assets/` and `data/` to the site's web root, for example `public_html/`. To put the trees under a sub-path such as `gokhale.com/vanshavali/`, upload the same files into that folder; all links are relative.

When you add or correct a घराणे, run the build again and re-upload `data/`.

## Search engines (SEO)

`tree.html#48` and `articles.html#slug` are drawn by JavaScript, and Google does not index anything after a `#`. So `tools/build_seo.py` (run at the end of every build) also writes:

- `families/index.html` and `families/<n>/index.html`: each घराणे's history, कुलदेव and कुलदेवी, photos and every name, generation by generation, with each name linking into the interactive tree. They show names, spouses' names and years only, never addresses or exact dates. `NAMES` at the top of the script can leave out people starred ★ (`"past"`) or all names (`"none"`).
- `articles/<slug>/index.html`: each article as a plain page, plus `articles/<slug>/en/` and `articles/<slug>/mr/` for its English and Marathi versions, linked to each other with `hreflang` so Google shows each reader the right language. The author line comes from `author_en` / `author_mr` in `source/articles/index.json`.
- `sitemap.xml` and `robots.txt` (which keeps `source/` and `tools/` out of search results).
- In `index.html`, `tree.html`, `map.html`, `articles.html` and `gallery.html`: the block between `<!-- seo:` and `<!-- /seo -->` (canonical URL, share card, structured data). Edit the page's `<title>` and `<meta name="description">` by hand; the build copies them into the block. Don't edit inside the block.

Images in articles that have no caption get their alt text from `source/articles/alt.json`. The share image is `assets/og-image.jpg` (1200×630).

After the first deploy, add `https://www.gokhale.com/` in [Google Search Console](https://search.google.com/search-console) and [Bing Webmaster Tools](https://www.bing.com/webmasters) and submit `sitemap.xml`.

## Adding a घराणे

Create `source/gharane/<number>/data.json` in this shape (see `source/gharane/48/data.json` for a full example):

```json
{
  "meta": {
    "number": "48", "number_mr": "४८", "village_mr": "आजगाव", "village_en": "Ajgaon",
    "region": "वेंगुर्ले, सिंधुदुर्ग", "source": "Gokhale Kulavruttanta (1978), pages 623–636",
    "branches": ["शाखा १ कृष्णभट"], "kuldev": ["..."], "kuldevi": ["..."], "places": ["..."],
    "intro": ["Paragraph about the village and family history"],
    "vanshavali": [{"id": "1", "label_mr": "वंशावळ १", "label_en": "Krishnabhat → Narayan"}]
  },
  "people": [
    {"id": "root", "parent": null, "name_mr": "...", "gen": 0, "gender": "X", "children": ["kb"]},
    {"id": "kb", "parent": "root", "name_mr": "कृष्णभट", "name_en": "Krishnabhat", "gen": 1,
     "gender": "M", "vanshaval": "1", "children": ["..."]}
  ]
}
```

Person fields: `id`, `parent`, `children`, `name_mr`, `name_en`, `alias_mr`, `alias_en`, `full_name_mr`, `full_name_en`, `gen`, `gender` (`M`, `F`, `X` for the root, or `REF` for an adoption cross-reference with `ref`), `vanshaval`, `living` (★ in the book), `born`, `died`, `died_age`, `age`, `education`, `occupation`, `address`, `residence`, `husband`, `spouses` (each with `name_mr`, `alias_mr`, `parent_or_maiden`, `living`, `age`, `education`, `note`), `birth_order`, `adopted`, `bio_parent`, `customs`, `notes` (list), `uncertain` (list of readings to check), `page`, `photo`, `spouse_photo`, `spouse_photo_caption`.

`photos` is a list of `{"src": "photos/<file>.jpg", "caption": "..."}`; put the image files in `source/gharane/<number>/photos/`.

## Spouses, in-laws and the ancestor chart

The build turns every wife, husband and in-law named in the book into a person of their own, so the viewer can link them and walk up any line:

- Each entry in `spouses` becomes a record `<id>~s1`, `<id>~s2`, … (`kind: "spouse"`), linked back with `spouse_of`.
- A daughter's `husband` becomes `<id>~h` (`kind: "husband"`).
- When a spouse's `parent_or_maiden` starts with `father `, her father becomes `<id>~sN~f` (`kind: "inlaw"`).
- Because Marathi names carry the father's first name in the middle, the build also adds that person's father (`…~f~f`) and marks him `derived: true`.
- Each member gets `father_id`, and `mother_id` when the mother can be told apart. When a man had more than one wife, the build matches the child's first name against "mother of …" in the wife's `note`.

The viewer's "Show ancestors" button draws a bottom-up chart from `father_id` and `mother_id`, so a person's mother's and grandmothers' families appear above them. In-law records are only as complete as the book. Usually that means a father's name and village.

## Place on chart (1978)

Each drawn वंशावळ in the book prints a town under its last generation, showing where that branch lived when the book was compiled. These are stored per family in `source/gharane/<n>/tree_places.json` (`{"person id": "place"}`), attached to the last-generation people in that column. Where two places are stacked under one column, both are kept as "A / B". `build_site.py` adds `tree_place` (and a transliterated `tree_place_en`) to each person, and the viewer shows it under the name and as "Place on chart (1978)" in the details panel. It is kept separate from "Lived in", which comes from the text.

## Map (map.html)

`tools/build_map.py` runs at the end of `build_site.py` and writes `data/map.json`. For each family member it estimates a birth year (from the book where it can, otherwise about 30 years after the father and before the children), a death year (the book's, or alive to 1978 if starred, or about 62 years), and a place: the 1978 chart place, else the address, else "lived in", else a "came to …" note, else the father's place, and the घराणे's home village for founders. People are shown at their father's place until about age 20.

To place a new name, add a row (or an alias) to `source/map/places.tsv` and rebuild. `source/map/unresolved.tsv` lists every place name the build could not place, most frequent first. Rows marked `l` in the `conf` column are best guesses still to be confirmed; the map draws them with a dashed circle. New families need a line in `source/map/families.tsv`.

## Language: Marathi, English or mixed

Every page has a switch in the top bar: **मिश्र · Mixed** (the default, Marathi and English side by side), **English** and **मराठी**. The choice is saved in the browser (`localStorage` key `siteLang`) and applies to the whole site. `assets/lang.js` does the work; load it in `<head>` before anything else draws.

- Mark text with the modes it shows in: `<span data-sl="mixed mr" lang="mr">लेख</span><span data-sl="mixed"> · </span><span data-sl="mixed en">Articles</span>`. Anything without `data-sl` shows in every mode.
- Attributes (`placeholder`, `title`, `aria-label`, `alt`, and `text` for `<option>`): list them in `data-sl-attr` and give `data-sl-en-<attr>` and `data-sl-mr-<attr>`. The attribute as written is the mixed value.
- In scripts: `SL.lang`, `SL.set(mode)`, `SL.on(fn)` (re-render when the mode changes), `SL.t(mr, en)`, `SL.n(number)` (Marathi digits in Marathi mode).
- An article or a family history can still be switched on its own (`SL.local(key)` / `SL.setLocal(key, mode)`); changing the site-wide switch clears those.
- Static article pages have an English and a Marathi address; the switch moves to the matching one through their `hreflang` links.
- Generated pages (`families/`, `places/`) get their text in all three modes from `tools/build_seo.py` (`bi()`, `tr()`); edit the template there, not the output.
- Form answers (join, correction, feedback) are saved with the same values in every mode: each `<option>` has a fixed `value`.

### Translating person details

`tools/details_i18n.py` runs inside `build_site.py` and adds translations beside each person's education, occupation, residence and notes (`education_mr`, `occupation_en`, `notes_mr`, `notes_en` and so on). The viewer shows them with a small "अनुवादित · translated" mark. It looks, in order, at:

1. `source/translations/people/<n>.json`: hand-checked translations for घराणे `<n>`, `{"person id": {"occupation_mr": "...", "notes_mr": ["..."]}}`. These always win.
2. `source/translations/glossary.json`: exact values used across many people (for example a degree or a job title), and note lines.
3. Rules in the script: degrees and common job words for education and occupation, and the place gazetteer `source/map/places.tsv` for residence.
4. `source/translations/machine/<field>_<lang>.json`: machine translations of everything the three above leave out, made by `python3 tools/machine_translate.py` (run it after a build; it only adds values that are new). These are not checked by hand. To correct one, add the right translation to the glossary or to `people/<n>.json`, which win; don't edit the machine files.

The build prints how many fields it filled. After adding people, run the build, then `tools/machine_translate.py`, then the build again. To improve quality, add common values to the glossary, or check a whole घराणे by hand into `people/<n>.json` (घराणे 48 is done).
