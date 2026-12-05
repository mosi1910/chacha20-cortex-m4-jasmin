# Publish this standalone project

Extract the project on Kali. The existing course repository is not changed.
First compare the bundled source with the copy verified on the board:

```bash
cd ~/Desktop/ECS/chacha20-cortex-m4-jasmin
cmp src/chacha20.jazz /tmp/verify/assignment1-chacha20/src/chacha20.jazz
```

A matching comparison prints nothing and exits zero. If they differ, inspect
the difference before publishing; do not silently replace the verified source.
If the temporary checkout no longer exists, compare against the preserved
verified backup instead.

The supplied course README does not establish permission to publish a solution.
Use the course's actual publication rules when choosing repository visibility.
The following creates a public repository and uploads only this project.

With Git and GitHub CLI installed, authenticate and confirm the account:

```bash
gh auth login --hostname github.com --git-protocol https --web
gh auth status
```

Then, from this standalone project directory:

```bash
git init -b main &&
git add . &&
git commit -m "Add constant-time ChaCha20 IETF implementation for Cortex-M4" &&
gh repo create chacha20-cortex-m4-jasmin --public --source=. --remote=origin --push \
  --description "Constant-time ChaCha20 IETF in Jasmin for ARM Cortex-M4; measured at 24,860.52 cycles per 1024 bytes."
```

Use `--private` instead of `--public` if public release is not yet appropriate.
The commit uses the Git identity already configured on the machine.

Optional repository topics:

```bash
gh repo edit --add-topic chacha20 --add-topic jasmin --add-topic cortex-m4 \
  --add-topic cryptography --add-topic constant-time --add-topic embedded
```

The supplied ZIP is a project draft, not proof that a GitHub repository has
already been created. The Jasmin source is unchanged; native checks were not
rerun while assembling this standalone project.
