# Translating

All text is in one file per language: `custom_components/xiaomi_s400/translations/<lang>.json`. English (`en.json`) is the source. Anything not translated is shown in English, so a partial translation is fine.

## Contributing

Translate on [Hosted Weblate](https://hosted.weblate.org/engage/xiaomi-s400/), in the browser: pick a language, or start a new one. Weblate opens a pull request here with the changes.

- Keep `{placeholders}` exactly as they are; you can move them within the sentence.
- Please don't open pull requests that edit languages other than English. They conflict with Weblate's own.

## Maintainers

- Edit English in `en.json` with a normal commit. A GitHub webhook tells Weblate to pull it.
- `tests/test_translations.py` checks placeholders, empty strings, stray spaces, HTML and web addresses.
