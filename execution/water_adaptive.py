"""Collect fresh scenes for the frozen threshold comparison."""
import argparse
import hashlib
import json
from pathlib import Path

import water_seasons as seasons

OUT = seasons.guide.DOCS/'water-adaptive'
SITES = [
    ('Lake Ontario, Canada',43.64,-79.37),
    ('Lake Garda, Italy',45.47,10.61),
    ('Lake Atitlán, Guatemala',14.74,-91.16),
    ('Lake Llanquihue, Chile',-41.31,-72.97),
    ('Lake Tana, Ethiopia',11.62,37.385),
    ('Lake Kivu, Rwanda',-1.71,29.25),
    ('Lake Qarun, Egypt',29.47,30.64),
    ('Lake Pichola, India',24.57,73.68),
    ('Lake Toba, Indonesia',2.66,98.93),
    ('Lake Macquarie, Australia',-33.04,151.62),
]
ROSTER = seasons.roster(SITES)


def plan():
    return hashlib.sha256((OUT/'protocol.md').read_bytes() +
                          json.dumps([ROSTER,seasons.WINDOWS]).encode()).hexdigest()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--cache', type=Path, required=True)
    seasons.acquire(parser.parse_args().cache, SITES, plan())
