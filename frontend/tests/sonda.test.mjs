import test from "node:test";
import assert from "node:assert/strict";
import { parsearCoordenada } from "../src/sonda.js";

test("aceita o formato do gestor: lat,lon com ponto", () => {
  assert.deepEqual(parsearCoordenada("-1.017863, -55.362177"), { lat: -1.017863, lon: -55.362177 });
});

test("aceita sem espaço, com ponto e vírgula e com hífen tipográfico", () => {
  assert.deepEqual(parsearCoordenada("-1.017863,-55.362177"), { lat: -1.017863, lon: -55.362177 });
  assert.deepEqual(parsearCoordenada("-1.017863; -55.362177"), { lat: -1.017863, lon: -55.362177 });
  assert.deepEqual(parsearCoordenada("−1.017863, −55.362177"), { lat: -1.017863, lon: -55.362177 });
});

test("aceita decimal com vírgula (pt-BR)", () => {
  assert.deepEqual(parsearCoordenada("-1,017863, -55,362177"), { lat: -1.017863, lon: -55.362177 });
});

test("sem sinal também entra", () => {
  assert.deepEqual(parsearCoordenada("-1.017863, 55.362177").lon, 55.362177);
});

test("rejeita texto comum e nomes de UC", () => {
  assert.equal(parsearCoordenada("Paru"), null);
  assert.equal(parsearCoordenada("UC GRCN-I"), null);
});

test("rejeita coordenada fora do intervalo", () => {
  assert.equal(parsearCoordenada("-95,0, -55.362177"), null);
  assert.equal(parsearCoordenada("-1.017863, -195.362177"), null);
  assert.equal(parsearCoordenada("1.017863, 190"), null);
});

test("rejeita incompleto e vazio", () => {
  assert.equal(parsearCoordenada(""), null);
  assert.equal(parsearCoordenada("   "), null);
  assert.equal(parsearCoordenada("-1.017863"), null);
  assert.equal(parsearCoordenada("-1.017863, "), null);
});
