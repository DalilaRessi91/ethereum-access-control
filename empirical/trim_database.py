"""Write a reduced copy of the analysis database containing only what export_aggregates.py reads:
the study used in the paper (ast_direct_runs, ast_direct_files) and the per-file replay of the workshop
regex (ast_files_v2: path, sha256, status, regex).
Usage: python3 empirical/trim_database.py full.sqlite reduced.sqlite"""
import os, sqlite3, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from export_aggregates import DIRECT_STUDY, REGEX_EXTRACTOR

src, dst = sys.argv[1], sys.argv[2]
out = sqlite3.connect(f'file:{dst}', uri=True)
out.execute(f"attach database 'file:{src}?mode=ro' as src")
out.executescript(f"""
create table ast_direct_runs as select * from src.ast_direct_runs where study = '{DIRECT_STUDY}';
create table ast_direct_files as select * from src.ast_direct_files where study = '{DIRECT_STUDY}';
create table ast_files_v2 as select cohort, path, sha256, status, regex,
  '{{"extractor_sha256": "{REGEX_EXTRACTOR}"}}' as setup
  from src.ast_files_v2 where cohort = 'Zellic' and setup like '{{"extractor_sha256": "{REGEX_EXTRACTOR}"%';
""")
out.commit(); out.execute('detach database src'); out.execute('vacuum'); out.close()
print('written', dst)
