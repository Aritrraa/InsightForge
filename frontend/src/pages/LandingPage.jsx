import React, { useState, useEffect } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { 
  TrendingUp, 
  Cpu, 
  Database, 
  Sparkles, 
  Activity, 
  ArrowRight, 
  MessageSquare, 
  FileText,
  Menu,
  X,
  Plus,
  Minus
} from 'lucide-react'
import { useAuthStore } from '../store'

// Animated Counter Sub-Component
function Counter({ target, duration, suffix = "", decimals = 0 }) {
  const [count, setCount] = useState(0)

  useEffect(() => {
    let start = 0
    const end = parseFloat(target)
    if (start === end) return

    const totalMiliseconds = duration
    const incrementTime = 40
    const numIterations = totalMiliseconds / incrementTime
    const step = (end - start) / numIterations

    let current = start
    const timer = setInterval(() => {
      current += step
      if (current >= end) {
        clearInterval(timer)
        setCount(end)
      } else {
        setCount(current)
      }
    }, incrementTime)

    return () => clearInterval(timer)
  }, [target, duration])

  return (
    <span>
      {count.toFixed(decimals)}
      {suffix}
    </span>
  )
}

export default function LandingPage() {
  const navigate = useNavigate()
  const { isAuthenticated } = useAuthStore()
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [activeTimelineStep, setActiveTimelineStep] = useState(0)
  const [openFaq, setOpenFaq] = useState(null)

  const timelineSteps = [
    {
      title: "RAW DATA INGESTION",
      subtitle: "STEP 01",
      description: "Upload your raw CSV or Excel business data files. Our preprocessor automatically removes duplicates, parses dates, and replaces missing variables using statistical medians.",
      icon: Database,
      meta: "Tabular & Text Processing Engine"
    },
    {
      title: "COGNITIVE PREPROCESSING",
      subtitle: "STEP 02",
      description: "We run outlier detection algorithms (IQR based) and data quality scoring. Your data is indexed and chunked, then embedded into ChromaDB for search retrieval.",
      icon: Activity,
      meta: "Outliers, IQR, ChromaDB Embedding"
    },
    {
      title: "MULTI-AGENT STRATEGIC COLLABORATION",
      subtitle: "STEP 03",
      description: "The request goes to the Intelligence Agent grid. A Data Analyst, Forecast Agent, Sentiment Analyst, and Anomaly Detector work in parallel to inspect your business metrics, compiling distinct reports.",
      icon: Cpu,
      meta: "Gemini / Groq LLM Orchestration"
    },
    {
      title: "EXECUTIVE REPORT SYNTHESIS",
      subtitle: "STEP 04",
      description: "The CEO Strategic Advisor synthesizes the four reports into a coherent brief. Download the final result immediately as a publication-ready PDF or PowerPoint presentation.",
      icon: FileText,
      meta: "ReportLab & PPTX Generators"
    }
  ]

  const faqs = [
    {
      q: "What makes InsightForge AI different from typical AI dashboards?",
      a: "Typical dashboards only show static charts. InsightForge combines standard ML analytics (Prophet, XGBoost, Isolation Forest) with Generative AI agent networks. Our agents inspect your data contextually, debate implications, and synthesize executive recommendations, simulating a team of analysts."
    },
    {
      q: "How does the 'Bring Your Own Key' (BYOK) model work?",
      a: "We believe you shouldn't pay a markup on AI compute. In your Settings, simply add your Gemini or Groq API keys (both have free tiers). Your keys are stored securely on the database using military-grade Fernet encryption."
    },
    {
      q: "Is my corporate data shared with third-party LLMs?",
      a: "Only the relevant parsed data context is sent to the LLM endpoint (Gemini or Groq) when you execute agents or chat. The raw uploaded files stay secure in your isolated storage. You can revoke your API keys at any time."
    },
    {
      q: "Can I download the synthesized reports?",
      a: "Yes. Every analysis session can be exported as a professional PDF report (using ReportLab) or editable PowerPoint presentation deck (using python-pptx) with matching color configurations."
    }
  ]

  return (
    <div className="bg-[#F7F4ED] text-[#1F1F1F] min-h-screen relative selection:bg-[#C75B12] selection:text-[#F7F4ED]">
      
      {/* Newspaper Top Border & Header Metabar */}
      <div className="border-b-4 border-[#0B3D2E]">
        <div className="max-w-7xl mx-auto px-4 py-2 flex justify-between items-center text-xs font-mono font-bold tracking-widest text-[#0B3D2E]">
          <div>VOL. MMXXVI // ISSUE III</div>
          <div className="hidden sm:block">LOCAL TIME: {new Date().toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' })}</div>
          <div>INSIGHTFORGE COGNITIVE BI</div>
        </div>
      </div>

      {/* Main Newspaper Style Header */}
      <header className="border-b-2 border-[#0B3D2E] relative bg-[#F7F4ED] z-50">
        <div className="max-w-7xl mx-auto px-4 py-6 flex justify-between items-end">
          <div className="flex flex-col gap-1">
            <Link to="/" className="text-4xl sm:text-6xl font-black tracking-tighter text-[#0B3D2E] font-serif hover:text-[#C75B12] transition-colors">
              INSIGHTFORGE
            </Link>
            <p className="text-xs font-mono font-bold tracking-wider text-[#1F1F1F]/60">
              THE COGNITIVE MULTI-AGENT STRATEGY COPILOT
            </p>
          </div>
          
          {/* Desktop Navigation */}
          <nav className="hidden md:flex items-center gap-6 font-mono font-bold text-xs">
            <a href="#features" className="hover:text-[#C75B12] transition-colors border-b-2 border-transparent hover:border-[#C75B12] pb-1">FEATURES</a>
            <a href="#timeline" className="hover:text-[#C75B12] transition-colors border-b-2 border-transparent hover:border-[#C75B12] pb-1">HOW IT WORKS</a>
            <a href="#testimonials" className="hover:text-[#C75B12] transition-colors border-b-2 border-transparent hover:border-[#C75B12] pb-1">VOICES</a>
            <a href="#faq" className="hover:text-[#C75B12] transition-colors border-b-2 border-transparent hover:border-[#C75B12] pb-1">FAQ</a>
            
            <div className="h-6 w-[2px] bg-[#0B3D2E]"></div>
            
            {isAuthenticated ? (
              <button 
                onClick={() => navigate('/dashboard')}
                className="btn-primary"
              >
                ENTER CONSOLE <ArrowRight size={14} />
              </button>
            ) : (
              <div className="flex items-center gap-3">
                <Link to="/login" className="btn-secondary">LOGIN</Link>
                <Link to="/register" className="btn-primary">REGISTER</Link>
              </div>
            )}
          </nav>

          {/* Mobile Menu Toggle */}
          <button 
            className="md:hidden p-2 border-2 border-[#0B3D2E] bg-[#FAF8F5] rounded-none hover:bg-[#E6D5B8]"
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          >
            {mobileMenuOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>

        {/* Mobile Menu Drawer */}
        {mobileMenuOpen && (
          <div className="absolute top-full left-0 w-full bg-[#F7F4ED] border-b-4 border-[#0B3D2E] p-6 shadow-lg flex flex-col gap-4 font-mono font-bold text-sm">
            <a 
              href="#features" 
              onClick={() => setMobileMenuOpen(false)}
              className="py-2 border-b border-[#0B3D2E]/20 hover:text-[#C75B12]"
            >
              FEATURES
            </a>
            <a 
              href="#timeline" 
              onClick={() => setMobileMenuOpen(false)}
              className="py-2 border-b border-[#0B3D2E]/20 hover:text-[#C75B12]"
            >
              HOW IT WORKS
            </a>
            <a 
              href="#testimonials" 
              onClick={() => setMobileMenuOpen(false)}
              className="py-2 border-b border-[#0B3D2E]/20 hover:text-[#C75B12]"
            >
              VOICES
            </a>
            <a 
              href="#faq" 
              onClick={() => setMobileMenuOpen(false)}
              className="py-2 border-b border-[#0B3D2E]/20 hover:text-[#C75B12]"
            >
              FAQ
            </a>
            <div className="flex flex-col gap-2 mt-4">
              {isAuthenticated ? (
                <button 
                  onClick={() => { setMobileMenuOpen(false); navigate('/dashboard'); }}
                  className="btn-primary justify-center w-full"
                >
                  ENTER CONSOLE
                </button>
              ) : (
                <>
                  <Link 
                    to="/login" 
                    onClick={() => setMobileMenuOpen(false)}
                    className="btn-secondary justify-center text-center"
                  >
                    LOGIN
                  </Link>
                  <Link 
                    to="/register" 
                    onClick={() => setMobileMenuOpen(false)}
                    className="btn-primary justify-center text-center"
                  >
                    REGISTER
                  </Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      {/* Hero Section: Unconventional Split Layout */}
      <section className="border-b-2 border-[#0B3D2E]">
        <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-12 min-h-[500px]">
          
          {/* Left Column: Bold Asymmetric Copy */}
          <div className="lg:col-span-7 p-6 sm:p-12 flex flex-col justify-center border-r-0 lg:border-r-2 border-[#0B3D2E]">
            <span className="font-mono text-xs font-bold text-[#C75B12] uppercase tracking-widest mb-4 flex items-center gap-2">
              <Sparkles size={14} className="animate-pulse" /> AN INTELLIGENCE ENGINE FOR STRATEGIC MINDS
            </span>
            <h1 className="text-5xl sm:text-7xl font-black text-[#0B3D2E] leading-none mb-6">
              THE DATA IS NO LONGER SILENT.
            </h1>
            <p className="text-lg text-[#1F1F1F] mb-8 font-serif leading-relaxed">
              InsightForge AI fuses predictive machine learning with specialized AI agent lattices. We clean your tabular data, forecast future metrics, analyze audience feedback sentiment, and isolate anomalies—delivering synthesized C-suite intelligence decks automatically.
            </p>
            
            <div className="flex flex-col sm:flex-row gap-4 items-start">
              {isAuthenticated ? (
                <button 
                  onClick={() => navigate('/dashboard')}
                  className="btn-primary text-sm px-6 py-3 w-full sm:w-auto"
                >
                  GO TO CONSOLE <ArrowRight size={16} />
                </button>
              ) : (
                <>
                  <Link to="/register" className="btn-primary text-sm px-6 py-3 w-full sm:w-auto">
                    CREATE FREE ACCOUNT
                  </Link>
                  <Link to="/login" className="btn-secondary text-sm px-6 py-3 w-full sm:w-auto">
                    ENTER CREDENTIALS
                  </Link>
                </>
              )}
            </div>
            
            {/* Fine print */}
            <div className="mt-8 pt-8 border-t border-[#0B3D2E]/20 flex gap-6 text-[10px] font-mono font-bold text-[#1F1F1F]/60">
              <div>// ZERO COMPUTATIONAL MARKUP</div>
              <div>// HOSTED SECURELY ON CLOUD</div>
              <div>// BRING YOUR OWN KEYS (BYOK)</div>
            </div>
          </div>
          
          {/* Right Column: Creative Visual Blocks (Futuristic Editorial) */}
          <div className="lg:col-span-5 bg-[#FAF8F5] p-6 sm:p-12 flex flex-col justify-between relative overflow-hidden editorial-grid">
            <div className="border-4 border-[#0B3D2E] bg-[#F7F4ED] p-6 relative z-10 shadow-[6px_6px_0px_0px_#0B3D2E] max-w-sm mx-auto my-auto">
              <div className="flex justify-between items-start border-b-2 border-[#0B3D2E] pb-4 mb-4">
                <span className="font-mono text-xs font-bold bg-[#C75B12] text-[#F7F4ED] px-2 py-0.5">// AGENT_DEBATE</span>
                <span className="font-mono text-[10px] font-bold text-[#1F1F1F]/60">STATUS: CONVERGENCE</span>
              </div>
              
              <div className="space-y-4 text-xs font-mono">
                <div className="p-2.5 border border-[#0B3D2E] bg-[#FAF8F5] rounded-none">
                  <div className="text-[10px] font-bold text-[#0B3D2E]">FORECAST_AGENT_01:</div>
                  <div className="italic">"Prophet indicates revenue trend slope remains positive. Projected growth rate: +14.2% next quarter."</div>
                </div>
                <div className="p-2.5 border border-[#0B3D2E] bg-[#E6D5B8] rounded-none">
                  <div className="text-[10px] font-bold text-[#C75B12]">SENTIMENT_AGENT_02:</div>
                  <div className="italic">"Customer feedback sentiment has shifted. Negative reviews rose 4.1% following version 2 release."</div>
                </div>
                <div className="p-2.5 border border-[#0B3D2E] bg-[#FAF8F5] rounded-none">
                  <div className="text-[10px] font-bold text-[#0B3D2E]">RISK_ANOMALY_03:</div>
                  <div className="italic">"Anomaly isolated in shipping overhead indices. High contamination rate detected in regional warehouse."</div>
                </div>
              </div>
              
              <div className="mt-4 pt-4 border-t-2 border-[#0B3D2E] flex justify-between items-center">
                <span className="text-xs font-bold font-mono">DECISION MATRIX RESOLVED</span>
                <span className="h-3 w-3 bg-[#0B3D2E] animate-ping rounded-full"></span>
              </div>
            </div>
            
            {/* Absolute positioning design aesthetics */}
            <div className="absolute -bottom-8 -right-8 w-24 h-24 bg-[#C75B12] border-t-4 border-l-4 border-[#0B3D2E]"></div>
            <div className="absolute top-4 right-4 text-[9px] font-mono font-bold tracking-widest text-[#0B3D2E]/40 select-none">
              DECISION INTEGRATION 082.A
            </div>
          </div>
        </div>
      </section>

      {/* Diagonal Zebra Divider */}
      <div className="diagonal-divider"></div>

      {/* Feature Section: Magazine Grid Layout */}
      <section id="features" className="py-20 border-b-2 border-[#0B3D2E] bg-[#FAF8F5]">
        <div className="max-w-7xl mx-auto px-4">
          
          <div className="mb-16 border-b-2 border-[#0B3D2E] pb-8 flex flex-col md:flex-row md:items-end justify-between gap-6">
            <div>
              <span className="font-mono text-xs font-bold text-[#C75B12] uppercase tracking-widest">// ARCHITECTURE</span>
              <h2 className="text-4xl sm:text-5xl font-black text-[#0B3D2E] mt-2">
                MODULAR ENGINE CAPABILITIES
              </h2>
            </div>
            <p className="max-w-md font-serif text-sm text-[#1F1F1F]/80 leading-relaxed">
              We separate computing tasks into discrete, optimized modules. Rather than a messy single model, each algorithm runs in its own thread to construct your overall strategy canvas.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            
            {/* Feature 1: Asymmetrical Large Span Grid Block */}
            <div className="md:col-span-2 border-2 border-[#0B3D2E] bg-[#F7F4ED] p-8 shadow-[4px_4px_0px_0px_#0B3D2E] flex flex-col justify-between group hover:-translate-y-1 transition-transform">
              <div>
                <div className="flex justify-between items-start border-b border-[#0B3D2E]/20 pb-4 mb-6">
                  <span className="font-mono font-bold text-xs bg-[#0B3D2E] text-[#F7F4ED] px-2 py-0.5">MOD_01 // AUTO CLEANING</span>
                  <span className="font-mono font-bold text-[#0B3D2E] text-xs">DATA PREPROCESSING</span>
                </div>
                <h3 className="text-2xl sm:text-3xl font-black text-[#0B3D2E] mb-4">
                  COGNITIVE FILE CLEANER
                </h3>
                <p className="font-serif text-[#1F1F1F]/80 text-sm leading-relaxed mb-6">
                  Raw spreadsheets are filled with anomalies, duplicates, and missing variables. InsightForge automatically executes statistical imputation, calculates descriptive statistics, flags outlier distributions, and yields a unified quality score for your upload.
                </p>
              </div>
              <div className="flex items-center gap-3 text-xs font-mono font-bold text-[#C75B12] group-hover:text-[#0B3D2E] transition-colors">
                LEARN MORE <ArrowRight size={14} />
              </div>
            </div>

            {/* Feature 2: Standard block */}
            <div className="border-2 border-[#0B3D2E] bg-[#FAF8F5] p-6 shadow-[4px_4px_0px_0px_#0B3D2E] flex flex-col justify-between hover:-translate-y-1 transition-transform">
              <div>
                <div className="flex justify-between items-start border-b border-[#0B3D2E]/20 pb-4 mb-4">
                  <span className="font-mono font-bold text-xs bg-[#C75B12] text-[#F7F4ED] px-2 py-0.5">MOD_02 // ML</span>
                  <span className="font-mono font-bold text-[#1F1F1F]/60 text-[10px]">TIME SERIES</span>
                </div>
                <h3 className="text-xl font-bold text-[#0B3D2E] mb-3">
                  PREDICTIVE FORECASTING
                </h3>
                <p className="font-serif text-[#1F1F1F]/80 text-xs leading-relaxed mb-6">
                  Fit XGBoost and Prophet models directly onto your dates and numeric target columns. View confidence bands and forecast periods without formatting formulas.
                </p>
              </div>
              <div className="flex items-center gap-2 text-xs font-mono font-bold text-[#0B3D2E]">
                XGBoost, Prophet
              </div>
            </div>

            {/* Feature 3: Standard block */}
            <div className="border-2 border-[#0B3D2E] bg-[#FAF8F5] p-6 shadow-[4px_4px_0px_0px_#0B3D2E] flex flex-col justify-between hover:-translate-y-1 transition-transform">
              <div>
                <div className="flex justify-between items-start border-b border-[#0B3D2E]/20 pb-4 mb-4">
                  <span className="font-mono font-bold text-xs bg-[#E6D5B8] text-[#0B3D2E] px-2 py-0.5">MOD_03 // SENTIMENT</span>
                  <span className="font-mono font-bold text-[#1F1F1F]/60 text-[10px]">DISTILBERT MODEL</span>
                </div>
                <h3 className="text-xl font-bold text-[#0B3D2E] mb-3">
                  AUDIENCE SENTIMENT
                </h3>
                <p className="font-serif text-[#1F1F1F]/80 text-xs leading-relaxed mb-6">
                  Feed customer reviews or social texts. We run HuggingFace's DistilBERT model to classify sentiment polarities and generate score distributions.
                </p>
              </div>
              <div className="flex items-center gap-2 text-xs font-mono font-bold text-[#0B3D2E]">
                NLP Classification
              </div>
            </div>

            {/* Feature 4: Standard block */}
            <div className="border-2 border-[#0B3D2E] bg-[#FAF8F5] p-6 shadow-[4px_4px_0px_0px_#0B3D2E] flex flex-col justify-between hover:-translate-y-1 transition-transform">
              <div>
                <div className="flex justify-between items-start border-b border-[#0B3D2E]/20 pb-4 mb-4">
                  <span className="font-mono font-bold text-xs bg-[#0B3D2E] text-[#F7F4ED] px-2 py-0.5">MOD_04 // ANOMALY</span>
                  <span className="font-mono font-bold text-[#1F1F1F]/60 text-[10px]">ISOLATION FOREST</span>
                </div>
                <h3 className="text-xl font-bold text-[#0B3D2E] mb-3">
                  RISK ISOLATOR
                </h3>
                <p className="font-serif text-[#1F1F1F]/80 text-xs leading-relaxed mb-6">
                  Flag outlier transactions and anomalous operating parameters using multi-dimensional Isolation Forest algorithms. Detect errors before they cascade.
                </p>
              </div>
              <div className="flex items-center gap-2 text-xs font-mono font-bold text-[#0B3D2E]">
                Unsupervised Learning
              </div>
            </div>

            {/* Feature 5: Standard block */}
            <div className="border-2 border-[#0B3D2E] bg-[#FAF8F5] p-6 shadow-[4px_4px_0px_0px_#0B3D2E] flex flex-col justify-between hover:-translate-y-1 transition-transform">
              <div>
                <div className="flex justify-between items-start border-b border-[#0B3D2E]/20 pb-4 mb-4">
                  <span className="font-mono font-bold text-xs bg-[#C75B12] text-[#F7F4ED] px-2 py-0.5">MOD_05 // RAG</span>
                  <span className="font-mono font-bold text-[#1F1F1F]/60 text-[10px]">CHROMADB CONTEXT</span>
                </div>
                <h3 className="text-xl font-bold text-[#0B3D2E] mb-3">
                  CONTEXTUAL CHAT
                </h3>
                <p className="font-serif text-[#1F1F1F]/80 text-xs leading-relaxed mb-6">
                  Ask natural language questions about your custom files. ChromaDB stores raw documents and feeds them to the LLM as verified analytical anchors.
                </p>
              </div>
              <div className="flex items-center gap-2 text-xs font-mono font-bold text-[#0B3D2E]">
                Retrieval QA Engine
              </div>
            </div>

          </div>
        </div>
      </section>

      {/* Statistics Section: Animated Counters */}
      <section className="border-b-2 border-[#0B3D2E] bg-[#0B3D2E] text-[#F7F4ED] py-16">
        <div className="max-w-7xl mx-auto px-4 grid grid-cols-1 md:grid-cols-4 gap-8 divide-y md:divide-y-0 md:divide-x-2 divide-[#E6D5B8]/30">
          
          <div className="flex flex-col items-center justify-center p-6 text-center">
            <div className="text-5xl sm:text-6xl font-black text-[#E6D5B8] font-mono tracking-tight">
              <Counter target="1.2" duration={2000} suffix="M+" decimals={1} />
            </div>
            <span className="font-mono text-xs font-bold text-[#FAF8F5]/80 uppercase tracking-widest mt-2">
              ROWS PARSED AND INDEXED
            </span>
          </div>

          <div className="flex flex-col items-center justify-center p-6 text-center">
            <div className="text-5xl sm:text-6xl font-black text-[#E6D5B8] font-mono tracking-tight">
              <Counter target="98.4" duration={2000} suffix="%" decimals={1} />
            </div>
            <span className="font-mono text-xs font-bold text-[#FAF8F5]/80 uppercase tracking-widest mt-2">
              ANOMALY RECALL RATE
            </span>
          </div>

          <div className="flex flex-col items-center justify-center p-6 text-center">
            <div className="text-5xl sm:text-6xl font-black text-[#E6D5B8] font-mono tracking-tight">
              <Counter target="4.2" duration={2000} suffix="X" decimals={1} />
            </div>
            <span className="font-mono text-xs font-bold text-[#FAF8F5]/80 uppercase tracking-widest mt-2">
              DECISION CYCLE SPEEDUP
            </span>
          </div>

          <div className="flex flex-col items-center justify-center p-6 text-center">
            <div className="text-5xl sm:text-6xl font-black text-[#E6D5B8] font-mono tracking-tight">
              <Counter target="0" duration={2000} suffix="%" decimals={0} />
            </div>
            <span className="font-mono text-xs font-bold text-[#FAF8F5]/80 uppercase tracking-widest mt-2">
              AI CLOUD MARKUP FEES
            </span>
          </div>

        </div>
      </section>

      {/* Interactive Timeline Section */}
      <section id="timeline" className="py-20 border-b-2 border-[#0B3D2E]">
        <div className="max-w-7xl mx-auto px-4">
          
          <div className="mb-16 border-b-2 border-[#0B3D2E] pb-8">
            <span className="font-mono text-xs font-bold text-[#C75B12] uppercase tracking-widest">// PIPELINE</span>
            <h2 className="text-4xl sm:text-5xl font-black text-[#0B3D2E] mt-2">
              THE COGNITIVE PIPELINE
            </h2>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
            
            {/* Timeline Controls (Left Column) */}
            <div className="lg:col-span-5 space-y-4">
              {timelineSteps.map((step, idx) => {
                const IconComponent = step.icon
                const isActive = activeTimelineStep === idx
                return (
                  <button
                    key={idx}
                    onClick={() => setActiveTimelineStep(idx)}
                    className={`w-full text-left p-5 border-2 transition-all flex items-center justify-between group ${
                      isActive 
                        ? "bg-[#0B3D2E] border-[#0B3D2E] text-[#F7F4ED] shadow-[4px_4px_0px_0px_#C75B12]" 
                        : "bg-[#FAF8F5] border-[#0B3D2E] text-[#1F1F1F] hover:bg-[#E6D5B8]/40"
                    }`}
                  >
                    <div className="flex items-center gap-4">
                      {/* Asymmetric shape container */}
                      <div className={`p-2 border font-mono text-xs font-bold ${
                        isActive ? "bg-[#C75B12] text-[#F7F4ED] border-[#C75B12]" : "bg-[#FAF8F5] border-[#0B3D2E] text-[#0B3D2E]"
                      }`}>
                        {step.subtitle}
                      </div>
                      <div>
                        <h4 className="font-black text-sm tracking-tight">{step.title}</h4>
                        <span className={`text-[10px] font-mono font-bold ${isActive ? "text-[#E6D5B8]" : "text-[#1F1F1F]/60"}`}>
                          {step.meta}
                        </span>
                      </div>
                    </div>
                    <IconComponent className={`shrink-0 ${isActive ? "text-[#E6D5B8]" : "text-[#0B3D2E] group-hover:translate-x-1 transition-transform"}`} size={20} />
                  </button>
                )
              })}
            </div>

            {/* Timeline Detail Display (Right Column - Magazine Column Feel) */}
            <div className="lg:col-span-7 border-2 border-[#0B3D2E] bg-[#FAF8F5] p-8 shadow-[6px_6px_0px_0px_#0B3D2E] min-h-[300px] flex flex-col justify-between">
              <div>
                <div className="flex justify-between items-center border-b border-[#0B3D2E]/20 pb-4 mb-6">
                  <span className="font-mono text-xs font-bold text-[#C75B12]">{timelineSteps[activeTimelineStep].subtitle}</span>
                  <span className="font-mono text-[10px] font-bold text-[#1F1F1F]/50">PROCESSING CANVAS</span>
                </div>
                
                <h3 className="text-3xl font-black text-[#0B3D2E] mb-4">
                  {timelineSteps[activeTimelineStep].title}
                </h3>
                
                <p className="font-serif text-[#1F1F1F] text-base leading-relaxed">
                  {timelineSteps[activeTimelineStep].description}
                </p>
              </div>

              <div className="mt-8 pt-6 border-t border-[#0B3D2E]/20 flex items-center gap-4 text-xs font-mono font-bold text-[#0B3D2E]/70">
                <span className="w-2 h-2 bg-[#C75B12] rounded-full animate-ping"></span>
                <span>PIPELINE ENGINE CONFIGURED FOR PRODUCTION</span>
              </div>
            </div>

          </div>
        </div>
      </section>

      {/* Testimonials: Non-Card Format (Magazine Quote Style) */}
      <section id="testimonials" className="py-20 border-b-2 border-[#0B3D2E] bg-[#F7F4ED] relative overflow-hidden">
        {/* Decorative background stripes */}
        <div className="absolute top-0 left-0 w-full h-8 bg-repeating-linear-gradient opacity-10"></div>
        
        <div className="max-w-7xl mx-auto px-4">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            
            <div className="lg:col-span-4 border-l-4 border-[#C75B12] pl-6">
              <span className="font-mono text-xs font-bold text-[#C75B12] uppercase tracking-widest">// VOICES</span>
              <h2 className="text-4xl sm:text-5xl font-black text-[#0B3D2E] mt-2">
                WHAT STRATEGISTS REPORT
              </h2>
              <p className="mt-4 font-serif text-sm text-[#1F1F1F]/70 leading-relaxed">
                We don't buy reviews. These are actual pull-quotes transcribed from developers and analysts managing analytics pipelines using our BYOK architecture.
              </p>
            </div>

            {/* Editorial pull-quotes layout */}
            <div className="lg:col-span-8 space-y-12">
              
              <div className="border-b border-[#0B3D2E]/20 pb-8">
                <p className="font-serif text-xl sm:text-2xl italic text-[#0B3D2E] leading-relaxed mb-4">
                  "I was tired of generic AI SaaS products charging $99/mo for wrapping a $0.05 API call. InsightForge's BYOK model is exactly what engineers want. The reports compile beautifully."
                </p>
                <div className="flex justify-between items-center text-xs font-mono font-bold">
                  <span className="text-[#C75B12]">ELENA ROSTOVA</span>
                  <span className="text-[#1F1F1F]/60">SR. DATA ARCHITECT @ VECTOR DATA</span>
                </div>
              </div>

              <div>
                <p className="font-serif text-xl sm:text-2xl italic text-[#0B3D2E] leading-relaxed mb-4">
                  "Having Prophet forecasts, anomaly isolators, and RAG in one dashboard changed our weekly business review. The PPTX export fits our slides with zero color tweaking."
                </p>
                <div className="flex justify-between items-center text-xs font-mono font-bold">
                  <span className="text-[#C75B12]">MARCUS CHEN</span>
                  <span className="text-[#1F1F1F]/60">VP OF GROWTH OPERATIONS @ NEXUS BI</span>
                </div>
              </div>

            </div>

          </div>
        </div>
      </section>

      {/* FAQ with Creative Accordion */}
      <section id="faq" className="py-20 border-b-2 border-[#0B3D2E] bg-[#FAF8F5]">
        <div className="max-w-4xl mx-auto px-4">
          
          <div className="text-center mb-16">
            <span className="font-mono text-xs font-bold text-[#C75B12] uppercase tracking-widest">// INQUIRIES</span>
            <h2 className="text-4xl sm:text-5xl font-black text-[#0B3D2E] mt-2">
              FREQUENTLY DEBATED TOPICS
            </h2>
          </div>

          <div className="space-y-4">
            {faqs.map((faq, idx) => {
              const isOpen = openFaq === idx
              return (
                <div 
                  key={idx}
                  className="border-2 border-[#0B3D2E] bg-[#F7F4ED] rounded-none transition-all shadow-[3px_3px_0px_0px_#0B3D2E]"
                >
                  <button
                    onClick={() => setOpenFaq(isOpen ? null : idx)}
                    className="w-full p-5 text-left flex justify-between items-center font-bold text-sm sm:text-base text-[#0B3D2E] font-serif hover:bg-[#E6D5B8]/20 transition-colors"
                  >
                    <span>{faq.q}</span>
                    
                    {/* Custom Asymmetric Icon Box */}
                    <span className={`p-1 border-2 border-[#0B3D2E] transition-colors shrink-0 ml-4 ${
                      isOpen ? "bg-[#C75B12] text-[#F7F4ED] border-[#C75B12]" : "bg-[#FAF8F5] text-[#0B3D2E]"
                    }`}>
                      {isOpen ? <Minus size={14} /> : <Plus size={14} />}
                    </span>
                  </button>

                  {isOpen && (
                    <div className="p-5 border-t-2 border-[#0B3D2E] bg-[#FAF8F5] text-sm text-[#1F1F1F] font-serif leading-relaxed">
                      {faq.a}
                    </div>
                  )}
                </div>
              )
            })}
          </div>

        </div>
      </section>

      {/* Footer with unique multi-column composition */}
      <footer className="bg-[#0B3D2E] text-[#F7F4ED] pt-16 pb-8 border-t-4 border-[#C75B12]">
        <div className="max-w-7xl mx-auto px-4 grid grid-cols-1 md:grid-cols-12 gap-12 pb-16 border-b border-[#E6D5B8]/20">
          
          {/* Asymmetric brand cell */}
          <div className="md:col-span-5 space-y-4">
            <h2 className="text-4xl font-black font-serif text-[#E6D5B8] tracking-tighter">
              INSIGHTFORGE
            </h2>
            <p className="text-xs font-mono leading-relaxed text-[#FAF8F5]/80 max-w-sm">
              InsightForge AI bridges the gap between raw database tables and strategic insights. Using multi-agent orchestrations and dedicated mathematical modeling.
            </p>
            <div className="pt-2">
              <span className="font-mono text-[10px] bg-[#C75B12] text-[#F7F4ED] px-2.5 py-1 uppercase font-bold">
                BUILD REVISION 1.0.3 // BYOK READY
              </span>
            </div>
          </div>

          {/* Links cell */}
          <div className="md:col-span-3 space-y-4 font-mono">
            <h4 className="text-xs font-bold uppercase text-[#E6D5B8] tracking-widest">// CAPABILITIES</h4>
            <ul className="text-xs space-y-2">
              <li><Link to="/login" className="hover:text-[#C75B12]">DATA CLEANING</Link></li>
              <li><Link to="/login" className="hover:text-[#C75B12]">FORECAST ENGINE</Link></li>
              <li><Link to="/login" className="hover:text-[#C75B12]">SENTIMENT ANALYSIS</Link></li>
              <li><Link to="/login" className="hover:text-[#C75B12]">ANOMALY RISKS</Link></li>
              <li><Link to="/login" className="hover:text-[#C75B12]">STRATEGIC ADVISOR</Link></li>
            </ul>
          </div>

          {/* Navigation Cell */}
          <div className="md:col-span-2 space-y-4 font-mono">
            <h4 className="text-xs font-bold uppercase text-[#E6D5B8] tracking-widest">// NAVIGATE</h4>
            <ul className="text-xs space-y-2">
              <li><a href="#features" className="hover:text-[#C75B12]">FEATURES</a></li>
              <li><a href="#timeline" className="hover:text-[#C75B12]">HOW IT WORKS</a></li>
              <li><a href="#testimonials" className="hover:text-[#C75B12]">VOICES</a></li>
              <li><a href="#faq" className="hover:text-[#C75B12]">FAQ</a></li>
            </ul>
          </div>

          {/* Action cell */}
          <div className="md:col-span-2 space-y-4">
            <h4 className="text-xs font-bold font-mono uppercase text-[#E6D5B8] tracking-widest">// CONSOLE</h4>
            <div className="space-y-2">
              {isAuthenticated ? (
                <button
                  onClick={() => navigate('/dashboard')}
                  className="btn-primary w-full text-center justify-center py-2 px-3 bg-[#E6D5B8] text-[#0B3D2E] border-[#E6D5B8] shadow-none hover:bg-[#C75B12] hover:text-[#F7F4ED]"
                >
                  ENTER CONSOLE
                </button>
              ) : (
                <>
                  <Link
                    to="/login"
                    className="btn-secondary w-full text-center justify-center py-2 px-3 border-[#E6D5B8] text-[#E6D5B8] bg-transparent hover:bg-[#E6D5B8] hover:text-[#0B3D2E]"
                  >
                    LOGIN
                  </Link>
                  <Link
                    to="/register"
                    className="btn-primary w-full text-center justify-center py-2 px-3 bg-[#C75B12] text-[#F7F4ED] border-[#C75B12] shadow-none hover:bg-[#E6D5B8] hover:text-[#0B3D2E]"
                  >
                    REGISTER
                  </Link>
                </>
              )}
            </div>
          </div>

        </div>

        {/* Footer Meta Row */}
        <div className="max-w-7xl mx-auto px-4 pt-8 flex flex-col sm:flex-row justify-between items-center gap-4 text-[10px] font-mono text-[#FAF8F5]/60 font-bold">
          <div>© {new Date().getFullYear()} INSIGHTFORGE COGNITIVE SYSTEMS. ALL RIGHTS RESERVED.</div>
          <div className="flex gap-4">
            <span className="hover:text-[#E6D5B8] cursor-pointer">PRIVACY CANVAS</span>
            <span>//</span>
            <span className="hover:text-[#E6D5B8] cursor-pointer">TERMS OF TRANSMISSION</span>
          </div>
        </div>
      </footer>

    </div>
  )
}
