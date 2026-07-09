# Prompt diff — Templar::template  (v2 → v2)

- claims: **12 → 11** (Δ -1)
- soft_validated: 12 → 11
- groundings: 14 → 12
- type distribution: {'behavior_contract': 8, 'interface_surface': 1, 'feature_concept': 1, 'architecture_component': 1, 'task_shape_hint': 1} → {'behavior_contract': 8, 'interface_surface': 1, 'architecture_component': 2}
- claim_text overlap: **1** exact (LLM rephrasing ⇒ expect ~0; judge by behavior coverage, not string equality)

## Added in v2 (10)
- Templar.template accepts parameters: variable (the data to template), convert_bare (bool, default False), preserve_trailing_newlines (bool, default True), escape_backslashes (bool, default True), fail_on_undefined (optional bool, defaults to instance setting), overrides (optional dict), convert_data (bool, default True), static_vars (list, default empty), cache (bool, default True), and disable_lookups (bool, default False).
- Templar.template caches the result of templating a single variable reference (only_one match) keyed by a SHA1 hash of the variable content and rendering options, and returns the cached result on subsequent calls with the same inputs.
- Templar.template is the primary public entry point on the Templar class for rendering Jinja2 templates in Ansible, delegating the actual rendering to the do_template method.
- Templar.template preserves the type of a variable that is a single variable reference and whose resolved value is a non-templated type (like a dict or list), returning the resolved value directly instead of rendering it as a string.
- Templar.template recursively templates each value in a mapping (dict) while skipping keys listed in the static_vars parameter, preserving the original value for those static keys.
- Templar.template returns the input unchanged for any data type that is not a string, sequence, or mapping, acting as a pass-through for scalars like numbers and booleans.
- Templar.template returns unsafe variables unchanged without passing them through the Jinja2 engine, by checking for the __UNSAFE__ attribute on the input variable.
- Templar.template short-circuits and returns the input unchanged when the input is a string that does not contain any Jinja2 delimiters, as determined by is_possibly_template.
- Templar.template wraps bare variable names in Jinja2 expression syntax when the convert_bare parameter is True, by calling _convert_bare_variable on the input.
- The InventoryModule.template method in the generator inventory plugin provides a simplified template interface that sets available_variables on the templar and directly calls do_template, bypassing the caching and type-checking logic of Templar.template.

## Removed in v2 (11)
- Templar.template accepts parameters: variable (the data to template), convert_bare (bool, default False), preserve_trailing_newlines (bool, default True), escape_backslashes (bool, default True), fail_on_undefined (optional bool, defaults to self._fail_on_undefined_errors), overrides (optional dict), convert_data (bool, default True), static_vars (list, default []), cache (bool, default True), and disable_lookups (bool, default False).
- Templar.template caches the result of templating a single variable reference keyed by a SHA1 hash of the variable text and rendering options, and returns the cached result on subsequent calls with the same input.
- Templar.template is a core method of the Templar class that delegates the actual Jinja2 rendering to do_template, and is called by over 39 callers across the executor, vars, and playbook subsystems.
- Templar.template is shaped to serve the task of safely and efficiently rendering user-provided data containing Jinja2 expressions, with guards for unsafe values, bare variables, caching, and recursive descent into nested structures.
- Templar.template is the primary entry point for recursively rendering Jinja2 templates in Ansible, handling strings, sequences, and mappings with caching and type-preservation for single-variable references.
- Templar.template preserves the type of a variable that is a single variable reference by returning the resolved value directly when it is a non-templated type like a dict or list, instead of rendering it through Jinja2.
- Templar.template recursively templates each value in a mapping (dict) while skipping keys listed in static_vars, preserving the original value for those static keys.
- Templar.template returns the input unchanged for any data type that is not a string, sequence, or mapping, acting as an identity passthrough for unsupported types.
- Templar.template returns unsafe variables unchanged without templating them, by checking for the __UNSAFE__ attribute on the input variable.
- Templar.template short-circuits and returns the input unchanged when the string does not contain any template markers, as determined by is_possibly_template.
- Templar.template wraps the input as a Jinja2 variable expression when convert_bare is True, by calling _convert_bare_variable before rendering.

