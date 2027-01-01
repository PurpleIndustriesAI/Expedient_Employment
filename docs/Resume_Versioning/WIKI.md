# Resume version knowledge

Version records bind a private job reference, profile snapshot, document hash, preview hash, structured source hash, design hash and renderer reference. Parent references preserve history. Restore is another version, not an overwrite. A portable metadata manifest permits a protected host to reconcile revisions, but contains neither the resume nor an authorization. The protected host owns storage and review authority, and must independently verify any eventual submission. [Guide](README.md) and [catalog](CATALOG.json).

A2 requires an explicit canonical job reference at review, even for a valid version and matching bytes. Generic chain inspection does not grant a review binding.

A3 validates ordinary string keys before mapping shape comparison. A malformed object key cannot impersonate a schema field or trigger an untyped export error.
