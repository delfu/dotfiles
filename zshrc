# Path to your oh-my-zsh configuration.
ZSH=$HOME/.oh-my-zsh

# Set name of the theme to load.
# Look in ~/.oh-my-zsh/themes/
# Optionally, if you set this to "random", it'll load a random theme each
# time that oh-my-zsh is loaded.
ZSH_THEME="miloshadzic"

# Example aliases
# alias zshconfig="mate ~/.zshrc"
# alias ohmyzsh="mate ~/.oh-my-zsh"

# Set to this to use case-sensitive completion
# CASE_SENSITIVE="true"

# Comment this out to disable weekly auto-update checks
# DISABLE_AUTO_UPDATE="true"

# Uncomment following line if you want to disable colors in ls
# DISABLE_LS_COLORS="true"

# Uncomment following line if you want to disable autosetting terminal title.
# DISABLE_AUTO_TITLE="true"

# Uncomment following line if you want red dots to be displayed while waiting for completion
COMPLETION_WAITING_DOTS="true"

# Which plugins would you like to load? (plugins can be found in ~/.oh-my-zsh/plugins/*)
# Custom plugins may be added to ~/.oh-my-zsh/custom/plugins/
# Example format: plugins=(rails git textmate ruby lighthouse)
plugins=(git macos git-extras brew)

source $ZSH/oh-my-zsh.sh
# Customize to your needs...
typeset -U path fpath  # dedupe PATH entries

# Homebrew (Apple Silicon). Login shells usually get this from ~/.zprofile too.
[[ -x /opt/homebrew/bin/brew ]] && eval "$(/opt/homebrew/bin/brew shellenv)"
export PATH="$HOME/.local/bin:$PATH"

autoload -Uz compinit && compinit

##############
# LS Alias   #
##############

function dircolors() {
	LS_COLORS='rs=0:di=01;35:ln=01;36:ex=01;32:*.tar=01;31:*.tgz=01;31:*.arj=01;31:*.taz=01;31:*.lzh=01;31:*.lzma=01;31:*.tlz=01;31:*.txz=01;31:*.zip=01;31:*.z=01;31:*.Z=01;31:*.dz=01;31:*.gz=01;31:*.lz=01;31:*.xz=01;31:*.bz2=01;31:*.bz=01;31:*.tbz=01;31:*.tbz2=01;31:*.tz=01;31:*.deb=01;31:*.rpm=01;31:*.jar=01;31:*.war=01;31:*.ear=01;31:*.sar=01;31:*.rar=01;31:*.ace=01;31:*.zoo=01;31:*.cpio=01;31:*.7z=01;31:*.rz=01;31:*.jpg=01;35:*.jpeg=01;35:*.gif=01;35:*.bmp=01;35:*.pbm=01;35:*.pgm=01;35:*.ppm=01;35:*.tga=01;35:*.xbm=01;35:*.xpm=01;35:*.tif=01;35:*.tiff=01;35:*.png=01;35:*.svg=01;35:*.svgz=01;35:*.mng=01;35:*.pcx=01;35:*.mov=01;35:*.mpg=01;35:*.mpeg=01;35:*.m2v=01;35:*.mkv=01;35:*.webm=01;35:*.ogm=01;35:*.mp4=01;35:*.m4v=01;35:*.mp4v=01;35:*.vob=01;35:*.qt=01;35:*.nuv=01;35:*.wmv=01;35:*.asf=01;35:*.rm=01;35:*.rmvb=01;35:*.flc=01;35:*.avi=01;35:*.fli=01;35:*.flv=01;35:*.gl=01;35:*.dl=01;35:*.xcf=01;35:*.xwd=01;35:*.yuv=01;35:*.cgm=01;35:*.emf=01;35:*.axv=01;35:*.anx=01;35:*.ogv=01;35:*.ogx=01;35:*.aac=00;36:*.au=00;36:*.flac=00;36:*.mid=00;36:*.midi=00;36:*.mka=00;36:*.mp3=00;36:*.mpc=00;36:*.ogg=00;36:*.ra=00;36:*.wav=00;36:*.axa=00;36:*.oga=00;36:*.spx=00;36:*.xspf=00;36:';
	export LS_COLORS
}
dircolors

#################
# General Alias #
#################

alias claer='clear'			# autocorrect bad spelling
alias cd='cd -P' # true path
alias pwd='pwd -P' # true path
alias clip='clipcopy'
alias it='git'
alias less='bat' # use bat instead, has syntax highlighting
alias x='exit'
alias gti='git' # cuz dyslexic
alias python="python3"
function ggb() {
	git grep --cached -n -e $1 -- . | awk '{split($1,a,":"); print " -L" a[2] ",+1 "  a[1]}' | xargs -L 1 git --no-pager blame
}

#################
# Git worktrees #
#################

# `git wt <branch>` jumps to the worktree on that branch, `git wt -` back to the
# main checkout, and `git close` in a worktree lands you in the main checkout
# after removing it. git-commands/git-wt and git-close find the path; this
# wrapper does the cd, which a git command can't do for your shell.
function git() {
	if [[ $1 == wt && -n $2 && $2 != --* ]]; then
		local dir
		dir=$(command git wt "${@:2}") && cd "$dir"
	elif [[ $1 == close ]]; then
		# cd even when a later step fails: the worktree may already be gone
		local dir rc
		dir=$(command git close "${@:2}")
		rc=$?
		[[ -n $dir ]] && cd "$dir"
		return $rc
	else
		command git "$@"
	fi
}
# tab completion for `git wt`, for zsh's git completion and git-completion.bash
_git-wt() { compadd -M 'l:|=* r:|=*' -- ${(f)"$(command git wt --branches)"} }
_git_wt() { __gitcomp_nl "$(command git wt --branches)" }
zstyle ':completion:*:*:git:*' user-commands wt:'jump to a worktree by branch name'

# Prompt: in a linked worktree, show "⎇ <repo>" (plus the current subdir)
# instead of the worktree's folder name, which is just a slug.
function _prompt_dir_precmd() {
	local -a info
	info=("${(@f)$(git rev-parse --path-format=absolute --git-dir --git-common-dir --show-toplevel 2>/dev/null)}")
	if (( ${#info} == 3 )) && [[ ${info[1]} != ${info[2]} ]]; then
		# common dir is /path/<repo>/.git (or /path/<repo>.git when bare)
		local repo=${info[2]:t}
		[[ $repo == .git ]] && repo=${info[2]:h:t} || repo=${repo%.git}
		_prompt_dir="%{$fg[magenta]%}⎇ ${repo//\%/%%}%{$reset_color%}"
		[[ ${PWD:A} != ${info[3]} ]] && _prompt_dir+=" %{$fg[cyan]%}%1~%{$reset_color%}"
	else
		_prompt_dir="%{$fg[cyan]%}%1~%{$reset_color%}"
	fi
}
autoload -U add-zsh-hook
add-zsh-hook precmd _prompt_dir_precmd
PROMPT='${_prompt_dir}%{$fg[red]%}|%{$reset_color%}$(git_prompt_info)%{$fg[cyan]%}⇒%{$reset_color%} '

export GOPATH="$HOME/go"
export PATH="$GOPATH/bin:$PATH"
export PKG_CONFIG_PATH="/opt/homebrew/opt/zlib/lib/pkgconfig:/opt/homebrew/opt/openssl@3/lib/pkgconfig:$PKG_CONFIG_PATH"

command -v rbenv >/dev/null && eval "$(rbenv init - zsh)"

# Machine- or work-specific settings (AWS profiles, company tooling, etc.) go in
# ~/.zshrc.local, which is not tracked in this repo.
[[ -f ~/.zshrc.local ]] && source ~/.zshrc.local

# Keep uv defaults ahead of Homebrew, but respect active virtual environments.
path=("$HOME/.local/bin" $path)
[[ -n "$VIRTUAL_ENV" ]] && path=("$VIRTUAL_ENV/bin" $path)

# nvm: load it here (not only in ~/.zprofile) so non-login shells get it too,
# then auto-switch node versions based on .nvmrc
export NVM_DIR="$HOME/.nvm"
if [[ -s "$NVM_DIR/nvm.sh" ]]; then
  source "$NVM_DIR/nvm.sh" --no-use
  autoload -U add-zsh-hook
  load-nvmrc() {
    local node_version="$(nvm version)"
    local nvmrc_path="$(nvm_find_nvmrc)"

    if [ -n "$nvmrc_path" ]; then
      local nvmrc_node_version=$(nvm version "$(cat "${nvmrc_path}")")

      if [ "$nvmrc_node_version" = "N/A" ]; then
        nvm install
      elif [ "$nvmrc_node_version" != "$node_version" ]; then
        nvm use
      fi
    elif [ "$node_version" != "$(nvm version default)" ]; then
      nvm use --silent default
    fi
    [[ -n "$NVM_BIN" ]] && path=("$NVM_BIN" $path)
  }
  add-zsh-hook chpwd load-nvmrc
  load-nvmrc
fi
