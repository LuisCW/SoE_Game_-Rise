#!/bin/bash
# Exporta los héroes sin modelo del autor (tropas_heroes.py), uno por Blender (si uno falla, los demás siguen; no se acumula
# memoria). Se puede cortar y volver a lanzar: salta los que ya tienen su FBX. NUNCA a la vez que una compilación de Unity.
#   bash Herramientas/exportar_heroes.sh [carpeta_salida] [ids separados por comas, en orden]
PROY="$(cd "$(dirname "$0")/.." && pwd)"
SAL="${1:-$PROY/Modelado/Heroes_gen}"
BL="/c/Program Files/Blender Foundation/Blender 5.1/blender.exe"
mkdir -p "$SAL/r"
ORDEN="${2:-alessia,eirik,freya,harald,darius,ezana,nadia,lauren,aren,magnus,mehran,zainab,cyrus,farid,sahir,alrik}"
IFS=',' read -ra IDS <<< "$ORDEN"
for id in "${IDS[@]}"; do
  if [ -f "$SAL/$id.fbx" ]; then echo "ya está: $id"; continue; fi
  echo "$(date +%H:%M) $id"
  "$BL" --background --python "$PROY/Herramientas/blender_tropas.py" -- --heroes "$id" --salida "$(cygpath -m "$SAL")" \
      --renders "$(cygpath -m "$SAL/r")" > "$SAL/$id.log" 2>&1
  if [ -f "$SAL/$id.fbx" ]; then grep -E "triángulos" "$SAL/$id.log" | sed 's/^/   /'
  else echo "   FALLO: $id"; grep -E "Traceback|Error" -A3 "$SAL/$id.log" | tail -6 | sed 's/^/   /'; fi
done
echo "$(date +%H:%M) fin"
