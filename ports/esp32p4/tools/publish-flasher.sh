#!/usr/bin/env bash
# Publica o web flasher no GitHub Pages, com o firmware de uma release.
#
#   ports/esp32p4/tools/publish-flasher.sh            # release esp32p4-* mais recente (sem "rev3" no nome)
#   ports/esp32p4/tools/publish-flasher.sh <tag>      # uma release especifica
#   ports/esp32p4/tools/publish-flasher.sh --dry-run  # so monta o site, sem publicar
#   ports/esp32p4/tools/publish-flasher.sh <tag> --rev3 <tag-v3>
#   ports/esp32p4/tools/publish-flasher.sh --test <tag>   # teste de interfaces de uma release especifica
#   ports/esp32p4/tools/publish-flasher.sh --no-test      # tira o teste de interfaces da pagina
#   ports/esp32p4/tools/publish-flasher.sh --local <dir>  # como --dry-run, com os zips de uma pasta
#
# Monta ports/esp32p4/flasher/ + os zips extraidos e faz push forcado para o
# branch gh-pages do remote origin. O branch gh-pages so contem o site; o
# historico dele nao importa.
#
# Duas familias de chip, uma pasta cada, escolhida pela pagina na conexao:
#
#   firmware/wave_43/     specter-diy-wave_43-*.zip     (v0.x/v1.x)
#   firmware/wave_43_v3/  specter-diy-wave_43_v3-*.zip  (v3.x, P4_REV3=1)
#
#   firmware/test/...     as mesmas duas pastas, da release test-interfaces-*
#                         mais recente. E a opcao "Interface test" da pagina.
#
#   firmware/nightly/...  as mesmas duas pastas, com a compilacao noturna. Quem
#                         atualiza e o tools/publish-nightly.sh; aqui ela so e
#                         copiada do site atual, para nao sumir.
#
#   docs/                 guia de uso, gerado de ports/esp32p4/docs-site
#
# O zip v3.x vem da release <tag-v3> se --rev3 for passado, senao da propria
# <tag>. Sem zip v3.x a pasta fica de fora e a pagina diz que nao ha build.
#
# Precisa do gh autenticado (gh auth login). O GitHub Pages do repositorio deve
# servir o branch gh-pages, pasta raiz.

set -euo pipefail

P4_DIR="$(cd "$(dirname -- "$0")/.." && pwd)"
SPECTER_DIR="$(cd "$P4_DIR/../.." && pwd)"

DRY_RUN=0
TAG=""
REV3_TAG=""
TEST_TAG=""
WITH_TEST=1
LOCAL_DIR=""
while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) DRY_RUN=1 ;;
    --rev3) shift; REV3_TAG="${1:?--rev3 precisa de uma tag}" ;;
    --test) shift; TEST_TAG="${1:?--test precisa de uma tag}" ;;
    --no-test) WITH_TEST=0 ;;
    --local) shift; LOCAL_DIR="$(cd "${1:?--local precisa de uma pasta}" && pwd)"; DRY_RUN=1 ;;
    *) TAG="$1" ;;
  esac
  shift
done

ORIGIN_URL="$(git -C "$SPECTER_DIR" remote get-url origin)"
REPO="$(printf '%s\n' "$ORIGIN_URL" | sed -E 's#^(https://github.com/|git@github.com:)##; s#\.git$##')"

if [ -n "$LOCAL_DIR" ]; then
  # Para ver a pagina antes de a release existir: <dir>/<tag>/*.zip
  TAG="${TAG:?--local precisa tambem da tag}"
elif [ -z "$TAG" ]; then
  TAG="$(gh release list -R "$REPO" --limit 50 --json tagName,publishedAt \
    --jq '[.[] | select(.tagName | startswith("esp32p4-") and (contains("rev3") | not))] | sort_by(.publishedAt) | last | .tagName')"
fi
if [ -z "$TAG" ] || [ "$TAG" = "null" ]; then
  echo "nenhuma release esp32p4-* em $REPO" >&2
  exit 1
fi

if [ "$WITH_TEST" = 0 ]; then
  TEST_TAG=""
elif [ -z "$TEST_TAG" ] && [ -z "$LOCAL_DIR" ]; then
  TEST_TAG="$(gh release list -R "$REPO" --limit 50 --json tagName,publishedAt,isDraft \
    --jq '[.[] | select((.tagName | startswith("test-interfaces-")) and (.isDraft | not))] | sort_by(.publishedAt) | last | .tagName // ""')"
fi

SITE="$(mktemp -d)"
trap 'rm -rf "$SITE"' EXIT

echo "==> Site: $P4_DIR/flasher"
cp -R "$P4_DIR/flasher/." "$SITE/"
# Sem Jekyll: o GitHub Pages serve os arquivos como estao.
touch "$SITE/.nojekyll"

# stage_profile <tag> <padrao do zip> <pasta>: baixa, extrai e grava o
# release.json lido pela pagina. Retorna 1 se a release nao tem o zip.
stage_profile() {
  local tag="$1" pattern="$2" fw="$3" zip f
  local tmp; tmp="$(mktemp -d)"
  if [ -n "$LOCAL_DIR" ]; then
    cp "$LOCAL_DIR/$tag"/$pattern "$tmp/" 2>/dev/null || { rm -rf "$tmp"; return 1; }
  elif ! gh release download "$tag" -R "$REPO" -p "$pattern" -D "$tmp" 2>/dev/null; then
    rm -rf "$tmp"; return 1
  fi
  zip="$(cd "$tmp" && ls $pattern | head -1)"
  mkdir -p "$fw"
  mv "$tmp/$zip" "$fw/"
  rm -rf "$tmp"
  unzip -q "$fw/$zip" -d "$fw"
  for f in flasher_args.json bootloader.bin partition-table.bin; do
    [ -f "$fw/$f" ] || { echo "o zip $zip nao tem $f" >&2; exit 1; }
  done
  # Uma versao com depuracao pelo cabo USB nunca pode ser publicada.
  if grep -qa SPECTER-USB-DEBUG-BUILD "$fw"/*.bin; then
    echo "o zip $zip foi compilado com depuracao pelo USB" >&2; exit 1
  fi
  if [ -n "$LOCAL_DIR" ]; then
    printf '{"tag": "%s", "url": "https://github.com/%s/releases/tag/%s", "zip": "%s"}\n' \
      "$tag" "$REPO" "$tag" "$zip" > "$fw/release.json"
    return 0
  fi
  gh release view "$tag" -R "$REPO" --json tagName,url,publishedAt \
    --jq "{tag: .tagName, url: .url, published: .publishedAt, zip: \"$zip\"}" > "$fw/release.json"
}

echo "==> Firmware v0.x/v1.x: $REPO $TAG"
stage_profile "$TAG" 'specter-diy-wave_43-*.zip' "$SITE/firmware/wave_43" \
  || { echo "a release $TAG nao tem specter-diy-wave_43-*.zip" >&2; exit 1; }

if [ -n "$REV3_TAG" ]; then
  echo "==> Firmware v3.x: $REPO $REV3_TAG"
  stage_profile "$REV3_TAG" 'specter-diy-wave_43_v3-*.zip' "$SITE/firmware/wave_43_v3" \
    || { echo "a release $REV3_TAG nao tem specter-diy-wave_43_v3-*.zip" >&2; exit 1; }
elif stage_profile "$TAG" 'specter-diy-wave_43_v3-*.zip' "$SITE/firmware/wave_43_v3"; then
  echo "==> Firmware v3.x: $REPO $TAG"
else
  echo "==> Sem build v3.x em $TAG: a pagina vai indicar o Custom ZIP"
fi

if [ -n "$TEST_TAG" ]; then
  echo "==> Teste de interfaces: $REPO $TEST_TAG"
  stage_profile "$TEST_TAG" 'specter-diy-wave_43-*.zip' "$SITE/firmware/test/wave_43" \
    || { echo "a release $TEST_TAG nao tem specter-diy-wave_43-*.zip" >&2; exit 1; }
  stage_profile "$TEST_TAG" 'specter-diy-wave_43_v3-*.zip' "$SITE/firmware/test/wave_43_v3" \
    || { echo "a release $TEST_TAG nao tem specter-diy-wave_43_v3-*.zip" >&2; exit 1; }
else
  echo "==> Sem teste de interfaces: a opcao fica desligada na pagina"
fi

# O push abaixo substitui o branch inteiro: leva junto a nightly que esta no ar.
if [ -z "$LOCAL_DIR" ]; then
  git -C "$SPECTER_DIR" fetch -q --depth 1 origin gh-pages
  if git -C "$SPECTER_DIR" cat-file -e FETCH_HEAD:firmware/nightly 2>/dev/null; then
    git -C "$SPECTER_DIR" archive FETCH_HEAD firmware/nightly | tar -x -C "$SITE"
    echo "==> Nightly mantida"
  fi
fi

# Guia de uso. Vai junto porque o push abaixo substitui o branch inteiro.
DOCS_VENV="$SPECTER_DIR/ports/esp32p4/deps/docs-venv"
[ -x "$DOCS_VENV/bin/mkdocs" ] || python3 -m venv "$DOCS_VENV"
"$DOCS_VENV/bin/pip" install -q --disable-pip-version-check -r "$SPECTER_DIR/ports/esp32p4/docs-site/requirements.txt"
NO_MKDOCS_2_WARNING=1 "$DOCS_VENV/bin/mkdocs" build -q --strict \
  -f "$SPECTER_DIR/ports/esp32p4/docs-site/mkdocs.yml" -d "$SITE/docs"
echo "==> Guia de uso em docs/"

if [ "$DRY_RUN" = 1 ]; then
  KEEP="$SPECTER_DIR/ports/esp32p4/deps/flasher-site"
  rm -rf "$KEEP"; mkdir -p "$(dirname "$KEEP")"; cp -R "$SITE" "$KEEP"
  echo "==> Dry run: site montado em $KEEP"
  exit 0
fi

echo "==> Publicando no branch gh-pages de $REPO"
cd "$SITE"
git init -q
git checkout -q -b gh-pages
git add -A
git commit -q -m "Publish web flasher with $TAG${REV3_TAG:+ and $REV3_TAG}${TEST_TAG:+ and $TEST_TAG}"
# Usa a autenticacao do gh para o push, sem depender do credential helper do git.
git -c credential.helper= -c credential.helper='!gh auth git-credential' \
  push -q --force "$ORIGIN_URL" gh-pages

OWNER="${REPO%%/*}"
NAME="${REPO#*/}"
echo "==> Pronto: https://${OWNER}.github.io/${NAME}/"
