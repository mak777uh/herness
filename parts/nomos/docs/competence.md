# Competence

A stack can be logically consistent and still not be law: the body that enacted one of its modules may
have had no power to do so. `nomos competence` answers that question separately from compatibility, and
with three verdicts, because "no basis found" is not "no basis exists".

```bash
$ nomos competence
competence: 37 authorized, 0 unauthorized, 0 undetermined (5 authorities)
```

## The register

`corpus/_authorities.json` declares the bodies, what they may enact, for which jurisdiction and in which
domains. It is a **declaration**, not an inference: nothing in the corpus proves that a parliament exists,
only that the modules claim it as their enactor.

| authority | kind | basis | instruments | domains |
|---|---|---|---|---|
| `uk-parliament` | legislature | constitution | statute, regulation, case_law | any |
| `uk-ico` | regulator | delegation from `uk-parliament` | guidance | data protection |
| `ru-parliament` | legislature | constitution | statute | any |
| `ca-parliament` | legislature | constitution | statute | any |
| `nomos-demo` | private | self-declared | model_law | any |

## The verdicts

| verdict | when | what it does not mean |
|---|---|---|
| `authorized` | the authority is registered and its instruments, jurisdiction and domains cover the module | that the authority itself was lawfully constituted |
| `unauthorized` | the authority exists, but the act is outside its competence | that the norm is void in every legal order — that is doctrine, not this check |
| `undetermined` | no authority declared, or the authority is not in the register | that there is no basis; only that none is recorded |

`undetermined` is the honest default: absence of a recorded basis is not proof of absence, and a check
that guessed would be worse than a check that refuses.

## How it enters the report

Every `nomos check` report carries a `competence` block with counts and the modules that are not
`authorized`. The stack verdict is unchanged by it: a `RESOLVED` stack can still contain an unauthorized
act, and the report says so instead of hiding the two questions behind one word.

## Limits

* **One hop.** The chain is not checked: `uk-ico` is declared as a delegation from `uk-parliament`, but
  nothing verifies that the delegation exists, is in force, or is within the delegator's own power.
* **No hierarchy of acts.** `void`, `voidable` and `partially ultra vires` are not distinguished yet; the
  verdict is about competence, not about the remedy.
* **Authored modules are authorized by declaration.** `nomos-demo` is a private authority with
  `basis: self-declared`; the verdict means "this text claims no state", not "this text is law".
* **The register is a claim.** Adding an authority is a political assertion; the report prints the count
  so that the assertion is at least visible.
