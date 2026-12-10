#!/bin/bash
# Exporta las tropas con las caras nuevas (2026-12-07), una por una (cada una en su propio Blender: si una falla, las demás
# siguen; y no se acumula memoria). Se puede cortar y volver a lanzar: salta las que ya tienen su FBX.
#   bash Herramientas/exportar_tropas_caras.sh [carpeta_salida] [ids separados por comas, en orden]
PROY="$(cd "$(dirname "$0")/.." && pwd)"
SAL="${1:-$PROY/Modelado/Tropas_caras}"
BL="/c/Program Files/Blender Foundation/Blender 5.1/blender.exe"
mkdir -p "$SAL/r"
# primero las que hay que mirar (pelo de mujer, bigote, cabezas de bestia); luego el resto y las mujeres
ORDEN="${2:-guerreroClan,guerreroClan_mujer,minotauro,faoladh,medico_mujer,legionario,arqueroLargo,arqueroLargo_mujer,jabalinero,jabalinero_mujer,druida,druida_mujer,medico,arqueroCaballo,arqueroCaballo_mujer,arqueroDesierto,arqueroDesierto_mujer,sacerdote,sacerdote_mujer,sagitario,sagitario_mujer,berserker,carro,carroNekhar,catafracto,centauro,ciclope,elefante,elefante_arquero,escorpion,gladiador,hachero,halcon,huscarle,ifrit,inmortal,jineteCamello,jotunn,lanceroReal,magoFuego,sirena,skald,soldadoRio,troll,valkiria,wulfen,zapador}"
IFS=',' read -ra IDS <<< "$ORDEN"
for id in "${IDS[@]}"; do
  if [ -f "$SAL/$id.fbx" ]; then echo "ya está: $id"; continue; fi
  echo "$(date +%H:%M) $id"
  EXTRA="--sin-mujeres"; case "$id" in *_mujer) EXTRA="";; esac       # cada versión en su propia vuelta
  "$BL" --background --python "$PROY/Herramientas/blender_tropas.py" -- --solo "$id" $EXTRA --salida "$(cygpath -m "$SAL")" \
      --renders "$(cygpath -m "$SAL/r")" --cara > "$SAL/log_$id.txt" 2>&1
  if [ -f "$SAL/$id.fbx" ]; then grep -E "triángulos|caras:" "$SAL/log_$id.txt" | sed 's/^/   /'
  else echo "   FALLO: $id"; grep -E "Traceback|Error" -A3 "$SAL/log_$id.txt" | tail -6 | sed 's/^/   /'; fi
done
echo "$(date +%H:%M) fin"
