# Blind validation comparison

Study: `a8827e47de2976839549f8a5b9cb1b22130bebfff38928bfca9e5265013f416f`. All five hashes in `FROZEN.sha256` matched before release and comparison. The annotations are unchanged. This is the pre-adjudication comparison.

## Counts by comparison level

| Level | Matched elements | Annotator only | Analyzer only | Agreeing fields | Disagreeing fields on matched elements | Unevaluable fields |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| site | 100 | 0 | 0 | 527 | 18 | 0 |
| pair | 161 | 6 | 21 | 762 | 43 | 0 |
| guard | 53 | 9 | 10 | 105 | 0 | 1 |

`comparison.csv` contains 1502 field comparisons, including the unmatched rows. `adjudication.csv` contains all 107 differences, with cause and evidence blank.

The 168 frozen pair rows represent 167 distinct entry–site pairs. S090 has two rows with the same phase, contract and entry signature. Their alternatives were united for pair-level denominators. Pairs from both phases contribute to entry and pair metrics. Site metrics are phase-specific.

### Alignment rules and limits

- Entries are matched by phase, contract context, function and normalized parameter types. If the frozen entry omits part of its signature or contract name, a unique compatible entry may complete the key using the annotated source lines and context. In S049 and S059 the recorded override selects the derived context over the ERC20 base. Remaining ambiguous keys stay unmatched. The alignment log below makes these decisions inspectable.

- Guard matching uses location and, where needed, an identified enclosing modifier or helper. The key has one representative witness per pair and mask. Guard matches and differences in guard sets therefore compare the saved witnesses. An unmatched annotated guard may appear on an alternative with the same mask that the key does not preserve. The pair label itself uses the full set of observed masks.

- Per-guard tags are compared when the saved witness masks identify them uniquely under bitwise union. A blank agreement field marks an unevaluable tag comparison. Annotator-only guard rows include the two conditions recorded as non-candidates for context. They are excluded from the authorization-share denominator.

- Category D agreement compares the set of frozen category labels against the stored set. Evidence levels are compared separately where the annotation specifies a level. The broad is-operation flag is affirmative for 100 annotated sites. Category membership is the stricter definition used for operation precision D.

- Operation precision S is derived from the frozen narrative descriptions. For call-with-value, the narrative must document an Ether or BNB transfer for a confirmed match, and an explicitly zero-value call is a mismatch. Underdetermined descriptions are reported in the Unknown column. Its ratio is the share of all sampled sites in the category with a documented semantic match, so where Unknown is positive the ratio is a lower bound on the semantic match share. The interval describes documented matches in the sample. Authorization share also uses the frozen semantic annotations. The AC-relevance judgment (36/100) is a separate question about the purpose of the operation.

- Semantic gap compares annotations D and S for the same site and phase. A semantic site label is derived by combining the frozen S labels across that phase: authorized maps to G, unrestricted to U, both to M. A phase with zero annotated entries is no observed entry in both references. The field is independent of agreement with the analyzer.

- Wilson 95% intervals are descriptive. Because of category and file quotas and within-file dependence, these pooled results are sample summaries. They cannot be interpreted as weighted corpus estimates.

## Protocol measures

### TOTAL

| Measure | Scope | Numerator / N | % | Wilson 95% | Unknown |
| --- | --- | ---: | ---: | --- | ---: |
| operation_precision_D | all | 99 / 100 | 99.00 | 94.55–99.82 | 0 |
| operation_precision_S | burn | 5 / 5 | 100.00 | 56.55–100.00 | 0 |
| operation_precision_S | call_with_value_option | 7 / 19 | 36.84 | 19.15–58.96 | 11 |
| operation_precision_S | delegatecall | 1 / 1 | 100.00 | 20.65–100.00 | 0 |
| operation_precision_S | mint | 11 / 11 | 100.00 | 74.12–100.00 | 0 |
| operation_precision_S | ownership | 5 / 5 | 100.00 | 56.55–100.00 | 0 |
| operation_precision_S | pause | 3 / 3 | 100.00 | 43.85–100.00 | 0 |
| operation_precision_S | role_management_name_only | 4 / 4 | 100.00 | 51.01–100.00 | 0 |
| operation_precision_S | selfdestruct_name_only | 3 / 3 | 100.00 | 43.85–100.00 | 0 |
| operation_precision_S | state_write | 31 / 33 | 93.94 | 80.39–98.32 | 2 |
| operation_precision_S | transfer_or_send_name_only | 10 / 10 | 100.00 | 72.25–100.00 | 0 |
| operation_precision_S | unpause | 3 / 3 | 100.00 | 43.85–100.00 | 0 |
| operation_precision_S | upgrade | 3 / 3 | 100.00 | 43.85–100.00 | 0 |
| operation_precision_S | all | 86 / 100 | 86.00 | 77.86–91.47 | 13 |
| entry_recall_D | all | 161 / 167 | 96.41 | 92.38–98.34 | 0 |
| entry_precision_D | all | 161 / 182 | 88.46 | 83.00–92.33 | 0 |
| guard_agreement_D | all | 148 / 161 | 91.93 | 86.68–95.22 | 0 |
| site_label_agreement_D | runtime | 95 / 100 | 95.00 | 88.83–97.85 | 0 |
| site_label_agreement_D | constructor | 98 / 100 | 98.00 | 93.00–99.45 | 0 |
| authorization_share_S | all | 47 / 60 | 78.33 | 66.38–86.88 | 0 |
| semantic_gap | runtime | 8 / 100 | 8.00 | 4.11–15.00 | 0 |
| semantic_gap | constructor | 0 / 100 | 0.00 | 0.00–3.70 | 0 |

### guarded_only

| Measure | Scope | Numerator / N | % | Wilson 95% | Unknown |
| --- | --- | ---: | ---: | --- | ---: |
| operation_precision_D | all | 25 / 25 | 100.00 | 86.68–100.00 | 0 |
| operation_precision_S | call_with_value_option | 4 / 4 | 100.00 | 51.01–100.00 | 0 |
| operation_precision_S | mint | 2 / 2 | 100.00 | 34.24–100.00 | 0 |
| operation_precision_S | ownership | 2 / 2 | 100.00 | 34.24–100.00 | 0 |
| operation_precision_S | pause | 3 / 3 | 100.00 | 43.85–100.00 | 0 |
| operation_precision_S | role_management_name_only | 1 / 1 | 100.00 | 20.65–100.00 | 0 |
| operation_precision_S | selfdestruct_name_only | 3 / 3 | 100.00 | 43.85–100.00 | 0 |
| operation_precision_S | transfer_or_send_name_only | 4 / 4 | 100.00 | 51.01–100.00 | 0 |
| operation_precision_S | unpause | 3 / 3 | 100.00 | 43.85–100.00 | 0 |
| operation_precision_S | upgrade | 3 / 3 | 100.00 | 43.85–100.00 | 0 |
| operation_precision_S | all | 25 / 25 | 100.00 | 86.68–100.00 | 0 |
| entry_recall_D | all | 28 / 30 | 93.33 | 78.68–98.15 | 0 |
| entry_precision_D | all | 28 / 34 | 82.35 | 66.49–91.65 | 0 |
| guard_agreement_D | all | 28 / 28 | 100.00 | 87.94–100.00 | 0 |
| site_label_agreement_D | runtime | 25 / 25 | 100.00 | 86.68–100.00 | 0 |
| site_label_agreement_D | constructor | 25 / 25 | 100.00 | 86.68–100.00 | 0 |
| authorization_share_S | all | 24 / 25 | 96.00 | 80.46–99.29 | 0 |
| semantic_gap | runtime | 0 / 25 | 0.00 | 0.00–13.32 | 0 |
| semantic_gap | constructor | 0 / 25 | 0.00 | 0.00–13.32 | 0 |

### mixed

| Measure | Scope | Numerator / N | % | Wilson 95% | Unknown |
| --- | --- | ---: | ---: | --- | ---: |
| operation_precision_D | all | 24 / 25 | 96.00 | 80.46–99.29 | 0 |
| operation_precision_S | mint | 1 / 1 | 100.00 | 20.65–100.00 | 0 |
| operation_precision_S | state_write | 22 / 23 | 95.65 | 79.01–99.23 | 1 |
| operation_precision_S | transfer_or_send_name_only | 1 / 1 | 100.00 | 20.65–100.00 | 0 |
| operation_precision_S | all | 24 / 25 | 96.00 | 80.46–99.29 | 1 |
| entry_recall_D | all | 82 / 83 | 98.80 | 93.49–99.79 | 0 |
| entry_precision_D | all | 82 / 92 | 89.13 | 81.14–93.99 | 0 |
| guard_agreement_D | all | 72 / 82 | 87.80 | 78.99–93.24 | 0 |
| site_label_agreement_D | runtime | 23 / 25 | 92.00 | 75.03–97.78 | 0 |
| site_label_agreement_D | constructor | 25 / 25 | 100.00 | 86.68–100.00 | 0 |
| authorization_share_S | all | 19 / 29 | 65.52 | 47.35–80.06 | 0 |
| semantic_gap | runtime | 8 / 25 | 32.00 | 17.21–51.59 | 0 |
| semantic_gap | constructor | 0 / 25 | 0.00 | 0.00–13.32 | 0 |

### without_only

| Measure | Scope | Numerator / N | % | Wilson 95% | Unknown |
| --- | --- | ---: | ---: | --- | ---: |
| operation_precision_D | all | 25 / 25 | 100.00 | 86.68–100.00 | 0 |
| operation_precision_S | burn | 2 / 2 | 100.00 | 34.24–100.00 | 0 |
| operation_precision_S | call_with_value_option | 3 / 8 | 37.50 | 13.68–69.43 | 5 |
| operation_precision_S | mint | 7 / 7 | 100.00 | 64.57–100.00 | 0 |
| operation_precision_S | ownership | 1 / 1 | 100.00 | 20.65–100.00 | 0 |
| operation_precision_S | role_management_name_only | 2 / 2 | 100.00 | 34.24–100.00 | 0 |
| operation_precision_S | transfer_or_send_name_only | 5 / 5 | 100.00 | 56.55–100.00 | 0 |
| operation_precision_S | all | 20 / 25 | 80.00 | 60.87–91.14 | 5 |
| entry_recall_D | all | 39 / 40 | 97.50 | 87.12–99.56 | 0 |
| entry_precision_D | all | 39 / 44 | 88.64 | 76.02–95.05 | 0 |
| guard_agreement_D | all | 38 / 39 | 97.44 | 86.82–99.55 | 0 |
| site_label_agreement_D | runtime | 24 / 25 | 96.00 | 80.46–99.29 | 0 |
| site_label_agreement_D | constructor | 25 / 25 | 100.00 | 86.68–100.00 | 0 |
| authorization_share_S | all | 0 / 1 | 0.00 | 0.00–79.35 | 0 |
| semantic_gap | runtime | 0 / 25 | 0.00 | 0.00–13.32 | 0 |
| semantic_gap | constructor | 0 / 25 | 0.00 | 0.00–13.32 | 0 |

### no_observed_entry

| Measure | Scope | Numerator / N | % | Wilson 95% | Unknown |
| --- | --- | ---: | ---: | --- | ---: |
| operation_precision_D | all | 15 / 15 | 100.00 | 79.61–100.00 | 0 |
| operation_precision_S | burn | 3 / 3 | 100.00 | 43.85–100.00 | 0 |
| operation_precision_S | call_with_value_option | 0 / 7 | 0.00 | 0.00–35.43 | 6 |
| operation_precision_S | delegatecall | 1 / 1 | 100.00 | 20.65–100.00 | 0 |
| operation_precision_S | mint | 1 / 1 | 100.00 | 20.65–100.00 | 0 |
| operation_precision_S | ownership | 1 / 1 | 100.00 | 20.65–100.00 | 0 |
| operation_precision_S | state_write | 2 / 2 | 100.00 | 34.24–100.00 | 0 |
| operation_precision_S | all | 8 / 15 | 53.33 | 30.12–75.19 | 6 |
| entry_recall_D | all | 0 / 2 | 0.00 | 0.00–65.76 | 0 |
| entry_precision_D | all | 0 / 0 | — | — | 0 |
| guard_agreement_D | all | 0 / 0 | — | — | 0 |
| site_label_agreement_D | runtime | 13 / 15 | 86.67 | 62.12–96.26 | 0 |
| site_label_agreement_D | constructor | 15 / 15 | 100.00 | 79.61–100.00 | 0 |
| authorization_share_S | all | 1 / 1 | 100.00 | 20.65–100.00 | 0 |
| semantic_gap | runtime | 0 / 15 | 0.00 | 0.00–20.39 | 0 |
| semantic_gap | constructor | 0 / 15 | 0.00 | 0.00–20.39 | 0 |

### incomplete_coverage

| Measure | Scope | Numerator / N | % | Wilson 95% | Unknown |
| --- | --- | ---: | ---: | --- | ---: |
| operation_precision_D | all | 10 / 10 | 100.00 | 72.25–100.00 | 0 |
| operation_precision_S | ownership | 1 / 1 | 100.00 | 20.65–100.00 | 0 |
| operation_precision_S | role_management_name_only | 1 / 1 | 100.00 | 20.65–100.00 | 0 |
| operation_precision_S | state_write | 7 / 8 | 87.50 | 52.91–97.76 | 1 |
| operation_precision_S | all | 9 / 10 | 90.00 | 59.59–98.21 | 1 |
| entry_recall_D | all | 12 / 12 | 100.00 | 75.75–100.00 | 0 |
| entry_precision_D | all | 12 / 12 | 100.00 | 75.75–100.00 | 0 |
| guard_agreement_D | all | 10 / 12 | 83.33 | 55.20–95.30 | 0 |
| site_label_agreement_D | runtime | 10 / 10 | 100.00 | 72.25–100.00 | 0 |
| site_label_agreement_D | constructor | 8 / 10 | 80.00 | 49.02–94.33 | 0 |
| authorization_share_S | all | 3 / 4 | 75.00 | 30.06–95.44 | 0 |
| semantic_gap | runtime | 0 / 10 | 0.00 | 0.00–27.75 | 0 |
| semantic_gap | constructor | 0 / 10 | 0.00 | 0.00–27.75 | 0 |

## Site-label confusion matrices

Rows are the frozen D annotation and columns are the analyzer label. No entry means no observed entry in that phase.

### TOTAL · runtime

| D annotation | G | M | U | No entry |
| --- | ---: | ---: | ---: | ---: |
| G | 26 | 1 | 1 | 1 |
| M | 0 | 24 | 0 | 0 |
| U | 0 | 1 | 24 | 1 |
| no observed entry | 0 | 0 | 0 | 21 |

### TOTAL · constructor

| D annotation | G | M | U | No entry |
| --- | ---: | ---: | ---: | ---: |
| G | 1 | 0 | 0 | 0 |
| M | 0 | 0 | 0 | 0 |
| U | 2 | 0 | 6 | 0 |
| no observed entry | 0 | 0 | 0 | 91 |

### guarded_only · runtime

| D annotation | G | M | U | No entry |
| --- | ---: | ---: | ---: | ---: |
| G | 25 | 0 | 0 | 0 |
| M | 0 | 0 | 0 | 0 |
| U | 0 | 0 | 0 | 0 |
| no observed entry | 0 | 0 | 0 | 0 |

### guarded_only · constructor

| D annotation | G | M | U | No entry |
| --- | ---: | ---: | ---: | ---: |
| G | 0 | 0 | 0 | 0 |
| M | 0 | 0 | 0 | 0 |
| U | 0 | 0 | 1 | 0 |
| no observed entry | 0 | 0 | 0 | 24 |

### mixed · runtime

| D annotation | G | M | U | No entry |
| --- | ---: | ---: | ---: | ---: |
| G | 0 | 1 | 0 | 0 |
| M | 0 | 23 | 0 | 0 |
| U | 0 | 1 | 0 | 0 |
| no observed entry | 0 | 0 | 0 | 0 |

### mixed · constructor

| D annotation | G | M | U | No entry |
| --- | ---: | ---: | ---: | ---: |
| G | 0 | 0 | 0 | 0 |
| M | 0 | 0 | 0 | 0 |
| U | 0 | 0 | 0 | 0 |
| no observed entry | 0 | 0 | 0 | 25 |

### without_only · runtime

| D annotation | G | M | U | No entry |
| --- | ---: | ---: | ---: | ---: |
| G | 0 | 0 | 1 | 0 |
| M | 0 | 0 | 0 | 0 |
| U | 0 | 0 | 24 | 0 |
| no observed entry | 0 | 0 | 0 | 0 |

### without_only · constructor

| D annotation | G | M | U | No entry |
| --- | ---: | ---: | ---: | ---: |
| G | 0 | 0 | 0 | 0 |
| M | 0 | 0 | 0 | 0 |
| U | 0 | 0 | 0 | 0 |
| no observed entry | 0 | 0 | 0 | 25 |

### no_observed_entry · runtime

| D annotation | G | M | U | No entry |
| --- | ---: | ---: | ---: | ---: |
| G | 0 | 0 | 0 | 1 |
| M | 0 | 0 | 0 | 0 |
| U | 0 | 0 | 0 | 1 |
| no observed entry | 0 | 0 | 0 | 13 |

### no_observed_entry · constructor

| D annotation | G | M | U | No entry |
| --- | ---: | ---: | ---: | ---: |
| G | 0 | 0 | 0 | 0 |
| M | 0 | 0 | 0 | 0 |
| U | 0 | 0 | 0 | 0 |
| no observed entry | 0 | 0 | 0 | 15 |

### incomplete_coverage · runtime

| D annotation | G | M | U | No entry |
| --- | ---: | ---: | ---: | ---: |
| G | 1 | 0 | 0 | 0 |
| M | 0 | 1 | 0 | 0 |
| U | 0 | 0 | 0 | 0 |
| no observed entry | 0 | 0 | 0 | 8 |

### incomplete_coverage · constructor

| D annotation | G | M | U | No entry |
| --- | ---: | ---: | ---: | ---: |
| G | 1 | 0 | 0 | 0 |
| M | 0 | 0 | 0 | 0 |
| U | 2 | 0 | 5 | 0 |
| no observed entry | 0 | 0 | 0 | 2 |

## Alignment and unclassified cases

| Item | Note | Detail |
| --- | --- | --- |
| S002 | guard_tags_not_derivable | S002-G3 |
| S003 | incomplete_entry_key_resolved | clearStuckBalance(uint256) → runtime Token.clearStuckBalance(uint256) |
| S023 | incomplete_entry_key_resolved | withdraw() → runtime SpookySpiderByJason.withdraw() |
| S024 | incomplete_entry_key_resolved | SFT(address,address,string,string) → runtime RedEth.SFT(address,address,string,string) |
| S025 | incomplete_entry_key_resolved | constructor() → constructor PURE.constructor() |
| S026 | incomplete_entry_key_resolved | transferOwnership(address) → runtime PixelFrankenstein.transferOwnership(address) |
| S031 | incomplete_entry_key_resolved | transfer(address,uint256) → runtime GEEK.transfer(address,uint256) |
| S031 | incomplete_entry_key_resolved | transferFrom(address,address,uint256) → runtime GEEK.transferFrom(address,address,uint256) |
| S031 | incomplete_entry_key_resolved | Chire(address[],uint256[]) → runtime GEEK.Chire(address[],uint256[]) |
| S032 | incomplete_entry_key_resolved | selfDestruct() → runtime CAEMintingFactory.selfDestruct() |
| S034 | incomplete_entry_key_resolved | unpause() → runtime ProofOfAttendanceIMX.unpause() |
| S038 | semantic_category_not_explicit | automatic swap-and-liquify adding liquidity to the owner during transfers |
| S040 | incomplete_entry_key_resolved | openTrading() → runtime luigiinuportal.openTrading() |
| S041 | incomplete_entry_key_resolved | transfer(address,uint256) → runtime SantaShiba.transfer(address,uint256) |
| S041 | incomplete_entry_key_resolved | transferFrom(address,address,uint256) → runtime SantaShiba.transferFrom(address,address,uint256) |
| S042 | incomplete_entry_key_resolved | transfer(address,uint256) → runtime MemeProtocol.transfer(address,uint256) |
| S042 | incomplete_entry_key_resolved | transferFrom(address,address,uint256) → runtime MemeProtocol.transferFrom(address,address,uint256) |
| S043 | incomplete_entry_key_resolved | transfer(address,uint256) → runtime Moeta.transfer(address,uint256) |
| S043 | incomplete_entry_key_resolved | transferFrom(address,address,uint256) → runtime Moeta.transferFrom(address,address,uint256) |
| S043 | semantic_category_not_explicit | automatic swap adding liquidity for the liquidity wallet during transfers |
| S044 | incomplete_entry_key_resolved | transfer(address,uint256) → runtime $0010110.transfer(address,uint256) |
| S044 | incomplete_entry_key_resolved | transferFrom(address,address,uint256) → runtime $0010110.transferFrom(address,address,uint256) |
| S044 | semantic_category_not_explicit | automatic swap-back adding liquidity to the auto-liquidity receiver during transfers |
| S049 | incomplete_entry_key_resolved | transfer(address,uint256) → runtime flOOr.transfer(address,uint256) |
| S049 | incomplete_entry_key_resolved | transferFrom(address,address,uint256) → runtime flOOr.transferFrom(address,address,uint256) |
| S049 | incomplete_entry_key_resolved | airdropToWallets(address[],uint256[]) → runtime flOOr.airdropToWallets(address[],uint256[]) |
| S052 | incomplete_entry_key_resolved | transfer(address,uint256) → runtime MoodForLambo.transfer(address,uint256) |
| S052 | incomplete_entry_key_resolved | transferFrom(address,address,uint256) → runtime MoodForLambo.transferFrom(address,address,uint256) |
| S052 | semantic_category_not_explicit | automatic swap-back adding liquidity to the dev wallet during transfers |
| S054 | semantic_category_not_explicit | Address library low-level call, never used by the token |
| S056 | semantic_category_not_explicit | Address.sendValue, never used |
| S059 | incomplete_entry_key_resolved | transfer(address,uint256) → runtime CLIQUE.transfer(address,uint256) |
| S059 | incomplete_entry_key_resolved | transferFrom(address,address,uint256) → runtime CLIQUE.transferFrom(address,address,uint256) |
| S059 | incomplete_entry_key_resolved | Chire(address[],uint256[]) → runtime CLIQUE.Chire(address[],uint256[]) |
| S060 | incomplete_entry_key_resolved | transfer(address,uint256) → runtime BabyGermanShepherd.transfer(address,uint256) |
| S060 | incomplete_entry_key_resolved | transferFrom(address,address,uint256) → runtime BabyGermanShepherd.transferFrom(address,address,uint256) |
| S062 | incomplete_entry_key_resolved | manualBurnLiquidityPairTokens(uint256) → runtime Pinnacle.manualBurnLiquidityPairTokens(uint256) |
| S063 | semantic_category_not_explicit | pair address created and stored in the constructor |
| S064 | ambiguous_entry_key | kill() |
| S071 | incomplete_entry_key_resolved | transfer(address,uint256) → runtime Supermojo.transfer(address,uint256) |
| S071 | incomplete_entry_key_resolved | transferFrom(address,address,uint256) → runtime Supermojo.transferFrom(address,address,uint256) |
| S073 | incomplete_entry_key_resolved | SmardexRouter.addLiquidityETH → runtime SmardexRouter.addLiquidityETH(address,uint256,uint256,uint256,address,uint256) |
| S073 | incomplete_entry_key_resolved | SmardexRouter.removeLiquidityETH → runtime SmardexRouter.removeLiquidityETH(address,uint256,uint256,uint256,address,uint256) |
| S073 | incomplete_entry_key_resolved | SmardexRouter.swapTokensForExactETH → runtime SmardexRouter.swapTokensForExactETH(uint256,uint256,address[],address,uint256) |
| S073 | incomplete_entry_key_resolved | SmardexRouter.swapExactTokensForETH → runtime SmardexRouter.swapExactTokensForETH(uint256,uint256,address[],address,uint256) |
| S073 | incomplete_entry_key_resolved | SmardexRouter.swapTokensForExactTokens → runtime SmardexRouter.swapTokensForExactTokens(uint256,uint256,address[],address,uint256) |
| S074 | semantic_category_not_explicit | last claim time of the caller in the staking contract |
| S075 | incomplete_entry_key_resolved | transfer(address,uint256) → runtime ShibariumMixer.transfer(address,uint256) |
| S075 | incomplete_entry_key_resolved | transferFrom(address,address,uint256) → runtime ShibariumMixer.transferFrom(address,address,uint256) |
| S075 | incomplete_entry_key_resolved | manualSwap() → runtime ShibariumMixer.manualSwap() |
| S076 | incomplete_entry_key_resolved | transfer(address,uint256) → runtime BlackBull.transfer(address,uint256) |
| S076 | incomplete_entry_key_resolved | transferFrom(address,address,uint256) → runtime BlackBull.transferFrom(address,address,uint256) |
| S082 | incomplete_entry_key_resolved | mintPartner() → runtime Degen.mintPartner() |
| S083 | semantic_category_not_explicit | TransferHelper.safeTransferETH, never used by the multisender |
| S086 | semantic_category_not_explicit | Address library low-level call, never used by the collection |
| S088 | incomplete_entry_key_resolved | gift(address) → runtime DaisukeEternalLove.gift(address) |
| S090 | duplicate_annotation_rows_combined | runtime PancakeLpMarket.swap(address,address,uint256,uint256,address,bytes) |
| S094 | incomplete_entry_key_resolved | withdrawERC20(address,uint256) → runtime TurboDegensContract.withdrawERC20(address,uint256) |
| S094 | incomplete_entry_key_resolved | withdrawRamppSurcharges() → runtime TurboDegensContract.withdrawRamppSurcharges() |
| S095 | semantic_category_not_explicit | Address library low-level call, never used by the token |
| S096 | semantic_category_not_explicit | Address.sendValue, never used by the collection |
| S097 | incomplete_entry_key_resolved | transfer(address,uint256) → runtime DogeDough.transfer(address,uint256) |
| S097 | incomplete_entry_key_resolved | transferFrom(address,address,uint256) → runtime DogeDough.transferFrom(address,address,uint256) |
| S098 | incomplete_entry_key_resolved | transfer(address,uint256) → runtime SHIBOT.transfer(address,uint256) |
| S098 | incomplete_entry_key_resolved | transferFrom(address,address,uint256) → runtime SHIBOT.transferFrom(address,address,uint256) |
| S098 | semantic_category_not_explicit | automatic swap-back adding liquidity sent to the dead address during transfers |
