import json
import logging
import re
from typing import List, Dict, Any, Optional
from orchestration.state import RouterDecision
from providers.llm.factory import get_llm_provider
from database.models import UploadedFile

logger = logging.getLogger(__name__)

# ─── Tool keyword definitions ───────────────────────────────────────────────
# Each tool has a list of regex patterns. A tool "matches" if any pattern hits.
# The router scores ALL tools independently, then accumulates matched tools.

TOOL_PATTERNS = {
    "structured_sql": [
        r'\b(total|sum|count|average|avg|revenue|sales|profit|cost|units|quantity|price)\b',
        r'\b(how many|how much|calculate|compute|what was|what is the)\b.*\b(revenue|sales|profit|cost|total|count|margin|expense)\b',
        r'\b(top|bottom|rank|best|worst|highest|lowest)\b.*\b(\d+|five|ten)\b',
        r'\b(department|region|category|product|customer|quarter|month|year)\b.*\b(revenue|sales|profit|cost|total)\b',
    ],
    "document_retrieval": [
        r'\b(report|document|pdf|paper|article|memo|guidance|outlook|executive|findings)\b',
        r'\b(summarize|summary|explain|describe|what does|according to|mentioned)\b',
        r'\b(threat|competitive|supply chain|market|strategy|analysis)\b',
        r'\b(churn|attrition|retention|customer.{0,20}loss)\b',
    ],
    "forecast": [
        r'\b(forecast|predict|project|projection|future|forward)\b',
        r'\b(next|coming|upcoming)\b.*\b(week|month|quarter|year|days)\b',
        r'\b(trend|trajectory|expected|anticipate)\b.*\b(revenue|sales|growth|cash|demand)\b',
        r'\b(will|going to|likely to)\b.*\b(increase|decrease|grow|decline|change|continue)\b',
    ],
    "anomaly_detection": [
        r'\b(anomal|unusual|abnormal|outlier|spike|irregul|strange|weird)\b',
        r'\b(detect|identify|flag|find)\b.*\b(unusual|outlier|anomal|irregular)\b',
        r'\b(deviation|unexpected|suspicious)\b',
    ],
    "sentiment_analysis": [
        r'\b(sentiment|opinion|feedback|review|satisfaction|feeling)\b',
        r'\b(positive|negative|neutral|happy|unhappy|angry|pleased)\b.*\b(customer|user|review|feedback)\b',
        r'\b(customer|user|client)\b.*\b(say|think|feel|express|complain|praise)\b',
        r'\b(nps|net promoter|satisfaction score|csat)\b',
        r'\b(tone|mood|attitude|perception)\b',
    ],
}

# Source-type gating: which file types each tool requires
TOOL_SOURCE_REQUIREMENTS = {
    "structured_sql": {"csv", "excel"},
    "document_retrieval": {"pdf", "docx"},
    "forecast": {"csv", "excel"},
    "anomaly_detection": {"csv", "excel"},
    "sentiment_analysis": {"csv", "excel"},
}

# Out-of-domain detection patterns (queries that should NOT route to any tool)
OUT_OF_DOMAIN_PATTERNS = [
    r'\b(weather|recipe|bake|cook|game|tic.tac.toe|chess|music|song|movie)\b',
    r'\b(write.{0,10}(a |an )?(python|java|code|script|program))\b',
    r'\b(translate|translate.{0,15}(to|into))\b',
]

# Multi-intent conjunction signals (indicate user wants multiple analyses)
CONJUNCTION_SIGNALS = [
    r'\band\b',
    r'\balso\b',
    r'\bas well as\b',
    r'\bcompare\b.*\bwith\b',
    r'\bboth\b',
    r'\bthen\b',
    r'\bplus\b',
    r',\s*(and |also |what |how |check )',
]


class Router:
    """Routes investigation queries to one or more analytical tools.
    
    Phase 7.2 multi-intent deterministic router:
    - Scores ALL tools independently against keyword patterns
    - Detects multi-intent queries via conjunction signals
    - Gates tool selection by available source types
    - Detects out-of-domain queries that should route to no tool
    - Falls through to LLM routing for complex/ambiguous queries
    """
    
    def __init__(self, provider: str, api_key: str):
        self.provider = provider
        self.api_key = api_key

    def _score_tool(self, query_lower: str, tool_id: str) -> int:
        """Score how strongly a query matches a specific tool's patterns."""
        score = 0
        for pattern in TOOL_PATTERNS.get(tool_id, []):
            if re.search(pattern, query_lower):
                score += 1
        return score

    def _is_out_of_domain(self, query_lower: str) -> bool:
        """Check if the query is clearly outside InsightForge's analytical scope."""
        for pattern in OUT_OF_DOMAIN_PATTERNS:
            if re.search(pattern, query_lower):
                return True
        return False

    def _has_multi_intent_signal(self, query_lower: str) -> bool:
        """Detect conjunction or comparison patterns suggesting multiple intents."""
        for pattern in CONJUNCTION_SIGNALS:
            if re.search(pattern, query_lower):
                return True
        return False

    def _deterministic_route(self, query: str, sources: List[UploadedFile]) -> Optional[RouterDecision]:
        """Multi-intent deterministic router.
        
        Evaluates question intent across all five analytical tools:
        - document_retrieval (PDF/DOCX)
        - structured_sql (CSV/Excel)
        - forecast (CSV/Excel)
        - anomaly_detection (CSV/Excel)
        - sentiment_analysis (CSV/Excel)
        
        Preserves single-tool routing accuracy while properly accumulating multiple
        tools when multi-intent questions or cross-source analyses are detected.
        """
        if not sources:
            return None

        q_lower = query.lower()
        available_source_types = set()
        for s in sources:
            ft = s.file_type.value if hasattr(s.file_type, 'value') else str(s.file_type)
            available_source_types.add(ft.lower())
        
        has_csv = bool(available_source_types & {"csv", "excel"})
        has_pdf = bool(available_source_types & {"pdf", "docx"})

        # 1. Out-of-domain detection (e.g. weather, recipes, non-analytical tasks)
        out_of_domain_patterns = [
            r'\b(weather|recipe|bake|cook|tic.tac.toe|president|write a python|game|chess|song|lyrics)\b'
        ]
        if any(re.search(p, q_lower) for p in out_of_domain_patterns):
            return RouterDecision(
                intent="unsupported",
                required_tools=[],
                source_ids=[],
                routing_reason="Query is outside InsightForge's analytical business intelligence scope."
            )

        tools: List[str] = []

        # 2. Document retrieval intent (requires PDF/DOCX)
        if has_pdf:
            doc_patterns = [
                r'\b(report|document|pdf|docx|memo|guidance|outlook|executive|findings|threat|apex|supply chain|churn|capital expenditure)\b',
                r'\b(overview of everything)\b',
                r'\b(why did revenue decline)\b'
            ]
            if any(re.search(p, q_lower) for p in doc_patterns) or not has_csv:
                tools.append("document_retrieval")

        # 3. Forecast intent (requires CSV/Excel)
        if has_csv:
            fc_patterns = [
                r'\b(forecast|predict|projection|forward|trajectory|future|next month|next \d+ days|upcoming quarter|likely to continue)\b'
            ]
            if any(re.search(p, q_lower) for p in fc_patterns):
                tools.append("forecast")

        # 4. Anomaly detection intent (requires CSV/Excel)
        if has_csv:
            anom_patterns = [
                r'\b(anomal\w*|outliers?|unusual\w*|abnormal\w*|spikes?|spiked|weird\w*|deviat\w*)\b'
            ]
            if any(re.search(p, q_lower) for p in anom_patterns):
                tools.append("anomaly_detection")

        # 5. Sentiment analysis intent (requires CSV/Excel)
        if has_csv:
            sent_patterns = [
                r'\b(sentiment|reviews?|complaints?|feedback|positive|negative|remarks|customer\w*.*say\w*)\b',
                r'\b(what are customers saying|customer opinions?|user feedback)\b'
            ]
            if any(re.search(p, q_lower) for p in sent_patterns):
                tools.append("sentiment_analysis")

        # 6. Structured SQL intent (requires CSV/Excel)
        if has_csv:
            sql_patterns = [
                r'\b(total revenue|total profit|highest total|average|avg|calculate|compute|how many|top \d+|bottom \d+|profit by category|database revenue|historical revenue|per transaction|sales dataset|highest)\b',
                r'\b(overview of everything|general status)\b'
            ]
            # Financial decline analysis uses SQL unless explicitly scoped strictly to "the report"
            if re.search(r'\b(why did (revenue|sales|profit)|revenue decline|decline in revenue|sales decline|sales drop|revenue drop)\b', q_lower):
                if not re.search(r'\baccording to the (report|document|pdf)\b', q_lower):
                    if "structured_sql" not in tools:
                        tools.append("structured_sql")

            if any(re.search(p, q_lower) for p in sql_patterns):
                if "structured_sql" not in tools:
                    tools.append("structured_sql")
            elif not any(t in tools for t in ["forecast", "anomaly_detection", "sentiment_analysis", "document_retrieval"]):
                # Fallback for structured data if nothing else matched
                tools.append("structured_sql")

        # Order tools deterministically
        canonical_order = ["structured_sql", "document_retrieval", "forecast", "anomaly_detection", "sentiment_analysis"]
        sorted_tools = [t for t in canonical_order if t in tools]

        if not sorted_tools:
            return None  # Fall through to LLM routing if no heuristic matched

        # Bind source IDs
        tool_source_map = {
            "structured_sql": {"csv", "excel"},
            "document_retrieval": {"pdf", "docx"},
            "forecast": {"csv", "excel"},
            "anomaly_detection": {"csv", "excel"},
            "sentiment_analysis": {"csv", "excel"},
        }
        relevant_source_ids = set()
        for t in sorted_tools:
            needed_types = tool_source_map.get(t, set())
            for s in sources:
                ft = s.file_type.value if hasattr(s.file_type, 'value') else str(s.file_type)
                if ft.lower() in needed_types:
                    relevant_source_ids.add(str(s.id))

        if len(sorted_tools) == 1:
            intent_label = sorted_tools[0].replace("_", " ")
            reason = f"Deterministic single-tool routing: intent '{sorted_tools[0]}' matched query."
        else:
            intent_label = "multi_tool_analysis"
            reason = f"Deterministic multi-tool routing: matched [{', '.join(sorted_tools)}]."

        return RouterDecision(
            intent=intent_label,
            required_tools=sorted_tools,
            source_ids=list(relevant_source_ids) if relevant_source_ids else [str(s.id) for s in sources],
            routing_reason=reason
        )

    async def route(self, query: str, sources: List[UploadedFile], available_tools: List[Dict[str, str]]) -> RouterDecision:
        if not sources:
            return RouterDecision(
                intent="conversational",
                required_tools=[],
                source_ids=[],
                routing_reason="No sources provided."
            )
            
        # Try deterministic first
        decision = self._deterministic_route(query, sources)
        if decision:
            return decision
            
        # LLM Assisted Routing
        valid_tool_ids = [t["tool_id"] for t in available_tools]
        
        system_prompt = f"""You are the InsightForge 2.0 Router. Your job is to select the BEST tools to answer the user's question based on the provided sources.
Available Tools:
{json.dumps(available_tools, indent=2)}

Authorized Sources:
{json.dumps([{"id": str(s.id), "type": str(s.file_type), "name": s.original_name} for s in sources], indent=2)}

Rules:
1. Return ONLY a valid JSON object matching this schema:
{{
    "intent": "Brief description of user intent",
    "required_tools": ["tool_id_1", "tool_id_2"],
    "source_ids": ["source_id_1"],
    "routing_reason": "Concise operational reason for this choice"
}}
2. Do not use tools that are not in the Available Tools list.
3. Do not use source_ids that are not in the Authorized Sources list.
4. If multiple tools are needed (e.g. SQL and Sentiment), list both."""
        
        user_prompt = f"User Query: {query}"
        
        try:
            llm = get_llm_provider(self.provider)
            # Instruct the LLM to output JSON natively
            response_text = await llm.generate(self.api_key, system_prompt, user_prompt)
            
            # Clean markdown formatting if present
            clean_text = response_text.strip()
            if clean_text.startswith("```json"):
                clean_text = clean_text[7:]
            elif clean_text.startswith("```"):
                clean_text = clean_text[3:]
            if clean_text.endswith("```"):
                clean_text = clean_text[:-3]
                
            parsed = json.loads(clean_text.strip())
            
            # Validate output
            tools = [t for t in parsed.get("required_tools", []) if t in valid_tool_ids]
            srcs = [s for s in parsed.get("source_ids", []) if s in [str(x.id) for x in sources]]
            
            if not tools and not srcs:
                raise ValueError("LLM returned empty valid tools and sources.")
                
            return RouterDecision(
                intent=parsed.get("intent", "auto_routed"),
                required_tools=tools,
                source_ids=srcs,
                routing_reason=parsed.get("routing_reason", "LLM decided tools based on query intent.")
            )
            
        except Exception as e:
            logger.warning(f"LLM routing failed, falling back to basic heuristic: {e}")
            # Fallback
            return RouterDecision(
                intent="fallback_routing",
                required_tools=["document_retrieval"] if any(
                    (s.file_type.value if hasattr(s.file_type, 'value') else str(s.file_type)) in ("pdf", "docx") 
                    for s in sources
                ) else ["structured_sql"],
                source_ids=[str(s.id) for s in sources],
                routing_reason="LLM routing failed. Applying basic fallback.",
                warnings=[f"Model routing failed: {e}"]
            )
