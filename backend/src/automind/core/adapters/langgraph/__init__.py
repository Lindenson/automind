"""The LangGraph adapter: the pipeline's nodes as graph nodes, an assembly of fragments as a graph, the board as the
state or as a channel of a larger state, the wait port as an interrupt."""

from automind.core.adapters.langgraph.assembly import add_assembly, channel_node, merge_board
from automind.core.adapters.langgraph.graph import LangGraphWait, board_serde, graph_node

__all__ = ["LangGraphWait", "add_assembly", "board_serde", "channel_node", "graph_node", "merge_board"]
