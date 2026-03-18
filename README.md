# bluesky-api-skill

Bluesky (AT Protocol) AgentSkill with packaging automation for `.skill` artifacts.

## Structure

- `skills/bluesky-api/` — skill source
- `tools/package_skill.py` — packager from OpenClaw skill-creator
- `.github/workflows/package-skill.yml` — GitHub Actions packaging flow

## Package locally

```bash
python tools/package_skill.py skills/bluesky-api dist
```

The output is generated in `dist/`.

## GitHub Actions

- Run manually via **Actions → Package Skill → Run workflow**
- Or push a tag like `v0.1.0` to package and attach `.skill` file to a release
