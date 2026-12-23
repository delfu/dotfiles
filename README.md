#  Dot Files for Delong

Inspired by [ryanb](https://github.com/ryanb/dotfiles) and [skwp](https://github.com/skwp/dotfiles)

## Install

You need Git and an existing `python3` to run the installer.

```
git clone https://github.com/delfu/dotfiles.git
cd dotfiles
python3 install.py
```

The installer sets up oh-my-zsh, Homebrew and selected packages from `Brewfile`.
It copies custom git commands into `~/.local/bin` and dotfiles into `$HOME`,
then offers to create an ed25519 SSH key and make zsh your default shell.

GitHub CLI (`gh`) is selected by default. On a new machine, sign in with
`gh auth login` once. Run `git pr` to open the pull request form in your browser.

Homebrew package versions are unpinned. The full installer sets the following
runtime defaults. Use `--dotfiles-only` to skip runtime setup.

- nvm defaults to Node.js 24 with its bundled npm. The patch version can vary.
  zsh switches Node versions automatically for projects with a `.nvmrc`.
- Corepack defaults to pnpm 10.33.2. A project's `packageManager` field in
  `package.json` overrides that default.
- If you select `uv`, it installs Python 3.14 as the default and pins 3.14
  globally for uv. Use `uv run python` to follow a project's `.python-version`.

To add a package, add it to `Brewfile` and rerun `python3 install.py`.
The installer shows a checkbox list: use Up/Down to move, Space to toggle
packages, Enter to continue, and q or Escape to quit. It uses Python's built-in
`curses` module, with no extra Python dependencies. Neovim is selected by default; toggle
Vim and Neovim to choose either, both, or neither. Unchecked packages are left
alone, not uninstalled. Running `brew bundle` directly installs all entries.

The installer skips Homebrew's Vorssaint installation when
`/Applications/Vorssaint.app` already exists, leaving that app in place.
Other Homebrew installation failures still stop setup.

Options:

- `--dotfiles-only` just copy dotfiles and git commands, skip installs and account setup
- `--skip-skills` omit `agents/skills` from the menu and leave skills, skill
  symlinks, ECC profiles and the edit hook untouched
- `--dry-run` print what would happen without changing anything
- `--editor vim` or `--editor neovim` skip only the package menu and select that editor.
  Other packages remain selected. Dry runs and noninteractive runs skip both
  menus and use the defaults unless overridden by a flag.

Only selected editors' configurations are copied. Neovim's `init.lua` and
`lazy-lock.json` live in `nvim/` and install into `~/.config/nvim/`; `sync.py`
copies changes back. Plugins download through lazy.nvim on first launch, which
needs network access. `universal-ctags` supports Tagbar. Launch Neovim with `nvim`
or Vim with `vim`.

Dotfiles are **copied**, not symlinked, so editing `~/.zshrc` etc. doesn't touch
this repo. Changes you want to keep have to be copied back with `sync.py`. Any
existing file that differs is replaced, with no backup.

Machine- or work-specific shell settings go in `~/.zshrc.local`, which `zshrc`
sources if it exists. `install.py` asks for `git user.email` per machine;
press Enter to keep the existing email, including when replacing `~/.gitconfig`.

Leave `agents/skills` checked to open the [skills checklist](#restore-codex-skills).

## Sync back

To pull edits made in `$HOME` back into the repo on a machine that's already set up:

```
python3 sync.py
```

Except for agent config, it copies every file `install.py` installs back to its place in
the repo, deletions included, and leaves the changes uncommitted so you can review them with `git diff`.
It asks before adding or removing a git command. It never copies
`git user.email`. At the end it lists added lines that look work specific: lines
that mention your git email's company domain, plus any `--flag REGEX` you pass.
Use `--dry-run` to preview.

## macOS settings

- **Keyboard shortcuts** (System Settings > Keyboard > Keyboard Shortcuts) live in
  `macos/symbolichotkeys.plist`. `install.py` loads them and `sync.py` exports them
  back. A few only take effect after logging out.
- **Vorssaint** settings live in `macos/vorssaint.plist`, a file exported from
  Vorssaint's Settings > Advanced. On a fresh install, `install.py` loads it before
  Vorssaint first runs. If Vorssaint is already set up, import the file from the app.
  `sync.py` can't export it, so re-export from the app when you change something.
- **Alfred** is installed from the Brewfile. To carry its settings across, point it at a
  synced folder in Alfred > Advanced > Syncing.

## Agent config

`~/.agents` holds the rules and config shared by every coding agent, and `agents/`
in this repo mirrors it:

- `AGENTS.md`: general workflow and preferences
- `rules/`: rules for specific file types, listed at the end of `AGENTS.md`
- `skills/`: skills
- `scripts/`: scripts that agent hooks run
- `claude/`: Claude Code's own `settings.json` and `mods/`

Each agent looks in its own places, so `install.py` copies `agents/` to `~/.agents`
and creates these symlinks:

- `~/AGENTS.md`, `~/.codex/AGENTS.md`, `~/.claude/CLAUDE.md` -> `~/.agents/AGENTS.md`
- `~/.claude/rules` -> `~/.agents/rules`
- `~/.claude/skills`, `~/.cursor/skills` -> `~/.agents/skills`
- `~/.claude/settings.json` -> `~/.agents/claude/settings.json`
- `~/.claude/mods` -> `~/.agents/claude/mods`

To support another agent, add its symlinks to `SYMLINKS` in `install.py`. Config that
only one agent understands goes in `agents/<agent>/`.

Codex reads skills from `~/.agents/skills` directly. It has no rules per file type, so
`AGENTS.md` tells agents which rule file to read. `~/.codex/config.toml` and
`~/.codex/rules` (command approvals) are written by Codex per machine and aren't shared.

Each agent entry has its own checkbox in the installer, selected by default.
Uncheck an entry to leave its existing files and related symlinks untouched.
The same menu is available with `--dotfiles-only`. `--editor`, dry runs, and
noninteractive runs keep the default agent entries unless overridden by a flag.

Rules, scripts, skills and mods are installed one at a time, so ones that only exist on
a machine (like workplace skills) are left in place.

`sync.py` skips agent config, because much of `~/.agents` is workplace specific. Ask an
agent to bring generic edits from `~/.agents` back into `agents/`. This repo is public, so
keep company and project details out.

The Terminal.app color scheme (`colors.terminal`) has to be imported by hand in
Terminal > Settings > Profiles.

## Restore Codex skills

`python3 install.py` includes a second checklist for skills by default. Use
Space to toggle one entry, `a` to clear or select all and Enter to continue.
Unchecked entries stay untouched. With `--dotfiles-only`, the checklist offers
only checked-in skills and skips downloads, ECC profiles and the edit hook.

- One checked ECC entry includes 26 skills, nine profiles under `~/.codex/agents`
  and the macOS edit hook. With `--dotfiles-only` it includes just the 15 local
  skills. Set `CODEX_HOME` to change the Codex destination.
- `unslop-pr` has its own checkbox and starts checked. Skills install under
  `~/.agents/skills`. Downloads use curl.
- Visualize Studio starts unchecked. It needs Git, Node.js 24+ and pnpm 10.
  For browser checks install Chrome or Chromium, or set `CHROME_PATH`.
  On macOS the browser helper also checks the Playwright cache.
  Allow about 700 MB locally plus package caches. No dependencies or gallery
  files are committed to this repo.
- Start a new Codex session and check the skill picker for your selections.
  If you chose ECC setup on macOS, open `/hooks`, review `ecc-checks.py` and
  trust that entry if you want automatic checks. No trust settings are imported.
- The hook checks Codex patches to JS/TS in eligible projects. It can format
  edited lines with Prettier, run TypeScript and flag debug statements.
  It skips unsupported local tool versions. The helper uses macOS sandboxing
  and needs local Node for the JavaScript tools.

The restore keeps unrelated skills, agents and hook groups. Changed entries
are backed up under `~/.agents/.previous-*`. Review those before deleting them.
The installer never imports credentials, chat history or `config.toml`.
Each run downloads and verifies only the archives needed for your selection.

### Updating the pinned versions

- [Everything Claude Code](https://github.com/WorldFlowAI/everything-claude-code/tree/432485ba6b92c14fb357276a98957f348bcff9ee)
  supplies eleven Markdown guides. `agents/setup/ecc.py` adapts them for local
  use. The other fifteen shortcuts and nine roles are maintained here.
  No upstream scripts, global rules or external integrations are activated.
- [Visualize](https://github.com/Aaryan1524/Visualize/tree/f64426ae1174c13d8d6399a131d97b6b77b20c8d)
  is installed as `visualize-studio`. The patch keeps session-log access off
  by default and removes unsafe browser flags. pnpm uses the frozen lockfile
  with package scripts disabled.

Review upstream changes before updating the revisions and SHA-256 checksums
in `agents/setup/`. Run `python3 -m unittest agents.setup.test_restore test_runtimes` and
test a clean restore in a disposable home before sharing changes.

## Uninstall

If you installed the ECC hook, first disable its entry in `/hooks`. Remove only
that entry from `~/.codex/hooks.json`, its `hooks/ecc-checks.py` helper and
the `agents/ecc-*.toml` profiles. Check `~/.agents/.previous-*` for backups.

Double check the contents of the files before removing them so you don't lose custom settings.

```
rm -rf ~/.vim ~/.oh-my-zsh
rm ~/.vimrc ~/.zshrc ~/.gitconfig ~/.gitignore_global
rm ~/AGENTS.md ~/.codex/AGENTS.md ~/.claude/CLAUDE.md ~/.claude/rules ~/.claude/skills ~/.claude/mods ~/.claude/settings.json ~/.cursor/skills
rm -rf ~/.agents
rm ~/.local/bin/git-prom ~/.local/bin/git-undo ~/.local/bin/git-unstage
chsh -s /bin/bash # change back to Bash if you want
```
