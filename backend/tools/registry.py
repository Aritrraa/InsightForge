from typing import Dict, List, Optional
from .base import BaseTool

class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, BaseTool] = {}

    def register(self, tool: BaseTool):
        self._tools[tool.tool_id] = tool

    def get_tool(self, tool_id: str) -> Optional[BaseTool]:
        return self._tools.get(tool_id)

    def discover_tools(self) -> List[Dict[str, str]]:
        return [
            {
                "tool_id": t.tool_id,
                "version": t.version,
                "purpose": t.purpose,
                "capabilities": ", ".join(t.capabilities)
            }
            for t in self._tools.values()
        ]

# Global registry instance
registry = ToolRegistry()

def register_default_tools():
    from .sql_tool import StructuredSQLTool
    from .forecast_tool import ForecastTool
    from .anomaly_tool import AnomalyTool
    from .sentiment_tool import SentimentTool
    from .retrieval_tool import DocumentRetrievalTool
    
    registry.register(StructuredSQLTool())
    registry.register(ForecastTool())
    registry.register(AnomalyTool())
    registry.register(SentimentTool())
    registry.register(DocumentRetrievalTool())

# Initialize defaults
register_default_tools()
