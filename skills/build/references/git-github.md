# Git and GitHub Workflow

How to name branches, write commits, open pull requests and handle review on GitHub. A repository's own rules override this file. Code and API design rules are in the other reference files.

## Rules

### Branches

- **GIT-1** Fork each branch from the branch it will merge into, and keep one topic per branch. Where the repository has no naming scheme, name it `<type>/<short-kebab-description>`, with the issue number when one exists: `fix/142-login-redirect-loop` (convention).

### Commits

- **GIT-2** Make each commit one logical change that builds and passes tests on its own. Split unrelated edits with `git add --patch`, and run `git diff --check` for whitespace errors before committing.
- **GIT-3** Commit a refactoring (move, rename, reformat) apart from a behaviour change. Each can then be reviewed and reverted alone.
- **GIT-4** Commit tests with the code they cover. A logic change with no test in the same commit or pull request is incomplete.
- **GIT-5** Start the message with a Conventional Commits header `type(scope): description`. Use `feat` for new behaviour, `fix` for a bug fix, and `docs`, `refactor`, `test` or `chore` otherwise. The scope is optional.
- **GIT-6** Mark a breaking change with `!` before the colon (`feat(api)!:`) or an upper-case `BREAKING CHANGE:` footer that says what breaks and how to migrate.
- **GIT-7** Write the description in the imperative mood without a final period (`add retry limit`). Aim for a header of 50 characters, never above 72. Test: "If applied, this commit will ...".
- **GIT-8** Add a body after one blank line, wrapped at 72 characters. Explain why the change is needed and how behaviour differs from before, not how the code works. "Fix bug" says nothing.

### Repository rules

- **GIT-9** Before the first commit, read the repository's own rules: `CONTRIBUTING`, the pull-request template, `CODEOWNERS`, branch protection, merge-method settings and commit-lint config. Where they differ from this file, they win.
- **GIT-10** Never rewrite shared history: no rebase or force push on a default branch, a protected branch, or a branch others have fetched or built on. On your own unshared branch use `--force-with-lease`, never `--force`.
- **GIT-11** Never commit secrets: keys, tokens, passwords, `.env` files. Once pushed, deleting the file or rewriting history does not undo the exposure. Rotate it as `backend.md` says.
- **GIT-12** Do not commit generated files such as build output, installed dependencies and caches (convention). List them in a committed `.gitignore`, and untrack a committed one with `git rm --cached`. Put personal editor files in the global ignore file or `.git/info/exclude`.
- **GIT-13** Update a branch by the repository's chosen method, merge or rebase, as shown by its settings and history. Do it for a reason (conflict, needed upstream change), and rebase only a branch nobody else uses.

### Pull requests

- **GIT-14** Keep a pull request to one self-contained change. About 100 lines is usually fine and about 1000 is too large. Split a big change into a series, each part passing CI alone.
- **GIT-15** Fill the pull-request template, or write: the problem, why this approach, how you checked it, known shortcomings. The text must make sense without following any link.
- **GIT-16** Link the issue with a closing keyword in the description: `Closes #142`. It works only when the pull request targets the default branch. For another base branch, link it by hand.
- **GIT-17** Open a draft pull request for work in progress or early feedback. Mark it ready only after you have read your own diff. A draft cannot merge and does not request code owners.
- **GIT-18** Ask for review only when CI is green and the branch has no conflicts. Run the same checks locally first. Required status checks block the merge anyway.
- **GIT-19** Answer every review comment: change the code, or add a comment where the reviewer was confused; ask when a comment is unclear; give reasons and trade-offs when you disagree. Update the description if the change moved.

## Examples

### GIT-1 Branch names

```text
# Bad
mo-work
fix_stuff
feature/NewInvoiceExportThing

# Good
fix/142-login-redirect-loop
feat/invoice-csv-export
```

### GIT-2 Split unrelated edits

```sh
# Bad: one commit holds a rename and a bug fix
git add -A && git commit -m "updates"

# Good: stage hunk by hunk, commit each change on its own
git diff --check
git add --patch src/invoices.ts
git commit -m "refactor(invoices): rename total helper"
git add --patch src/invoices.ts
git commit -m "fix(invoices): round tax per line item"
```

### GIT-7 Commit message

```text
# Bad
fixed the bug in invoices.

# Good
fix(invoices): round tax per line item

Rounding the invoice total after summing let cents drift from the
sum of the printed lines, so customers saw totals that did not add
up. Round each line item first, then sum.

Closes #142
```

### GIT-10 Force push

```sh
# Bad: overwrites commits a teammate pushed meanwhile
git push --force origin feat/invoice-csv-export

# Good: fails if the remote moved since you last fetched
git rebase origin/main
git push --force-with-lease origin feat/invoice-csv-export
```

### GIT-11 A secret was committed

```sh
# Bad: delete the file and push; the key stays in history
git rm .env && git commit -m "remove env" && git push

# Good: rotate the key first (see backend.md), then untrack and ignore the file
git rm --cached .env
echo ".env" >> .gitignore
git add .gitignore
git commit -m "chore: stop tracking .env"
```

### GIT-15 Pull request description

```text
# Bad
Title: updates
Body:  see ticket

# Good
Title: fix(invoices): round tax per line item
Body:
Problem: invoice totals differed from the printed lines by up to 3 cents.
Approach: round each line item, then sum. Rounding at the end was rejected
because it keeps the drift.
Checked: new test with 7 mixed-rate lines; existing invoice tests pass.
Known gap: PDF export still uses the old total (tracked in #150).
Closes #142
```

## When not to apply

- GIT-1: follow the repository's naming scheme when it has one (for example a ticket-key prefix), and the scheme a bot or release tool requires.
- GIT-5: a repository that does not use Conventional Commits (no commit lint, a different history style) keeps its own header format. Match the last 20 commits.
- GIT-10: a repository's documented flow may rewrite a shared branch (a rebuilt integration branch). Do that only as that document says, with notice to the team.
- GIT-13: with a squash-merge repository and a short-lived branch, a merge of the base into the branch is harmless because the history is squashed. Follow the maintainers.
- GIT-14: a generated change, a mass rename by a tool, or a file deletion may be large. Say so in the description and keep it free of hand edits.
- GIT-17: a repository without draft support (a plan limit) uses a `WIP` title prefix or a label, as its contributing guide says.

## Sources

- [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/), conventionalcommits.org. Supports GIT-5, GIT-6, GIT-8. The text was read from the project's published source file.
- [Pro Git: Contributing to a Project](https://git-scm.com/book/en/v2/Distributed-Git-Contributing-to-a-Project), Scott Chacon and Ben Straub. Supports GIT-2, GIT-7, GIT-8.
- [How to Write a Git Commit Message](https://cbea.ms/git-commit/), Chris Beams. Supports GIT-7, GIT-8.
- [gitworkflows](https://git-scm.com/docs/gitworkflows), Git documentation. Supports GIT-1 (fork point, one topic per branch), GIT-13.
- [git-rebase](https://git-scm.com/docs/git-rebase), Git documentation. Supports GIT-10, GIT-13.
- [git-push](https://git-scm.com/docs/git-push), Git documentation. Supports GIT-10.
- [Ignoring files](https://docs.github.com/en/get-started/git-basics/ignoring-files), GitHub Docs. Supports GIT-12 (`.gitignore`, `git rm --cached`, global ignore, `.git/info/exclude`).
- [Secrets Management Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html), OWASP. Supports GIT-11.
- [Setting guidelines for repository contributors](https://docs.github.com/en/communities/setting-up-your-project-for-healthy-contributions/setting-guidelines-for-repository-contributors), GitHub Docs. Supports GIT-9.
- [Creating a pull request template](https://docs.github.com/en/communities/using-templates-to-encourage-useful-issues-and-pull-requests/creating-a-pull-request-template-for-your-repository), GitHub Docs. Supports GIT-9, GIT-15.
- [About code owners](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners), GitHub Docs. Supports GIT-9, GIT-17.
- [About protected branches](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches), GitHub Docs. Supports GIT-9, GIT-10, GIT-13, GIT-18.
- [About pull requests](https://docs.github.com/en/pull-requests/collaborating-with-pull-requests/proposing-changes-to-your-work-with-pull-requests/about-pull-requests), GitHub Docs. Supports GIT-17.
- [Linking a pull request to an issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue), GitHub Docs. Supports GIT-16.
- [Small CLs](https://google.github.io/eng-practices/review/developer/small-cls.html), Google Engineering Practices. Supports GIT-3, GIT-4, GIT-14.
- [Writing good CL descriptions](https://google.github.io/eng-practices/review/developer/cl-descriptions.html), Google Engineering Practices. Supports GIT-7, GIT-8, GIT-15, GIT-19.
- [How to handle reviewer comments](https://google.github.io/eng-practices/review/developer/handling-comments.html), Google Engineering Practices. Supports GIT-19.
