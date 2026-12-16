# Releases

- [v1.0.0 notes](v1.0.0.md): first portfolio snapshot.
- [v1.1.0 notes](v1.1.0.md): EXP23 and repeated sub-20,000-cycle measurements.
- [v1.2.0 notes](v1.2.0.md): EXP34_P at 13,981.52 cycles, with the faster but not safety-checked EXP38_H_P0 as an experimental variant.
- [v1.3.0 notes](v1.3.0.md): EXP46 at 13,204.53 cycles.
- [v1.3.1 notes](v1.3.1.md): EXP47, fast at any output address and length.

Notes files are preparation material. Published releases and tags are listed on the [GitHub Releases page](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/releases).

## Publishing v1.1.0

The EXP23 source passed full post-merge verification in [run 48155138101](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/48155138101) for commit `276817d4f6b4024c22abdcd4cf59b214abe6dd73`. Before tagging, confirm full verification for the intended source and any intervening changes to implementation, tooling, build, checker, dependency or workflow files. A successful documentation-only run is not a new full checker pass.

From a clean, up-to-date personal repository clone (not the university checkout), after verification:

```bash
git switch main
git pull --ff-only origin main
sha256sum -c docs/evidence/exp23/source.sha256
git status --short
```

Check that the worktree is clean and that the intended release commit is the remote main commit. Inspect the corresponding full workflow run; both routing and verification jobs must have succeeded.

```bash
git tag -a v1.1.0 -m "v1.1.0 - ChaCha20 below 20,000 cycles"
git push origin v1.1.0
gh release create v1.1.0 --verify-tag \
    --title "v1.1.0 - ChaCha20 below 20,000 cycles" \
    --notes-file docs/releases/v1.1.0.md
```

Do not overwrite existing published tags. The release is a source snapshot; recorded hardware evidence retains its original identity and limitations. See the [GitHub CLI manual](https://cli.github.com/manual/gh_release_create).
