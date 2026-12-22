# TAC cross-chain layer: one voter was enough (20 and 21 December 2026)

Every bridge message, genuine or forged, was approved by a single address. An independent review from public data, with a read-only script that reproduces the on-chain evidence.

| | |
|---|---|
| What happened | Six message batches approved by one voter paid one address WETH, cbBTC, minted USD₮, vault shares and 4.27 billion TAC |
| Loss | About $4.97 million (reported by DefiLlama), mostly TAC at its price before the crash |
| Root cause | Consensus thresholds are percentages with no minimum number of voters, and one voter met them alone |
| Not known | How the voter's approval was obtained. TAC had not confirmed the cause |

- **[REPORT.md](REPORT.md)**: the full report, with timeline, evidence, root cause, findings and recommendations.
- **[evidence/](evidence/)**: the script's output (`evidence.json`, `run.log`).
- **[scripts/](scripts/)**: the script.

## Reproduce

Python 3.8 or later, standard library only. It takes about a minute.

```bash
python3 scripts/collect.py
```

The script only sends read requests to the TAC block explorer. It signs and sends no transaction. Balances and other live values change over time, and free public nodes sometimes limit requests; if that happens, run it again.

## Notes

- The live voter and group counts could not be read; the finding rests on observed votes.
- Times are UTC. The report marks which facts were measured on-chain and which were only reported by others.
- No claim is made about the identity of any person behind any address.
