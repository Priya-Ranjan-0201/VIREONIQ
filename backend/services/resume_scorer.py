import re
from typing import Tuple, List, Dict, Any, Optional

try:
    import spacy  # type: ignore
    try:
        nlp = spacy.load("en_core_web_sm")
    except OSError:
        import spacy.cli  # type: ignore
        spacy.cli.download("en_core_web_sm")
        nlp = spacy.load("en_core_web_sm")
except Exception:
    nlp = None

STRONG_ACTION_VERBS = {
    "architected", "spearheaded", "developed", "engineered", "designed", 
    "optimized", "reduced", "increased", "managed", "implemented", "launched",
    "orchestrated", "transformed", "modernized"
}

def analyze_resume(sections: dict, target_role: str) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    # Combine text for holistic NLP analysis
    full_text = "\n".join(sections.values())
    entities = []
    quantified_count = 0
    strong_verb_count = 0
    weak_verb_count = 0
    doc = None

    if nlp is not None:
        try:
            doc = nlp(full_text)
            for sent in doc.sents:
                has_number = any(token.like_num for token in sent)
                if has_number and ("%" in sent.text or "$" in sent.text or "reduced" in sent.text.lower() or "increased" in sent.text.lower()):
                    quantified_count += 1
                    entities.append({"entity_type": "quantified_achievement", "entity_value": "metric", "context": sent.text})

                for token in sent:
                    if token.pos_ == "VERB":
                        if token.lemma_.lower() in STRONG_ACTION_VERBS:
                            strong_verb_count += 1
                            entities.append({"entity_type": "action_verb", "entity_value": token.lemma_.lower(), "context": sent.text})
                        else:
                            weak_verb_count += 1
        except Exception:
            doc = None

    if nlp is None or doc is None:
        # High-speed fallback analyzer without spacy
        sentences = [s.strip() for s in re.split(r'[.\n]+', full_text) if s.strip()]
        for sentence in sentences:
            sent_lower = sentence.lower()
            if any(char.isdigit() for char in sentence) and any(m in sent_lower for m in ["%", "$", "reduced", "increased", "latency", "f1", "roc"]):
                quantified_count += 1
                entities.append({"entity_type": "quantified_achievement", "entity_value": "metric", "context": sentence})
            words = re.findall(r'\b[a-zA-Z]+\b', sent_lower)
            for w in words:
                if w in STRONG_ACTION_VERBS:
                    strong_verb_count += 1
                    entities.append({"entity_type": "action_verb", "entity_value": w, "context": sentence})
                elif w.endswith(('ed', 'ing')):
                    weak_verb_count += 1
                    
    # Calculate Scores (0-100)
    # Completeness checks if major sections are populated
    completeness_score = min(100.0, sum([20 for k, v in sections.items() if len(v.strip()) > 50]))
    
    # 5 quantified achievements = 100 points
    quantified_score = min(100.0, quantified_count * 20.0)
    
    # Action verb ratio
    total_verbs = strong_verb_count + weak_verb_count
    verb_ratio = (strong_verb_count / total_verbs) if total_verbs > 0 else 0
    action_verb_score = min(100.0, verb_ratio * 100.0 * 2) # Assume 50% strong verbs is a 100 score
    
    # Keyword match (simplified heuristic vs target role)
    role_keywords = [w.strip().lower() for w in target_role.split()]
    matched_keywords = sum(1 for kw in role_keywords if kw in full_text.lower())
    keyword_score = (matched_keywords / len(role_keywords)) * 100.0 if role_keywords else 100.0
    
    # Master Score Formula
    overall_score = (
        (completeness_score * 0.20) +
        (quantified_score * 0.20) +
        (action_verb_score * 0.15) +
        (keyword_score * 0.25) +
        (85.0 * 0.10) + # Formatting clarity baseline (OCR based in a full impl)
        (80.0 * 0.10)   # Role Relevance baseline
    )
    
    scores = {
        "overall_score": round(overall_score, 2),
        "keyword_match_score": round(keyword_score, 2),
        "completeness_score": round(completeness_score, 2),
        "quantified_achievements_score": round(quantified_score, 2),
        "action_verb_score": round(action_verb_score, 2),
        "formatting_score": 85.00,
        "role_relevance_score": 80.00,
        "improvement_notes": {
            "quantified": f"Found {quantified_count} quantified achievements. Add more metrics to your bullet points to increase this score.",
            "verbs": f"Used {strong_verb_count} strong action verbs. Replace weak verbs with strong leadership verbs.",
            "keywords": f"Matched {matched_keywords} out of {len(role_keywords)} keywords for the role '{target_role}'."
        }
    }
    
    return scores, entities


_TECH_DISPLAY_MAP: Dict[str, str] = {
    "python": "Python",
    "javascript": "JavaScript",
    "typescript": "TypeScript",
    "c++": "C++",
    "java": "Java",
    "go": "Go",
    "rust": "Rust",
    "react": "React",
    "next.js": "Next.js",
    "angular": "Angular",
    "node.js": "Node.js",
    "fastapi": "FastAPI",
    "express": "Express",
    "django": "Django",
    "spring boot": "Spring Boot",
    "html": "HTML",
    "css": "CSS",
    "tailwind": "Tailwind CSS",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "aws": "AWS",
    "gcp": "GCP",
    "azure": "Azure",
    "terraform": "Terraform",
    "git": "Git",
    "github": "GitHub",
    "ci/cd": "CI/CD",
    "sql": "SQL",
    "postgresql": "PostgreSQL",
    "mysql": "MySQL",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "kafka": "Kafka",
    "qdrant": "Qdrant",
    "scikit-learn": "scikit-learn",
    "pytorch": "PyTorch",
    "machine learning": "Machine Learning",
    "nlp": "NLP",
    "generative ai": "Generative AI",
    "linux": "Linux",
    "rest api": "REST API",
    "graphql": "GraphQL",
    "pytest": "pytest",
    "vitest": "Vitest",
    "system design": "System Design",
    "microservices": "Microservices",
    "pandas": "Pandas",
    "numpy": "NumPy",
}

_COMMON_MISSPELLINGS: Dict[str, str] = {
    "experiance": "experience",
    "recieve": "receive",
    "recieved": "received",
    "managment": "management",
    "mangement": "management",
    "developement": "development",
    "devlopment": "development",
    "langauge": "language",
    "algoritm": "algorithm",
    "algorithim": "algorithm",
    "databse": "database",
    "framewrok": "framework",
    "responsibilty": "responsibility",
    "responsiblities": "responsibilities",
    "achievment": "achievement",
    "acheivement": "achievement",
    "seperate": "separate",
    "occured": "occurred",
    "definately": "definitely",
    "sucessful": "successful",
    "sucessfully": "successfully",
    "performence": "performance",
    "architechture": "architecture",
    "comunication": "communication",
    "collabration": "collaboration",
    "implmented": "implemented",
    "implementated": "implemented",
    "integation": "integration",
    "deplyoment": "deployment",
    "deployement": "deployment",
    "kubernets": "Kubernetes",
    "postgressql": "PostgreSQL",
    "javasript": "JavaScript",
    "typescipt": "TypeScript",
    "pyhton": "Python",
    "machien": "machine",
    "artifical": "artificial",
    "intellingence": "intelligence",
    "knowlege": "knowledge",
    "proficienty": "proficiency",
    "optimze": "optimize",
    "optimzation": "optimization",
    "enviroment": "environment",
    "maintanence": "maintenance",
    "teh": "the",
}


def _format_tech_label(kw: str) -> str:
    return _TECH_DISPLAY_MAP.get(kw.lower(), kw)


def _audit_resume_mechanics(cv_text: str) -> List[Dict[str, str]]:
    """
    Senior HR & ATS Mechanics Audit:
    Checks spelling, comma/punctuation spacing, alignment/layout structure,
    date format consistency, first-person pronouns, and passive phrasing.
    """
    import re

    issues: List[Dict[str, str]] = []
    lines = cv_text.splitlines()

    # 1. Spelling & Typo Check
    words_found = re.findall(r"\b[a-zA-Z]{3,}\b", cv_text)
    typos_seen: List[str] = []
    for w in words_found:
        wl = w.lower()
        if wl in _COMMON_MISSPELLINGS and wl not in typos_seen:
            typos_seen.append(wl)
    if typos_seen:
        corrections = ", ".join(f"'{t}' -> '{_COMMON_MISSPELLINGS[t]}'" for t in typos_seen[:5])
        issues.append({
            "category": "Spelling & Typos",
            "severity": "High",
            "issue": f"Detected {len(typos_seen)} spelling/typo error(s) that reduce recruiter confidence.",
            "sample": corrections,
            "recommendation": "Correct every misspelled technical or general term before submitting to any enterprise ATS.",
        })

    # 2. Comma & Punctuation Spacing Check
    space_before_comma = re.findall(r"\S+\s+,", cv_text)
    missing_space_after_comma = re.findall(r"[A-Za-z],[A-Za-z]", cv_text)
    double_spaces = [ln.strip()[:70] for ln in lines if "  " in ln.strip() and not ln.strip().startswith("-")]
    if space_before_comma or missing_space_after_comma:
        samples = (space_before_comma[:2] + missing_space_after_comma[:3])[:4]
        issues.append({
            "category": "Comma & Punctuation",
            "severity": "Medium",
            "issue": "Inconsistent comma spacing detected (space before comma or missing space after comma).",
            "sample": " | ".join(s.strip() for s in samples),
            "recommendation": "Use standard punctuation: no space before commas and exactly one space after every comma (e.g., 'Python, FastAPI, Docker').",
        })
    if double_spaces:
        issues.append({
            "category": "Spacing & Alignment",
            "severity": "Low",
            "issue": f"Found {len(double_spaces)} line(s) with irregular double spacing (often caused by copy-pasting multi-column layouts).",
            "sample": double_spaces[0],
            "recommendation": "Replace irregular multi-spaces with single spaces or clean '|' / bullet separators so ATS tokenizers do not split phrases.",
        })

    # 3. Layout, Pipe-Table & Wall-of-Text Alignment Check
    pipe_lines = [ln.strip()[:70] for ln in lines if ln.count("|") >= 3]
    long_unbulleted = [
        ln.strip()[:75] + "..."
        for ln in lines
        if len(ln.strip()) > 190 and not ln.strip().startswith(("-", "•", "*"))
    ]
    if pipe_lines:
        issues.append({
            "category": "Column & Table Alignment",
            "severity": "High",
            "issue": f"Detected {len(pipe_lines)} table/multi-column line(s) with 3+ '|' separators.",
            "sample": pipe_lines[0],
            "recommendation": "Enterprise parsers (Workday/Taleo) scramble multi-column tables. Keep at most 1–2 separators on the header line and use clean vertical bullets below.",
        })
    if long_unbulleted:
        issues.append({
            "category": "Bullet Readability",
            "severity": "Medium",
            "issue": f"Found {len(long_unbulleted)} dense paragraph line(s) over 190 characters without bullet points.",
            "sample": long_unbulleted[0],
            "recommendation": "Break dense paragraphs into crisp 1–2 line STAR bullets (<= 28 words each) for 6-second recruiter scannability.",
        })

    # 4. Date Format Consistency Check
    slash_dates = re.findall(r"\b\d{1,2}/\d{4}\b", cv_text)
    month_dates = re.findall(r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{4}\b", cv_text, re.I)
    if slash_dates and month_dates:
        issues.append({
            "category": "Date Alignment",
            "severity": "Low",
            "issue": "Mixed date formats detected (numeric MM/YYYY alongside Month YYYY).",
            "sample": f"{slash_dates[0]} vs {month_dates[0]}",
            "recommendation": "Standardize all dates to one format across the entire resume (recommended: 'May 2024 – Aug 2024').",
        })

    # 5. Executive Tone: First-Person Pronouns & Weak Passive Phrasing
    first_person = re.findall(r"\b(?:I|my|me|we|our)\b", cv_text)
    passive_phrases = re.findall(r"\b(?:responsible for|worked on|helped with|assisted in|duties included)\b", cv_text, re.I)
    if first_person:
        issues.append({
            "category": "Executive Tone",
            "severity": "Medium",
            "issue": f"Found {len(first_person)} first-person pronoun(s) ('I', 'my', 'we').",
            "sample": ", ".join(dict.fromkeys(first_person)),
            "recommendation": "Remove first-person pronouns; start bullets directly with past-tense ownership verbs (e.g., 'Engineered...', 'Reduced...').",
        })
    if passive_phrases:
        issues.append({
            "category": "Passive Phrasing",
            "severity": "Medium",
            "issue": f"Found {len(passive_phrases)} passive duty phrase(s) instead of impact statements.",
            "sample": ", ".join(dict.fromkeys(p.lower() for p in passive_phrases)),
            "recommendation": "Replace 'Responsible for / Worked on' with measurable achievement verbs ('Architected', 'Automated', 'Delivered').",
        })

    return issues


def compute_ats_compatibility_score(
    cv_text: str,
    candidate_skills: Optional[List[str]] = None,
    job_description: Optional[str] = None,
    github_url: Optional[str] = None,
    certificate_links: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Company-grade ATS Compatibility & Parser Simulation (Greenhouse / Lever / Workday style).
    Scores out of 100 across 4 zero-floor pillars:
      1. Parseability & Contact (20 pts)
      2. Section Completeness (25 pts)
      3. Role / JD Keyword Alignment (30 pts; capped at 20 if no Target JD provided)
      4. Quantified Impact & STAR Ownership (25 pts)
    """
    import re

    if not cv_text or not cv_text.strip():
        return {
            "score": 0,
            "categories": {
                "Parseability & Contact": 0,
                "Section Completeness": 0,
                "JD / Skill Alignment": 0,
                "Quantified Impact & STAR": 0
            },
            "recommendations": ["Upload or paste your resume text to receive an ATS score."],
            "action_plan": [],
            "parser_checks": [],
            "section_checks": [],
            "matched_target_keywords": [],
            "missing_target_keywords": [],
            "has_jd": False,
        }

    text_lower = cv_text.lower()
    jd_lower = (job_description or "").lower()
    skills = [s.strip() for s in (candidate_skills or []) if s and s.strip()]

    # 1. Parseability & Contact Checks (Max 20 pts, 0 free floor)
    has_email = bool(re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", cv_text))
    has_phone = bool(re.search(r"(?:\+?\d{1,3}[\s-]?)?\(?\d{3,5}\)?[\s.-]?\d{3,5}[\s.-]?\d{4}", cv_text))
    has_links = bool(re.search(r"(?:github\.com/|linkedin\.com/in/|https?://)", text_lower))
    has_dates = bool(re.search(r"\b(?:199\d|20[0-3]\d)\b|\bpresent\b", text_lower))
    words = cv_text.split()
    word_count = len(words)
    pipe_lines = sum(1 for ln in cv_text.splitlines() if ln.count("|") >= 3)
    clean_length = (250 <= word_count <= 850) and (pipe_lines <= 2)

    parseability_score = (
        (5.0 if has_email else 0.0)
        + (3.0 if has_phone else 0.0)
        + (4.0 if has_links else 0.0)
        + (4.0 if has_dates else 0.0)
        + (4.0 if clean_length else (2.0 if 180 <= word_count <= 1100 else 0.0))
    )

    parser_checks = [
        {"name": "Email Address", "passed": has_email, "points": 5 if has_email else 0, "max_points": 5},
        {"name": "Phone Number", "passed": has_phone, "points": 3 if has_phone else 0, "max_points": 3},
        {"name": "GitHub / LinkedIn URL", "passed": has_links, "points": 4 if has_links else 0, "max_points": 4},
        {"name": "Timeline Dates (Years)", "passed": has_dates, "points": 4 if has_dates else 0, "max_points": 4},
        {"name": "Length & Table-Free Layout", "passed": clean_length, "points": 4 if clean_length else 0, "max_points": 4},
    ]

    # 2. Structural Section Checks (Max 25 pts, 0 free floor)
    has_summary = any(x in text_lower for x in ["summary", "profile", "about me", "professional summary", "executive summary", "objective", "overview"])
    has_education = any(x in text_lower for x in ["education", "academic", "university", "college", "institute", "iit", "nit", "iiit", "degree", "bachelor", "master", "b.s.", "m.s.", "b.tech", "m.tech", "school", "cgpa", "percentage", "matriculation", "intermediate"])
    has_experience = any(x in text_lower for x in ["experience", "employment", "work history", "professional experience", "career history", "internship", "internships", "training", "trainings", "industrial training"])
    has_projects = any(x in text_lower for x in ["projects", "personal projects", "key projects", "technical projects", "open source", "academic projects"])
    has_skills = bool(skills) or any(x in text_lower for x in ["skills", "technical skills", "competencies", "technologies", "languages", "frameworks", "tools & platforms"])

    section_score = (
        (8.0 if has_experience else 0.0)
        + (6.0 if has_projects else 0.0)
        + (5.0 if has_skills else 0.0)
        + (4.0 if has_education else 0.0)
        + (2.0 if has_summary else 0.0)
    )

    # 3. Role / JD Keyword Alignment (Max 30 pts, 0 free floor)
    common_tech = [
        "python", "javascript", "typescript", "c++", "java", "go", "rust", "react", "next.js",
        "angular", "node.js", "fastapi", "express", "django", "spring boot", "html", "css", "tailwind",
        "docker", "kubernetes", "aws", "gcp", "azure", "terraform", "git", "github", "ci/cd",
        "sql", "postgresql", "mysql", "mongodb", "redis", "kafka", "qdrant", "scikit-learn",
        "pytorch", "machine learning", "nlp", "generative ai", "linux", "rest api", "graphql",
        "pytest", "vitest", "system design", "microservices", "pandas", "numpy",
    ]
    detected_skills = [ct for ct in common_tech if ct in text_lower]

    target_keywords: List[str] = []
    for s in skills:
        sl = s.lower()
        if sl not in target_keywords:
            target_keywords.append(sl)
    if jd_lower.strip():
        for ct in common_tech:
            if ct in jd_lower and ct not in target_keywords:
                target_keywords.append(ct)

    has_jd = bool(target_keywords)
    matched_target_keywords: List[str] = []
    missing_target_keywords: List[str] = []

    if target_keywords:
        for kw in target_keywords:
            if kw in text_lower:
                matched_target_keywords.append(kw)
            else:
                missing_target_keywords.append(kw)
        keyword_score = round(30.0 * (len(matched_target_keywords) / len(target_keywords)), 2)
    else:
        keyword_score = min(20.0, len(detected_skills) * 1.5)

    # 4. Quantified Impact & Action Verb / STAR Density (Max 25 pts, 0 free floor)
    metric_regex = r"(\d+(?:\.\d+)?%|\$\d+(?:,\d+)*(?:\.\d+)?(?:k|m|b)?|₹\d+(?:,\d+)*(?:\.\d+)?(?:l|cr|k)?|\d+\+?\s*(?:users|requests|req/sec|ms|events|queries|nodes|clusters|seconds|minutes|hours|days|years|clients|customers|rps|tps|lpa|stars|downloads|skus|records)|\b\d+(?:\.\d+)?x\b|cgpa:\s*\d+(?:\.\d+)?|gpa:\s*\d+(?:\.\d+)?|f1-score|roc-auc|99\.\d+%)"
    quantified_matches = re.findall(metric_regex, text_lower)
    quantified_count = len(quantified_matches)

    action_verbs = [
        "architected", "engineered", "spearheaded", "orchestrated", "developed",
        "optimized", "accelerated", "designed", "implemented", "scaled", "automated",
        "built", "reduced", "increased", "streamlined", "containerized", "refactored",
        "contributed", "improved", "enhanced", "wrote", "evaluated", "deployed", "integrated",
        "authored", "standardized", "applied", "pioneered", "championed", "led"
    ]
    action_matches = [v for v in action_verbs if re.search(r"\b" + v + r"\b", text_lower)]
    action_verb_count = len(action_matches)

    impact_score = min(15.0, quantified_count * 2.5) + min(10.0, action_verb_count * 1.5)

    total_score = round(parseability_score + section_score + keyword_score + impact_score)
    total_score = max(0, min(99, total_score))

    recs: List[str] = []
    action_plan: List[Dict[str, str]] = []

    if not has_email or not has_phone or not has_links:
        missing_contact = [
            label for label, ok in [
                ("email address", has_email),
                ("phone number", has_phone),
                ("GitHub/LinkedIn URL", has_links),
            ] if not ok
        ]
        recs.append(f"Add missing contact details ({', '.join(missing_contact)}) at the top in plain text so ATS parsers can index your profile.")
        action_plan.append({
            "priority": "High",
            "title": f"Add Missing Contact Info ({', '.join(missing_contact)})",
            "potential_gain": "+3 to +12 pts",
            "why_it_matters": "Enterprise ATS parsers (Greenhouse, Lever, Workday) extract contact info from plain text at the top. Missing links or email causes incomplete candidate profiles.",
            "exact_fix": "Place your Name, Email, Phone, LinkedIn, and GitHub on the top 2 lines in plain text (never inside a header/footer box or image).",
            "example_before": "Priya Ranjan (missing links or hidden in PDF header)",
            "example_after": "Priya Ranjan | priya@example.com | +91-9876543210 | github.com/priya | linkedin.com/in/priya",
            "template_snippet": "<Full Name>\n<email@domain.com> | <+91-XXXXXXXXXX> | github.com/<username> | linkedin.com/in/<username>",
        })

    if not has_dates:
        recs.append("Include clear start and end years (e.g., May 2024 – Aug 2024) on Experience and Education entries for ATS timeline parsing.")
        action_plan.append({
            "priority": "High",
            "title": "Add Timeline Dates (Month & Year)",
            "potential_gain": "+4 pts",
            "why_it_matters": "ATS systems calculate years of experience and graduation year directly from date ranges. Missing dates can misclassify your seniority.",
            "exact_fix": "Add 'Month YYYY – Month YYYY' or 'YYYY – Present' to every role, project, and degree.",
            "example_before": "Software Intern, Acme Corp",
            "example_after": "Software Engineering Intern, Acme Corp (May 2025 – Jul 2025)",
            "template_snippet": "<Role> — <Company> (<Month YYYY> – <Month YYYY>)",
        })

    if not has_experience:
        recs.append("Detail your Work Experience or Internships with quantified achievements using the STAR methodology.")
        action_plan.append({
            "priority": "High",
            "title": "Add Work Experience or Internships Section",
            "potential_gain": "+8 pts",
            "why_it_matters": "ATS parsers look for a dedicated Experience or Internships heading to verify real-world application of your skills.",
            "exact_fix": "Add an 'Experience' or 'Internships' section with role title, organization, dates, and 2–4 STAR bullets.",
            "example_before": "Worked on backend APIs during summer internship.",
            "example_after": "Engineered 6 FastAPI REST endpoints with Redis caching, reducing p95 response latency by 42% for 5,000+ daily requests.",
            "template_snippet": "EXPERIENCE\nSoftware Engineering Intern — <Company> (<Month Year> – <Month Year>)\n- Engineered <feature/service> using <tech stack>, improving <metric> by <X>%.",
        })
    if not has_projects:
        recs.append("Add a Key Projects section with links to verified GitHub repositories or live production demos.")
        action_plan.append({
            "priority": "High",
            "title": "Add Technical Projects with Links & Impact",
            "potential_gain": "+6 pts",
            "why_it_matters": "For students and early-career engineers, a Projects section is the strongest proof of hands-on engineering.",
            "exact_fix": "Include a 'Projects' heading with 2–3 projects, tech stack, GitHub/live URL, and 1 measurable outcome each.",
            "example_before": "Built an e-commerce website in React.",
            "example_after": "Architected a full-stack e-commerce platform (React, FastAPI, PostgreSQL) supporting 1,200+ SKUs with sub-150ms search latency.",
            "template_snippet": "PROJECTS\n<Project Name> | <Tech Stack> | <GitHub URL>\n- Built <what it does> serving <scale/users>, achieving <measurable result>.",
        })
    if not has_education:
        recs.append("Add an Education section with degree, institution name, graduation year, and CGPA/percentage.")
        action_plan.append({
            "priority": "Medium",
            "title": "Add Education Section with Graduation Year",
            "potential_gain": "+4 pts",
            "why_it_matters": "Campus and early-career ATS filters screen strictly on degree, branch, and expected graduation year.",
            "exact_fix": "Include a dedicated 'Education' heading with degree, university/college, graduation year, and CGPA.",
            "example_before": "B.Tech student",
            "example_after": "B.Tech in Computer Science & Engineering, ABC Institute of Technology (2022 – 2026) | CGPA: 8.6/10",
            "template_snippet": "EDUCATION\n<Degree & Branch>, <Institution> (<Start Year> – <Grad Year>) | CGPA: <X.X/10>",
        })
    if not has_summary:
        recs.append("Add a concise 2-line Summary targeted to the exact role title you are applying for.")
        action_plan.append({
            "priority": "Low",
            "title": "Add a Focused 2-Line Role Summary",
            "potential_gain": "+2 pts",
            "why_it_matters": "Recruiters spend 6–8 seconds on first scan; a 2-line summary anchors your target role and top 3–4 stack keywords.",
            "exact_fix": "Add a 'Summary' heading above Experience/Education stating your target role, core stack, and 1 proof point.",
            "example_before": "Hardworking student looking for an opportunity.",
            "example_after": "Final-year CS undergrad specializing in Python, FastAPI, and React; built 3 production-tested web apps serving 1,000+ test requests.",
            "template_snippet": "SUMMARY\n<Target Role> with hands-on experience in <Top 3 Skills>; delivered <key measurable project/internship outcome>.",
        })

    if has_jd and missing_target_keywords:
        formatted_missing = [_format_tech_label(k) for k in missing_target_keywords[:8]]
        missing_preview = ", ".join(formatted_missing)
        recs.append(f"Missing target JD/role keywords: {missing_preview}. Incorporate the ones you genuinely know into your Skills and Project bullets.")
        action_plan.append({
            "priority": "High",
            "title": f"Cover Missing Target Keywords ({len(missing_target_keywords)} missing)",
            "potential_gain": f"+{max(3, round(30 - keyword_score))} pts",
            "why_it_matters": "Real company ATS search relies heavily on exact keyword matching against the Job Description. Missing required stack keywords lowers recruiter search rank.",
            "exact_fix": f"Add genuine experience or skills for: {missing_preview}. Never stuff keywords you cannot defend in an interview.",
            "example_before": "Built backend services for a web app.",
            "example_after": f"Built REST APIs using {missing_preview}, with automated tests and containerized deployment.",
            "template_snippet": f"TECHNICAL SKILLS\nTarget Stack Coverage: {missing_preview}",
        })
    elif not has_jd:
        recs.append("Paste a Target Job Description or target skills to unlock full 30-pt JD alignment scoring (currently capped at 20/30 without a JD).")
        action_plan.append({
            "priority": "High",
            "title": "Evaluate Against a Real Target Job Description",
            "potential_gain": "Up to +10 pts",
            "why_it_matters": "Companies never score a resume in a vacuum—they score it against a specific Job Description. Without a JD, keyword scoring is capped at 20/30.",
            "exact_fix": "Paste the full Job Description you are applying to into the Target Job Description field and re-run.",
            "example_before": "Generic resume check with no target role",
            "example_after": "Resume matched directly against Backend Engineer / SDE-1 JD requirements",
            "template_snippet": "",
        })
    elif len(detected_skills) < 6:
        recs.append("Include more industry-standard technical competencies to satisfy ATS keyword filters.")
        action_plan.append({
            "priority": "High",
            "title": "Expand Technical Skills Section (Aim for 8–12 Core Skills)",
            "potential_gain": "+6 to +12 pts",
            "why_it_matters": f"Only {len(detected_skills)} canonical skill(s) detected. ATS keyword filters typically require 6+ matching languages, frameworks, and tools.",
            "exact_fix": "Add a clear 'Technical Skills' section grouped by Languages, Frameworks, Databases, and DevOps/Tools.",
            "example_before": "Skills: Python, SQL",
            "example_after": "Technical Skills: Python, TypeScript, FastAPI, React, PostgreSQL, Redis, Docker, Git, Linux, REST APIs",
            "template_snippet": "TECHNICAL SKILLS\nLanguages: Python, TypeScript, C++\nFrameworks: React, FastAPI, Node.js\nDatabases & Cloud: PostgreSQL, Redis, Docker, AWS, Git",
        })

    if quantified_count < 4:
        recs.append(f"Quantify more achievements ({quantified_count} found; aim for 4–6+ measurable metrics such as latency %, users, accuracy, or scale).")
        action_plan.append({
            "priority": "High",
            "title": f"Increase Quantified Metrics ({quantified_count}/6 target found)",
            "potential_gain": f"+{max(2, round(15 - min(15.0, quantified_count * 2.5)))} pts",
            "why_it_matters": f"Only {quantified_count} metric(s) found. Real hiring bar expects 4–6+ concrete numbers (%, ms, users, x speedup, test coverage) across bullets.",
            "exact_fix": "Attach at least 1 number to every project/experience bullet (latency, users, accuracy, dataset size, or time saved).",
            "example_before": "Optimized database queries to make the app faster.",
            "example_after": "Optimized PostgreSQL indexing and connection pooling, cutting query latency from 420ms to 85ms (80% faster).",
            "template_snippet": "- Reduced <bottleneck> by <X>% (<before> -> <after>) across <N> requests/users.",
        })
    if action_verb_count < 5:
        recs.append(f"Use stronger engineering ownership verbs ({action_verb_count}/6+ found): e.g., 'Architected', 'Engineered', 'Optimized', 'Automated'.")
        action_plan.append({
            "priority": "Medium",
            "title": f"Upgrade Bullet Action Verbs ({action_verb_count}/6+ target)",
            "potential_gain": f"+{max(2, round(10 - min(10.0, action_verb_count * 1.5)))} pts",
            "why_it_matters": f"Only {action_verb_count} strong verb(s) detected. Avoid 'Responsible for' or 'Helped with'; lead every bullet with ownership verbs.",
            "exact_fix": "Begin each bullet with verbs like Engineered, Architected, Automated, Optimized, Implemented, Deployed, or Reduced.",
            "example_before": "Responsible for testing and deploying the app.",
            "example_after": "Automated CI/CD testing and containerized deployment with Docker, cutting release regressions to zero.",
            "template_snippet": "Strong verbs: Architected | Engineered | Automated | Optimized | Implemented | Deployed | Reduced | Scaled",
        })
    if word_count < 250:
        recs.append(f"Your resume is short ({word_count} words). Aim for 300–700 words of concrete technical bullets.")
        action_plan.append({
            "priority": "Medium",
            "title": "Increase Content Depth to 300–700 Words",
            "potential_gain": "+2 to +4 pts",
            "why_it_matters": f"Current length is {word_count} words. Short resumes lack context for both ATS keyword matching and human reviewers.",
            "exact_fix": "Aim for 300–700 words on a single page: 2–3 bullets per project/role plus grouped technical skills and education.",
            "example_before": f"Current length: {word_count} words",
            "example_after": "Target length: 300–700 words (1-page dense technical resume)",
            "template_snippet": "SUMMARY\n<Degree/Role> focused on <domain> with hands-on experience in <top 3 technologies>.",
        })
    elif word_count > 850:
        recs.append(f"Your resume is {word_count} words. Tighten to 350–800 words so high-signal skills stay above the fold.")
        action_plan.append({
            "priority": "Medium",
            "title": "Tighten Resume Length to 350–800 Words",
            "potential_gain": "+2 to +4 pts",
            "why_it_matters": f"Current length is {word_count} words. Overly long resumes dilute high-signal keywords.",
            "exact_fix": "Keep 1 page for <3 yrs experience; remove generic soft skills and keep 2–4 high-impact bullets per entry.",
            "example_before": f"Current length: {word_count} words",
            "example_after": "Target length: 400–750 words",
            "template_snippet": "",
        })

    if not recs:
        recs.append("Strong parseability, section structure, JD keyword alignment, and quantified STAR bullets.")

    section_checks = [
        {"name": "Experience / Internships", "present": has_experience, "points": 8 if has_experience else 0, "max_points": 8},
        {"name": "Key Projects", "present": has_projects, "points": 6 if has_projects else 0, "max_points": 6},
        {"name": "Technical Skills", "present": has_skills, "points": 5 if has_skills else 0, "max_points": 5},
        {"name": "Education", "present": has_education, "points": 4 if has_education else 0, "max_points": 4},
        {"name": "Summary", "present": has_summary, "points": 2 if has_summary else 0, "max_points": 2},
    ]

    mechanics_issues = _audit_resume_mechanics(cv_text)

    # Build personalized, copy-ready ATS-friendly paragraphs & lines
    ats_rewrites: List[Dict[str, str]] = []
    top_skills = [_format_tech_label(s) for s in detected_skills[:6]]
    top_stack_str = ", ".join(top_skills) if top_skills else "Python, FastAPI, React, PostgreSQL, Docker"
    gh_clean = (github_url or "").strip()
    if not gh_clean:
        gh_match = re.search(r"https?://github\.com/[^\s|,;)]+|github\.com/[^\s|,;)]+", cv_text, re.I)
        gh_clean = gh_match.group(0) if gh_match else ""

    cert_list = [c.strip() for c in re.split(r"[\n,]+", certificate_links or "") if c.strip()]

    # 1. Personalized ATS Summary Paragraph
    summary_role = "Software Engineer"
    if any(k in text_lower for k in ["machine learning", "pytorch", "scikit-learn", "nlp", "generative ai"]):
        summary_role = "Full-Stack & AI/ML Software Engineer"
    elif any(k in text_lower for k in ["react", "typescript", "node.js", "fastapi"]):
        summary_role = "Full-Stack Software Engineer"

    gh_suffix = f" Portfolio & code samples: {gh_clean}." if gh_clean else ""
    summary_text = (
        f"SUMMARY\n"
        f"{summary_role} with hands-on experience in {top_stack_str}. "
        f"Engineered production-grade web applications and APIs with automated testing, "
        f"clean architecture, and measurable performance improvements.{gh_suffix}"
    )
    ats_rewrites.append({
        "section": "Professional Summary (Ready to Paste)",
        "reason": "Missing Summary costs +2 pts and weakens the 6-second recruiter scan." if not has_summary else "Refined role-targeted Summary anchored on your detected stack.",
        "original": "Not present in CV" if not has_summary else "Existing Summary section",
        "rewritten": summary_text,
    })

    # 2. Rewrite long unbulleted lines (> 190 chars) or multi-pipe lines (| >= 3)
    raw_lines = [ln.strip() for ln in cv_text.splitlines() if ln.strip()]
    for ln in raw_lines:
        if ln.count("|") >= 3:
            parts = [p.strip() for p in ln.split("|") if p.strip() and p.strip().lower() not in {"certificate", "g", "link"}]
            title_part = parts[0] if parts else "Certification / Role"
            org_part = parts[1] if len(parts) > 1 else "Issuing Organization"
            extra_part = f" ({parts[2]})" if len(parts) > 2 else ""
            cert_ref = f" — Verify: {cert_list[0]}" if cert_list else (f" — Code/Proof: {gh_clean}" if gh_clean else " — Verify: <Paste Certificate or GitHub URL>")
            ats_rewrites.append({
                "section": "Single-Column Certification / Header Fix",
                "reason": "3+ '|' columns get scrambled by Workday/Taleo parsers. Converted into a clean 1-line ATS format.",
                "original": ln,
                "rewritten": f"- {title_part} — {org_part}{extra_part}{cert_ref}",
            })
            break

    long_lines = [ln for ln in raw_lines if len(ln) > 190 and not ln.startswith(("-", "•", "*"))]
    for ln in long_lines[:2]:
        clauses = [c.strip(" .;-") for c in re.split(r"[.;]\s+", ln) if len(c.strip()) > 20]
        if len(clauses) >= 2:
            bullets = "\n".join(f"- {c[0].upper() + c[1:]}." for c in clauses[:3])
        else:
            bullets = f"- {ln[:140].rstrip()} [Add metric: e.g., reducing latency by X% / serving N+ users]."
        ats_rewrites.append({
            "section": "Dense Paragraph -> Scannable ATS Bullets",
            "reason": "Paragraphs over 190 chars hurt 6-second readability. Split into crisp single-thought bullets with metrics.",
            "original": ln[:220] + ("..." if len(ln) > 220 else ""),
            "rewritten": bullets,
        })

    # 3. GitHub & Certificate Verification Block (when provided or missing)
    if cert_list or gh_clean:
        cert_lines = [f"- Verified Credential ({idx + 1}): {url}" for idx, url in enumerate(cert_list)]
        if gh_clean:
            cert_lines.append(f"- Verified Engineering Portfolio & Repositories: {gh_clean}")
        ats_rewrites.append({
            "section": "Verified Links & Credentials Block",
            "reason": "Plain-text URLs let recruiters and ATS parsers verify your projects and certificates in 1 click.",
            "original": "Provided GitHub / Certificate verification links",
            "rewritten": "VERIFIED LINKS & CREDENTIALS\n" + "\n".join(cert_lines),
        })

    if total_score >= 85 and not mechanics_issues:
        hr_verdict = "Strong Shortlist Readiness"
    elif total_score >= 70:
        hr_verdict = "Competitive — Targeted Polish Recommended"
    elif total_score >= 50:
        hr_verdict = "Borderline — Remediate Gaps Before Applying"
    else:
        hr_verdict = "High Screen-Out Risk"

    jd_note = (
        f"Matched {len(matched_target_keywords)}/{len(target_keywords)} target JD keywords."
        if has_jd
        else "No Target JD was supplied, so keyword alignment is capped at 20/30 pts."
    )
    mechanics_note = (
        "Zero spelling, comma, or layout defects detected."
        if not mechanics_issues
        else f"Identified {len(mechanics_issues)} mechanics/formatting issue(s) (spelling, punctuation, alignment, or tone) that a senior recruiter will notice immediately."
    )

    executive_review = {
        "verdict": hr_verdict,
        "recruiter_summary": (
            f"Senior HR & ATS Audit Assessment ({total_score}/100): Your document contains {word_count} words, "
            f"{quantified_count} quantified metric(s), and {action_verb_count} ownership action verb(s). "
            f"{jd_note} {mechanics_note}"
        ),
        "six_second_scan": [
            f"Header & Parseability: {'Complete plain-text contact & timeline signals.' if parseability_score >= 16 else 'Missing key contact, link, or timeline date signals—fix top header first.'}",
            f"Structure & Hierarchy: {'Core sections (Experience, Projects, Skills, Education) are cleanly indexed.' if section_score >= 21 else 'Missing or weakly labeled standard headings—use exact ATS section titles.'}",
            f"Impact & Ownership: {'Strong quantified STAR density.' if quantified_count >= 4 and action_verb_count >= 5 else f'Only {quantified_count}/6 target metrics and {action_verb_count}/6+ action verbs—bullets need harder numbers.'}",
            f"Typography & Mechanics: {mechanics_note}",
        ],
        "mechanics_issues": mechanics_issues,
    }

    return {
        "score": total_score,
        "categories": {
            "Parseability & Contact": round((parseability_score / 20.0) * 100),
            "Section Completeness": round((section_score / 25.0) * 100),
            "JD / Skill Alignment": round((keyword_score / 30.0) * 100),
            "Quantified Impact & STAR": round((impact_score / 25.0) * 100),
        },
        "metrics_found": quantified_count,
        "action_verbs_found": action_verb_count,
        "word_count": word_count,
        "detected_skills": [_format_tech_label(s) for s in detected_skills],
        "matched_target_keywords": [_format_tech_label(s) for s in matched_target_keywords],
        "missing_target_keywords": [_format_tech_label(s) for s in missing_target_keywords],
        "has_jd": has_jd,
        "action_verbs_matched": action_matches,
        "parser_checks": parser_checks,
        "section_checks": section_checks,
        "recommendations": recs,
        "action_plan": action_plan,
        "executive_review": executive_review,
        "ats_rewrites": ats_rewrites,
        "score_basis": (
            "Heuristic company-ATS estimate out of 100 (no baseline floor): "
            "Parseability & Contact (20 pts), Section Completeness (25 pts), "
            "JD / Skill Alignment (30 pts; capped at 20 if no Target JD provided), "
            "and Quantified Impact & STAR Verbs (25 pts). Estimate only, not a hiring prediction."
        ),
    }
