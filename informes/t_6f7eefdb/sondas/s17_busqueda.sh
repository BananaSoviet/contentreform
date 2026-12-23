#!/usr/bin/env bash
# Busqueda en fuentes de la comunidad (evidencia literal). Solo lectura.
K=/c/Proyectos/dev/contentreform-kit
P=/c/Proyectos/dev
B=/d/Proyectos-build/contentreform-kit-build/t_6f7eefdb/comunidad
echo "## 1) donde estan las referencias locales"
echo "\$ ls -ld $K/build/refs"; ls -ld "$K/build/refs" 2>&1
echo "\$ ls $P/pokopia-f2/taller/refs"; ls "$P/pokopia-f2/taller/refs" 2>&1
echo "\$ ls $P/pokopia-f3/taller/refs"; ls "$P/pokopia-f3/taller/refs" 2>&1
echo "\$ ls $P/pokopia-tools/build/pokohex"; ls "$P/pokopia-tools/build/pokohex" 2>&1
echo "\$ ls $P/pokopia-stgdat/taller/pokohex"; ls "$P/pokopia-stgdat/taller/pokohex" 2>&1
echo "\$ cd $P/pokopia-tools/build/pokohex; git log -1 --format=%h%x20%s; git remote get-url origin"; (cd "$P/pokopia-tools/build/pokohex" && git log -1 --format='%h %s' && git remote get-url origin) 2>&1

echo; echo "## 2) textpool en las referencias locales (antes de la busqueda web): 0 lineas"
echo "\$ grep -rniE '\btextpool\b|\btext_pool\b' $P/pokopia-tools/build/pokohex $P/pokopia-f2/taller/refs $P/pokopia-stgdat/taller/pokohex --include=*.cs --include=*.md --include=*.py --include=*.json | wc -l"
grep -rniE '\btextpool\b|\btext_pool\b' "$P/pokopia-tools/build/pokohex" "$P/pokopia-f2/taller/refs" "$P/pokopia-stgdat/taller/pokohex" --include=*.cs --include=*.md --include=*.py --include=*.json 2>/dev/null | wc -l

echo; echo "## 3) PokoHex (main, commit del tarball 2de3651): ids de tabla que lee de fijo"
echo "\$ grep -rnE 'archive\.Read\(|ReadNames\(|ReadTable\(|GetItemList\(' .../PokoHex.Parsing"
grep -rnE 'archive\.Read\(|ReadNames\(|ReadTable\(|GetItemList\(' $B/pokohex-main/berichan-PokoHex-2de3651/PokoHex.Parsing --include=*.cs | sed "s#$B/##" | head -40

echo; echo "## 4) esas geometrias en el dump 3.0.0 de esta tarjeta (contradicen a PokoHex)"
echo "  id raw_size es_tabla count/version"
cd "$K"
.venv/Scripts/python.exe - <<'PY'
import sys
sys.path.insert(0, "C:/Proyectos/dev/contentreform-kit")
from pokopia.container import ktgl
from pokopia.tables import textpool
ROM = "C:/games/switch2/Recompia-0.25.5/nup_dump/base/romfs"
idx = ktgl.read_index(ROM + "/LI_C0_R.IDX"); bd = ktgl.read_file(ROM + "/LD_C0_R.BIN")
for i in (4942, 2332, 4933, 4537, 5059, 4870, 4141, 4454, 4646, 4650):
    b = ktgl.unpack_entry(bd, idx[i], i)
    t = textpool.es_tabla(b)
    print("  #%d %d %s" % (i, len(b), (t.count, t.version) if t else None))
PY

echo; echo "## 5) repos de la comunidad consultados por API (descripcion y ultimo push) y grep de textpool/pokopia"
echo "\$ gh api repos/{berichan/PokoHex,umin135/KashiraModManager,DeathChaos25/fdata_dump,eArmada8/yumia_fdata_tools} --jq ..."
for r in berichan/PokoHex umin135/KashiraModManager DeathChaos25/fdata_dump eArmada8/yumia_fdata_tools; do gh api repos/$r --jq '"  '$r' | "+(.description//"-")+" | pushed "+.pushed_at' 2>&1; done
echo "\$ grep -rniE 'textpool|pokopia' $B/KashiraModManager $B/fdata_dump $B/yumia_fdata_tools | wc -l (sin .git)"
for d in KashiraModManager fdata_dump yumia_fdata_tools; do echo -n "  $d: "; grep -rniE 'textpool|pokopia' "$B/$d" --exclude-dir=.git 2>/dev/null | wc -l; done

echo; echo "## 6) catalogo comunitario encontrado: ChicoEevee/PokopiaTexts"
echo "\$ gh api repos/ChicoEevee/PokopiaTexts/commits?per_page=3 --jq ..."
gh api 'repos/ChicoEevee/PokopiaTexts/commits?per_page=3' --jq '.[] | "  "+.sha[0:8]+" "+.commit.author.date+" "+.commit.message' 2>&1
echo "\$ tarball: sha256sum $B/pokopia-texts.tar.gz"
sha256sum "$B/pokopia-texts.tar.gz"
echo "\$ ls <tarball>: 9 dirs de idioma + all; ficheros JSON"
for d in all de en es fr it ja ko zh-Hans zh-Hant; do echo -n "  $d: "; ls "$B/ChicoEevee-PokopiaTexts-4941282/$d" | wc -l; done

echo; echo "## 7) eden/yuzu local (fork-src) y otros repos: sin datos de textpool"
echo "\$ grep -rniE '\btextpool\b|\btext_pool\b' $P/Switch2/fork-src $P/pokopia-native $P/eden-trace | wc -l"
grep -rniE '\btextpool\b|\btext_pool\b' "$P/Switch2/fork-src" "$P/pokopia-native" "$P/eden-trace" 2>/dev/null | wc -l
