#!/bin/zsh
# Projet ETICS - reprise de toute la partie LLM du corpus, a relancer chaque jour apres la remise a zero du quota.
# Chaque script reprend la ou il s'est arrete ; si le quota est atteint, le script s'arrete et on relance le lendemain.
#   05  fiches + roles (documents manquants)   05c propositions pour les desaccords   05b role final
#   03  verdicts Detoxify recalcules avec les roles finaux   06  tactiques + decision finale
# Usage (depuis Projet_Etics_BD/Projet_Etics_BD) : zsh scripts/reprise_llm.sh
set -e
cd "$(dirname "$0")/.."
source ~/.zshrc >/dev/null 2>&1 || true
export ETICS_LLM_MODELS="gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3.1-flash-lite-preview,gemini-3-flash-preview,gemma-4-26b-a4b-it"
PY=~/venvs/etics/bin/python
caffeinate -i $PY -u scripts/05_llm_fiches.py
$PY scripts/05c_propositions_roles.py
$PY scripts/05b_role_final.py
$PY scripts/03_moderation_toxicite.py --verdict-seul | head -3
caffeinate -i $PY -u scripts/06_llm_tactiques_decision.py
