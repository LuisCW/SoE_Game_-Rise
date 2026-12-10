// Prueba de punta a punta de la API: node prueba.js [url]   (por defecto http://localhost:3000)
// Crea un usuario de prueba al azar, guarda partidas de dos civilizaciones, las lee, borra una y comprueba los errores.
import { readFileSync } from "node:fs";

const base = (process.argv[2] || "http://localhost:3000").replace(/\/$/, "");
let fallos = 0;
const ok = (cond, texto) => { console.log((cond ? "  ✔ " : "  ✘ ") + texto); if (!cond) fallos++; };

async function api(ruta, { metodo = "GET", cuerpo, token } = {}) {
  const r = await fetch(base + "/api/" + ruta, {
    method: metodo,
    headers: { "Content-Type": "application/json", ...(token ? { Authorization: "Bearer " + token } : {}) },
    body: cuerpo === undefined ? undefined : typeof cuerpo === "string" ? cuerpo : JSON.stringify(cuerpo),
  });
  return { estado: r.status, datos: await r.json().catch(() => null) };
}

const sufijo = Math.random().toString(36).slice(2, 8);
const usuario = "prueba_" + sufijo, correo = `prueba_${sufijo}@ejemplo.com`, clave = "secreta123";
const partida = (civ) => ({ version: 2, civ, nombre: "Ciudad de " + civ, gloria: 12, ultimaHora: 1765300000,
  ciudad: { tipo: "ciudad", edificios: [{ id: 1, tipo: "centro", nivel: 3, x: 16, y: 16 }] }, puerto: null,
  investigado: ["a", "b"], heroes: [{ id: "aria", nivel: 2 }] });

console.log("API en " + base);
let r = await api("salud");
ok(r.estado === 200 && r.datos?.db, "salud: la base de datos responde");

r = await api("registro", { metodo: "POST", cuerpo: { usuario, correo, clave } });
ok(r.estado === 201 && r.datos?.token, "registro de " + usuario);
const token = r.datos?.token;

r = await api("registro", { metodo: "POST", cuerpo: { usuario: usuario.toUpperCase(), correo: "otro" + correo, clave } });
ok(r.estado === 409, "no deja repetir el usuario (sin distinguir mayúsculas): " + r.datos?.error);
r = await api("registro", { metodo: "POST", cuerpo: { usuario: "x" + sufijo, correo, clave } });
ok(r.estado === 409, "no deja repetir el correo: " + r.datos?.error);
r = await api("registro", { metodo: "POST", cuerpo: { usuario: "ab", correo: "a@b.co", clave } });
ok(r.estado === 400, "rechaza un usuario corto");

r = await api("entrar", { metodo: "POST", cuerpo: { usuario, clave: "mala" } });
ok(r.estado === 401, "rechaza la contraseña mala");
r = await api("entrar", { metodo: "POST", cuerpo: { usuario: correo.toUpperCase(), clave } });
ok(r.estado === 200 && r.datos?.token, "entra con el correo");

r = await api("partidas");
ok(r.estado === 401, "sin sesión no hay partidas");

for (const civ of ["imperio", "nordmark"]) {
  r = await api("partidas/" + civ, { metodo: "PUT", cuerpo: partida(civ), token });
  ok(r.estado === 200, "guarda la partida de " + civ);
}
r = await api("partidas/zahar", { metodo: "PUT", cuerpo: partida("imperio"), token });
ok(r.estado === 400, "rechaza una partida de otra civilización");
r = await api("partidas/zahar", { metodo: "PUT", cuerpo: "{roto", token });
ok(r.estado === 400, "rechaza JSON roto");

// la partida real del juego, si está en este equipo
try {
  const ruta = process.env.APPDATA + "/../LocalLow/Sombras de un Imperio/Sombras de un Imperio - Dominios/partida_imperio.json";
  const real = JSON.parse(readFileSync(ruta, "utf8"));
  r = await api("partidas/imperio", { metodo: "PUT", cuerpo: real, token });
  ok(r.estado === 200, "guarda una partida real del juego");
  r = await api("partidas/imperio", { token });
  ok(JSON.stringify(r.datos?.datos) === JSON.stringify(real), "la partida real vuelve idéntica");
} catch { console.log("  · (sin partida real en este equipo)"); }

r = await api("partidas", { token });
ok(r.datos?.partidas?.length === 2 && !r.datos.partidas[0].datos, "lista dos partidas (resumen sin datos)");
ok(r.datos?.partidas?.some((p) => p.resumen?.nivelCiudad >= 1), "el resumen trae el nivel del centro");
r = await api("partidas?completas=1", { token });
ok(r.datos?.partidas?.every((p) => p.datos?.ciudad), "con completas=1 trae las partidas enteras");

r = await api("partidas/nordmark", { metodo: "DELETE", token });
ok(r.estado === 200, "borra la de nordmark");
r = await api("partidas/nordmark", { token });
ok(r.estado === 404, "ya no está");

console.log(fallos ? `\n${fallos} fallos` : "\nTodo bien");
process.exit(fallos ? 1 : 0);
