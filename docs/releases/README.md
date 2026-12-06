# Releases

[v1.0.0 notes](v1.0.0.md) describe the first portfolio snapshot. A notes file is
preparation material; published releases and tags are listed on the
[GitHub Releases page](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/releases).

## Publishing the first snapshot

The required full CI run is
[47584536327](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/47584536327),
for commit `ddaf0dc47910b3ef0a88c95b279015d4fe2ac75d`. Confirm that it is
completed successfully and that both `Classify changes` and
`Compile, test, and check safety` actually succeeded. A green documentation-only
run, where full verification was skipped, does not replace this check.

Commit and push the release documentation before tagging. If the release
commit follows the full-CI commit, check that its intervening changes are only
documentation and that the source hash remains the one in the release notes.
Any implementation, build, checker, dependency or workflow change needs full
verification for the changed code. The worktree should be clean and the
intended release commit should be present on the remote.

Use a new annotated `v1.0.0` tag at the chosen commit, push that tag, and create
the release with:

```bash
gh release create v1.0.0 --verify-tag \
    --title "v1.0.0 — ChaCha20 IETF for ARM Cortex-M4" \
    --notes-file docs/releases/v1.0.0.md
```

Do not overwrite an existing published tag to select another commit.

The GitHub CLI [release-create manual](https://cli.github.com/manual/gh_release_create)
documents `--verify-tag` and file-based notes. This procedure publishes a source
snapshot; the hardware measurements remain tied to the source, firmware and
harness hashes recorded in the benchmark metadata.
