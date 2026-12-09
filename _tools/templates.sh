#!/bin/sh
# Gera, recalcula (LibreOffice) e empacota os modelos. Uso: sh _tools/templates.sh /caminho/para/recalc.py
set -e
python3 _tools/gerar-templates.py
for f in assets/templates/*.xlsx api/_arquivos/*.xlsx; do python3 "$1" "$f" 180 >/dev/null; done
python3 -c "import importlib.util as u;s=u.spec_from_file_location('g','_tools/gerar-templates.py');g=u.module_from_spec(s);s.loader.exec_module(g);g.pacote()"
