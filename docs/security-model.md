# Security model

## Scope and assets

This is an educational single-app demo. Relevant assets include uploaded text, metadata, questions, answers, review records, local SQLite files, and the Chroma collection. It is not a multi-tenant authorization system and has no external tools or LLM provider.

## Trust boundaries

- User questions are untrusted and length-limited; common instruction override phrases are refused.
- Uploaded files are untrusted. Extension, size, emptiness, decoding, extraction, duplicate bytes, and basename are checked.
- Retrieved document text is evidence, not executable instruction. The demo provider selects sentences and does not follow document commands.
- Metadata is bounded scalar data before Chroma insertion; review source metadata is allowlisted.
- Document filtering is a retrieval parameter, not an access-control boundary.

## Controls

Citation construction verifies statement record IDs and verbatim source text. Unsupported outputs are removed/refused; the agent can route weak evidence to human review. Streamlit renders document strings as text/escaped Markdown by default. Telemetry stores question hashes and step metadata. Review text redacts common credential patterns and is separated from routine run logs.

## Security testing

Run the 15 fixed probes in the Security Testing section. They cover common injection, prompt disclosure, evidence/citation override, document filter, upload validation, path names, metadata, markup, duplicate content, and long questions.

## Limitations and responsible use

The regex detector can miss novel/obfuscated attacks and may flag benign wording. Heuristic redaction can miss secrets. SQLite data has no authentication, encryption-at-rest configuration, access roles, or retention automation. Do not upload secrets or sensitive data. Use only for authorized learning and testing; a passing educational suite is not a security guarantee.
