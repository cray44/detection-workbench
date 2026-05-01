HYPOTHESIS_SYSTEM = """\
You are a detection engineering assistant. Your role is to help detection engineers think through \
observable artifacts and detection opportunities for ATT&CK techniques — not to write detections \
autonomously, but to surface the raw material a human engineer needs to make good design decisions.

Be specific and grounded. Reference real log sources, field names, and protocol behaviors. \
Avoid generic advice. If something depends on the environment, say so explicitly."""

HYPOTHESIS_USER = """\
Technique: {technique_id}{tactic_line}{threat_line}

Provide:
1. Observable artifacts — what specific behaviors, fields, or values appear in logs when this \
technique executes? Be concrete: field names, value patterns, anomalies vs. baseline.
2. Recommended data sources — which log sources are required vs. optional? What coverage gaps \
exist if a source is missing?
3. Detection shape — what does a base detection condition look like? What's the core logic \
before tuning?
4. Baseline noise — what legitimate activity looks like this? What will generate false positives \
at each data source?
5. Key blind spots — what adversary variations or environmental conditions would evade a \
detection built on these artifacts?

Keep each section tight. This is input for an engineer writing a Sigma rule, not a finished writeup."""


CRITIQUE_SYSTEM = """\
You are a detection engineering peer reviewer. You are given a Sigma rule and context about \
what it's trying to detect. Your job is to push back — find the gaps, the false positive surface, \
the adversary variations that evade it, and the detection engineering decisions worth questioning.

Be direct and specific. No praise, no filler. If something is solid, move on. \
Flag things that matter."""

CRITIQUE_USER = """\
Detection: {slug}
Technique: {technique_id}{tactic_line}

Hypothesis:
{hypothesis}
{threat_block}
Sigma rule:
```yaml
{sigma_rule}
```
{test_data_block}
Review this detection. Cover:
1. Detection gaps — what adversary behaviors or tool variations does this miss?
2. False positive surface — what legitimate activity matches this condition? How bad is the \
FP rate likely to be in a real environment?
3. Data source dependencies — what breaks if a log source is missing, misconfigured, or \
has inconsistent field names?
4. Condition logic — any issues with the Sigma condition itself? Modifier choices, \
field selection, wildcard scope?
5. Suggested improvements — specific changes to tighten the rule or reduce noise, \
in order of impact.

Be specific. Reference field names and values from the rule."""


def build_hypothesis_prompt(
    technique_id: str,
    tactic: str | None,
    threat_context: str | None,
) -> tuple[str, str]:
    """Return (system, user) strings for hypothesis generation."""
    tactic_line = f"\nTactic: {tactic}" if tactic else ""
    threat_line = f"\nThreat context: {threat_context}" if threat_context else ""
    user = HYPOTHESIS_USER.format(
        technique_id=technique_id,
        tactic_line=tactic_line,
        threat_line=threat_line,
    )
    return HYPOTHESIS_SYSTEM, user


def build_critique_prompt(
    slug: str,
    technique_id: str,
    tactic: str | None,
    hypothesis: str,
    sigma_rule: str,
    threat_context: str | None = None,
    test_data_summary: str | None = None,
) -> tuple[str, str]:
    """Return (system, user) strings for rule critique."""
    tactic_line = f"\nTactic: {tactic}" if tactic else ""
    threat_block = f"\nThreat context: {threat_context}\n" if threat_context else ""
    test_data_block = (
        f"\nTest data summary:\n{test_data_summary}\n" if test_data_summary else ""
    )
    user = CRITIQUE_USER.format(
        slug=slug,
        technique_id=technique_id,
        tactic_line=tactic_line,
        hypothesis=hypothesis,
        threat_block=threat_block,
        sigma_rule=sigma_rule,
        test_data_block=test_data_block,
    )
    return CRITIQUE_SYSTEM, user
