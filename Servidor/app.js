// La API de cuentas y partidas de «Dominios de Asterra».
//
//   POST   /api/registro        { usuario, correo, clave }      → { token, usuario }
//   POST   /api/entrar          { usuario (o correo), clave }   → { token, usuario }
//   GET    /api/yo                                              → { usuario }
//   GET    /api/partidas        [?completas=1[&texto=1]]        → { partidas: [ { civ, resumen, ultimaHora, actualizada, datos?|datosTexto? } ] }
//   GET    /api/partidas/:civ                                   → { civ, ultimaHora, actualizada, datos }
//   PUT    /api/partidas/:civ   (la partida tal cual la guarda el juego)  → { ok, actualizada }
//   DELETE /api/partidas/:civ                                   → { ok }
//   GET    /api/salud                                           → { ok, db }
//
// Cada usuario tiene a lo sumo una partida por civilización, y puede tener las cinco a la vez (una por facción).
// La partida se guarda como documento anidado (el árbol completo: bases, edificios, tropas, héroes, investigaciones…),
// no como texto, así que se puede consultar desde Atlas.
import express from "express";
import bcrypt from "bcryptjs";
import jwt from "jsonwebtoken";
import { ObjectId } from "mongodb";
import { conectar } from "./db.js";

const CIVS = new Set(["imperio", "avalorn", "nordmark", "zahar", "nekhar"]);
const DURACION_TOKEN = "60d";
const MAX_FALLOS = 8, BLOQUEO_MS = 10 * 60 * 1000;

function secreto() {
  const s = process.env.JWT_SECRETO;
  if (!s || s.length < 16) throw new Error("Falta la variable de entorno JWT_SECRETO (al menos 16 caracteres)");
  return s;
}

const app = express();
app.disable("x-powered-by");
app.use(express.json({ limit: "2mb" }));

// Las rutas asíncronas: un error se convierte en una respuesta en vez de tumbar la función.
const ruta = (f) => async (req, res) => {
  try { await f(req, res); }
  catch (e) {
    console.error(e);
    if (!res.headersSent) res.status(500).json({ error: "Error del servidor. Inténtalo de nuevo en un momento." });
  }
};

const fallo = (res, codigo, error) => res.status(codigo).json({ error });

function normal(s) { return String(s ?? "").trim(); }

function publico(u) {
  return { id: String(u._id), usuario: u.usuario, correo: u.correo, creado: u.creado };
}

function firmar(u) {
  return jwt.sign({ sub: String(u._id), u: u.usuario }, secreto(), { expiresIn: DURACION_TOKEN });
}

async function autenticado(req, res, next) {
  const m = /^Bearer\s+(.+)$/i.exec(req.get("authorization") || "");
  if (!m) return fallo(res, 401, "Inicia sesión.");
  try {
    const datos = jwt.verify(m[1], secreto());
    req.usuarioId = new ObjectId(datos.sub);
    next();
  } catch {
    fallo(res, 401, "La sesión ha caducado: vuelve a entrar.");
  }
}

// ───────────────────────── salud ─────────────────────────

app.get("/api/salud", ruta(async (req, res) => {
  let db = false;
  try { await (await conectar()).command({ ping: 1 }); db = true; } catch (e) { console.error(e.message); }
  res.status(db ? 200 : 503).json({ ok: db, db, servicio: "soe-dominios", hora: new Date().toISOString() });
}));

// ───────────────────────── cuentas ─────────────────────────

const RE_USUARIO = /^[\p{L}\p{N}_.\-]{3,24}$/u;
const RE_CORREO = /^[^\s@]{1,64}@[^\s@]{1,190}\.[^\s@]{2,}$/;

app.post("/api/registro", ruta(async (req, res) => {
  const usuario = normal(req.body?.usuario), correo = normal(req.body?.correo), clave = String(req.body?.clave ?? "");
  if (!RE_USUARIO.test(usuario)) return fallo(res, 400, "El nombre de usuario debe tener de 3 a 24 letras, números, «_», «.» o «-».");
  if (!RE_CORREO.test(correo)) return fallo(res, 400, "El correo no es válido.");
  if (clave.length < 6 || clave.length > 128) return fallo(res, 400, "La contraseña debe tener al menos 6 caracteres.");
  const db = await conectar();
  const doc = {
    usuario, usuarioMin: usuario.toLowerCase(), correo, correoMin: correo.toLowerCase(),
    clave: await bcrypt.hash(clave, 10), creado: new Date(), ultimoAcceso: new Date(), fallos: 0,
  };
  try {
    const r = await db.collection("usuarios").insertOne(doc);
    doc._id = r.insertedId;
  } catch (e) {
    if (e.code === 11000) {
      const campo = e.keyPattern?.correoMin ? "Ese correo ya tiene una cuenta." : "Ese nombre de usuario ya existe.";
      return fallo(res, 409, campo);
    }
    throw e;
  }
  res.status(201).json({ token: firmar(doc), usuario: publico(doc) });
}));

app.post("/api/entrar", ruta(async (req, res) => {
  const quien = normal(req.body?.usuario || req.body?.correo).toLowerCase(), clave = String(req.body?.clave ?? "");
  if (!quien || !clave) return fallo(res, 400, "Escribe tu usuario (o correo) y tu contraseña.");
  const db = await conectar();
  const usuarios = db.collection("usuarios");
  const u = await usuarios.findOne(quien.includes("@") ? { correoMin: quien } : { usuarioMin: quien });
  if (!u) return fallo(res, 401, "Usuario o contraseña incorrectos.");
  if (u.bloqueadoHasta && u.bloqueadoHasta > new Date()) {
    const min = Math.ceil((u.bloqueadoHasta - new Date()) / 60000);
    return fallo(res, 429, `Demasiados intentos fallidos. Prueba de nuevo en ${min} min.`);
  }
  if (!(await bcrypt.compare(clave, u.clave))) {
    const fallos = (u.fallos || 0) + 1;
    const set = fallos >= MAX_FALLOS ? { fallos: 0, bloqueadoHasta: new Date(Date.now() + BLOQUEO_MS) } : { fallos };
    await usuarios.updateOne({ _id: u._id }, { $set: set });
    return fallo(res, 401, "Usuario o contraseña incorrectos.");
  }
  await usuarios.updateOne({ _id: u._id }, { $set: { fallos: 0, ultimoAcceso: new Date() }, $unset: { bloqueadoHasta: "" } });
  res.json({ token: firmar(u), usuario: publico(u) });
}));

app.get("/api/yo", autenticado, ruta(async (req, res) => {
  const u = await (await conectar()).collection("usuarios").findOne({ _id: req.usuarioId });
  if (!u) return fallo(res, 401, "La cuenta ya no existe.");
  res.json({ usuario: publico(u) });
}));

// ───────────────────────── partidas ─────────────────────────

function civValida(req, res) {
  const civ = String(req.params.civ || "").toLowerCase();
  if (!CIVS.has(civ)) { fallo(res, 404, "Esa civilización no existe."); return null; }
  return civ;
}

/** Lo que se enseña en las listas sin descargar la partida entera. */
function resumir(p) {
  const centro = (b) => (b?.edificios || []).find((e) => e.tipo === "centro" || e.tipo === "capitania")?.nivel || 1;
  return {
    nombre: typeof p.nombre === "string" ? p.nombre : "",
    senor: typeof p.senor === "string" ? p.senor : "",
    gloria: Number(p.gloria) || 0,
    victorias: Number(p.victorias) || 0,
    nivelCiudad: centro(p.ciudad),
    nivelPuerto: p.puerto ? centro(p.puerto) : 0,
  };
}

// «texto»: la partida también como texto JSON (datosTexto), que es lo que sabe leer el JsonUtility de Unity.
function salida(d, completa, texto) {
  const o = { civ: d.civ, resumen: d.resumen, ultimaHora: d.ultimaHora, actualizada: d.actualizada };
  if (completa) { if (texto) o.datosTexto = JSON.stringify(d.datos); else o.datos = d.datos; }
  return o;
}

app.get("/api/partidas", autenticado, ruta(async (req, res) => {
  const completas = req.query.completas === "1", texto = req.query.texto === "1";
  const proyeccion = completas ? {} : { datos: 0 };
  const lista = await (await conectar()).collection("partidas")
    .find({ usuarioId: req.usuarioId }, { projection: proyeccion }).sort({ actualizada: -1 }).toArray();
  res.json({ partidas: lista.map((d) => salida(d, completas, texto)) });
}));

app.get("/api/partidas/:civ", autenticado, ruta(async (req, res) => {
  const civ = civValida(req, res); if (!civ) return;
  const d = await (await conectar()).collection("partidas").findOne({ usuarioId: req.usuarioId, civ });
  if (!d) return fallo(res, 404, "No tienes partida de esa civilización.");
  res.json(salida(d, true));
}));

app.put("/api/partidas/:civ", autenticado, ruta(async (req, res) => {
  const civ = civValida(req, res); if (!civ) return;
  const p = req.body;
  if (!p || typeof p !== "object" || Array.isArray(p)) return fallo(res, 400, "La partida no es válida.");
  if (p.civ !== civ) return fallo(res, 400, "La partida no es de esa civilización.");
  if (!p.ciudad || typeof p.ciudad !== "object") return fallo(res, 400, "La partida no tiene ciudad.");
  const ahora = new Date();
  await (await conectar()).collection("partidas").updateOne(
    { usuarioId: req.usuarioId, civ },
    {
      $set: { datos: p, resumen: resumir(p), ultimaHora: Number(p.ultimaHora) || 0, actualizada: ahora },
      $setOnInsert: { creada: ahora },
      $inc: { guardados: 1 },
    },
    { upsert: true },
  );
  res.json({ ok: true, actualizada: ahora });
}));

app.delete("/api/partidas/:civ", autenticado, ruta(async (req, res) => {
  const civ = civValida(req, res); if (!civ) return;
  await (await conectar()).collection("partidas").deleteOne({ usuarioId: req.usuarioId, civ });
  res.json({ ok: true });
}));

app.use("/api", (req, res) => fallo(res, 404, "No existe esa ruta."));

// Un cuerpo JSON roto o demasiado grande
app.use((err, req, res, next) => {
  if (err?.type === "entity.too.large") return fallo(res, 413, "La partida es demasiado grande.");
  if (err?.type === "entity.parse.failed") return fallo(res, 400, "El cuerpo no es JSON válido.");
  next(err);
});

export default app;
