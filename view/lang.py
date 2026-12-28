"""Language is chosen before the UI label tables are built."""
import argparse
import os

_options=argparse.ArgumentParser(add_help=False,allow_abbrev=False)
_options.add_argument('--lang',choices=['en','de'],default=os.environ.get('D2R_LANG','en'))
GERMAN=_options.parse_known_args()[0].lang=='de'


def tr(de,en):
    return de if GERMAN else en
