# Prompt diff — Templar::template  (v1 → v2)

- claims: **13 → 12** (Δ -1)
- soft_validated: 13 → 12
- groundings: 13 → 14
- type distribution: {'behavior_contract': 9, 'interface_surface': 1, 'feature_concept': 1, 'architecture_component': 1, 'task_shape_hint': 1} → {'behavior_contract': 8, 'interface_surface': 1, 'feature_concept': 1, 'architecture_component': 1, 'task_shape_hint': 1}
- claim_text overlap: **0** exact (LLM rephrasing ⇒ expect ~0; judge by behavior coverage, not string equality)

## Added in v2 (12)
- Templar.template accepts parameters: variable (the data to template), convert_bare (bool, default False), preserve_trailing_newlines (bool, default True), escape_backslashes (bool, default True), fail_on_undefined (optional bool, defaults to self._fail_on_undefined_errors), overrides (optional dict), convert_data (bool, default True), static_vars (list, default []), cache (bool, default True), and disable_lookups (bool, default False).
- Templar.template caches the result of templating a single variable reference keyed by a SHA1 hash of the variable text and rendering options, and returns the cached result on subsequent calls with the same input.
- Templar.template is a core method of the Templar class that delegates the actual Jinja2 rendering to do_template, and is called by over 39 callers across the executor, vars, and playbook subsystems.
- Templar.template is shaped to serve the task of safely and efficiently rendering user-provided data containing Jinja2 expressions, with guards for unsafe values, bare variables, caching, and recursive descent into nested structures.
- Templar.template is the primary entry point for recursively rendering Jinja2 templates in Ansible, handling strings, sequences, and mappings with caching and type-preservation for single-variable references.
- Templar.template preserves the type of a variable that is a single variable reference by returning the resolved value directly when it is a non-templated type like a dict or list, instead of rendering it through Jinja2.
- Templar.template recursively templates each element when the input is a sequence (list or tuple), returning a new list of templated values.
- Templar.template recursively templates each value in a mapping (dict) while skipping keys listed in static_vars, preserving the original value for those static keys.
- Templar.template returns the input unchanged for any data type that is not a string, sequence, or mapping, acting as an identity passthrough for unsupported types.
- Templar.template returns unsafe variables unchanged without templating them, by checking for the __UNSAFE__ attribute on the input variable.
- Templar.template short-circuits and returns the input unchanged when the string does not contain any template markers, as determined by is_possibly_template.
- Templar.template wraps the input as a Jinja2 variable expression when convert_bare is True, by calling _convert_bare_variable before rendering.

## Removed in v2 (13)
- For a string that matches a single variable reference, Templar.template returns the resolved value directly without Jinja2 rendering if the resolved value is a NON_TEMPLATED_TYPES instance, preserving its type.
- Templar.template accepts parameters: variable, convert_bare, preserve_trailing_newlines, escape_backslashes, fail_on_undefined, overrides, convert_data, static_vars, cache, and disable_lookups.
- Templar.template caches results keyed by a SHA1 hash of the variable and options, and returns the cached result on a cache hit when cache=True.
- Templar.template is called by 39 callers across Ansible's playbook, strategy, and action plugins, making it a central templating hub.
- Templar.template is shaped to handle both simple variable substitution and complex nested data structure templating, with caching for single-variable cases.
- Templar.template is the primary entry point for recursively applying Jinja2 templating to Ansible data structures, including strings, lists, and dictionaries.
- Templar.template only stores results in the cache when cache=True and the input is a single variable reference (only_one is truthy).
- Templar.template returns non-string, non-sequence, non-Mapping inputs unchanged.
- Templar.template returns the input variable unchanged if it has the __UNSAFE__ attribute, bypassing all templating.
- Templar.template short-circuits and returns the input string unchanged if is_possibly_template returns False.
- When convert_bare is True, Templar.template wraps the variable as a Jinja2 variable ('{{foo}}') before templating by calling _convert_bare_variable.
- When the input variable is a Mapping (dict), Templar.template recursively templates each value, skipping keys listed in static_vars which are copied unchanged.
- When the input variable is a sequence (list/tuple), Templar.template recursively templates each element and returns a new list.

