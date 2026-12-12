# Owner decision register

| ID | Existing restriction | Finding / gate | Status and next action |
|---|---|---|---|
| D01 | Accounting/engine/exposure/journal contracts immutable | 1.1, V62-01/03, CR-01, V62-08 adjacency | BLOCKED; owner versioned contract required; diagnostics independent |
| D02 | Evaluation selection unchanged | 5.1, 5.2 | BLOCKED; no tuning |
| D03 | Native RC10 and historical data admission closed | 5.3 and native/evidence gates | BLOCKED; no admission |
| D04 | No external provider/inference or cost | CR-04 | BLOCKED; mocks only |
| D05 | No incompatible API, license or historical relocation | packaging/reporting | BLOCKED for incompatible changes; preserve legacy |
| D06 | No automatic merge or branch promotion | release | BLOCKED; separate written approval |
| D07 | Option A read-only recovery | V62-05, CR-04 | APPROVED only recorded scope; see D07 approved record |
| RiskPolicy clarification (not new approval) | max_entries default 4, init=False; asdict includes field | 1.2 | Initial criterion requires constructor input; making it configurable would change API/potential evidence. Preserve constructor, request explicit decision on future version; no change now |

Pyrefly approval is separate dependency review, not an override of D01–D07. No new owner approval inferred.
