# TAC cross-chain layer: one voter was enough (20 and 21 December 2026)

Independent review from public data. Times are UTC. "Measured" means read from the chain by the script in this repository; "reported" means taken from a source in section 9.

## 1. Summary

TAC links TON to an EVM chain. Its `Consensus` contract accepts a batch of messages from TON once enough registered voters approve the batch's Merkle root. In practice **one voter address approved every batch we could see, and each approval reached consensus in the same transaction**. Whoever could make that voter sign could release anything the bridge held.

Between 22:46 on 20 December and 00:31 on 21 December, six batches approved this way paid one beneficiary WETH, cbBTC, vault shares, freshly minted USD₮ and **4.27 billion TAC**.

DefiLlama lists the loss at $4.97 million. Most of that is TAC at its price before the crash (reported fall: 88%).

| | |
|---|---|
| Severity | Critical |
| Class | Single point of failure in bridge validation |
| Beneficiary | `0x549B26D06079Db077a47a17f32Fb58E85b584A8C` |
| Voter | `0x8f1B53B1Bf9b24BAa2054Bd2d8C0b7923ABff9df` |
| Official cause | Not confirmed by TAC when checked on 22 December |

## 2. What was released

All measured.

| Time | Asset | Amount | Transaction |
|---|---|---:|---|
| 22:46:31 | WETH | 0.01 | `0xd9bf778de71194312f725cecd627d1ba1849a6b4abf7df0a4b28cae8ba12847c` |
| 22:51:33 | WETH | 107.19854237 | `0x8aad4b03db4a1b7c3dd5beea31ffb24f0fee786bb8f7f0d3d31e50fa2f7a3a00` |
| 22:51:33 | cbBTC | 5.55426874 | `0x8c5f9f562371788794114de69e28742a0b81c648d8c4d9f96cd1a617292bb316` |
| 22:56:46 | USD₮ (newly minted) | 439,047.681779 | `0xbf083a8a83c8da26c4a76c9a79e480efe30014a1073be5404eec472912674b1f` |
| 23:54:20 | mRe7YIELD | 156,246.11364878 | `0x369ac667ecefba199a24536246f10448cf4a9471f16bd4fa08304202be7ee307` |
| 23:54:20 | Re7USDTv2 | 130,129.42711197 | `0xe9546988b05761e482c7e592accdce9d5bab842b874d593ed918816bd4b7f34b` |
| 00:31:09 | TAC (native) | 4,265,519,077.3952 | `0x6dda86b2e91295b697ac7beac4dc2e3f00e789c20cbb4bdcdaf7407cb7e3e7c2` |

The USD₮ did not leave a reserve. It was minted on TAC, so the forged message created unbacked tokens.

GoPlus reports five forged roots. We see six that paid this beneficiary. The first released only 0.01 WETH and may have been a trial or a genuine transfer; we could not tell.

## 3. Evidence for the single voter

1. The 50 most recent `vote` calls to the Consensus proxy `0xAe635dE674cFE4aFD179CDE441aBBE6504A20A98` were all sent by the same address.
2. For the 25 votes whose event logs were in the explorer's first page, `ConsensusReached` was emitted **in the same transaction as the vote, for the same root**.
3. This includes ordinary traffic. At 18:41:19 the voter approved a root used five seconds later by a different TON account, with the same relayer (`0x7563858f4962b3d8104440a9437d330698eeceb67138560fd09bcfa38e9382db`).

Votes behind the seven releases:

| Vote time | Root |
|---|---|
| 22:46:26 | `0x53aac59c80789146d4bf529a43574282d787416a3e719b2e40c7c2a6863a4fe4` |
| 22:51:30 | `0xaffd810e99d63ca370925a322012c70c26e8d1e7918ab20106a0858e9afd2cdc` |
| 22:56:43 | `0x273ceeb21b74a51ff11c49230d757fbc20767478c94c276546aa8796248ed73c` |
| 23:54:15 | `0x78304fbaed29198bd998e02985a4f26bbc6a0d9e9dcc9dd19099e86ba6ea7b0d` |
| 23:54:29 | `0x21106df29b993a01052143b45b83817a13ddcdbee927cc27095984bd97e6e67b` |
| 00:31:04 | `0x4c986d3b444e3b56953aae14ed5ccd5c6a6d63a31504646af96c8ee16103bbf4` |

## 4. Root cause

The verified source of `Consensus` describes groups of voters with percentage thresholds. `vote(uint64, bytes32)` counts a vote for its group and calls `_checkConsensus`. When that passes, the root becomes valid. Both thresholds are **percentages, with no minimum number of voters or groups**. With one active voter in one group, one vote is 100% of both.

`CrossChainLayer` then checks only that a message belongs to an approved, unexpired root. It does not check the message against TON independently, and we saw no limit on amount.

So the code behaved as configured. What failed was the configuration, plus whatever let the attacker obtain that voter's approval. That second part is **not known**: a stolen key, a compromised signing service, or a sequencer deceived by false TON data would all look the same on this chain.

## 5. Findings

| # | Severity | Finding |
|---|---|---|
| 1 | Critical | One voter could approve any message batch |
| 2 | High | Thresholds are percentages with no absolute minimum, so a multi-group design can silently become 1-of-1 |
| 3 | High | No cap on the value or number of tokens released per message or per hour; one message released 4.27 billion TAC |
| 4 | High | A message could mint bridged USD₮ without a check against locked reserves |
| 5 | Medium | 105 minutes passed between the first and last forged releases without a pause |

## 6. Where the money went

Measured from the beneficiary's transactions:

- About **2,320,007,203 TAC** was sent out through the TAC OFT contract `0x3B56716bDE6Ec5E960D9b294cfc8F0527452B967`, in steps that grew to one billion.
- About **161,000,534 TAC** went back through the TON bridge.
- **1,784,519,335.82 TAC** was still in the wallet when checked.
- The WETH and cbBTC were sent out through their own bridge contracts at 23:21 and 23:35. The Re7 vault shares were redeemed at 00:11 and 00:12.

Reported: PeckShield counted 698.2 ETH reaching Ethereum. TAC offered a 69.8 ETH bounty for returning 628.3 ETH and the TAC by 12:00 on 23 December.

## 7. Recommendations

1. Enforce a hard minimum in the contract, for example at least three groups and five voters, and reject any change that goes below it.
2. Run voters on separate infrastructure under separate operators.
3. Cap releases per asset per hour, and send larger ones to a delayed queue.
4. Compare minted supply with locked reserves on TON before each mint.
5. Pause automatically when one message exceeds a set share of the bridge's holdings.
6. Publish the live voter set and thresholds, so users can see the real security level.

## 8. Limits of this review

- We could not read the live voter and group counts, because the RPC endpoint was unavailable. The finding rests on observed votes, not on the configured numbers.
- We did not examine the TON side, so we cannot say whether matching TON transactions existed.
- The way the voter was compromised is unknown.
- No claim is made about who controls any address.

## 9. Sources

- GoPlus Security, <https://x.com/GoPlusSecurity/status/2134863053934166172>
- PeckShield, <https://x.com/PeckShieldAlert/status/2134847880515158230>
- TAC, <https://x.com/TacBuild/status/2134880986945208354> and <https://x.com/TacBuild/status/2134955379721404736>
- Tech Times, <https://www.techtimes.com/articles/332846/20261222/tac-crypto-bridge-hack-one-voter-approved-fake-transfers-despite-multi-group-design.htm>
- Cointelegraph, <https://cointelegraph.com/news/tac-bridge-suffers-3rd-security-breach-2026-token-plunges>
- DefiLlama hacks list, <https://defillama.com/hacks>
- TAC explorer, <https://explorer.tac.build>
