import { careerIntelligenceApi } from "@/api/careerIntelligenceApi";
import { UiverseBadge } from "@/components/uiverse/UiverseBadge";
import { UiverseProgressBar } from "@/components/uiverse/UiverseProgressBar";
import { UiverseScanner } from "@/components/uiverse/UiverseScanner";
import { AnimatePresence, motion } from "framer-motion";
import {
    AlertTriangle, ArrowRight,
    Check,
    CheckCircle2,
    Code2,
    Copy,
    FileText,
    Gauge,
    Layers,
    RefreshCw,
    ShieldCheck,
    Sparkles,
    UploadCloud
} from "lucide-react";
import React, { useRef, useState } from "react";
import { toast } from "sonner";

export const AtsScoreChecker: React.FC = () => {
  const [cvText, setCvText] = useState("");
  const [skillsInput, setSkillsInput] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [githubUrl, setGithubUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);
  const [copiedRewriteIdx, setCopiedRewriteIdx] = useState<number | null>(null);
  const [copiedTemplate, setCopiedTemplate] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const [uploadedFileName, setUploadedFileName] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const atsTemplate = `FULL NAME
email@example.com | +91-9876543210 | github.com/username | linkedin.com/in/username

SUMMARY
<Target Role> with hands-on experience in <Top 3 Stack Skills>; built <key measurable outcome>.

TECHNICAL SKILLS
Languages: Python, TypeScript, C++
Frameworks: React, FastAPI, Node.js
Databases & Cloud: PostgreSQL, Redis, Docker, Git

EXPERIENCE
<Role Title> — <Company> (<Month YYYY> – <Month YYYY>)
- Engineered <system/feature> using <tech>, reducing <latency/cost> by <X>% across <N> requests.
- Automated <workflow/tests> with <tools>, cutting <errors/deploy time> from <before> to <after>.

PROJECTS
<Project Name> | <Tech Stack> | github.com/<username>/<repo>
- Built <what it does> serving <scale/users>, achieving <measurable metric>.

EDUCATION
<Degree & Branch>, <College/University> (<Start Year> – <Grad Year>) | CGPA: <X.X/10>`;

  const handleCopyTemplate = () => {
    navigator.clipboard.writeText(atsTemplate);
    setCopiedTemplate(true);
    toast.success("1-Page ATS Resume Template copied!");
    setTimeout(() => setCopiedTemplate(false), 2000);
  };

  const handleFileSelected = async (file: File) => {
    const lower = file.name.toLowerCase();
    if (lower.endsWith(".doc") && !lower.endsWith(".docx")) {
      toast.error("Legacy .doc format is not supported. Please save as .docx or .pdf.");
      return;
    }
    setUploadedFileName(file.name);
    if (lower.endsWith(".txt") || lower.endsWith(".md")) {
      const reader = new FileReader();
      reader.onload = (e) => {
        const text = e.target?.result as string;
        if (text) {
          setCvText(text);
          toast.success(`Loaded text from ${file.name}`);
        }
      };
      reader.readAsText(file);
      return;
    }

    setLoading(true);
    try {
      const extracted = await careerIntelligenceApi.extractResumeText(file);
      if (extracted?.text) {
        setCvText(extracted.text);
        toast.success(`Extracted ${extracted.word_count} words from ${file.name}`);
      } else {
        toast.error("No readable text found in this document.");
      }
    } catch (err: any) {
      const detail = err?.response?.data?.detail || `Failed to parse ${file.name}. Ensure it is a valid text-based PDF or DOCX.`;
      toast.error(detail);
      setUploadedFileName(null);
    } finally {
      setLoading(false);
    }
  };

  const sampleResume = `Alex Chen
San Francisco, CA | alex.chen@example.com | github.com/alexchen | linkedin.com/in/alexchen

PROFESSIONAL SUMMARY
Results-driven Senior Backend Engineer with 4+ years of expertise architecting high-scale distributed microservices, low-latency RESTful APIs, and cloud-native infrastructure handling 10M+ daily events across Tier-1 cloud environments.

WORK EXPERIENCE
Senior Backend Engineer | CloudScale Tech (2022 – Present)
• Architected asynchronous event-driven telemetry pipeline with FastAPI, Redis, and Apache Kafka, reducing ingestion latency by 45% under 50,000 req/sec load.
• Engineered distributed caching layer with Redis and PostgreSQL connection poolers, increasing query throughput by 3.8x with 99.99% system availability.
• Spearheaded containerized microservices deployment across AWS ECS using Docker, Terraform, and automated GitHub Actions CI/CD pipelines.

Software Engineer | Apex Systems (2020 – 2022)
• Developed scalable REST APIs using Python, PostgreSQL, and Docker, serving 2M+ active mobile and web clients.
• Automated end-to-end integration test suites with PyTest, reducing production release bugs by 35%.

KEY PROJECTS
Distributed Vector Intelligence Engine
• Engineered high-performance semantic retrieval service using Qdrant vector database, FastAPI, and Docker.
• Implemented sub-second cosine similarity search over 250,000+ vector records with automated anomaly alerts.

EDUCATION
B.S. in Computer Science | University of California, Berkeley (2020) — GPA: 3.85 / 4.0

TECHNICAL COMPETENCIES
Languages: Python, TypeScript, SQL, Go
Frameworks: FastAPI, React, Next.js, Node.js
Databases & Cache: PostgreSQL, Redis, Qdrant, MongoDB
Cloud & DevOps: AWS, Docker, Kubernetes, Terraform, CI/CD GitHub Actions`;

  const handleLoadSample = () => {
    setCvText(sampleResume);
    setSkillsInput("Python, FastAPI, PostgreSQL, Docker, AWS, Redis, Kafka, React, Qdrant");
    toast.success("Sample 90+ ATS Resume Loaded!");
  };

  const handleAnalyze = async () => {
    if (!cvText.trim()) {
      toast.error("Please paste or load your resume text to evaluate ATS score.");
      return;
    }
    setLoading(true);
    try {
      const skills = skillsInput.split(",").map(s => s.trim()).filter(Boolean);
      const data = await careerIntelligenceApi.computeAtsScore(cvText, skills, jobDescription, githubUrl);
      setResult(data);
      toast.success("ATS Compatibility Audit Complete!");
    } catch {
      toast.error("Unable to reach ATS scoring service. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handleCopyRec = (text: string, index: number) => {
    navigator.clipboard.writeText(text);
    setCopiedIndex(index);
    toast.success("Recommendation copied to clipboard!");
    setTimeout(() => setCopiedIndex(null), 2000);
  };

  const getScoreBadge = (score: number) => {
    if (score >= 85) return { label: "Strong ATS Alignment", color: "text-emerald-400 border-emerald-500/30 bg-emerald-500/10" };
    if (score >= 70) return { label: "Competitive ATS Fit", color: "text-indigo-400 border-indigo-500/30 bg-indigo-500/10" };
    if (score >= 50) return { label: "Moderate Fit (Needs Polish)", color: "text-amber-400 border-amber-500/30 bg-amber-500/10" };
    return { label: "High Rejection Risk", color: "text-rose-400 border-rose-500/30 bg-rose-500/10" };
  };

  return (
    <div className="space-y-8 animate-in fade-in duration-500">
      {/* Header Banner */}
      <div className="relative overflow-hidden rounded-3xl bg-white/85 dark:bg-slate-900/80 border border-slate-200/90 dark:border-white/10 p-6 md:p-8 backdrop-blur-2xl shadow-xl dark:shadow-2xl transition-all">
        <div className="absolute top-0 right-0 w-96 h-96 bg-primary/10 rounded-full blur-3xl pointer-events-none -mr-20 -mt-20" />
        
        <div className="relative z-10 flex flex-col md:flex-row justify-between items-start md:items-center gap-6">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-[#fdbcb4]/20 border border-[#fdbcb4]/40 text-[#fca59b] dark:text-[#fdbcb4] text-xs font-semibold shadow-[0_0_12px_rgba(253,188,180,0.3)]">
              <Gauge className="w-3.5 h-3.5 text-[#fdbcb4]" />
              <span>Company ATS Parser & Scoring Engine</span>
            </div>
            <h1 className="text-3xl lg:text-4xl font-extrabold tracking-tight bg-gradient-to-r from-slate-900 via-slate-800 to-slate-700 dark:from-[#fdbcb4] dark:via-[#add8e6] dark:to-[#22c55e] bg-clip-text text-transparent font-heading">
              ATS Resume Compatibility Audit
            </h1>
            <p className="text-slate-500 dark:text-slate-400 text-sm max-w-2xl">
              Simulates real enterprise ATS screening (Greenhouse, Lever, Workday): contact &amp; date parseability, section structure, Target Job Description keyword match, and quantified STAR impact with zero baseline inflation.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 shrink-0">
            <button
              onClick={handleCopyTemplate}
              className="flex items-center gap-2 px-4 py-2 rounded-xl bg-emerald-500/10 hover:bg-emerald-500/20 border border-emerald-500/30 text-xs font-bold text-emerald-700 dark:text-emerald-300 transition-all shadow-md"
            >
              <span>{copiedTemplate ? "Copied Template!" : "Copy 1-Page ATS Template"}</span>
            </button>
            <button
              onClick={handleLoadSample}
              className="flex items-center gap-2 px-4 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 dark:bg-white/[0.06] dark:hover:bg-white/[0.1] border border-slate-300 dark:border-white/10 text-xs font-bold text-slate-800 dark:text-slate-200 hover:text-slate-900 dark:hover:text-white transition-all hover:scale-105 active:scale-95 shadow-md"
            >
              <Sparkles className="w-3.5 h-3.5 text-[#fdbcb4]" />
              <span>Load Sample Resume</span>
            </button>
          </div>
        </div>
      </div>

      {/* Input Section */}
      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-4">
          <div className="glass-panel rounded-3xl p-6 backdrop-blur-xl shadow-xl space-y-4">
            <div className="flex items-center justify-between">
              <label className="text-sm font-bold text-slate-800 dark:text-slate-200 flex items-center gap-2">
                <FileText className="w-4 h-4 text-indigo-400" />
                <span>Resume Raw Text / Paste Payload</span>
              </label>
              <span className="text-xs text-slate-500 font-mono">
                {cvText.length > 0 ? `${cvText.split(/\s+/).filter(Boolean).length} words` : "0 words"}
              </span>
            </div>

            {/* File Upload Zone */}
            <div 
              onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={(e) => {
                e.preventDefault();
                setIsDragging(false);
                const file = e.dataTransfer.files?.[0];
                if (file) handleFileSelected(file);
              }}
              className={`border-2 border-dashed rounded-2xl p-4 text-center transition-all cursor-pointer ${
                isDragging 
                  ? 'border-indigo-400 bg-indigo-500/10' 
                  : 'border-slate-300 dark:border-slate-800 hover:border-[#add8e6] bg-slate-50/80 dark:bg-slate-950/40 text-slate-800 dark:text-slate-300'
              }`}
              onClick={() => fileInputRef.current?.click()}
            >
              <input 
                type="file" 
                ref={fileInputRef} 
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) handleFileSelected(file);
                }} 
                accept=".txt,.pdf,.docx,.md" 
                className="hidden" 
              />
              <div className="flex items-center justify-center gap-3 text-xs text-slate-400">
                <UploadCloud className="w-5 h-5 text-indigo-400 shrink-0" />
                <span>
                  {uploadedFileName ? (
                    <strong className="text-emerald-400 font-semibold">{uploadedFileName} loaded</strong>
                  ) : (
                    <>Drag & drop resume (<span className="text-slate-300">.PDF, .DOCX, .TXT</span>) or <span className="text-indigo-400 font-semibold underline">browse file</span></>
                  )}
                </span>
              </div>
            </div>

            <textarea
              rows={11}
              value={cvText}
              onChange={(e) => setCvText(e.target.value)}
              placeholder="Paste your full resume text here (Summary, Work Experience, Technical Projects, Education, Core Skills)..."
              className="w-full bg-white/80 dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800 focus:border-[#add8e6] rounded-2xl p-4 text-xs text-slate-900 dark:text-slate-200 placeholder-slate-400 dark:placeholder-slate-600 focus:outline-none transition-all resize-none font-mono custom-scrollbar leading-relaxed"
            />

            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1.5 flex items-center gap-1.5">
                <Code2 className="w-3.5 h-3.5 text-cyan-400" />
                <span>Target Skill Keywords (Optional Comma-Separated List)</span>
              </label>
              <input
                type="text"
                value={skillsInput}
                onChange={(e) => setSkillsInput(e.target.value)}
                placeholder="Python, FastAPI, PostgreSQL, Docker, AWS, React, Redis, System Design"
                className="w-full bg-white/80 dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800 focus:border-[#add8e6] rounded-xl px-4 py-2.5 text-xs text-slate-900 dark:text-slate-200 placeholder-slate-400 dark:placeholder-slate-600 focus:outline-none transition-all"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1.5 flex items-center gap-1.5">
                <FileText className="w-3.5 h-3.5 text-emerald-400" />
                <span>Target Job Description (Paste Real JD for Company ATS Match)</span>
              </label>
              <textarea
                rows={4}
                value={jobDescription}
                onChange={(e) => setJobDescription(e.target.value)}
                placeholder="Paste the target job description here (e.g., SDE-1 / Backend Engineer requirements) so the ATS engine scores your exact keyword coverage instead of capping at 20/30..."
                className="w-full bg-white/80 dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800 focus:border-[#add8e6] rounded-2xl p-3 text-xs text-slate-900 dark:text-slate-200 placeholder-slate-400 dark:placeholder-slate-600 focus:outline-none transition-all resize-none font-mono leading-relaxed"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-400 mb-1.5">
                <span>GitHub Profile URL (Optional — auto-detected from your CV to verify skills &amp; projects)</span>
              </label>
              <input
                type="url"
                value={githubUrl}
                onChange={(e) => setGithubUrl(e.target.value)}
                placeholder="https://github.com/username"
                className="w-full bg-white/80 dark:bg-slate-950/80 border border-slate-200 dark:border-slate-800 focus:border-[#add8e6] rounded-xl px-3.5 py-2.5 text-xs text-slate-900 dark:text-slate-200 placeholder-slate-400 dark:placeholder-slate-600 focus:outline-none transition-all"
              />
            </div>

            <div className="pt-2 flex justify-end">
              <button
                onClick={handleAnalyze}
                disabled={loading}
                className="glow-button px-8 py-3.5 text-sm font-bold disabled:opacity-50 flex items-center gap-2"
              >
                {loading ? (
                  <>
                    <RefreshCw className="w-4 h-4 animate-spin" />
                    <span>Executing ATS NLP Parser...</span>
                  </>
                ) : (
                  <>
                    <Sparkles className="w-4 h-4" />
                    <span>Run Full ATS Compliance Audit</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </div>

        {/* Scoring Rubric Sidebar */}
        <div className="space-y-4">
          <div className="glass-panel rounded-3xl p-6 backdrop-blur-xl shadow-xl space-y-4">
            <h3 className="text-xs font-bold text-slate-600 dark:text-slate-400 uppercase tracking-widest flex items-center gap-2">
              <Layers className="w-4 h-4 text-indigo-400" />
              <span>ATS Benchmark Standards</span>
            </h3>

            <div className="space-y-3">
              <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-white/[0.02] border border-slate-200 dark:border-white/5 space-y-1">
                <div className="flex items-center justify-between text-xs font-bold text-slate-800 dark:text-slate-200">
                  <span className="flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-cyan-400" />
                    Parseability &amp; Contact
                  </span>
                  <span className="text-cyan-400">20 pts</span>
                </div>
                <p className="text-[11px] text-slate-600 dark:text-slate-400 leading-relaxed">
                  Verifies plain-text Email (5), Phone (3), GitHub/LinkedIn (4), Timeline Dates (4), and 250–850 word table-free layout (4).
                </p>
              </div>

              <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-white/[0.02] border border-slate-200 dark:border-white/5 space-y-1">
                <div className="flex items-center justify-between text-xs font-bold text-slate-800 dark:text-slate-200">
                  <span className="flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                    Section Completeness
                  </span>
                  <span className="text-emerald-400">25 pts</span>
                </div>
                <p className="text-[11px] text-slate-600 dark:text-slate-400 leading-relaxed">
                  Checks Experience (8), Projects (6), Technical Skills (5), Education (4), and Summary (2) with zero baseline floor.
                </p>
              </div>

              <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-white/[0.02] border border-slate-200 dark:border-white/5 space-y-1">
                <div className="flex items-center justify-between text-xs font-bold text-slate-800 dark:text-slate-200">
                  <span className="flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-indigo-400" />
                    JD / Skill Alignment
                  </span>
                  <span className="text-indigo-400">30 pts</span>
                </div>
                <p className="text-[11px] text-slate-600 dark:text-slate-400 leading-relaxed">
                  Matches your resume against Target JD &amp; skill keywords (capped at 20/30 if no Target JD or skill list is provided).
                </p>
              </div>

              <div className="p-3.5 rounded-2xl bg-slate-50 dark:bg-white/[0.02] border border-slate-200 dark:border-white/5 space-y-1">
                <div className="flex items-center justify-between text-xs font-bold text-slate-800 dark:text-slate-200">
                  <span className="flex items-center gap-1.5">
                    <CheckCircle2 className="w-3.5 h-3.5 text-amber-400" />
                    Quantified Impact &amp; STAR
                  </span>
                  <span className="text-amber-400">25 pts</span>
                </div>
                <p className="text-[11px] text-slate-600 dark:text-slate-400 leading-relaxed">
                  Requires 6+ measurable metrics (15 pts) and 7+ engineering ownership action verbs (10 pts) for full marks.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Active Neural Scanner Animation during Loading */}
      {loading && (
        <div className="animate-in fade-in duration-300">
          <UiverseScanner
            label="Deep Neural ATS Compliance Parser & AST Extraction Active"
            isScanning={true}
          />
        </div>
      )}

      {/* Results Section */}
      <AnimatePresence>
        {result && (
          <motion.div
            initial={{ opacity: 0, y: 25 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            className="space-y-6"
          >
            {/* Top Stat Gauges */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5">
              {/* Main Score Gauge */}
              <div className="glass-card p-6 rounded-3xl flex flex-col items-center justify-center text-center shadow-2xl relative overflow-hidden">
                <div className="absolute inset-0 bg-gradient-to-b from-indigo-500/10 to-transparent pointer-events-none" />
                <span className="text-xs font-bold uppercase tracking-widest text-slate-400">Overall ATS Score</span>
                
                <div className="my-3 relative flex items-center justify-center">
                  <span className="text-6xl font-black font-heading text-slate-900 dark:text-white tracking-tight">
                    {result.score}
                  </span>
                  <span className="text-2xl font-bold text-slate-400 dark:text-slate-500">/100</span>
                </div>

                <UiverseBadge variant={result.score >= 80 ? "emerald" : result.score >= 60 ? "sky" : "peach"}>
                  {getScoreBadge(result.score).label}
                </UiverseBadge>
              </div>

              {/* Breakdown Categories */}
              {Object.entries(result.categories || {}).map(([category, val]: any) => {
                const numVal = Number(val) || 0;
                return (
                  <div key={category} className="glass-card p-6 rounded-3xl flex flex-col justify-between shadow-xl">
                    <div>
                      <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">{category}</span>
                      <div className="flex items-baseline justify-between mt-2 mb-2">
                        <span className="text-3xl font-extrabold text-slate-900 dark:text-white">{numVal}%</span>
                        <span className="text-xs text-slate-500">Benchmark: 80%+</span>
                      </div>
                    </div>

                    <div className="space-y-1">
                      <UiverseProgressBar
                        value={numVal}
                        height={7}
                        variant={numVal >= 80 ? 'emerald' : numVal >= 55 ? 'sky' : 'peach'}
                        showStripes={true}
                        animatedStripes={true}
                      />
                      <div className="flex justify-between text-[10px] text-slate-500 font-semibold">
                        <span>0%</span>
                        <span>{numVal >= 80 ? "Optimal" : numVal >= 55 ? "Acceptable" : "Critical"}</span>
                        <span>100%</span>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Company ATS Parser Checks & JD Keyword Match */}
            <div className="grid md:grid-cols-2 gap-4">
              <div className="glass-panel rounded-3xl p-6 space-y-3">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Company ATS Parser Simulation</h3>
                <div className="flex flex-wrap gap-2">
                  {(result.parser_checks || []).map((chk: any) => (
                    <span
                      key={chk.name}
                      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border ${
                        chk.passed
                          ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                          : "bg-red-500/10 border-red-500/30 text-red-300"
                      }`}
                    >
                      <span>{chk.passed ? "✓" : "✗"}</span>
                      <span>{chk.name}</span>
                      <span className="opacity-80">
                        {chk.passed ? `(+${chk.points} pts)` : `(missing +${chk.max_points} pts)`}
                      </span>
                    </span>
                  ))}
                </div>
              </div>

              <div className="glass-panel rounded-3xl p-6 space-y-3">
                <div className="flex items-center justify-between">
                  <h3 className="text-sm font-bold text-slate-900 dark:text-white">Target JD Keyword Match</h3>
                  <span className="text-[11px] text-slate-400">
                    {result.has_jd
                      ? `${(result.matched_target_keywords || []).length} matched / ${(result.missing_target_keywords || []).length} missing`
                      : "No JD provided (capped at 20/30 pts)"}
                  </span>
                </div>
                {result.has_jd ? (
                  <div className="space-y-2 text-xs">
                    {(result.matched_target_keywords || []).length > 0 && (
                      <div className="flex flex-wrap gap-1.5">
                        {(result.matched_target_keywords || []).map((kw: string) => (
                          <span key={kw} className="px-2.5 py-1 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 font-medium">
                            ✓ {kw}
                          </span>
                        ))}
                      </div>
                    )}
                    {(result.missing_target_keywords || []).length > 0 && (
                      <div className="flex flex-wrap gap-1.5">
                        {(result.missing_target_keywords || []).map((kw: string) => (
                          <span key={kw} className="px-2.5 py-1 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300 font-medium">
                            + Missing: {kw}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                ) : (
                  <p className="text-xs text-slate-400 leading-relaxed">
                    Paste a real Job Description above to see exact matched vs. missing company keywords. Without a JD, keyword scoring is capped at 20/30.
                  </p>
                )}
              </div>
            </div>

            {/* Section Checklist & Live Diagnostics */}
            <div className="grid md:grid-cols-2 gap-4">
              <div className="glass-panel rounded-3xl p-6 space-y-3">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Section Detection Breakdown</h3>
                <div className="flex flex-wrap gap-2">
                  {(result.section_checks || []).map((sec: any) => (
                    <span
                      key={sec.name}
                      className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold border ${
                        sec.present
                          ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                          : "bg-red-500/10 border-red-500/30 text-red-300"
                      }`}
                    >
                      <span>{sec.present ? "✓" : "✗"}</span>
                      <span>{sec.name}</span>
                      <span className="opacity-80">
                        {sec.present ? `(+${sec.points} pts)` : `(missing +${sec.max_points} pts)`}
                      </span>
                    </span>
                  ))}
                </div>
              </div>

              <div className="glass-panel rounded-3xl p-6 space-y-3">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Parsed Resume Signals</h3>
                <div className="grid grid-cols-2 gap-2 text-xs">
                  <div className="p-2.5 rounded-xl bg-slate-950/60 border border-white/10">
                    <span className="text-slate-400 block">Word Count</span>
                    <strong className="text-white">{result.word_count ?? 0} words</strong>
                    <span className="text-[10px] text-slate-500 block">Ideal: 220–950</span>
                  </div>
                  <div className="p-2.5 rounded-xl bg-slate-950/60 border border-white/10">
                    <span className="text-slate-400 block">Quantified Metrics</span>
                    <strong className="text-white">{result.metrics_found ?? 0} found</strong>
                    <span className="text-[10px] text-slate-500 block">Target: 4–6+</span>
                  </div>
                  <div className="p-2.5 rounded-xl bg-slate-950/60 border border-white/10">
                    <span className="text-slate-400 block">Action Verbs</span>
                    <strong className="text-white">{result.action_verbs_found ?? 0} found</strong>
                    <span className="text-[10px] text-slate-500 block">Target: 6+</span>
                  </div>
                  <div className="p-2.5 rounded-xl bg-slate-950/60 border border-white/10">
                    <span className="text-slate-400 block">Skills Detected</span>
                    <strong className="text-white">{result.detected_skills?.length ?? 0} matched</strong>
                    <span className="text-[10px] text-slate-500 block">Target: 8–12+</span>
                  </div>
                </div>
                {result.detected_skills?.length > 0 && (
                  <p className="text-[11px] text-slate-400">
                    <strong className="text-slate-200">Detected skills:</strong> {result.detected_skills.join(", ")}
                  </p>
                )}
              </div>
            </div>

            {/* Senior HR & ATS Mechanics Audit (Spelling, Commas, Alignment, Tone) */}
            {result.executive_review && (
              <div className="glass-panel rounded-3xl p-6 md:p-8 backdrop-blur-xl shadow-2xl space-y-5 border border-indigo-500/20">
                <div className="flex items-start justify-between flex-wrap gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <ShieldCheck className="w-5 h-5 text-indigo-400" />
                      <h3 className="text-base font-bold text-slate-900 dark:text-white font-heading">
                        Senior HR &amp; ATS Compliance Officer Brief
                      </h3>
                    </div>
                    <p className="text-xs text-slate-400 mt-1 leading-relaxed max-w-3xl">
                      {result.executive_review.recruiter_summary}
                    </p>
                  </div>
                  <span className={`text-xs font-bold px-3 py-1.5 rounded-full border shrink-0 ${
                    result.score >= 85
                      ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                      : result.score >= 70
                      ? "bg-indigo-500/10 border-indigo-500/30 text-indigo-300"
                      : result.score >= 50
                      ? "bg-amber-500/10 border-amber-500/30 text-amber-300"
                      : "bg-rose-500/10 border-rose-500/30 text-rose-300"
                  }`}>
                    {result.executive_review.verdict}
                  </span>
                </div>

                {/* 6-Second Recruiter Scan */}
                <div className="grid sm:grid-cols-2 gap-2.5">
                  {(result.executive_review.six_second_scan || []).map((line: string, idx: number) => (
                    <div key={idx} className="p-3 rounded-xl bg-slate-950/60 border border-white/10 text-xs text-slate-300 leading-relaxed">
                      {line}
                    </div>
                  ))}
                </div>

                {/* Spelling, Comma, Alignment & Tone Findings */}
                <div className="space-y-3 pt-2 border-t border-white/10">
                  <div className="flex items-center justify-between">
                    <h4 className="text-xs font-bold uppercase tracking-wider text-slate-300">
                      Spelling, Comma, Alignment &amp; Executive Tone Audit
                    </h4>
                    <span className="text-[11px] font-semibold text-slate-400">
                      {(result.executive_review.mechanics_issues || []).length} issue(s) flagged
                    </span>
                  </div>

                  {(result.executive_review.mechanics_issues || []).length > 0 ? (
                    <div className="grid md:grid-cols-2 gap-3">
                      {result.executive_review.mechanics_issues.map((m: any, i: number) => (
                        <div key={i} className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 space-y-2 text-xs">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-bold text-white">{m.category}</span>
                            <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                              m.severity === "High"
                                ? "bg-rose-500/15 text-rose-300 border border-rose-500/30"
                                : m.severity === "Medium"
                                ? "bg-amber-500/15 text-amber-300 border border-amber-500/30"
                                : "bg-sky-500/15 text-sky-300 border border-sky-500/30"
                            }`}>
                              {m.severity}
                            </span>
                          </div>
                          <p className="text-slate-300 leading-relaxed">{m.issue}</p>
                          {m.sample && (
                            <div className="p-2 rounded-lg bg-slate-900 border border-white/5 font-mono text-[11px] text-amber-300 break-words">
                              Detected: {m.sample}
                            </div>
                          )}
                          <p className="text-emerald-300/90 leading-relaxed">
                            <strong className="text-emerald-300">Officer Fix:</strong> {m.recommendation}
                          </p>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 text-xs text-emerald-300 flex items-center gap-2">
                      <CheckCircle2 className="w-4 h-4 shrink-0" />
                      <span>Clean mechanics: No common misspellings, comma spacing errors, table-alignment issues, or passive first-person phrasing detected.</span>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Live GitHub Profile & CV Claim Verification */}
            {result.github_verification && (
              <div className="glass-panel rounded-3xl p-6 md:p-8 backdrop-blur-xl shadow-2xl space-y-4 border border-cyan-500/20">
                <div className="flex items-start justify-between flex-wrap gap-3">
                  <div>
                    <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2 font-heading">
                      <Code2 className="w-5 h-5 text-cyan-400" />
                      <span>GitHub Profile &amp; CV Claim Verification</span>
                    </h3>
                    <p className="text-xs text-slate-400 mt-1">
                      Cross-checks skills and projects claimed in your CV against your live public GitHub repositories.
                    </p>
                  </div>
                  {result.github_verification.status === "verified" && (
                    <a
                      href={result.github_verification.profile_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-xs font-semibold px-3 py-1.5 rounded-full bg-cyan-500/10 border border-cyan-500/30 text-cyan-300 hover:bg-cyan-500/20"
                    >
                      @{result.github_verification.username} · {result.github_verification.public_repos} public repos
                    </a>
                  )}
                </div>

                {result.github_verification.status === "verified" ? (
                  <div className="space-y-4 text-xs">
                    <div className="grid md:grid-cols-2 gap-4">
                      <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 space-y-2">
                        <span className="font-bold text-emerald-300 block">
                          Verified in Public GitHub Code ({(result.github_verification.verified_skills || []).length})
                        </span>
                        <div className="flex flex-wrap gap-1.5">
                          {(result.github_verification.verified_skills || []).length > 0 ? (
                            result.github_verification.verified_skills.map((s: string) => (
                              <span key={s} className="px-2.5 py-1 rounded-lg bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 font-medium">
                                ✓ {s}
                              </span>
                            ))
                          ) : (
                            <span className="text-slate-400">No direct skill matches in public repo metadata.</span>
                          )}
                        </div>
                      </div>

                      <div className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 space-y-2">
                        <span className="font-bold text-amber-300 block">
                          Not Seen in Public Repos ({(result.github_verification.unverified_skills || []).length})
                        </span>
                        <p className="text-[11px] text-slate-400">
                          May be in private repos, internships, or coursework—be ready to explain them in interviews.
                        </p>
                        <div className="flex flex-wrap gap-1.5">
                          {(result.github_verification.unverified_skills || []).map((s: string) => (
                            <span key={s} className="px-2.5 py-1 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300 font-medium">
                              {s}
                            </span>
                          ))}
                        </div>
                      </div>
                    </div>

                    {(result.github_verification.extra_github_skills || []).length > 0 && (
                      <div className="p-3.5 rounded-2xl bg-cyan-500/5 border border-cyan-500/20 flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-cyan-300">Languages on GitHub missing from CV:</span>
                        {result.github_verification.extra_github_skills.map((lang: string) => (
                          <span key={lang} className="px-2 py-0.5 rounded bg-cyan-500/10 border border-cyan-500/30 text-cyan-200 font-mono text-[11px]">
                            + {lang}
                          </span>
                        ))}
                      </div>
                    )}

                    {(result.github_verification.top_repos || []).length > 0 && (
                      <div className="space-y-2">
                        <span className="font-bold text-slate-300 block">Top Public Repositories Inspected</span>
                        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
                          {result.github_verification.top_repos.map((repo: any) => (
                            <a
                              key={repo.name}
                              href={repo.url}
                              target="_blank"
                              rel="noreferrer"
                              className="p-3 rounded-xl bg-slate-950/70 border border-slate-800 hover:border-cyan-500/40 transition-all space-y-1 block"
                            >
                              <div className="flex items-center justify-between gap-2">
                                <span className="font-bold text-white truncate">{repo.name}</span>
                                <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 shrink-0">
                                  {repo.language} · ★ {repo.stars}
                                </span>
                              </div>
                              <p className="text-[11px] text-slate-400 line-clamp-2">{repo.description}</p>
                            </a>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                ) : (
                  <p className="text-xs text-slate-400">{result.github_verification.message}</p>
                )}
              </div>
            )}

            {/* Personalized ATS-Friendly Line & Paragraph Rewrites */}
            {result.ats_rewrites && result.ats_rewrites.length > 0 && (
              <div className="glass-panel rounded-3xl p-6 md:p-8 backdrop-blur-xl shadow-2xl space-y-4 border border-emerald-500/20">
                <div className="flex items-center justify-between flex-wrap gap-2">
                  <div>
                    <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2 font-heading">
                      <Sparkles className="w-5 h-5 text-emerald-400" />
                      <span>ATS-Friendly Line &amp; Paragraph Rewrites (Ready to Paste)</span>
                    </h3>
                    <p className="text-xs text-slate-400 mt-1">
                      Tailored directly from your CV, detected stack, GitHub, and certificate links. Copy any block below straight into your resume.
                    </p>
                  </div>
                  <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/20 text-emerald-300">
                    {result.ats_rewrites.length} Custom Rewrites
                  </span>
                </div>

                <div className="space-y-3">
                  {result.ats_rewrites.map((rw: any, idx: number) => (
                    <div key={idx} className="p-4 rounded-2xl bg-slate-950/70 border border-slate-800 space-y-2.5 text-xs">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <h4 className="font-bold text-white text-sm">{rw.section}</h4>
                          <p className="text-slate-400 mt-0.5">{rw.reason}</p>
                        </div>
                        <button
                          onClick={() => {
                            navigator.clipboard.writeText(rw.rewritten);
                            setCopiedRewriteIdx(idx);
                            toast.success("ATS rewrite copied!");
                            setTimeout(() => setCopiedRewriteIdx(null), 2000);
                          }}
                          className="flex items-center gap-1 text-[11px] text-emerald-300 hover:text-white px-2.5 py-1 rounded-lg bg-emerald-500/10 border border-emerald-500/25 shrink-0"
                        >
                          {copiedRewriteIdx === idx ? (
                            <>
                              <Check className="w-3.5 h-3.5 text-emerald-400" />
                              <span>Copied</span>
                            </>
                          ) : (
                            <>
                              <Copy className="w-3.5 h-3.5" />
                              <span>Copy Rewrite</span>
                            </>
                          )}
                        </button>
                      </div>

                      {rw.original && (
                        <div className="p-2.5 rounded-xl bg-rose-500/5 border border-rose-500/15 text-[11px] text-rose-200/80 font-mono break-words">
                          <span className="font-bold text-rose-300">Original: </span>{rw.original}
                        </div>
                      )}

                      <pre className="p-3 rounded-xl bg-emerald-500/5 border border-emerald-500/20 text-xs text-emerald-200 font-mono whitespace-pre-wrap leading-relaxed">
                        {rw.rewritten}
                      </pre>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Detailed Step-by-Step How to Raise Your Score */}
            <div className="glass-panel rounded-3xl p-6 md:p-8 backdrop-blur-xl shadow-2xl space-y-4">
              <div className="flex items-center justify-between flex-wrap gap-2">
                <div>
                  <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2 font-heading">
                    <AlertTriangle className="w-5 h-5 text-amber-400" />
                    <span>What to Correct to Raise Your ATS Score</span>
                  </h3>
                  <p className="text-xs text-slate-400 mt-1">
                    Follow each fix below and copy the template snippets directly into your resume, then re-run the audit.
                  </p>
                </div>
                <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-amber-500/10 border border-amber-500/20 text-amber-300">
                  {(result.action_plan?.length || result.recommendations?.length || 0)} Action Items
                </span>
              </div>

              {result.action_plan && result.action_plan.length > 0 ? (
                <div className="grid md:grid-cols-2 gap-4">
                  {result.action_plan.map((item: any, idx: number) => (
                    <div
                      key={idx}
                      className="bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800/80 hover:border-indigo-500/30 p-5 rounded-2xl text-xs text-slate-700 dark:text-slate-300 space-y-3"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="space-y-1">
                          <div className="flex items-center gap-2">
                            <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                              item.priority === "High"
                                ? "bg-red-500/15 text-red-300 border border-red-500/30"
                                : "bg-amber-500/15 text-amber-300 border border-amber-500/30"
                            }`}>
                              {item.priority} Priority
                            </span>
                            <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                              Est. {item.potential_gain}
                            </span>
                          </div>
                          <h4 className="text-sm font-bold text-slate-900 dark:text-white">{item.title}</h4>
                        </div>
                        {item.template_snippet && (
                          <button
                            onClick={() => handleCopyRec(item.template_snippet, idx)}
                            title="Copy Template Snippet"
                            className="flex items-center gap-1 text-[11px] text-indigo-300 hover:text-white px-2.5 py-1 rounded-lg bg-indigo-500/10 border border-indigo-500/20 shrink-0"
                          >
                            {copiedIndex === idx ? (
                              <>
                                <Check className="w-3.5 h-3.5 text-emerald-400" />
                                <span>Copied</span>
                              </>
                            ) : (
                              <>
                                <Copy className="w-3.5 h-3.5" />
                                <span>Copy Template</span>
                              </>
                            )}
                          </button>
                        )}
                      </div>

                      <p className="text-slate-400 leading-relaxed">
                        <strong className="text-slate-200">Why it matters:</strong> {item.why_it_matters}
                      </p>
                      <p className="text-slate-300 leading-relaxed">
                        <strong className="text-indigo-300">Exact fix:</strong> {item.exact_fix}
                      </p>

                      {(item.example_before || item.example_after) && (
                        <div className="p-3 rounded-xl bg-slate-900/80 border border-white/5 space-y-1.5 text-[11px]">
                          {item.example_before && (
                            <p className="text-red-300/90"><strong>Before:</strong> {item.example_before}</p>
                          )}
                          {item.example_after && (
                            <p className="text-emerald-300"><strong>After:</strong> {item.example_after}</p>
                          )}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <div className="grid md:grid-cols-2 gap-3.5">
                  {result.recommendations?.map((rec: string, idx: number) => (
                    <div
                      key={idx}
                      className="flex items-start justify-between gap-3 bg-slate-50 dark:bg-slate-950/70 border border-slate-200 dark:border-slate-800/80 hover:border-indigo-500/30 p-4 rounded-2xl text-xs text-slate-700 dark:text-slate-300 transition-all hover:bg-slate-100 dark:hover:bg-slate-950"
                    >
                      <div className="flex items-start gap-2.5">
                        <ArrowRight className="w-4 h-4 text-indigo-400 shrink-0 mt-0.5" />
                        <span className="leading-relaxed">{rec}</span>
                      </div>
                      <button
                        onClick={() => handleCopyRec(rec, idx)}
                        title="Copy Action Item"
                        className="text-slate-500 hover:text-white p-1 rounded-lg hover:bg-white/5 transition-colors shrink-0"
                      >
                        {copiedIndex === idx ? (
                          <Check className="w-3.5 h-3.5 text-emerald-400" />
                        ) : (
                          <Copy className="w-3.5 h-3.5" />
                        )}
                      </button>
                    </div>
                  ))}
                </div>
              )}

              {result.score_basis && (
                <p className="text-[11px] text-slate-500 pt-2 border-t border-white/5">
                  <strong>Scoring Basis:</strong> {result.score_basis}
                </p>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};
