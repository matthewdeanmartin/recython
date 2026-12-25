# Releasing

Recython has not been released yet, and publishing to PyPI is on the roadmap. This page
describes the workflows that are ready for it.

Releases take two steps, so a tag always contains the version it names.

1. Run the **Prepare Release** workflow. It moves the changelog's `[Unreleased]` entries under
   the new version, runs `make check` and a build on that commit, and opens a pull request.
   Leave the version as `auto` to have it chosen from the changelog; the first will be 0.0.1.
2. Merge the pull request. **Create Draft Release** drafts a GitHub release from it.
   Publishing the draft creates the tag and starts **Release**, which uploads to PyPI and
   then compares the published files with the ones it built.

If a release fails, don't bump the version again. The options are listed at the top of
`release.yml`.

## Before the first release

- On PyPI, add a trusted publisher for this repository: workflow `release.yml`,
  environment `pypi`.
- On Read the Docs, import the repository. The configuration is in `.readthedocs.yaml`.
- In the GitHub repository settings, allow Actions to create pull requests.
