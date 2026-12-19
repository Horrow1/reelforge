# Contributing to ReelForge

Thanks for helping! ReelForge is a free, local, open-source story-to-video app. Contributions of every size are welcome: bug reports, translations, new styles, scenes, voices and docs.

## Ground rules

- **Free and local first.** Every feature must work without paid services. Paid or online AI is only ever optional.
- **Licenses matter.** Only add code, models, fonts, sounds or images that allow free commercial use (MIT, Apache-2.0, BSD, OFL, CC0, CC-BY). Name the source and license in your pull request. No "non-commercial" models.
- **Works on Windows, macOS and Linux.** Use `os.path` / `path.join`, write text files as UTF-8, and don't call shell-only tools.
- **Be honest in the UI and docs.** Don't promise quality or features the code doesn't deliver.

## Set up for development

```bash
./install.sh            # Windows: install.bat
./start.sh --no-browser # Windows: start.bat
python -m unittest discover -s tests   # fast tests, no models needed
.venv/bin/python tests/smoke.py        # renders two short videos end to end
```

## Where things live

| Want to… | Edit |
|---|---|
| Change the UI | `app/index.html` (one file, no build step) |
| Add an API endpoint or setting | `app/server.py` |
| Improve the free director (keywords, scene choice) | `director_free.py` |
| Improve the AI director prompt | `planner.py`, `director_rules.json` |
| Add a style | `templates.json` + a theme in `engine/main.js`, then run `.venv/bin/python tools/make_previews.py <id>` for its card preview |
| Add or change a scene type | `engine/scenes.js` (+ schema in `planner.py`) |
| Add a language or voice | `languages.json` (+ UI text in `app/index.html` for interface languages) |
| Music and sound effects | `build.py` (all generated in code) |

## Adding an interface language

Copy the `hi:` block in the `T` object of `app/index.html`, translate the values, and add the language to the `#uiLang` menu. Right-to-left languages also need `dir="rtl"` handling in `applyUI()`.

## Pull requests

1. Fork, then branch from `main`.
2. Keep changes focused, and run the unit tests and the smoke test.
3. For visual changes, attach a screenshot or a short clip.
4. Describe what changed and why, and any new third-party files with their licenses.

CI runs the tests and renders a real video on Windows, macOS and Linux for every pull request.

By contributing you agree your work is released under the MIT license.
