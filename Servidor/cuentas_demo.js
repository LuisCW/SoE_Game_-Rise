// Crea (o actualiza) las cuentas de demostración y sube sus partidas.
//   node cuentas_demo.js <carpeta_cuentas> [url]
// <carpeta_cuentas> es la que escribe el juego con «-escaparate -cuentas DIR»: maestro/<civ>.json y novato/imperio.json.
// Si la cuenta ya existe, entra con la misma contraseña y sobrescribe sus partidas (y borra las que no estén en la carpeta).
import { readFileSync, readdirSync, existsSync } from "node:fs";
import { join } from "node:path";

const carpeta = process.argv[2];
const base = (process.argv[3] || "https://soe-dominios.vercel.app").replace(/\/$/, "");
if (!carpeta || !existsSync(carpeta)) { console.error("Uso: node cuentas_demo.js <carpeta_cuentas> [url]"); process.exit(1); }

const CUENTAS = [
  { dir: "maestro", usuario: "maestro_asterra", correo: "maestro_asterra@demo.asterra.net", clave: "Asterra2026" },
  { dir: "novato", usuario: "novato_asterra", correo: "novato_asterra@demo.asterra.net", clave: "Asterra2026" },
];
const CIVS = ["imperio", "avalorn", "nordmark", "zahar", "nekhar"];

async function api(ruta, { metodo = "GET", cuerpo, token } = {}) {
  const r = await fetch(base + "/api/" + ruta, {
    method: metodo,
    headers: { "Content-Type": "application/json", ...(token ? { Authorization: "Bearer " + token } : {}) },
    body: cuerpo === undefined ? undefined : typeof cuerpo === "string" ? cuerpo : JSON.stringify(cuerpo),
  });
  return { estado: r.status, datos: await r.json().catch(() => null) };
}

let fallos = 0;
console.log("Servidor " + base);
const salud = await api("salud");
if (!salud.datos?.db) { console.error("El servidor no responde bien:", salud.estado, salud.datos); process.exit(1); }

for (const c of CUENTAS) {
  let r = await api("registro", { metodo: "POST", cuerpo: { usuario: c.usuario, correo: c.correo, clave: c.clave } });
  if (r.estado === 409) r = await api("entrar", { metodo: "POST", cuerpo: { usuario: c.usuario, clave: c.clave } });
  if (!r.datos?.token) { console.error(`  ✘ ${c.usuario}: ${r.estado} ${r.datos?.error ?? ""}`); fallos++; continue; }
  const token = r.datos.token;
  console.log(`${c.usuario} (${r.estado === 201 ? "creada" : "ya existía"})`);
  const ficheros = readdirSync(join(carpeta, c.dir)).filter((f) => f.endsWith(".json"));
  const subidas = new Set();
  for (const f of ficheros) {
    const civ = f.replace(/\.json$/, "");
    const texto = readFileSync(join(carpeta, c.dir, f), "utf8");
    const s = await api("partidas/" + civ, { metodo: "PUT", cuerpo: texto, token });
    const ok = s.estado === 200;
    if (!ok) fallos++; else subidas.add(civ);
    console.log(`  ${ok ? "✔" : "✘"} ${civ}: ${(texto.length / 1024).toFixed(0)} KB ${ok ? "" : s.estado + " " + (s.datos?.error ?? "")}`);
  }
  for (const civ of CIVS) if (!subidas.has(civ)) await api("partidas/" + civ, { metodo: "DELETE", token });
  const l = await api("partidas", { token });
  for (const p of l.datos?.partidas ?? [])
    console.log(`    ${p.civ}: ${p.resumen?.nombre}, centro ${p.resumen?.nivelCiudad}, puerto ${p.resumen?.nivelPuerto}, gloria ${p.resumen?.gloria}`);
}
process.exit(fallos ? 1 : 0);
