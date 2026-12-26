# Sampling record

Study: `a8827e47de2976839549f8a5b9cb1b22130bebfff38928bfca9e5265013f416f`
B4 study: `a8827e47de2976839549f8a5b9cb1b22130bebfff38928bfca9e5265013f416f`
Seed: `20261219`

No entry in either phase, else incomplete on any observed pair, else runtime G/M/U. Constructor-only sites without a frontier are ineligible.

Seeded BLAKE2b ranks; lowest ranks from up to 160 candidates per stratum × mode × category, max two per source in each pool. Fill rare categories first, then fill strata with mode balance. Final order is a separately seeded shuffle. The category and file quotas make this a constrained draw, not a simple random sample.

One recovered witness per pair and distinct mask. The key retains every persisted pair for the sampled sites, but does not enumerate equivalent or cyclic paths.

| Stratum | Typed population | Typed drawn | File population | File drawn | Total population | Total drawn |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| guarded_only | 282671 | 13 | 993765 | 12 | 1276436 | 25 |
| mixed | 33325 | 12 | 243439 | 13 | 276764 | 25 |
| without_only | 101796 | 14 | 542333 | 11 | 644129 | 25 |
| no_observed_entry | 19827 | 6 | 157108 | 9 | 176935 | 15 |
| incomplete_coverage | 102463 | 5 | 688905 | 5 | 791368 | 10 |

## SQLite inputs

Study query

```sql
SELECT status, configuration, summary FROM ast_direct_runs WHERE study=?
```

Population query

```sql
SELECT path, mode, status, sha256, evidence FROM ast_direct_files
               WHERE study=? ORDER BY path
```

Parameters: `["a8827e47de2976839549f8a5b9cb1b22130bebfff38928bfca9e5265013f416f"]`
