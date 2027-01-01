**English** · [فارسی](report_fa.md)

# Simple project report

This project reads a contract PDF and finds five things: the contract name, the parties, the date, the governing law, and the notice needed to stop a renewal. Everything is free and open source, and the model runs on an ordinary computer.

## What was done

1. **Reading the whole contract:** the model used to see only the start. Now relevant passages from the whole contract are chosen for each question.
2. **Fair scoring:** unimportant differences, such as capital letters or punctuation, no longer count as errors.
3. **Renewal notice:** the model was weak here, so text rules replaced it.
4. **Broken answers:** the model must answer in a fixed format. Broken answers fell from 3 to 0 out of 40.
5. **No guessing:** if the contract does not support an answer, the field stays empty. Wrong answers fell from 49 to 36.
6. **Automatic tests:** GitHub runs every test after each change.
7. **Larger free model:** a 7B model with a clearer prompt replaced the 1.5B model as the recommended choice. Wrong answers fell from 125 to 85 on 160 contracts.

## What the numbers mean

- **Precision:** of the answers the system gave, the share that were right.
- **Recall:** of the answers present in the contracts, the share it found correctly.
- **F1:** one score combining the two. It is high only when both are good. 100% is perfect.
- **Broken answer:** an answer with the wrong format, which cannot be used.

## Latest improvement on 160 other contracts

| Measure | 1.5B model | 7B model, new prompt |
| --- | ---: | ---: |
| Precision | 79.9% | 86.1% |
| Recall | 77.4% | 82.2% |
| **F1** | **78.6%** | **84.1%** |
| Governing law F1 | 87.7% | 91.0% |
| Date F1 | 84.2% | 85.4% |
| Parties F1 | 63.9% | 70.6% |
| Contract name F1 | 80.6% | 91.9% |

The date gain is too small to be sure of. The larger model is about four times slower.

## Earlier progress on the same 40 contracts

These contracts are different, so the two tables should not be joined into one improvement.

| Measure | Start | After steps 1-5 |
| --- | ---: | ---: |
| Precision | 57.2% | 74.6% |
| Recall | 60.4% | 73.6% |
| **F1** | **58.8%** | **74.1%** |
| Governing law F1 | 23.2% | 79.4% |
| Date F1 | 73.0% | 86.2% |
| Parties F1 | 60.0% | 62.5% |
| Contract name F1 | 80.0% | 73.4% |

The contract name got slightly worse. Renewal notice reached 78.5% in a separate test on 199 contracts.

## Compared with the best published results

| Work | Result (F1) |
| --- | --- |
| This project, free 7B model | 0.84 |
| [Closest study](https://arxiv.org/abs/2510.19334), large models | 0.66 to 0.77 basic, **0.80 to 0.84** improved |
| [ContractEval](https://arxiv.org/abs/2508.03080), all 41 clause types | 0.64 for GPT-4.1 mini and 0.54 for Qwen3 8B |

Our result is in the range of the closest study's improved methods. It is higher than ContractEval's, but their task is much harder, so this does not mean our system is better. The fields, contracts and scoring differ, so the comparison is approximate.

## Limits

- All results are from development contracts.
- The new system has not been run on the 102 final test contracts. Their earlier result (18.45%) used another model, only the first page and stricter scoring, and should not be compared directly with 84%.
- About one answer in seven is still wrong, so a person should review them.
