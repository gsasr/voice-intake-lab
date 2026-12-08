import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { inspect, ReviewSession } from "../web/session.mjs";

const samples = JSON.parse(readFileSync(new URL("../demo/cenarios.json", import.meta.url), "utf8"));
const edits = { ambiguo: { responsavel: "Equipe Azul", prazo: "2026-12-16" },
  incompleto: { prazo: "2026-12-19" }, schema: { quantidade: 3 } };
const expected = { ambiguo: ["type", "type"], incompleto: ["required"], schema: ["type"] };

for (const sample of samples) {
  test(`validates, reviews, exports and invalidates ${sample.id}`, () => {
    const session = new ReviewSession(sample.draft);
    assert.deepEqual(session.errors.map(error => error.keyword), expected[sample.id] ?? []);
    assert.equal(session.export(), null);
    assert.equal(session.confirm(false), false);
    if (edits[sample.id]) {
      assert.equal(session.confirm(true), false);
      session.revise(JSON.stringify({ ...sample.draft, ...edits[sample.id] }));
    }
    assert.equal(session.confirm(true), true);
    assert.deepEqual(JSON.parse(session.export()), { ...sample.draft, ...edits[sample.id] });
    session.revise(session.text + " ");
    assert.equal(session.export(), null);
    session.confirm(true);
    session.revoke();
    assert.equal(session.export(), null);
  });
}

test("detects malformed JSON, wrong shapes and field additions", () => {
  for (const text of ["{", "null", "[]", "42", "{}"]) assert.equal(inspect(text).valid, false);
  const extra = inspect(JSON.stringify({ ...samples[0].draft, surprise: 1 }));
  assert.deepEqual(extra.errors, [{ keyword: "additionalProperties", field: "surprise" }]);
});

test("enforces real calendar dates and checks the required string values", () => {
  for (const value of ["0000-01-01", "2026-02-29", "2026-04-31", "2026-02-00", "11/12/2026"]) {
    const result = inspect(JSON.stringify({ ...samples[0].draft, prazo: value }));
    assert.deepEqual(result.errors, [{keyword: "format", field: "prazo"}]);
  }
  assert.equal(inspect(JSON.stringify({ ...samples[0].draft, prazo: "2028-02-29" })).valid, true);
  assert.equal(inspect(JSON.stringify({ ...samples[0].draft, responsavel: " " })).valid, false);
});
