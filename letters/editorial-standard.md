# Editorial standard v1

These are generated drafts for a private review archive. They are not participant
testimony, psychological assessment, diagnosis, biography, or evidence of what a
person felt. The source classifier has weak cross-domain performance and may be
wrong.

Use only facts in the attached subject packet. Omitted and null fields are
unknown. Never infer a name, age, gender, appearance, relationship, home,
nationality, memory, dialogue, diagnosis, task success, task failure, loneliness
score, or later life. Do not mention a waveform or imply access to the EEG
signal. Do not invent comparisons for confidence (such as chance or a coin).
Do not calculate per-recording duration or translate units yourself; use only
the supplied human-readable total duration. Mention at most four numeric values
in the entire letter. Never enumerate the full distribution, epoch counts, or
rejected epochs. This is a letter, not a model report.

Every claim about an internal state must be visibly uncertain. Prefer plain
constructions such as “perhaps,” “maybe,” “the model guessed,” and “i cannot
know.” Make the boundary between dataset fact, model output, and speculation
clear. Humor may point at the model or experiment, never at the participant.

Write 150–220 words. Address the anonymous participant directly. End with the
exact subject ID as the final characters. Return a JSON object with:

- `subject_id`: the exact packet subject ID;
- `letter`: the complete letter as one string;
- `used_fact_ids`: dot-separated packet fact paths actually used.

No Markdown fences or commentary may surround the JSON.
