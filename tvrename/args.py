# tvrename/args.py
import argparse

def parse_arguments():
    """Parses command-line arguments."""
    parser = argparse.ArgumentParser(description="Rename and organize series files.")
    parser.add_argument(
        "--add-key",
        nargs="?",
        const="",
        default=None,
        metavar="API_KEY",
        help="Store your TMDb API key or v4 read access token and exit. Without a "
             "value the key is prompted for without echoing. Get one at "
             "https://www.themoviedb.org/settings/api",
    )
    parser.add_argument("--q", help="TMDb ID or series title to search for.")
    parser.add_argument("--input", nargs='+', help="Path to the input directory or file (supports wildcards). Accepts multiple patterns.", default=["."])
    parser.add_argument("--format", help="Custom format for renaming files. Use placeholders like {n} for series, {t} for title, and {s00e00} for season and episode. (e.g. {t} - {s00e00} - {e})")
    parser.add_argument("--lang", default="ja-JP", help="Language for TMDb data in ISO 639-1 format (default: ja-JP).")
    parser.add_argument("--shift", type=int, metavar="N",
                        help="Override the episode shift from .config (N is subtracted from the "
                             "TMDb episode number to get your local number). Wins over any "
                             ".config file, which is only read when this is omitted.")
    parser.add_argument("--season", type=int, help="Process only a specific season (default: all).")
    parser.add_argument("--output", help="Output directory for renamed files.")
    parser.add_argument("--action", choices=["dry-run", "rename", "copy", "hardlink"], default="dry-run", help="Action to perform (default: dry-run).")
    parser.add_argument("-r", "--recursive", action="store_true", help="Process files recursively in the input directory.")
    parser.add_argument("--rename-hardlink", action="store_true", help="When using hardlink, rename the destination file if it has the same inode but a different name. Use only with --action hardlink.")
    parser.add_argument("--title-match", action="store_true", help="Use fuzzy matching for episode titles using pykakasi and rapidfuzz.")
    return parser.parse_args()

