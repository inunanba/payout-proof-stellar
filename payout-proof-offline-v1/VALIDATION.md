# Validation notes · synthetic build

- Initial demo and independent verify command: ran as expected. The first unit-test run failed before most checks: the error wrapper accepted positional arguments only but the test helper called it with named arguments. The fix forwards positional and keyword arguments; checks were not weakened.
- Retest: 31 test methods pass with Python 3.12.16, including 36 journal/snapshot ordering permutations and multiple boundary cases within methods. Read outage is injected, not a real network failure.
- Independent check: a separate Node.js reconstruction of the three plain fixture rows using BigInt and sorted JSON matched the SHA-256 review pin printed in README. Node.js is not required to run or test this project.

| Required behavior | Reproducible test method in test_payout_proof.py |
| --- | --- |
| One correct entry | test_one_correct_payment |
| Memo missing before approval or in the observed transaction | test_missing_required_memo_at_review / test_missing_memo_at_observation |
| Reviewed batch changed, even if observation was changed too | test_edited_amount_rejected_before_matching_even_if_evidence_also_altered |
| Unknown result and read-only retry | test_unknown_then_reread_without_resending |
| Same terms without stable identifiers | test_identical_claims_without_ids_never_guessed_even_with_two_operations |
| Read error cannot produce success | test_connection_outage_never_success |

These tests exercise local logic and a command-line entry point. They do not constitute a network test, a signed approval, an external review or a competition submission.
