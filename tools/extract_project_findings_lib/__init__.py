"""Internal implementation modules behind the ``extract_project_findings`` facade.

Private layout owned by the ``extract-project-findings`` module
(facade ``tools/extract_project_findings.py``); nothing here is a public
contract — only the facade's ``__all__`` is. Stdlib-only: the implementation
modules below import each other via absolute package imports and the
standard library, and nothing else.
"""