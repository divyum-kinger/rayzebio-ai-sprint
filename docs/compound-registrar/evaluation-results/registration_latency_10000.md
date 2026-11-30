# Registration latency with 10,000 registered parents

Registry holds 10,000 parents (index 10,000). Filling took 183 s for 10,000 registrations. Padded file SHA-256 `b09171087d6081bd...`. Database 28.0 MB.
Hardware: Intel64 Family 6 Model 186 Stepping 2, GenuineIntel, Python 3.11.9, RDKit 2025.09.2, Windows-10-10.0.26300-SP0. SQLite on a throwaway file; each registration commits (RDKit engine, RdkitSimilarityIndex).

| Path | p50 ms | p95 ms | p99 ms | max ms | Requests |
|---|---|---|---|---|---|
| while filling to 10,000 (all registrations, service call) | 16.7 | 28.2 | 36.3 | 120.0 | 10000 |
| while filling: first 1,000 | 14.9 | 19.6 | 26.8 | 46.7 | 1000 |
| while filling: last 1,000 | 16.5 | 22.3 | 28.1 | 42.1 | 1000 |
| POST /register of the 400 labelled submissions at 10,000+ | 17.6 | 23.6 | 31.8 | 64.4 | 400 |
| POST /register of 200 structures already registered (duplicate path) | 9.5 | 13.8 | 16.2 | 21.3 | 200 |

By label group (POST /register at 10,000+; decisions are deliberately not shown here):

| Group | p50 ms | p95 ms | p99 ms | max ms | Requests |
|---|---|---|---|---|---|
| duplicate | 9.1 | 14.4 | 18.0 | 19.8 | 70 |
| invalid | 4.1 | 5.6 | 7.2 | 7.2 | 40 |
| isotope | 19.2 | 25.1 | 31.2 | 31.2 | 25 |
| labelled | 19.7 | 24.4 | 25.2 | 25.2 | 30 |
| labelled-duplicate | 10.6 | 14.6 | 14.8 | 14.8 | 15 |
| near-miss | 12.4 | 23.3 | 32.5 | 64.4 | 60 |
| new | 19.4 | 23.1 | 24.4 | 24.4 | 25 |
| salt | 18.5 | 22.9 | 27.3 | 35.8 | 60 |
| salt-duplicate | 9.4 | 14.0 | 14.4 | 14.4 | 25 |
| stereo | 20.3 | 28.9 | 44.6 | 44.6 | 50 |

The brief sets no registration-latency target; this is reported for information. The similarity target (p95 < 500 ms) is measured in layer 3.
