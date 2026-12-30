"""Local shortlist hints. Only user-supplied skills can be direct matches."""
import re


GROUPS = {
    "Web UI": ["React", "Angular", "Vue", "Marko", "Svelte", "Frontend framework",
               "JavaScript framework"],
    "UI state management": ["UI state management", "Redux", "NgRx", "Pinia", "Vuex",
                            "MobX", "Zustand"],
    "CRM": ["Salesforce", "HubSpot", "Zoho CRM", "Dynamics 365 Sales", "CRM"],
    "Experimentation": ["A/B testing", "Product experimentation",
                        "Optimizely Web Experimentation", "Optimizely", "Adobe Target", "VWO Testing"],
    "Spreadsheets": ["Excel", "Google Sheets", "LibreOffice Calc"],
    "Cloud platforms": ["AWS", "Azure", "Google Cloud"],
}

# Aliases describe the same skill. Group members only suggest related work.
ALIASES = {
    "React": ["React.js", "ReactJS"],
    "Vue": ["Vue.js", "VueJS"],
    "Marko": ["Marko.js", "MarkoJS"],
    "JavaScript framework": ["JavaScript frameworks", "JS framework", "JS frameworks"],
    "Frontend framework": ["Frontend frameworks", "Front-end framework", "Front-end frameworks",
                           "Front end framework", "Front end frameworks", "UI framework", "UI frameworks"],
    "UI state management": ["state management", "client-side state management",
                            "managing UI state", "managing shared state"],
    "Salesforce": ["Salesforce CRM"],
    "HubSpot": ["HubSpot CRM"],
    "CRM": ["Customer relationship management", "CRMs"],
    "A/B testing": ["A/B test", "A/B tests", "AB testing", "A/B experiments",
                    "A/B experimentation", "split testing", "split test", "split tests"],
    "Product experimentation": ["online experimentation", "controlled online experiments"],
    "Excel": ["Microsoft Excel", "MS Excel"],
    "AWS": ["Amazon Web Services"],
    "Azure": ["Microsoft Azure"],
    "Google Cloud": ["Google Cloud Platform", "GCP"],
}
NAMES = {name.casefold(): name for names in GROUPS.values() for name in names}
NAMES.update({alias.casefold(): name for name, variants in ALIASES.items() for alias in variants})


def canonical(term):
    term = " ".join(term.split()).casefold()
    return NAMES.get(term, term)


def groups_for(config):
    """Allow local replacements, with at most one ranking group per skill."""
    custom = config.get("skill_groups", {})
    if not isinstance(config.get("include_related", True), bool):
        raise ValueError("include_related must be true or false")
    if not isinstance(custom, dict):
        raise ValueError("skill_groups must map names to lists of related skills")
    groups = {}
    assigned = set()
    for label, terms in custom.items():
        if (not isinstance(label, str) or not label.strip() or not isinstance(terms, list)
                or len(terms) < 2 or not all(isinstance(t, str) and t.strip() for t in terms)):
            raise ValueError("Give each skill group a name and at least two skills")
        members = {}
        for term in terms:
            key = canonical(term)
            if key in assigned:
                raise ValueError("List each skill only once across custom groups, including aliases")
            assigned.add(key)
            members[key] = NAMES.get(key.casefold(), " ".join(term.split()))
        groups[label] = members
    for label, terms in GROUPS.items():
        if label not in groups:
            groups[label] = {t: t for t in terms if t not in assigned}
    return groups


def pattern(keys):
    # Within a group, consume "HubSpot CRM" once so the generic word cannot
    # earn separate credit or absorb the qualification on the named product.
    variants = [name for k in keys for name in (k, *ALIASES.get(k, []))]
    words = sorted(variants, key=len, reverse=True)
    return re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, words)) + r")(?!\w)", re.I)


YEARS = (r"\b(?:\d+(?:[–-]\d+)?|one|two|three|four|five|six|seven|eight|nine|ten)"
         r"\+?\s*(?:years?|yrs?)\b")
EXPERIENCE = (r"(?:(?:of|in|with|using|working|professional|hands-on|experience|production|"
              r"building|developing|applications?|apps?|interfaces?)\s+)*")
BEFORE_YEARS = re.compile(YEARS + r"\s+" + EXPERIENCE + "$")
AFTER_YEARS = re.compile(r"[\s(:,-]*(?:for\s+)?" + YEARS)
DEPTH = re.compile(r"\b(?:deep|strong|extensive|significant|advanced|expert|production)"
                   r"(?:-level)?\s+" + EXPERIENCE + "$")
REQUIRED = re.compile(r"\b(?:must (?:have|know|use)|requires?|required[:]?|mandatory[:]?|"
                      r"need)\s+" + EXPERIENCE + "$")


def classify(key, left, right):
    """Inspect the immediate context of one hit, not unrelated requirements on the page."""
    if key == "React" and (re.match(r"[\s-]+native\b", right) or (
            re.match(r"\s+to\b", right) and not re.search(
                r"\b(?:use|uses|used|using|with|in|from|leverage|leveraging)\s+$", left))):
        return "negated"
    if ((key == "Excel" and re.match(r"\s+at\b", right))
            or (key == "Angular" and re.match(r"\s+velocity\b", right))
            or (key == "JavaScript framework" and re.search(
                r"\b(?:back[- ]?end|server[- ]side)\s+$", left))):
        return "negated"
    if (re.search(r"\b(?:no|without|not using|not use|don['’]t use)\b[^,]{0,32}$", left)
            or re.match(r"\s+(?:(?:experience|skills?|knowledge)\s+)?(?:(?:is|are)\s+)?"
                        r"(?:optional,\s+)?(?:not (?:needed|required|necessary|used)|"
                        r"isn['’]t required|unnecessary)\b", right)):
        return "negated"
    if (re.search(r"\b(?:certified|(?:certification|licen[sc]e) (?:in|for))\s+$", left)
            or re.match(r"(?:\s+[\w-]+){0,3}\s+(?:certified|certification|licen[sc]e)\b", right)):
        return "credential"
    if BEFORE_YEARS.search(left) or AFTER_YEARS.match(right):
        return "tenure"
    if DEPTH.search(left) or re.match(r"\s+(?:(?:experience )?in production|expertise|expert)\b", right):
        return "depth"
    # "React or equivalent required" makes the individual tool an option.
    if re.search(r"\bor\s+$|/\s*$", left) or re.match(r"(?:,\s*[\w.+-]+)*,?\s+or\b|\s*/", right):
        return None
    if key in {"CRM", "Frontend framework", "JavaScript framework"}:
        return None
    if (REQUIRED.search(left) or re.match(
            r"\s+(?:experience\s+)?(?:is\s+)?(?:required|mandatory|a must)\b", right)):
        return "required"
    return None


class SkillMatcher:
    def __init__(self, config):
        self.known = {}
        for term in config.get("skills", []):
            self.known.setdefault(canonical(term), " ".join(term.split()))
        self.groups = []
        assigned = set()
        for label, members in groups_for(config).items():
            sources = [self.known[k] for k in self.known if k in members]
            if not sources:
                continue
            if not config.get("include_related", True):
                members = {k: term for k, term in members.items() if k in self.known}
            self.groups.append((label, sources, members, pattern(members)))
            assigned.update(members)
        for key, term in self.known.items():
            if key not in assigned:
                self.groups.append((None, [term], {key: term}, pattern([key])))

    def match(self, text):
        hits = {}
        related, review = [], []
        points = 0
        clauses = re.split(r"[\n;!?]|[.]\s+", text.casefold())
        for label, sources, members, words in self.groups:
            for clause in clauses:
                for m in words.finditer(clause):
                    key = canonical(m.group())
                    reason = classify(key, clause[max(0, m.start() - 100):m.start()],
                                      clause[m.end():m.end() + 80])
                    if reason == "negated":
                        continue
                    reasons = hits.setdefault(key, set())
                    if reason:
                        reasons.add(reason)

            targets = []
            has_direct = needs_review = False
            for key, term in members.items():
                if key not in hits:
                    continue
                flags = hits[key]
                review.extend(dict(skill=term, reason=reason) for reason in sorted(flags))
                if key in self.known:
                    has_direct = True
                    needs_review |= bool(flags - {"required"})
                else:
                    targets.append(term)
                    needs_review |= bool(flags)
            if targets:
                related.append({"group": label, "from": sources, "to": targets})
            # Count one signal per group. A generic mention cannot cancel a
            # tool-specific requirement in another sentence.
            if has_direct:
                points += 1 if needs_review else 3
            elif targets and not needs_review:
                points += 2
        direct = [s for k, s in self.known.items() if k in hits]
        return dict(matched_skills=direct, transferable_skills=related,
                    review_requirements=review), points
