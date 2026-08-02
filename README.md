# Kaiyu Yang — personal site preview

Static, dependency-free GitHub Pages preview for the research-institution profile.
The preview is intentionally separate from the production repository and carries
`noindex, nofollow` metadata. Production analytics are not included.

## Content model

- `data/publications.json` is the canonical structured publication source.
- `scripts/build_site.py` renders `index.html` and `archive.html` as semantic HTML.
- `index.html` contains the current research overview and six featured systems.
- `archive.html` contains the complete research record, timeline, and advisor history.
- `data/production_publication_urls.json` records the public URLs migrated from the
  production site; `data/url_redirects.json` records repaired legacy links.

The generated HTML is committed so GitHub Pages does not need Python or a client-side
rendering framework.

## Build and verify

```sh
python3 scripts/build_site.py
python3 scripts/check_site.py
python3 scripts/check_external_links.py
```

`check_site.py` verifies publication counts, featured entries, local assets, legacy
fragments, preview guards, favicon references, semantic headings, image alternatives,
typography constraints, and the production URL migration manifest. The external-link
check is network-dependent and treats timeouts as transient rather than deleting
historical references.

`scripts/import_publications.py` is a migration utility for rebuilding the structured
source from the former production homepage; normal content edits should be made in
`data/publications.json` and rendered with `build_site.py`.

## CV files

The public PDFs in `data/` remain unchanged in this design iteration:

- `Kaiyu_Yang_Resume.pdf`
- `Kaiyu_Yang_Academic_CV.pdf`
- `CV___Kaiyu_Yang.pdf` (compatibility alias)
