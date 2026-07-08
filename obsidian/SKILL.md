---
name: obsidian
description: Read, search, create, and edit notes in the Obsidian vault.
platforms: [linux, macos, windows]
---

# Obsidian Vault

Use this skill for filesystem-first Obsidian vault work: reading notes, listing notes, searching note files, creating notes, appending content, and adding wikilinks.

## Vault path

Use a known or resolved vault path before calling file tools.

The documented vault-path convention is the `OBSIDIAN_VAULT_PATH` environment variable, for example from `~/.hermes/.env`. If it is unset, use `~/Documents/Obsidian Vault`.

File tools do not expand shell variables. Do not pass paths containing `$OBSIDIAN_VAULT_PATH` to `read_file`, `write_file`, `patch`, or `search_files`; resolve the vault path first and pass a concrete absolute path. Vault paths may contain spaces, which is another reason to prefer file tools over shell commands.

If the vault path is unknown, `terminal` is acceptable for resolving `OBSIDIAN_VAULT_PATH` or checking whether the fallback path exists. Once the path is known, switch back to file tools.

## Read a note

Use `read_file` with the resolved absolute path to the note. Prefer this over `cat` because it provides line numbers and pagination.

## List notes

Use `search_files` with `target: "files"` and the resolved vault path. Prefer this over `find` or `ls`.

- To list all markdown notes, use `pattern: "*.md"` under the vault path.
- To list a subfolder, search under that subfolder's absolute path.

## Search

Use `search_files` for both filename and content searches. Prefer this over `grep`, `find`, or `ls`.

- For filenames, use `search_files` with `target: "files"` and a filename `pattern`.
- For note contents, use `search_files` with `target: "content"`, the content regex as `pattern`, and `file_glob: "*.md"` when you want to restrict matches to markdown notes.

## Create a note

Use `write_file` with the resolved absolute path and the full markdown content. Prefer this over shell heredocs or `echo` because it avoids shell quoting issues and returns structured results.

## Append to a note

Prefer a native file-tool workflow when it is not awkward:

- Read the target note with `read_file`.
- Use `patch` for an anchored append when there is stable context, such as adding a section after an existing heading or appending before a known trailing block.
- Use `write_file` when rewriting the whole note is clearer than constructing a fragile patch.

For an anchored append with `patch`, replace the anchor with the anchor plus the new content.

For a simple append with no stable context, `terminal` is acceptable if it is the clearest safe option.

## Targeted edits

Use `patch` for focused note changes when the current content gives you stable context. Prefer this over shell text rewriting.

## Git / GitHub sync

### Git / GitHub sync

**Credential store location:** The credentials file lives **inside the vault**, at `{vault}/.git/credentials` — NOT `~/.git-credentials` (that's a different path used by other tools). The vault's `.git/config` uses:
```
[credential]
    helper = store --file .git/credentials
```

**Credential file format (HTTPS, not SSH):**
```
https://<your-username>:<GITHUB_PAT>@github.com
```
The token is the GitHub Fine-Grained PAT (starts with `github_pat_`). This is what enables push. If push fails with `Authentication failed`, the credential file is missing or has wrong format — check `{vault}/.git/credentials` first.

### Fully automatic 2-way sync

The vault sync is handled by a `no_agent` cron job (job_id `bf90a489ae7c`) that runs `~/.hermes/scripts/obsidian-sync.sh` every 5 minutes:

1. `git add -A` — stage all changes
2. `git commit` — commit only if there are changes
3. `git fetch origin` + `git rebase origin/main` — absorb changes from other devices (2-way)
4. `git push origin main` — push local commits

**Silence-on-success behavior:** When there are no changes and no conflicts, nothing is delivered anywhere — zero spam. The user only gets a Telegram notification if there was a conflict or push failure.

**Conflict handling:** If rebase fails (same line edited on two devices), the script auto-resolves via `git merge origin/main`. If that also fails, it logs the conflict and the user is notified. Always check `~/.hermes/logs/obsidian-sync.log` when investigating sync issues.

### Log

```
~/.hermes/logs/obsidian-sync.log
```

### Manual sync (if needed)

```bash
bash ~/.hermes/scripts/obsidian-sync.sh
```

### Clone to new device

```bash
git clone https://github.com/<your-username>/<your-vault-repo>.git ~/Documents/Obsidian\ Vault
# On the new device, configure credential helper:
git config credential.helper "store --file ~/.git-credentials"
echo "https://<your-username>:<PAT>@github.com" > ~/.git-credentials
chmod 600 ~/.git-credentials
```

### Note organization: retrokonsole/

For hardware mod notes (PSX, Dreamcast, GameCube, etc.), use **per-console subfolders**:

```
retrokonsole/
├── PSX/
│   ├── PSX - nazwa modyfikacji.md
│   └── assets/
│       └── *.jpg / *.png
├── Dreamcast/
│   ├── Dreamcast - nazwa modyfikacji.md
│   └── assets/
└── GameCube/
    ├── GameCube - nazwa modyfikacji.md
    └── assets/
```

- Markdown notes go **inside** the console folder
- Assets (images, PDFs) go in `assets/` subfolder of that console's folder
- Wikilinks like `![[assets/filename.jpg]]` are vault-root-relative and work as-is after the move — **as long as note and its `assets/` are moved together**
- **Do NOT flatten** — flat `retrokonsole/note.md` + `retrokonsole/assets/` structure is wrong; use per-console folders

### Note style for experienced users

When creating technical/hardware mod notes (electronics, retro consoles, etc.):

- **Concise** — skip step-by-step hand-holding. Assume the user knows how to solder and read schematics.
- Tables > prose for specs and parts lists
- Bullet points > numbered steps for things experienced users will figure out
- Include: what to change, what parts (with TME/Conrad links), photo references
- Skip: safety lectures, tool lists, disassembly play-by-play
- Two to four lines per major section maximum

### Pitfalls

- **Post-commit hook vs cron:** The vault does NOT use a `post-commit` Git hook. Sync runs via cron only. Do not add or recommend a post-commit hook — it would duplicate the cron behavior.
- **`*` wildcard in `.gitignore`:** If `.gitignore` contains `*` before any `!*.md` negation rule, git silently blocks all `.md` files. Fix: keep only specific ignores (e.g. `.obsidian/`, `workspace.json`).
- **Moving notes with wikilinks to a new subfolder breaks image paths:** Wikilinks to `![[assets/foo.jpg]]` are relative to the vault root, not the note. If you move both the `.md` and its `assets/` subfolder together to a new directory, the wikilink stays `![[assets/foo.jpg]]` and works fine. But if you move assets separately (e.g. from `assets/psx-230v/` to `retrokonsole/assets/`), you MUST update the wikilinks in the note — otherwise they 404. Always verify image paths after a move, or keep note + its assets in the same parent directory move.
- **Symlinks in `~/.hermes/scripts/`:** Scripts in `~/.hermes/scripts/` must be real files, not symlinks pointing outside the directory — the cron scheduler validates resolved paths and rejects traversal. Use `cp` to copy, not `ln -s`.
- **Script path for `no_agent` cron jobs:** Scripts must be placed in `~/.hermes/scripts/` (not `~/scripts/`). The scheduler resolves paths relative to `~/.hermes/scripts/`.
- **Delivery platform `origin`:** For `no_agent` scripts, `deliver: "origin"` sends output to the user's origin platform (Telegram). When there are no changes the script outputs `=== No changes ===` which suppresses delivery silently.

### Relocating scattered notes into the vault

If the user has notes in `~/notes/` or similar that belong in the vault:
- Move them into the appropriate vault subfolder with `mv`
- Then `git add -A && git commit` to capture the rename + new structure
- Delete the source files after confirming the move succeeded

## Monthly media bill template

For `Rachunki/` folder: a ready-to-fill monthly media bill template lives at `templates/media-bill-monthly.md`. Copy it, replace `__PERIOD__`, fill in the numbers, save as `Rachunki/YYYY-MM Mieszkanie 3.md`, then `git add -A && git commit`.

## Media uploads (images/video/audio → vault)

When the user asks to upload media to Obsidian (image, video, YouTube):

**Image download:** Imgur direct links (`i.imgur.com/*.png`) return HTTP 429 — try `curl -sL -A "Mozilla/5.0 ..."`. If that also gets blocked, try imgbb (`i.ibb.co/*.png`) which tends to work better as a direct download source. Also try browser navigation as fallback. If all else fails, note the external link in the asset field instead of embedding.

**YouTube:** `yt-dlp` requires deno runtime or browser cookies — if neither is available, use `web_extract` on the video URL for rich metadata (title, channel, duration, key points), then embed the YouTube link in the note body. No local download needed for reference notes.

**Asset path convention for new note:** When creating a note with associated assets, create `assets/<topic>/` folder under the note's parent directory, place the asset there, and use `![[assets/<topic>/filename.ext]]` in the note (vault-root-relative, always works as long as note and its `assets/` share a parent directory).

## YouTube video notes

For YouTube video references, use `web_extract` on the video URL to pull a rich summary (channel, date, duration, key points) — no auth needed. Then embed:
```markdown
[![Video](https://img.youtube.com/vi/<id>/mqdefault.jpg)](<youtube-url>)
```
or a plain link block with extracted metadata. This works even when yt-dlp is unavailable.
