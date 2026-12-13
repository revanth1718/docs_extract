import json
import re

from dateutil import parser as dateparser

from . import config, llm

TYPES = {"string", "number", "date", "boolean"}

GENERATE_SYSTEM = (
    "You design document extraction schemas. Convert the user's request into one JSON object: "
    '{"instructions": "<2-3 sentences telling an extraction model what to look for and how>", '
    '"fields": [{"name": "snake_case_name", "type": "string|number|date|boolean", '
    '"description": "<short and precise>", "required": true}]}. '
    "Use only those four types. Return only JSON."
)


def clean_fields(raw):
    out, seen = [], set()
    for field in raw if isinstance(raw, list) else []:
        if not isinstance(field, dict):
            continue
        name = re.sub(r"[^a-z0-9]+", "_", str(field.get("name", "")).lower()).strip("_")
        if not name or name in seen:
            continue
        seen.add(name)
        out.append(
            {
                "name": name,
                "type": field.get("type") if field.get("type") in TYPES else "string",
                "description": str(field.get("description", "")),
                "required": bool(field.get("required", False)),
            }
        )
    return out


def fields_from_description(description):
    raw = llm.chat(
        [{"role": "system", "content": GENERATE_SYSTEM}, {"role": "user", "content": description}],
        config.LLM_MODEL,
    )
    data = llm.parse_json(raw) or {}
    return {"instructions": str(data.get("instructions", "")), "fields": clean_fields(data.get("fields"))}


def validate(field, value):
    if value is None or str(value).strip() == "":
        return "required value is missing" if field.get("required") else None
    text = str(value).strip()
    kind = field.get("type", "string")
    try:
        if kind == "number":
            float(re.sub(r"[^\d.\-]", "", text))
        elif kind == "date":
            dateparser.parse(text)
        elif kind == "boolean" and text.lower() not in {"true", "false", "yes", "no"}:
            return "must be true or false"
    except (ValueError, OverflowError):
        return f"not a valid {kind}"
    return None


def _system_prompt(fields, instructions):
    spec = "\n".join(
        f'- "{f["name"]}" ({f["type"]}{", required" if f.get("required") else ""}): {f.get("description", "")}'
        for f in fields
    )
    return (
        f"You are a precise document data extraction engine. {instructions}\n\n"
        f"Extract these fields:\n{spec}\n\n"
        "Rules:\n"
        "- Return only one JSON object whose keys are exactly the field names above.\n"
        "- Copy values exactly as written in the document. Do not reformat or infer.\n"
        "- Use null when a field is not present."
    )


def _chunks(text, size=3000):
    chunks, current = [], ""
    for line in text.splitlines(keepends=True):
        if current and len(current) + len(line) > size:
            chunks.append(current)
            current = ""
        current += line
    return chunks + ([current] if current else [])


def select_context(text, fields, budget):
    if len(text) <= budget:
        return text
    chunks = _chunks(text)
    terms = {
        word
        for f in fields
        for word in re.findall(r"[a-z0-9]{3,}", f"{f['name'].replace('_', ' ')} {f.get('description', '')}".lower())
    }
    ranked = sorted(range(len(chunks)), key=lambda i: -sum(chunks[i].lower().count(t) for t in terms))
    picked, used = [0], len(chunks[0])
    for i in ranked:
        if i not in picked and used + len(chunks[i]) <= budget:
            picked.append(i)
            used += len(chunks[i])
    return "\n...\n".join(chunks[i] for i in sorted(picked))


def _norm(text):
    return re.sub(r"[\W_]+", "", text.lower())


def _ground(value, text, norm_text):
    index = text.lower().find(value.lower())
    if index >= 0:
        return True, text[max(0, index - 80) : index + len(value) + 80].replace("\n", " ")
    nv = _norm(value)
    return bool(nv) and nv in norm_text, None


def _stringify(value):
    if value is None or value == "":
        return None
    return json.dumps(value) if isinstance(value, (list, dict)) else str(value).strip()


def run(fields, instructions, route, text, image):
    if route == "vision":
        content = [
            {"type": "text", "text": "Extract the fields from this document."},
            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image}"}},
        ]
        model = config.VISION_MODEL
    else:
        context = select_context(text, fields, config.MAX_DOC_CHARS)
        content = f"Extract the fields from this document.\n\nDocument:\n{context}"
        model = config.LLM_MODEL

    messages = [
        {"role": "system", "content": _system_prompt(fields, instructions or "")},
        {"role": "user", "content": content},
    ]
    attempt = 0
    while True:
        attempt += 1
        raw = llm.chat(messages, model)
        data = llm.parse_json(raw) or {}
        errors = {}
        for f in fields:
            error = validate(f, data.get(f["name"]))
            if error:
                errors[f["name"]] = error
        if not errors or attempt > config.MAX_RETRIES:
            break
        problems = "; ".join(f"{k}: {v}" for k, v in errors.items())
        messages += [
            {"role": "assistant", "content": raw},
            {"role": "user", "content": f"Validation failed ({problems}). Re-read the document and return the corrected JSON object."},
        ]

    norm_text = _norm(text)
    results = []
    for f in fields:
        value = _stringify(data.get(f["name"]))
        error = errors.get(f["name"])
        evidence = None
        if error:
            confidence = 0.2
        elif value is None:
            confidence = 0.85
        elif text:
            grounded, evidence = _ground(value, text, norm_text)
            confidence = 0.95 if grounded else 0.45
        else:
            confidence = 0.75
        if value and not error:
            confidence = max(0.0, confidence - 0.1 * (attempt - 1))
        results.append(
            {"name": f["name"], "type": f["type"], "value": value, "confidence": round(confidence, 2), "evidence": evidence, "error": error}
        )
    return results, attempt
