# Contributing to csvmd

## Set up

```sh
uv sync --frozen
```

## Before you open a pull request

```sh
uv run pytest -q
```

## Commits and pull requests

- Commit messages and PR titles follow [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/): `type(scope): subject`, imperative, lowercase, no trailing period, 72 characters at most.
- One logical change per pull request, with tests for behaviour changes.
- Pull requests are squash-merged once CI is green.
