## Publication Sync

You can check InspireHEP for new publications with:

```bash
python3 scripts/sync_publications.py
```

This performs a dry run and prints missing arXiv entries that are not yet in `_publications/`.

To create new markdown files automatically:

```bash
python3 scripts/sync_publications.py --write
```

The script:

- fetches publications from the InspireHEP author record `1712090`
- compares them against local `_publications/*.md` files by `arXiv`
- creates new numbered markdown files only for missing entries

Recommended workflow:

1. Run the dry check.
2. If the output looks correct, run with `--write`.
3. Review the new files in `_publications/`.
4. Run your Jekyll build/preview.
5. Commit and push.

## Home Page Photos

The portrait on the home page is a slideshow built from `img/photos/`. To add a
picture, drop the file in and commit — there is no HTML to edit:

```text
img/photos/01-portrait.jpg     (already there)
img/photos/02-anything.jpg     (new slide)
```

- Order is the filename sorted as text, so keep the number zero-padded: `01`, `02`, ... `10`.
- `.jpg`, `.png` and `.webp` all work.
- Photos are cropped to a 2:3 portrait frame; a portrait shot fills it best.
- One photo means no dots and no rotation. Two or more adds dot navigation.
- Slides advance every 5 s, pause on hover/focus, and stay still when the
  visitor has `prefers-reduced-motion` set.
