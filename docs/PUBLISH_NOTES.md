# Publish Notes

This local release repo is ready to push.

GitHub CLI is not installed in the current environment, and no GitHub HTTPS/SSH credential was available, so remote creation/push could not be completed here.

## Option 1: GitHub CLI

```bash
cd /Users/ryanwood/Documents/greg-glitter-flame
gh auth login
gh repo create woodie228/greg-glitter-flame --public --source=. --remote=origin --push
```

## Option 2: GitHub Website

1. Create a public empty repo named `greg-glitter-flame` under `woodie228`.
2. Then run:

```bash
cd /Users/ryanwood/Documents/greg-glitter-flame
git push -u origin main
```

If `origin` needs to be reset:

```bash
cd /Users/ryanwood/Documents/greg-glitter-flame
git remote set-url origin https://github.com/woodie228/greg-glitter-flame.git
git push -u origin main
```
