**English** · [فارسی](CHANGELOG.fa.md)

# Change log

## 2026-12-28

- Rebuild the demo page with Bootstrap 5.3, stored in the project so it works offline. Fields and source text sit side by side, and there is a dark mode.

## 2026-12-27

- All project documentation is also available in Persian, and the README explains how to use and test the system.
- Withhold model answers the contract does not support, and write named-month dates as YYYY-MM-DD. Development F1 71.3% to 74.1%. [Results](docs/results.md)
- Find the renewal notice with text rules and constrain the model's output shape. Malformed answers 3/40 to 0/40. [Details](docs/renewal_notice.md)
- Run all tests on GitHub for every push.
- Read the whole contract and choose passages for each field; score with normalized matching. Development F1 58.8% to 71.8%. [Details](docs/page_selection.md)

Each figure is from the same 40 development contracts. The 102 held-out contracts were not used.
