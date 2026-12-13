# Test Log — AI-19 Bank Transaction Categorizer

Record actual results after running the application. Do not mark tests as passed until you have run them.

| # | Test input / scenario | Expected result | Actual result | Pass/Fail |
|---|---|---|---|---|
| 1 | Valid sample CSV (150 rows) | CSV loads and preview appears | Sucessfully uploaded sample CSV and viewed transaction | Pass |
| 2 | Empty CSV | Clear empty-file error | Displayed "Invalid CSV: no columns to parse from file" | Pass |
| 3 | CSV missing `narration` | Missing-column error | Displayed "Invalid CSV: Missing required columns: narration" | Pass |
| 4 | Row has both debit and credit | Validation error |  Displayed "Invalid CSV: Each row must have either debit or credit, but not both." | Pass |
| 5 | Row has neither debit nor credit | Validation error | Displayed "Invalid CSV: Each row must have either debit or credit, but not both." | Pass |
| 6 | Invalid date value | Invalid-date error | Displayed "Invalid CSV: Some txn_date values are missing or invalid." | Pass |
| 7 | Narration contains only a reference number | AI returns a category or low confidence; low confidence is held for review | Not run | Pending |
| 8 | Refund credit narration | Credit is recognized as a credit; unclear category is reviewed if confidence is low | Not run | Pending |
| 9 | Confidence below threshold | `Needs review`; excluded from automatic totals | Not run | Pending |
| 10 | Valid categorization and download | Categorized CSV downloads | AI categorization completed and categorized CSV downloaded sucessfully  | Pass |

## Prompt improvement

**Original prompt:** See `prompts/category_prompt.txt`.

**One change made:** [Describe exactly one change after the first test run.]

**Re-test result:** [Record actual pass/fail results and whether the change helped.]
