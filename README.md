# PocketPi App Store starter repository

1. Create a public GitHub repository (for example, `pocketpi-apps`) with branch `main`.
2. Extract this starter archive and upload the **contents** into the root of the repository. The `catalog.json` file must be at the root, alongside `packages` and `screenshots`.
3. In PocketPi 3.0 Alpha 5, open App Store → Repo, enter `YOUR_GITHUB_USERNAME/pocketpi-apps`, and tap Save.
4. Tap Refresh to check the catalog, then select an app to install/update or preview it.

No GitHub access token is required for a public repository. Only the configured public HTTPS raw repository is accessed. Packages are JSON data for supported native app types, not executable scripts. Every download is checked for size and SHA-256 digest against the catalog.

## Updating an app
Create a new package with the next integer version, e.g. `packages/dictionary-v3.ppapp`. The JSON id and version must match the filename. Run `python3 build_catalog.py` and commit the package and regenerated `catalog.json` together. The script selects the highest version of each supported app. Keep screenshot files in `screenshots` and regenerate the catalog after changing them.

The launcher currently supports Converter (conversion definitions), Dictionary (word/definition pairs) Tasks (task UI), and Doc Reader (PDF and text files). Adding a new app engine or executable code needs a future launcher update. Repository checksums verify integrity, not independent publisher identity; only configure repositories you trust. Use GitHub account security and review changes before committing.

## Document Reader
Install the updated firmware and run `sudo apt install poppler-utils` on Debian for PDF support. Copy files into `~/Documents` or `~/Downloads`. Install Doc Reader from the App Store. PDF files up to 50 MiB and plain text files up to 1 MiB are supported.
