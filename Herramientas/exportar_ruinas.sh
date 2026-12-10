#!/bin/bash
# Exporta las ruinas de cada estilo, uno por Blender (≈25 min cada uno). Salta los que ya tienen su FBX.
# Con «--esperar <archivo>», antes espera a que ese archivo (la salida de otro lote, p. ej. exportar_heroes.sh) diga «fin».
# NUNCA a la vez que una compilación de Unity.
#   bash Herramientas/exportar_ruinas.sh [--esperar archivo] [estilos separados por comas]
PROY="$(cd "$(dirname "$0")/.." && pwd)"
if [ "${1:-}" = "--esperar" ]; then
  while ! grep -q " fin$" "$2" 2>/dev/null; do sleep 60; done
  shift 2
fi
SAL="$PROY/Modelado/Ruinas"
BL="/c/Program Files/Blender Foundation/Blender 5.1/blender.exe"
mkdir -p "$SAL/r"
IFS=',' read -ra ESTILOS <<< "${1:-celta,nordico,persa,nilotico}"
for e in "${ESTILOS[@]}"; do
  if [ -f "$SAL/${e}_ruinas.fbx" ]; then echo "ya está: $e"; continue; fi
  echo "$(date +%H:%M) $e"
  "$BL" --background --factory-startup --python "$PROY/Herramientas/blender_ruinas.py" -- --estilo "$e" \
      --salida "$(cygpath -m "$SAL")" --renders "$(cygpath -m "$SAL/r")" > "$SAL/$e.log" 2>&1
  if [ -f "$SAL/${e}_ruinas.fbx" ]; then grep -E "EXPORTADO" "$SAL/$e.log" | sed 's/^/   /'
  else echo "   FALLO: $e"; grep -E "Traceback|Error" -A3 "$SAL/$e.log" | tail -6 | sed 's/^/   /'; fi
done
echo "$(date +%H:%M) fin"
