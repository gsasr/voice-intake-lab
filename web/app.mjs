import { ReviewSession } from "./session.mjs";

const $ = id => document.getElementById(id);
const element = (name, text) => {
  const node = document.createElement(name);
  node.textContent = text;
  return node;
};
const messages = {
  parse: () => "O rascunho precisa estar em JSON válido.",
  required: name => "Informe o campo obrigatório " + name + ".",
  additionalProperties: name => "Remova o campo não previsto " + name + ".",
  type: name => "Corrija o tipo de dado em " + name + ".",
  format: name => "Use uma data válida no formato AAAA-MM-DD em " + name + ".",
  enum: name => "Use uma opção prevista no contrato para " + name + ".",
  minimum: name => "O valor de " + name + " precisa ser maior ou igual a 1.",
  pattern: name => "Preencha " + name + " com texto."
};
let scenario, session, schema;

function update() {
  const status = $("status");
  status.textContent = session.confirmed ? "Registro confirmado" :
    session.valid ? "JSON válido · aguardando revisão" : "Exportação bloqueada · corrija o JSON";
  status.dataset.state = session.confirmed ? "confirmed" : session.valid ? "valid" : "invalid";
  $("errors").replaceChildren(...session.errors.map(error => {
    const field = schema.properties[error.field]?.title ?? (error.field || "registro");
    return element("li", (messages[error.keyword] ?? (() => "Confira as regras do contrato."))(field));
  }));
  $("reviewed").disabled = !session.valid;
  $("confirm").disabled = !session.valid || !$("reviewed").checked || session.confirmed;
  $("export").disabled = !session.confirmed;
}

function show(item, reloadAudio = true) {
  scenario = item;
  for (const button of $("scenarios").children) {
    button.setAttribute("aria-pressed", String(button.dataset.scenario === item.id));
  }
  $("sample-title").textContent = item.title;
  $("sample-kind").textContent = item.kind;
  if (reloadAudio) $("audio").src = "./demo/audio/" + item.id + ".wav";
  $("transcript").textContent = item.transcript;
  $("uncertainties").replaceChildren(...(item.issues.length ? item.issues.map(issue =>
    element("li", schema.properties[issue.field].title + " · " + issue.reason)) :
    [element("li", "Nenhum campo marcado como incerto nesta amostra.")]));
  session = new ReviewSession(item.draft);
  $("draft").value = session.text;
  $("reviewed").checked = false;
  $("notice").textContent = "A confirmação vale para a versão revisada. Qualquer edição pede nova confirmação.";
  update();
}

function syncDraft() {
  if (session.revise($("draft").value)) {
    $("reviewed").checked = false;
    $("notice").textContent = "O rascunho mudou. Revise e confirme novamente.";
  }
  update();
}

async function json(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(path);
  return response.json();
}

async function main() {
  const [samples, contract] = await Promise.all([
    json("./demo/cenarios.json"), json("./schemas/registro_acao.json")
  ]);
  schema = contract;
  $("schema").textContent = JSON.stringify(schema, null, 2);
  for (const item of samples) {
    const button = element("button", "");
    button.type = "button";
    button.className = "scenario";
    button.dataset.scenario = item.id;
    button.append(element("strong", item.title), element("small", item.kind));
    button.addEventListener("click", () => show(item));
    $("scenarios").append(button);
  }
  $("draft").disabled = false;
  $("reset").disabled = false;
  $("draft").addEventListener("input", syncDraft);
  $("reviewed").addEventListener("change", () => {
    if (!$("reviewed").checked && session.confirmed) {
      session.revoke();
      $("notice").textContent = "Confirmação revogada. O JSON precisa ser confirmado novamente.";
    }
    update();
  });
  $("reset").addEventListener("click", () => show(scenario, false));
  $("confirm").addEventListener("click", () => {
    syncDraft();
    if (session.confirm($("reviewed").checked)) $("notice").textContent = "Registro confirmado em memória. O JSON está pronto para baixar.";
    update();
  });
  $("export").addEventListener("click", () => {
    syncDraft();
    const payload = session.export();
    if (payload === null) return;
    const url = URL.createObjectURL(new Blob([payload], {type: "application/json;charset=utf-8"}));
    const link = document.createElement("a");
    link.href = url;
    link.download = "voice-intake-" + scenario.id + ".json";
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    $("notice").textContent = "Download gerado com o JSON revisado.";
  });
  show(samples[0]);
}

main().catch(() => {
  $("status").textContent = "Não foi possível carregar o laboratório. Atualize a página.";
});
