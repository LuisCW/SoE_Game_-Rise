# Servidor de cuentas y partidas · Dominios de Asterra

API pequeña (Node + Express) que guarda las **cuentas** y las **partidas** del juego en **MongoDB Atlas**, desplegada
gratis en **Vercel**. El juego (Assets/Scripts/Nube.cs) se conecta a ella; también hay una página web para registrarse
(`public/index.html`).

- Cada usuario puede tener **una partida por civilización**, y las cinco a la vez (no hay límite de facciones).
- La partida se guarda como documento anidado en la colección `partidas` (el árbol entero: bases, edificios, tropas,
  héroes, investigaciones…), con un `resumen` (nombre, nivel del centro, gloria) para las listas.
- Contraseñas con bcrypt; sesiones con JWT (60 días); bloqueo de 10 min tras 8 intentos fallidos.

## Gratis: lo que da cada plan

| Servicio | Plan | Límite que importa |
|---|---|---|
| MongoDB Atlas | M0 (Free) | 512 MB: una partida ocupa ~10 KB → decenas de miles de partidas |
| Vercel | Hobby | De sobra para una beta (el juego sube como mucho un guardado cada 30 s por partida) |

## Desplegar (una sola vez)

### 1. MongoDB Atlas
1. Entra en <https://cloud.mongodb.com> (cuenta gratis) → **Create** → **M0 Free** → proveedor y región cercanos → Create.
2. **Database Access** → Add New Database User → usuario y contraseña (solo letras y números, para no tener que
   escapar caracteres en la URI) → rol *Read and write to any database*.
3. **Network Access** → Add IP Address → **Allow access from anywhere** (`0.0.0.0/0`): Vercel no tiene IP fija.
4. **Connect** → Drivers → copia la cadena `mongodb+srv://…` y pon tu usuario y contraseña en ella.

### 2. Vercel
1. Entra en <https://vercel.com> con tu cuenta de GitHub → **Add New… → Project** → importa `LuisCW/SoE_Game_-Rise`.
2. **Root Directory**: `Servidor`. Framework: *Other*.
3. **Environment Variables**:
   - `MONGODB_URI` = la cadena de Atlas
   - `MONGODB_DB` = `soe_dominios`
   - `JWT_SECRETO` = una cadena larga al azar (la de `Servidor/.env` de este equipo sirve)
4. **Deploy**. Comprueba `https://<tu-proyecto>.vercel.app/api/salud` → `{"ok":true,"db":true,…}`.

Cada `git push` a `main` vuelve a desplegar el servidor solo.

### 3. El juego
Pon la dirección (sin barra final) en `Assets/Resources/Datos/servidor.txt` y compila. Para cambiarla sin compilar:
un `servidor.txt` junto a `SoE_Dominios.exe`, o el argumento `-servidor https://…`.

## Probar

```bash
npm install
npm start                                   # local, con .env (copia .env.example)
npm run prueba                              # contra http://localhost:3000
node prueba.js https://<tu-proyecto>.vercel.app   # contra el servidor publicado
```

## API

| Método | Ruta | |
|---|---|---|
| POST | `/api/registro` | `{usuario, correo, clave}` → `{token, usuario}` |
| POST | `/api/entrar` | `{usuario (o correo), clave}` → `{token, usuario}` |
| GET | `/api/yo` | la cuenta |
| GET | `/api/partidas[?completas=1[&texto=1]]` | las partidas de la cuenta |
| GET / PUT / DELETE | `/api/partidas/:civ` | una partida (`imperio`, `avalorn`, `nordmark`, `zahar`, `nekhar`) |
| GET | `/api/salud` | estado de la base de datos |

Todas menos registro, entrar y salud llevan `Authorization: Bearer <token>`.
