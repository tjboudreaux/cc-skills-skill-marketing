# CLI Registry Playbooks (Class B Surfaces)

This guide covers the two Class B registries with a documented local verification or publication path in the tracker.

---

## Safety Rule for CLI Registries

Before running any publication command:

1. Run the pinned CLI's `--help` command and inspect available verbs, flags, and authentication requirements.
2. Record the exact version and supported verb in the tracker notes.
3. Never guess a publish verb or construct a listing URL. If help does not document publication, record the capability probe and leave the listing URL blank.

---

## Surface 1: skills.sh (Vercel)

`skills.sh` indexes public GitHub repositories containing valid Agent Skills layouts.

### Local discovery verification

```console
npx -y skills@1.5.22 add . --list
```

The local skill name must appear in the discovered list.

### Remote discovery verification

After pushing the canonical repository to GitHub:

```console
npx -y skills@1.5.22 add <owner>/<repo> --list
```

Example:

```console
npx -y skills@1.5.22 add tjboudreaux/cc-skills-skill-marketing --list
```

Record the command output and exit code. Record a listing URL only when the command or a verified platform page returns that URL directly. Never construct a guessed `skills.sh` URL.

---

## Surface 2: LobeHub Skills Marketplace (`@lobehub/market-cli`)

### CLI pinning

Run the version and help probes before any publish action:

```console
bunx @lobehub/market-cli --version
bunx @lobehub/market-cli --help
bunx @lobehub/market-cli skill publish --help
```

Record the observed version, exact publish verb, and supported arguments in the tracker notes.

### Verification and publish

1. Validate `.claude-plugin/plugin.json`, `marketplace.json`, and `skills-lock.json` against the canonical `SKILL.md`.
2. Execute `skill publish` only when the help output documents its arguments and authentication is already available.
3. Record a listing URL only when the CLI or a verified marketplace page returns it directly.
4. Treat an authentication failure as `blocked-auth`; it is not evidence that the skill was published.

---

## Summary of Verification Commands

| Surface | Local pre-check | Remote verification or publish |
|---|---|---|
| **skills.sh** | `npx -y skills@1.5.22 add . --list` | `npx -y skills@1.5.22 add <owner>/<repo> --list` |
| **LobeHub** | `bunx @lobehub/market-cli --version` + `--help` + `skill publish --help` | Execute only the documented publish command; record only a CLI- or page-returned URL |
