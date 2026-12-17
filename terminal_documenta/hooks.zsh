# Cargado por `td start`: tu configuración normal de zsh + marcas invisibles
# (secuencias OSC 7770) que dicen dónde empieza cada comando y cómo acabó.
# ZDOTDIR se queda apuntando aquí: si tu .zshrc relanza la shell (p. ej. con `exec script`),
# la nueva vuelve a cargar estos hooks. Solo se fija dónde guarda oh-my-zsh su caché.
: ${ZSH_COMPDUMP:=$HOME/.zcompdump-${HOST%%.*}-$ZSH_VERSION}
[[ -f $HOME/.zshrc ]] && source $HOME/.zshrc

autoload -Uz add-zsh-hook

_td_preexec() {
  printf '\e]7770;C;%s;%s\a' "$(print -rn -- "$1" | base64 -w0)" "$(print -rn -- "$PWD" | base64 -w0)"
}

_td_precmd() {
  printf '\e]7770;E;%s\a' "$?"
}

add-zsh-hook preexec _td_preexec
# El primero de la lista, para leer $? antes de que otro hook lo cambie.
precmd_functions=(_td_precmd ${precmd_functions:#_td_precmd})

PROMPT="%F{red}(td)%f $PROMPT"
