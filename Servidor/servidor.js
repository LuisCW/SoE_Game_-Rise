// Arranque local: node servidor.js (lee .env si existe). En Vercel se usa api/index.js.
import { readFileSync, existsSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import express from "express";

const aqui = path.dirname(fileURLToPath(import.meta.url));
const env = path.join(aqui, ".env");
if (existsSync(env)) {
  for (const linea of readFileSync(env, "utf8").split(/\r?\n/)) {
    const m = /^\s*([A-Z_][A-Z0-9_]*)\s*=\s*(.*)\s*$/.exec(linea);
    if (m && !(m[1] in process.env)) process.env[m[1]] = m[2].replace(/^["']|["']$/g, "");
  }
}
const { default: app } = await import("./app.js");
const raiz = express();
raiz.use(express.static(path.join(aqui, "public")));
raiz.use(app);
const puerto = Number(process.env.PORT) || 3000;
raiz.listen(puerto, () => console.log(`Servidor de Dominios de Asterra en http://localhost:${puerto}`));
