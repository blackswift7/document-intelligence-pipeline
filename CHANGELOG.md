**English** · [فارسی](CHANGELOG.fa.md)

# Change log

## 2027-01-01

- Fix the demo freezing when the browser keeps a spare connection open. Explain a missing model server, a wrong file and a scan without text instead of showing a Python error.
- The installed `document-intelligence` command now extracts a contract. Before, it only printed help.
- Run the final test once on the 102 held-out contracts. F1 78.3% with the 7B model, against 58.6% for the first version. [Results](docs/results.md)
- Recommend the free Qwen2.5-7B model and ask for shorter titles and place names. F1 78.6% to 84.1% on 160 development contracts, different from the 40 used below. [Details](docs/model_choice.md)
- Allow ten minutes per answer, so the larger model also works on a slow computer.

## 2026-12-28

- Rebuild the demo page with Bootstrap 5.3, stored in the project so it works offline. Fields and source text sit side by side, and there is a dark mode.

## 2026-12-27

- All project documentation is also available in Persian, and the README explains how to use and test the system.
- Withhold model answers the contract does not support, and write named-month dates as YYYY-MM-DD. Development F1 71.3% to 74.1%. [Results](docs/results.md)
- Find the renewal notice with text rules and constrain the model's output shape. Malformed answers 3/40 to 0/40. [Details](docs/renewal_notice.md)
- Run all tests on GitHub for every push.
- Read the whole contract and choose passages for each field; score with normalized matching. Development F1 58.8% to 71.8%. [Details](docs/page_selection.md)

Each 2026 figure is from the same 40 development contracts. The 102 held-out contracts were not used.
