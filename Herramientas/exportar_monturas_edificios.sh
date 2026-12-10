#!/bin/bash
# Después de las tropas (2026-12-07): las monturas con sus caras nuevas y los edificios de las cinco civilizaciones con la
# vegetación nueva (vegetacion_edificios.py) y la hoguera viva (marcas Fuego_). Cada cosa en su propio Blender, una tras
# otra; se puede cortar y volver a lanzar (salta lo que ya tiene su FBX).
#   bash Herramientas/exportar_monturas_edificios.sh [carpeta]
PROY="$(cd "$(dirname "$0")/.." && pwd)"
BASE="${1:-$PROY/Modelado}"
BL="/c/Program Files/Blender Foundation/Blender 5.1/blender.exe"
M="$BASE/Monturas_caras"; E="$BASE/Edificios_veg"
mkdir -p "$M/r" "$E"
w() { cygpath -m "$1"; }

# antes, las tropas que falten (las que se rehicieron tras revisarlas: se borró su FBX)
bash "$PROY/Herramientas/exportar_tropas_caras.sh" "$BASE/Tropas_caras" | grep --line-buffered -v "^ya está"

for f in "$PROY"/Assets/Resources/Modelos/Monturas/*.fbx; do
  id=$(basename "$f" .fbx)
  [ -f "$M/$id.fbx" ] && { echo "ya está: $id"; continue; }
  echo "$(date +%H:%M) montura $id"
  "$BL" --background --factory-startup --python "$PROY/Herramientas/blender_monturas.py" -- --solo "$id" --salida "$(w "$M")" \
      --renders "$(w "$M/r")" > "$M/log_$id.txt" 2>&1
  [ -f "$M/$id.fbx" ] && grep -E "triángulos" "$M/log_$id.txt" | sed 's/^/   /' || { echo "   FALLO: $id"; grep -E "Traceback|Error" -A3 "$M/log_$id.txt" | tail -5 | sed 's/^/   /'; }
done

for est in imperial celta nordico persa nilotico; do
  mkdir -p "$E/$est"
  for f in "$PROY"/Assets/Resources/Modelos/Edificios/${est}_*.fbx; do
    nom=$(basename "$f" .fbx); id=${nom#${est}_}
    [ -f "$E/$est/$nom.fbx" ] && { echo "ya está: $nom"; continue; }
    echo "$(date +%H:%M) edificio $nom"
    "$BL" --background --factory-startup --python "$PROY/Herramientas/blender_edificios_imperio.py" -- --estilo "$est" --solo "$id" \
        --salida "$(w "$E/$est")" > "$E/$est/log_$id.txt" 2>&1
    [ -f "$E/$est/$nom.fbx" ] && grep -E "triángulos|fuego|Fuego" "$E/$est/log_$id.txt" | head -2 | sed 's/^/   /' || { echo "   FALLO: $nom"; grep -E "Traceback|Error" -A3 "$E/$est/log_$id.txt" | tail -5 | sed 's/^/   /'; }
  done
done
echo "$(date +%H:%M) fin"
