# tvrename

A command-line tool to rename and organize TV series files automatically using data from The Movie Database (TMDb).

## Description

`tvrename` is a command-line tool designed to simplify the process of renaming and organizing your TV series files. It fetches episode information from The Movie Database (TMDb) and uses that data to rename your files according to a consistent and customizable format. This makes it easier to manage your media library and keep your files organized.

## Features

*   **Automatic Renaming:**  Renames TV series files based on data from TMDb.
*   **Customizable Formats:**  Supports custom naming formats using placeholders for series name, season number, episode number, episode title, etc.
*   **Wildcard Input:** Accepts wildcard patterns to process multiple files at once (e.g., `*mkv`, `*.ass`).
*   **TMDb ID or Series Title:**  Can identify series using either the TMDb ID or the series title.
*   **Dry-Run Mode:**  Allows you to preview the changes before actually renaming files.
*   **Copy or Rename:**  Supports both renaming and copying files to a new location.
*   **Episode Shift:**  Handles cases where local episode numbering differs from TMDb, via a `.config` file with an `episode_shift` setting or a one-off `--shift` on the command line.
*   **Subtitle Language Tags:**  Keeps the language tag in front of a subtitle extension (`.eng.srt`, `.chs&jpn.ass`, `.cht&jpn.ass`, `.zh-Hant.srt`), so the different subtitle variants of one episode are kept side by side instead of overwriting each other.
*   **First-Run Key Setup:**  `tvrename --add-key` stores your own TMDb key in your user profile (mode `600`), verifying it against TMDb before saving, so no administrator rights are needed.
*   **Configuration File:**  Supports a `.config` file for specifying an episode shift.
*   **Colorized Output:** Provides informative and visually appealing output using `colorama`.

## Installation

1.  **Clone the repository:**

    ```
    git clone https://github.com/AngusLearn/tvrename-package.git
    cd tvrename-package
    ```


2.  **Create a virtual environment (recommended):**

    ```
    python3 -m venv .venv
    source .venv/bin/activate  # On Linux/macOS
    .venv\Scripts\activate  # On Windows
    ```

3.  **Install the package and dependencies:**

    ```
    pip install -e .
    ```

4.  **Register an account and obtain a TMDb API Key:**

    *   This script requires an API key from [The Movie Database (TMDb)](https://www.themoviedb.org/).
    *   **Why?** The API key allows the script to fetch series and episode information automatically.
    *   **How to get an API key:**
        1.  Go to [https://www.themoviedb.org/](https://www.themoviedb.org/) and click "Join TMDb" to create a free account.
        2.  After creating your account, log in and navigate to your account settings (usually by clicking your profile picture).
        3.  Look for a section called "API" or "Request an API Key".
        4.  Fill out the required information to request an API key.  You may need to provide a brief description of how you plan to use the API.
        5.  Once your request is approved, you will receive your API key.
    *   **Keep your API key safe!**  Treat it like a password and don't share it publicly.
    

5.  **Add your TMDb API key:**

    The easiest way is the built-in helper. It asks for your key (without echoing it), checks it against TMDb, and saves it to a file only your account can read — no administrator rights needed:

    ```bash
    tvrename --add-key
    ```

    You can also pass the key directly if you prefer (beware: it then appears in your shell history):

    ```bash
    tvrename --add-key YOUR_TMDB_API_KEY
    ```

    Both the **API Key (v3 auth)** and the **API Read Access Token (v4 API)** work; the tool detects which one you pasted and sends it the correct way. Nothing is written unless TMDb accepts the key, and running `--add-key` again replaces the stored key after asking first.

    **Manual alternative:** create a `.env` file containing one line and place it where the tool looks (see the lookup order below):

    ```plaintext
    API_KEY=YOUR_TMDB_API_KEY
    ```

    **Where the key is read from**, in order — the first one that exists wins:

    1.  the `API_KEY` environment variable;
    2.  `DOTENV_PATH`, if you set it;
    3.  `~/.config/tvrename/.env` on Linux/macOS (`%APPDATA%\tvrename\.env` on Windows) — what `--add-key` writes;
    4.  the legacy system-wide `/etc/tvrename/.env` (`C:\tvrename\.env`), still supported for shared machines.

    **Other ways to set it:**

    - **Windows**: Set environment variable through System Properties:
      1. Open System Properties (Windows key + Break)
      2. Click "Environment Variables"
      3. Under "User variables", click "New"
      4. Variable name: `API_KEY`
      5. Variable value: Your TMDb API key
    
    - **Linux/macOS**: Set in shell:
      ```bash
      export API_KEY=your_tmdb_api_key
      ```

## Usage

tvrename [options]

**Options:**

*   `--add-key [API_KEY]`: Store your TMDb API key or v4 read access token and exit. Without a value the key is prompted for without echoing.
*   `--q SERIES_TITLE_OR_TMDB_ID`: TMDb ID or series title to search for.
*   `--input INPUT`: Path to the input directory or file (supports wildcards). Accepts multiple patterns (e.g. `"*mkv" "*.ass"`). Defaults to the current directory.
*   `--format FORMAT`: Custom format for renaming files.  Supports placeholders like `{n}` (series name), `{t}` (episode title), `{s00e00}` (season and episode number), and `{e}` (zero-padded episode number).  Also supports `.take(length)` for truncation.
*   `--lang LANG`: Language for TMDb data (default: `ja-JP`).
*   `--shift N`: Override the episode shift from `.config` for this run. Wins over any `.config` file; see [Configuration File](#configuration-file).
*   `--season SEASON`: Process only a specific season (default: all).
*   `--output OUTPUT`: Output directory for renamed files.
*   `--action {dry-run,rename,copy,hardlink}`: Action to perform (default: `dry-run`).
*   `-r`, `--recursive`: Process files recursively in the input directory.
*   `--rename-hardlink`: When using hardlink, rename the destination file if it has the same inode but a different name. Use only with `--action hardlink`.
*   `--title-match`: Use fuzzy matching for episode titles using `pykakasi` and `rapidfuzz`.
*   `--help`: Show this help message and exit.

**Examples:**

*   **Dry-run rename of all `.mkv` files in the current directory:**

    ```bash
    # Linux/macOS
    tvrename --input "*.mkv" --q "My Series" --action dry-run
    
    # Windows
    tvrename --input "*.mkv" --q "My Series" --action dry-run
    ```

*   **Rename all `.mkv` and `.ass` files in the "episodes" directory:**

    ```bash
    # Linux/macOS
    tvrename --input "episodes/*mkv" "episodes/*.ass" --q 12345 --output "/output" --action copy
    
    # Windows
    tvrename --input "episodes\*mkv" "episodes\*.ass" --q 12345 --output "D:\output" --action copy
    ```

*   **Rename files in the current directory using a custom format:**

    ```
    tvrename --q "My Series" --format "{n} - {s00e00} - {t.take(30)}" --action rename
    ```

    (This example truncates the episode title to 30 characters.)

*   **Rename files in the current directory, automatically determining the series based on the folder name (e.g. "Series Name [tmdbid-12345]"):**

    ```
    tvrename --action rename
    ```

## Configuration File

You can use a `.config` file in the input directory to specify an episode shift. This is useful if your local episode numbering is different from TMDb. The `.config` file should have the following format:

.config
```
[ShiftConfig]
episode_shift = 1
```


This example sets the episode shift to 1, meaning that the script will subtract 1 from the TMDb episode number to determine the local episode number.

### Choosing the shift

The shift is resolved in this order, and the run always prints which one was used:

| # | Source | Example |
|---|---|---|
| 1 | `--shift` (wins, and is meant as a one-off) | `tvrename --shift 0` |
| 2 | `episode_shift` in the `.config` file | `episode_shift = 1` |
| 3 | Default, when neither is given | `0` |

`--shift 0` is an explicit override, not "unset" — it cancels a shift that the `.config` file asks for, which is the usual way to handle one episode that is numbered the normal way. Negative values work (`--shift=-1`), and `--shift` is read even when the `.config` file is missing or broken.

A `.config` file that exists but cannot be used (no `[ShiftConfig]` header, a non-integer value, unreadable permissions) stops the run with an error instead of quietly falling back to `0`, because a wrong shift renames every episode to the wrong number. Pass `--shift` to proceed without fixing the file.

## Subtitle Files

Files with a subtitle extension (`.ass`, `.srt`, `.ssa`, `.sub`, `.vtt`, `.smi`, `.lrc`, `.txt`) keep the language tag that sits right before the extension, so a release that ships more than one subtitle for the same episode lands as separate files instead of overwriting itself:

```
[Group][Series][43][1080p].chs&jpn.ass  ->  Series - S01E43 - Episode Title.chs&jpn.ass
[Group][Series][43][1080p].cht&jpn.ass  ->  Series - S01E43 - Episode Title.cht&jpn.ass
```

A tag is a dot-separated word made of letters, digits, `_`, `-`, and `&`/`+` separators (`.cht`, `.zh-Hant`, `.chs&jpn`). Bracketed or spaced parts of the release name are not treated as tags, so `[Group][Series][43][1080p].ass` is simply renamed to `Series - S01E43 - Episode Title.ass`.

## How Files Are Recognised

`tvrename` reads the episode marker out of the file name instead of looking for one fixed layout. It collects every number presented as an episode marker and keeps the strongest one:

| Marker | Examples |
|---|---|
| Season and episode | `S01E01`, `s1e1`, `S01 ep 03`, `[S01E01v2]` |
| `NxEE` | `1x07`, `2x03` |
| Episode words | `Ep01`, `Episode 05`, `EP.03`, `[E02]`, `#05`, `No.12` |
| CJK counters | `第3话`, `第12話`, `第2巻`, `第01夜` |
| A delimited bare number | `[01]`, `(07)`, `- 03 -`, `_12_`, `.05.` |

*   **Re-download tags are ignored:** `v2`, `_v2` and `ver.10` after the number never change which episode is matched.
*   **Technical tags are not episodes:** resolutions (`1080p`, `2160p`), codecs (`x264`, `HEVC`), colour depth (`10bit`), audio (`5.1`, `DTS-HD`, `AAC`), file sizes (`700MB`), years and dates (`(2019)`, `2024-01-13`, `24.01.13`) and CRC hashes (`[7422A61D]`) are blanked out before the name is read. A number glued to a letter is always read as a tag, never an episode.
*   **A release group's number is not an episode:** in `[Chihaya-08] Show - 03`, the `08` belongs to the group's tag and the `03` is the episode. Digits hanging off a word inside brackets are treated as part of that tag, unless the bracket spells a season (`[S01-01]`).
*   **Fractional numbering stays with its episode:** `Ep01.5` is episode 1, not episode 5.
*   **A run of episodes is named by its first one:** `01-03`, `01 - 03` and `S01E01-03` all name the file after episode 1, joined with the titles of the run.
*   **Specials must announce themselves:** a marker without a season counts as the main season; season 0 only matches when the name says `S00`, `SP01` or `Special`.
*   **Ties go to the lowest season,** so an unqualified `Ep03` means `S01E03`.
*   Anything that still matches nothing is listed at the end and left untouched — `--action dry-run` (the default) shows the plan before anything moves.

The conventions above are covered by tests:

```bash
pip install -e ".[dev]"
pytest
```

## Platform-Specific Notes

### Windows
- Use backslashes (`\`) in file paths or forward slashes (`/`)
- Per-user key file (written by `--add-key`): `%APPDATA%\tvrename\.env`
- Legacy system-wide key file, still read: `C:\tvrename\.env`
- Use quotes around wildcard patterns: `"*.mkv"`
- UNC paths are supported for network locations

### Linux/macOS
- Use forward slashes (`/`) in file paths
- Per-user key file (written by `--add-key`): `~/.config/tvrename/.env`, or `$XDG_CONFIG_HOME/tvrename/.env` when set
- Legacy system-wide key file, still read: `/etc/tvrename/.env`
- Use quotes around wildcard patterns: `"*.mkv"`
- Shell expansion is supported

## Contributing

Contributions are welcome! If you'd like to contribute to `tvrename`, please follow these steps:

1.  Fork the repository.
2.  Create a new branch for your feature or bug fix.
3.  Make your changes.
4.  Test your changes thoroughly.
5.  Submit a pull request.

## Data Source

This script uses the TMDb API to retrieve TV series and episode information. For more information about TMDb, please visit [https://www.themoviedb.org/](https://www.themoviedb.org/).

## License

This project is licensed under the [MIT License](LICENSE).  See the `LICENSE` file for details.