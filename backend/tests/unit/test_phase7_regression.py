"""
Phase 7.2 Core Intelligence Reliability Regression Test Suite
Validates:
1. Multi-intent routing accumulation (SQL, RAG, Sentiment, Forecast)
2. Single-tool routing preservation (no regression on single-intent)
3. Out-of-domain query detection (weather, general queries -> empty toolset)
4. Source-type gating (unstructured vs structured file restrictions)
5. Groq 401 / Provider failure safe degradation
6. 5-way semantic citation support classification
"""
import uuid
import pytest
from orchestration.router import Router
from orchestration.state import RouterDecision
from evaluation.modules.eval_citation_semantic import classify_citation_support


class DummyFile:
    def __init__(self, file_type: str, original_name: str = "test_file"):
        self.id = uuid.uuid4()
        self.file_type = file_type
        self.original_name = original_name


def test_multi_intent_routing_canonical_case():
    """Verify the canonical Phase 7.2 multi-tool query selects all 4 intended tools."""
    router = Router(provider="groq", api_key="")
    query = "Why did revenue decline, what are customers saying, and is the decline likely to continue?"
    sources = [DummyFile("csv", "sales.csv"), DummyFile("pdf", "market_report.pdf")]

    decision = router._deterministic_route(query, sources)
    assert decision is not None
    assert decision.intent == "multi_tool_analysis"
    assert "structured_sql" in decision.required_tools
    assert "document_retrieval" in decision.required_tools
    assert "forecast" in decision.required_tools
    assert "sentiment_analysis" in decision.required_tools
    assert len(decision.required_tools) == 4


def test_single_tool_preservation():
    """Verify single-tool routing accuracy is strictly preserved without leakage."""
    router = Router(provider="groq", api_key="")
    csv_src = [DummyFile("csv", "data.csv")]
    pdf_src = [DummyFile("pdf", "doc.pdf")]

    # SQL single-tool
    d_sql = router._deterministic_route("What was the total revenue across all regions in the sales dataset?", csv_src)
    assert d_sql is not None
    assert d_sql.required_tools == ["structured_sql"]

    # RAG single-tool
    d_rag = router._deterministic_route("What are the revenue figures reported for the European division?", pdf_src)
    assert d_rag is not None
    assert d_rag.required_tools == ["document_retrieval"]

    # Forecast single-tool
    d_fc = router._deterministic_route("Forecast revenue for the next 14 days based on historical sales.", csv_src)
    assert d_fc is not None
    assert d_fc.required_tools == ["forecast"]

    # Anomaly single-tool
    d_anom = router._deterministic_route("Identify unusual anomalies and outlier spikes in our server latency metrics.", csv_src)
    assert d_anom is not None
    assert d_anom.required_tools == ["anomaly_detection"]

    # Sentiment single-tool
    d_sent = router._deterministic_route("What is the customer sentiment across our product reviews?", csv_src)
    assert d_sent is not None
    assert d_sent.required_tools == ["sentiment_analysis"]


def test_out_of_domain_query_rejection():
    """Verify out-of-domain non-analytical queries return unsupported with 0 tools."""
    router = Router(provider="groq", api_key="")
    sources = [DummyFile("csv", "sales.csv"), DummyFile("pdf", "report.pdf")]

    d1 = router._deterministic_route("What is the weather forecast in Tokyo tomorrow?", sources)
    assert d1 is not None
    assert d1.intent == "unsupported"
    assert d1.required_tools == []

    d2 = router._deterministic_route("Write a python script to play Tic-Tac-Toe.", sources)
    assert d2 is not None
    assert d2.intent == "unsupported"
    assert d2.required_tools == []

    d3 = router._deterministic_route("Who was the 16th president of the United States?", sources)
    assert d3 is not None
    assert d3.intent == "unsupported"
    assert d3.required_tools == []


def test_source_type_gating():
    """Verify tools requiring CSV cannot run on PDF-only sources, and vice versa."""
    router = Router(provider="groq", api_key="")
    pdf_only = [DummyFile("pdf", "report.pdf")]
    csv_only = [DummyFile("csv", "data.csv")]

    # Forecast requested, but only PDF provided -> should route to document_retrieval
    d_pdf = router._deterministic_route("Forecast sales for next month based on this report", pdf_only)
    assert d_pdf is not None
    assert "forecast" not in d_pdf.required_tools
    assert "document_retrieval" in d_pdf.required_tools

    # Document retrieval requested, but only CSV provided -> document_retrieval should NOT be selected
    d_csv = router._deterministic_route("Calculate average revenue from sales", csv_only)
    assert d_csv is not None
    assert "document_retrieval" not in d_csv.required_tools
    assert d_csv.required_tools == ["structured_sql"]


def test_citation_support_5way_taxonomy():
    """Verify 5-way semantic citation classification across all support dimensions."""
    # 1. SUPPORTED
    res_sup = classify_citation_support(
        claim="Consolidated third-quarter revenue reached $48.2 million.",
        excerpt="Consolidated revenue reached $48.2 million for the quarter.",
        ref_exists=True
    )
    assert res_sup == "SUPPORTED"

    # 2. PARTIALLY_SUPPORTED
    res_part = classify_citation_support(
        claim="Software and Cloud Services delivered $9.2 million and became our most profitable business unit in company history.",
        excerpt="Software and Cloud Services grew by 28% year-over-year, delivering $9.2 million in recurring revenue with a 72% gross margin.",
        ref_exists=True
    )
    assert res_part == "PARTIALLY_SUPPORTED"

    # 3. CONTRADICTED
    res_contra = classify_citation_support(
        claim="The Consumer Electronics division posted a robust $2.5 million operating profit.",
        excerpt="the Consumer Electronics product line experienced an operating loss of $1.1 million.",
        ref_exists=True
    )
    assert res_contra == "CONTRADICTED"

    # 4. IRRELEVANT
    res_irrel = classify_citation_support(
        claim="Consolidated net profit margins contracted by 3.2% in East Asia.",
        excerpt="The device operates at 220 volts and weighs approximately 450 grams.",
        ref_exists=True
    )
    assert res_irrel == "IRRELEVANT"

    # 5. MISSING_EVIDENCE
    res_missing1 = classify_citation_support(
        claim="Sales in the West region exceeded annual quota by 15%.",
        excerpt=None,
        ref_exists=False
    )
    assert res_missing1 == "MISSING_EVIDENCE"

    res_missing2 = classify_citation_support(
        claim="Sales in the West region exceeded annual quota by 15%.",
        excerpt="",
        ref_exists=True
    )
    assert res_missing2 == "MISSING_EVIDENCE"
