# Signing and offline verification

A manifest answers one question: **is this registry the one that was signed, and by which key?** It does
not answer whether the law is just, and it does not replace the digest — the digest is the content, the
signature is the claim about it.

```bash
nomos keygen --out keys/release        # writes keys/release.key and keys/release.pub
nomos sign --key-file keys/release.key --public "$(cat keys/release.pub)"
nomos verify
```

```
manifest: registry/manifest.json · digest f1eab5796190 · 37 modules
verify: ok
  digest f1eab5796190 · 37 modules
```

## What is signed

The canonical bytes of the payload, not the file as stored:

```json
{
  "schema": "nomos.manifest/1",
  "digest": "f1eab579...",
  "modules": 37,
  "atoms": 45,
  "sources": 11
}
```

Re-indenting the file does not break the signature; changing one value does. That is the same rule as
everywhere else in the repository: identity is the canonical form, not the presentation.

The signature is Ed25519, produced and checked by the Rust core (`ed25519-dalek`). Python does not
reimplement it: a second crypto implementation is a second place to be wrong, with worse consequences
than a second parser.

## The manifest

```json
{
  "payload": { "schema": "nomos.manifest/1", "digest": "…", "modules": 37, "atoms": 45, "sources": 11 },
  "public_key": "0b4cc9…",
  "signature": "9f2a…"
}
```

`nomos verify` recomputes the payload from the corpus, refuses if it differs from the stored one, and only
then checks the signature. A manifest that does not describe the current registry is stale, and staleness
is reported as a failure rather than a warning.

## Offline

Verification needs the corpus and the manifest. It does not need the service, a network, or a database:

```bash
nomos verify --manifest bundle/manifest.json
```

The public key travels inside the manifest, so the verifier does not have to be told which key to trust —
but it also means **trusting the manifest's own claim about its key**. Pinning the expected key out of
band (`--public` in a future release) is the next step; until then, a manifest proves internal consistency,
not authorship.

## Limits

* **No revocation.** A key that signs a bad release cannot be un-trusted by this format; that needs a
  revocation list or a key registry with dates.
* **No timestamp.** The signature says nothing about when it was made. Time belongs to the registry
  (`valid_from`, `as_of`), not to the envelope.
* **No threshold.** One key, one signature. A release signed by two independent keys is a policy decision
  not expressed here.
* **Development keys are not secrets in the repository sense.** `registry/manifest.json` is generated per
  release and git-ignored; a committed manifest would go stale on the next corpus edit and teach people to
  ignore the check.
