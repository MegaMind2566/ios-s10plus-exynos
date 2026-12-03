# Large-output delivery: cost review, no transfer enabled

The owner requires zero **additional** spending. Existing local storage,
connection and AI/client plan are accounted for; this is not permission to buy
services, change account budgets or upload proprietary plaintext.

The current official
[Actions billing documentation](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
and [billing/usage overview](https://docs.github.com/en/actions/concepts/billing-and-usage)
were inspected on 2026-12-03:

- Standard public-repository runner compute remains free.
- Artifact storage is described separately, shared with Packages and measured
  by accrued GB-hours. Deletion does not erase already accrued storage usage.
  The plan table lists 500 MB for GitHub Free; this is not proof of the owner's
  currently available shared quota or of free arbitrary-size root delivery.
- Cache storage has a separate **10-GiB per-repository** included allowance.
  The documentation says cache overage is charged only if the repository cache
  storage limit has been configured higher than that allowance. This is a
  candidate cost-enforcement boundary, **not an implemented delivery route**.

No billing/payment data, other-repository usage or account settings were read
or changed. The actual cache limit, suitable encrypted-only transfer protocol,
permitted use, bounded peak size and authenticated local reconstruction have
not been established. Do not treat cache storage as a ready or authorized way
to publish firmware, credentials or signed download URLs in logs.

Large cloud delivery remains **BLOCKED**. Local compilation/inventory continues
without a cloud upload. The old small encrypted-kernel handoff is a separate
bounded historical experiment, not clearance for an entire root image.
