#!/bin/zsh
# ETICS - lance tout ce qu'il faut pour la demo, dans l'ordre.
# Utilisation (depuis n'importe quel dossier) :
#   ~/Downloads/EI2D/DBA/ETICS\ V2/Projet_Etics_BD/Projet_Etics_BD/lancer_demo.sh
# Options :
#   --sans-oracle   ne demarre pas Docker ni Oracle (l'application marche sans)
#   --documents     ouvre aussi la presentation, le PDF INT010 et SQL Developer
# Ctrl+C arrete l'application. Oracle reste allume : docker stop oracle-tp pour l'arreter.

PROJET="${0:A:h}"
cd "$PROJET" || exit 1

SANS_ORACLE=0
DOCUMENTS=0
for a in "$@"; do
  case "$a" in
    --sans-oracle) SANS_ORACLE=1 ;;
    --documents)   DOCUMENTS=1 ;;
    *) echo "Option inconnue : $a"; exit 1 ;;
  esac
done

ok()   { print -P "%F{green}[OK]%f $1"; }
info() { print -P "%F{blue}[..]%f $1"; }
warn() { print -P "%F{yellow}[!!]%f $1"; }
ko()   { print -P "%F{red}[KO]%f $1"; }

PY=~/venvs/etics/bin/python
ST=~/venvs/etics/bin/streamlit
PORT=8501

echo "=== ETICS : lancement de la demo ==="
echo "Dossier : $PROJET"

# 1. Environnement Python
if [[ ! -x $ST ]]; then
  ko "Environnement Python introuvable ($ST)."
  exit 1
fi
ok "Environnement Python"

# 2. Cle Gemini (jamais affichee)
if [[ -z "$GEMINI_API_KEY" ]]; then
  source ~/.zshrc >/dev/null 2>&1
fi
if [[ -n "$GEMINI_API_KEY" ]]; then
  ok "Cle Gemini presente"
else
  warn "Cle Gemini absente : utiliser 'Analyse rapide sans LLM' dans l'application."
fi

# 3. Docker puis Oracle
if (( SANS_ORACLE )); then
  info "Oracle ignore (--sans-oracle)"
else
  if ! docker info >/dev/null 2>&1; then
    info "Ouverture de Docker Desktop..."
    open -a Docker
    for i in {1..60}; do
      docker info >/dev/null 2>&1 && break
      sleep 2
    done
  fi
  if ! docker info >/dev/null 2>&1; then
    ko "Docker ne repond pas. Ouvrir Docker Desktop a la main, puis relancer ce script."
    warn "On continue sans Oracle : l'application marche quand meme."
  else
    ok "Docker"
    docker start oracle-tp >/dev/null 2>&1
    info "Attente d'Oracle (jusqu'a 3 minutes)..."
    etat=""
    for i in {1..90}; do
      etat=$(docker inspect -f '{{.State.Health.Status}}' oracle-tp 2>/dev/null)
      [[ "$etat" == "healthy" ]] && break
      sleep 2
    done
    if [[ "$etat" == "healthy" ]]; then
      ok "Oracle pret (conteneur oracle-tp, port 1521)"
    else
      warn "Oracle pas encore pret (etat : ${etat:-inconnu}). Attendre un peu avant SQL Developer."
    fi
  fi
fi

# 4. Fichiers de la demo
manque=0
for f in bd/decision_finale.csv bd/repliques.csv rag/embeddings.npy PDF_TEST/TEST_toxique.pdf PDF_TEST/TEST_bon.pdf; do
  [[ -f $f ]] || { ko "Fichier manquant : $f"; manque=1; }
done
(( manque )) || ok "Donnees et PDF de test presents"

# 5. Documents a ouvrir (option)
if (( DOCUMENTS )); then
  [[ -f livrables/ETICS_presentation_finale.pdf ]] && open livrables/ETICS_presentation_finale.pdf
  [[ -f documents/pdf/interrogatoire/INT010.pdf ]] && open documents/pdf/interrogatoire/INT010.pdf
  [[ -d /Applications/SQLDeveloper.app ]] && open -a SQLDeveloper
  open PDF_TEST
  ok "Presentation, INT010.pdf, dossier PDF_TEST et SQL Developer ouverts (requetes : demo/requetes_demo.sql)"
fi

# 6. Application Streamlit
if lsof -iTCP:$PORT -sTCP:LISTEN >/dev/null 2>&1; then
  ok "L'application tourne deja : http://localhost:$PORT"
  open "http://localhost:$PORT"
  exit 0
fi

echo
ok "Lancement de l'application : http://localhost:$PORT  (Ctrl+C pour arreter)"
echo "Test rapide : onglet 'Analyser un dossier', deposer PDF_TEST/TEST_toxique.pdf -> TOXIQUE"
echo
( sleep 4; open "http://localhost:$PORT" ) &
HF_HUB_OFFLINE=1 exec $ST run --server.port $PORT --server.headless true scripts/app_etics.py
