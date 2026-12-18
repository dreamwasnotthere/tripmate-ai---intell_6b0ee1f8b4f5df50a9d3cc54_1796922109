"""LangGraph workflow.

START -> flight_agent  and hotel_agent (run in parallel)
      -> itinerary_agent (waits for both)
      -> final_agent -> END
"""

from langgraph.graph import END, START, StateGraph

from app.agents import final_agent, flight_agent, hotel_agent, itinerary_agent
from app.agents.state import TripState


def build_graph(checkpointer):
    builder = StateGraph(TripState)
    builder.add_node("flight_agent", flight_agent)
    builder.add_node("hotel_agent", hotel_agent)
    builder.add_node("itinerary_agent", itinerary_agent)
    builder.add_node("final_agent", final_agent)

    builder.add_edge(START, "flight_agent")
    builder.add_edge(START, "hotel_agent")
    builder.add_edge(["flight_agent", "hotel_agent"], "itinerary_agent")
    builder.add_edge("itinerary_agent", "final_agent")
    builder.add_edge("final_agent", END)

    return builder.compile(checkpointer=checkpointer)
