// La conexión a MongoDB, reutilizada entre peticiones (en Vercel cada función «caliente» conserva el cliente).
import { MongoClient } from "mongodb";

let promesa = null;

export function conectar() {
  if (promesa) return promesa;
  const uri = process.env.MONGODB_URI;
  if (!uri) throw new Error("Falta la variable de entorno MONGODB_URI");
  const cliente = new MongoClient(uri, { maxPoolSize: 5, serverSelectionTimeoutMS: 8000 });
  promesa = cliente.connect().then(async (c) => {
    const db = c.db(process.env.MONGODB_DB || "soe_dominios");
    await prepararIndices(db);
    return db;
  }).catch((e) => { promesa = null; throw e; });
  return promesa;
}

async function prepararIndices(db) {
  await Promise.all([
    db.collection("usuarios").createIndex({ usuarioMin: 1 }, { unique: true }),
    db.collection("usuarios").createIndex({ correoMin: 1 }, { unique: true }),
    db.collection("partidas").createIndex({ usuarioId: 1, civ: 1 }, { unique: true }),
  ]);
}
