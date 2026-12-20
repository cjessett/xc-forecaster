# Task index

Each ID is one PR. Dependencies are merge prerequisites. Start independent tasks with synthetic data. Read [AGENTS.md](../AGENTS.md) before claiming work. Status lives in GitHub branches and PRs.

**First parallel batch** — A0, F1, W1, W2, V1 and U1. Only A0 touches shared infrastructure. F1, W1, W2 and V1 can use standard-library tests before A0 merges. U1 produces a mock JSON fixture only.

| ID | Deliverable | Needs |
|---|---|---|
| [A0](data.md#a0) | Python skeleton, schemas and offline CI | Ready |
| [F1](data.md#f1) | Parse and deduplicate Ridgecast snapshots | Ready |
| [W1](data.md#w1) | HRRR coverage and source manifest | Ready |
| [W2](data.md#w2) | Route points and terrain metadata | Ready |
| [V1](analysis.md#v1) | Season splits and leakage tests | Ready |
| [U1](delivery.md#u1) | Dashboard fixtures | Ready |
| [F2](data.md#f2) | Daily outcomes | A0, F1 |
| [F3](data.md#f3) | Prior pilot ability | A0, F1, V1 |
| [W3](data.md#w3) | One-day HRRR surface sample | A0, W1, W2 |
| [W4](data.md#w4) | Ridge winds and temperature profiles | W3 |
| [W5](data.md#w5) | Synoptic history | A0, W2 |
| [J1](data.md#j1) | Reproduce one day end to end | F2, W3 |
| [W6](data.md#w6) | Incremental history | J1, W4, W5 |
| [X1](analysis.md#x1) | Heating and instability | W4 |
| [X2](analysis.md#x2) | Wind and route consistency | W4 |
| [X3](analysis.md#x3) | Atmospheric rank and variable analysis | X1, X2, W6, V1 |
| [N1](analysis.md#n1) | Historical analogs | X3 |
| [D1](analysis.md#d1) | Pilot distance quantiles | F3, X3 |
| [D2](analysis.md#d2) | Threshold probabilities | D1 |
| [D3](analysis.md#d3) | XC rank and route comparison | D1 |
| [L1](analysis.md#l1) | Productive launch probability | F3, X1, X2, W6 |
| [L2](analysis.md#l2) | Onset sensitivity study | L1 |
| [L3](analysis.md#l3) | Atmospheric window | L1 |
| [R1](delivery.md#r1) | Archived GFS run | A0, W2, V1 |
| [R2](delivery.md#r2) | Archived ECMWF run | R1 |
| [R3](delivery.md#r3) | Forecast replay | R2, X3, D3 |
| [U2](delivery.md#u2) | Static forecast display | U1, A0 |
| [V2](delivery.md#v2) | Release scorecard | R3, D2, L2, L3, N1 |
| [P1](delivery.md#p1) | Validated JSON export | V2, U2 |
| [P2](delivery.md#p2) | Scheduled build and Pages | P1 |

The first integration checkpoint is J1. Get that working before scaling collection. Later studies can end with a documented unavailable result. Do not block the rest of the product on an unidentifiable estimate.
