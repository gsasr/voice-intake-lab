import validate from "./validator.mjs";

export function inspect(text) {
  let value;
  try {
    value = JSON.parse(text);
  } catch {
    return { valid: false, errors: [{ keyword: "parse", field: "" }] };
  }
  const valid = validate(value);
  const errors = valid ? [] : validate.errors.map(error => ({
    keyword: error.keyword,
    field: error.params.missingProperty ?? error.params.additionalProperty ??
      error.instancePath.replace(/^\//, "")
  }));
  return { valid, errors, value };
}

export class ReviewSession {
  #text;
  #result;
  #confirmed = null;

  constructor(draft) {
    this.revise(JSON.stringify(draft, null, 2));
  }

  get text() { return this.#text; }
  get valid() { return this.#result.valid; }
  get errors() { return this.#result.errors; }
  get confirmed() { return this.#confirmed !== null; }

  revise(text) {
    if (text === this.#text) return false;
    this.#text = text;
    this.#result = inspect(text);
    this.#confirmed = null;
    return true;
  }

  confirm(reviewed) {
    if (reviewed !== true || !this.valid) return false;
    this.#confirmed = JSON.stringify(this.#result.value, null, 2) + "\n";
    return true;
  }

  export() { return this.#confirmed; }
  revoke() { this.#confirmed = null; }
}
