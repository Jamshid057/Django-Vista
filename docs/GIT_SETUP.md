# Git repository setup

The repository is [Jamshid057/Django-Vista](https://github.com/Jamshid057/Django-Vista).
Use `main` as the default branch. No maintainer email or Git author identity is
assumed by the project.

## Prepare the initial commit

If the local source tree has no Git metadata, run from the repository root:

```bash
git init -b main
git add .
git status --short
git diff --cached --stat
git diff --cached --check
```

Source, documentation, tests, and the npm lockfile belong in Git. Virtual
environments, dependencies, generated UI assets, distribution archives, local
environment files, and credentials are excluded by `.gitignore`.

Run the checks in [CONTRIBUTING.md](../CONTRIBUTING.md). Review the staged files,
then create the initial commit:

```bash
git commit -m "Initial DjangoVista release preparation"
```

Git must have your author name and email configured before committing. Use your
own identity; the project does not provide a default author.

## Connect and push

For an empty remote repository:

```bash
git remote add origin https://github.com/Jamshid057/Django-Vista.git
git push -u origin main
```

If `origin` already exists, inspect `git remote -v` before changing it. If the
remote contains commits, fetch and review its history before integrating it.
Do not force-push to resolve an unexpected history mismatch.

A Git push publishes source only. Uploading packages to PyPI and publishing editor
extensions are separate release actions; see [distribution](DISTRIBUTION.md).
