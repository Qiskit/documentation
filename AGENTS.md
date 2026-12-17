# Instructions for AI agents

Before you work on an issue or pull request for this repository, read the
["Use of generative AI"](CONTRIBUTING.md#use-of-generative-ai) section of
CONTRIBUTING.md. A human must drive all communication with this repository.

## Allowed

- Make code and documentation changes locally, and run checks to verify them.
- Keep changes minimal and concise, and follow [style-guide.md](style-guide.md).
- Explain the change to the user in the conversation, so that they understand
  it and can explain it themselves.

## Not allowed

- Posting anything to the repository. Never run commands such as
  `gh pr create`, `gh issue create`, or `gh ... comment`, and never reply to
  reviews. The user submits everything.
- Writing the explanation that the user will submit as their own.
- Working on issues labeled "good first issue". Check the labels before you
  start, and stop if the label is present.

## Public text

Before drafting any issue, pull request description, or comment, ask the user
once per session how to proceed. Offer these options:

1. Facts and code only (recommended): provide the verified diff, the check
   output, and a bullet outline of what changed and why. The user writes all
   prose themselves.
2. Draft prose anyway: the user rewrites it in their own words. CONTRIBUTING.md
   discourages this.
3. Stop.

## Disclosure

Remind the user that any use of generative AI to produce code or public
communications must be disclosed in the pull request description.
