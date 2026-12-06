# www.belleshenoy.in

Personal academic website of Belle Damodara Shenoy.

- `template.html` - page layout and text
- `build.py` - builds `index.html` from OpenAlex data (`python build.py --refresh` to fetch new publications)
- `data/extra-publications.json` - publications without a DOI that OpenAlex misses
- A GitHub Action refreshes the publication list every Monday.
