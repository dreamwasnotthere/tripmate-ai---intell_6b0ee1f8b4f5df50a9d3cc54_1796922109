# TripMate AI - Project Report

## 1. Abstract

TripMate AI is a prototype intelligent travel-planning application that converts a natural-language travel request into a structured travel plan. The system uses a multi-agent workflow to coordinate flight schedule research, hotel web research, itinerary generation, and final plan preparation. It combines a FastAPI backend, Groq-powered language-model calls, LangGraph orchestration, external information services, and an interactive browser interface. The generated response includes travel suggestions, a day-by-day itinerary, an itemised budget estimate, recommendations, and relevant warnings.

The project demonstrates how specialised AI agents can divide a complex user request into smaller tasks and combine their outputs through a shared workflow state. It is an academic prototype and does not perform bookings or payments.

## 2. Problem statement

Travel planning often requires users to collect information from several sources, compare options, organise activities across multiple days, and estimate costs. Performing these tasks manually can be time-consuming. TripMate AI aims to reduce this effort by accepting a single natural-language request and coordinating a set of specialised software agents to prepare an initial plan.

## 3. Objectives

1. Accept travel requirements in natural language.
2. Extract relevant details such as origin, destination, duration, travellers, budget, currency, interests, and travel style.
3. Retrieve flight schedule information using an external flight-data API.
4. Research hotel options using web search.
5. Generate a day-by-day itinerary based on the parsed requirements and research results.
6. Prepare an itemised budget estimate and recommendations.
7. Support continuation of a previous trip-planning session.
8. Provide browser, REST API, and command-line interfaces.
9. Validate inputs and handle external-service failures with useful warnings.

## 4. Scope

### Included

- Natural-language trip request processing.
- Multi-agent orchestration using LangGraph.
- Flight schedule lookup through AviationStack.
- Hotel research through Tavily.
- AI-generated itinerary and final summary.
- Estimated budget calculation and recommendations.
- Session checkpointing with PostgreSQL and an in-memory development fallback.
- FastAPI endpoints and a browser interface.
- Automated tests using mocked model and external-service responses.

### Not included

- Flight or hotel booking.
- Payment processing.
- Guaranteed live flight fares or hotel availability.
- Visa approval or official travel-document advice.
- User account management or production-grade authentication/rate limiting.

## 5. System architecture

The application follows a layered design:

1. **Presentation layer:** Jinja2 templates, CSS, and JavaScript provide the browser interface.
2. **API layer:** FastAPI exposes the web page, planning endpoint, session retrieval endpoint, and health endpoint.
3. **Request-processing layer:** the parser uses a language model to convert the user's text into structured trip intent.
4. **Orchestration layer:** LangGraph coordinates specialised agents and passes shared state between them.
5. **Integration layer:** AviationStack supplies flight schedule information and Tavily supplies web-search results for hotel research.
6. **Persistence layer:** LangGraph checkpointing stores workflow state in PostgreSQL when configured; an in-memory backend is available for local development.

### Agent responsibilities

| Agent | Responsibility | Main output |
|---|---|---|
| Flight agent | Search for flights between recognised origin and destination airports | Flight options and warnings |
| Hotel agent | Search the web for accommodation information and prepare a shortlist | Hotel options and warnings |
| Itinerary agent | Build a day-by-day plan using the request and research results | Daily activities |
| Final agent | Prepare the overall summary, budget, recommendations, and tips | Final trip plan |

The flight and hotel research branches are independent and run in parallel. Their results are combined before itinerary generation. The final agent then prepares the consolidated response.

## 6. Technology used

| Technology | Purpose |
|---|---|
| Python | Main application language |
| FastAPI | REST API and web application server |
| Groq | Language-model inference for parsing and planning tasks |
| LangGraph | Multi-agent workflow orchestration and state management |
| LangChain Core | Tool and model integration abstractions |
| AviationStack | Flight schedule/status information |
| Tavily | Web search for hotel research |
| Pydantic | Input, output, and configuration validation |
| PostgreSQL | Durable workflow checkpoint storage |
| Jinja2, HTML, CSS, JavaScript | Browser interface |
| Docker Compose | Local container orchestration |
| pytest | Automated backend tests |

## 7. Workflow

1. The user submits a trip description through the browser, API, or CLI.
2. FastAPI validates the request and passes it to the service layer.
3. The request parser extracts structured travel intent.
4. LangGraph starts the flight and hotel research agents.
5. The flight agent requests schedule data from AviationStack when the required airport codes and API configuration are available.
6. The hotel agent searches Tavily and prepares accommodation information.
7. The itinerary agent uses the request and available research to create daily activities.
8. The final agent produces a summary, recommendations, travel tips, and budget information.
9. The service returns a validated response and stores the workflow state under the session identifier when checkpointing is configured.

## 8. Testing approach

The repository includes automated tests for API routes, request/response schemas, graph behaviour, budget calculations, external tools, session continuation, and frontend UI logic. Backend tests use a fake language model and mocked HTTP calls so they can run without live provider credentials. The frontend smoke test runs with Node.js and does not require an npm dependency installation.

The test suite is designed to check expected application behaviour in a controlled environment. A separate live end-to-end test should be performed with valid API keys and a reachable PostgreSQL instance before a deployment or live demonstration. Do not describe mocked tests as proof that external services are currently available.

## 9. Limitations

- AviationStack provides flight schedules/status, not guaranteed ticket prices.
- Hotel information depends on web-search results and may be incomplete or outdated.
- Budget values are estimates and must be verified.
- External API quotas, network failures, and model availability can affect results.
- The prototype does not book travel or process payments.
- Authentication and production-grade rate limiting are outside the current implementation scope.

## 10. Future enhancements

1. Add authentication, user profiles, and secure session ownership.
2. Add request throttling, monitoring, and structured operational logging.
3. Integrate verified fare and hotel inventory providers where permitted.
4. Add map-based itinerary visualisation and route-time estimates.
5. Add currency conversion with clearly timestamped exchange rates.
6. Add user feedback and itinerary editing controls.
7. Add deployment automation and live integration tests using securely managed secrets.

## 11. Conclusion

TripMate AI demonstrates a practical use of multi-agent AI orchestration for a complex planning task. By separating flight research, hotel research, itinerary creation, and final plan preparation, the system provides a modular structure that can be tested and extended. The prototype brings together natural-language processing, external API integration, workflow state, data validation, persistence, and a browser interface in one application. Its results are intended as planning assistance and should be verified with travel providers before use.
