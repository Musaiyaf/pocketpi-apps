# PocketPi App Store — Runtime 1

PocketPi 3.0 Alpha 6 introduces independent app packages. The built-in repository remains `Musaiyaf/pocketpi-apps`.

## Publish

1. Extract the archive. Merge its contents into the root of your public GitHub repository on the `main` branch. Keep any custom apps you already published.
2. Keep `catalog.json` at the root, with `packages/` and `screenshots/` beside it.
3. On PocketPi Alpha 6, open App Store and tap Refresh. Use the page arrows to see all six apps. Install Pocket Counter or Quick Quiz.
4. To publish another app or update one, add its package in `packages/`, run `python3 build_catalog.py`, and commit your package and regenerated catalog together. Screenshots are optional; put them in `screenshots/<id>.png` before regenerating.

The catalog selects the highest version of each app ID; up to 32 entries. Package size and SHA-256 are checked before installation. Hashes detect mismatched content, not publisher authenticity: use a trusted repository.

## Write an independent app

Use a unique lowercase ID (letters, numbers and hyphens, 2–31 characters, beginning with a letter). Package filename: `<id>-v<version>.ppapp`. The JSON object must contain exactly `id`, `version` (positive integer), `kind` (runtime1), `name` (1–32 chars), `description` (up to 180 chars), and `script` (up to 16 KiB). See `packages/pocket-counter-v1.ppapp` and `packages/quick-quiz-v1.ppapp` for complete working examples.

The script is a limited Python-like language, not ordinary executable Python. Define one function:

```python
def app(state,event):
    n = get(state,"count",0)
    if get(event,"id","") == "increment":
        n = n + 1
    return {"title":"My Counter","text":["Count: "+str(n)],"buttons":[{"id":"increment","label":"+1"}],"state":{"count":n}}
```

The firmware calls it for `{"type":"start"}`, `{"type":"button","id":"..."}`, or `{"type":"input","value":"..."}`. Return a JSON-like screen with title, text (up to 30 lines of 300 characters), buttons (up to 8, each with id and label), state (a dictionary, up to 16 KB), and optionally `"input":{"label":"Name","value":""}` to enable the touchscreen keyboard. State is automatically saved separately for each app and survives restarts. Increasing the package version preserves state.

Supported: literals, variable assignments, list/dictionary indexing, arithmetic, comparisons, conditional expressions, if/else, bounded for loops, and functions get, range, len, str, int, float, round, min, max, sum, abs, bool. No imports, attributes, arbitrary Python calls, filesystem access, network access, hardware access, or shell commands. Each event runs with operation, memory, CPU and timeout limits in a separate worker. This is a restricted interpreter, not a general Linux security sandbox. New privileged capabilities require a firmware update.

## Existing apps

Converter, Dictionary, Tasks and Doc Reader keep their native engines and existing data. Alpha 5 cannot run Runtime 1 apps. For PDF support, install `poppler-utils` if needed. Doc Reader opens PDFs (up to 50 MiB) and supported text documents (up to 1 MiB) in `~/Documents` and `~/Downloads`.
