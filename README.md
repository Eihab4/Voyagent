# Voyagent

**Tell it where you're leaving from, what you're into and what you can spend. Three AI agents go off, search the web, and come back with one place to go.**

![The trip result for a week out of Cairo: Sharm El Sheikh, 1,310 of a 2,000 USD budget](docs/images/trip-result.png)

Most trip planning starts the wrong way around. You pick a place you've heard of, then spend an evening finding out whether the flights, the hotel and the food actually fit your money. Voyagent flips that. You describe the trip you want (a week by the sea, nothing over four hours away, 2,000 dollars all in) and a small team of agents does the legwork: one finds places that match, one prices them, and one weighs everything up and tells you which to pick and why.

You get a single recommendation, the route and flight time from home, a breakdown of flight, hotel and food against your budget, a few restaurants within walking distance of where you'd stay, and up to two runner-ups in case the first pick isn't for you.

> More depth lives in the [project wiki](https://github.com/Eihab4/Voyagent/wiki): architecture, each agent in detail, the data models, testing and the reasoning behind the design.

---

## Contents

- [What it does](#what-it-does)
- [How it works](#how-it-works)
- [Architecture](#architecture)
- [Design decisions](#design-decisions)
- [Getting started](#getting-started)
- [Running the tests](#running-the-tests)
- [Project layout](#project-layout)
- [Limits and what's next](#limits-and-whats-next)

---

## What it does

You fill in one form:

| Field | What it means |
| --- | --- |
| **Leaving from** | Your home city. Every flight time and price is from here. |
| **Dates** | When you leave and when you come back (1 to 30 nights). |
| **Total budget** | Everything: return flight, hotel and food for the whole stay. |
| **Hotel per night** | The most you want to pay for a night's sleep. |
| **Currency** | USD, EUR or GBP. |
| **What you're into** | Any mix of nature, sea, mountains, culture, food, nightlife, shopping and quiet places. |
| **Longest flight** | Hours you're willing to sit on a plane, one way. |
| **Biggest time difference** | How far from home time you're willing to go. |
| **Restaurants within walking distance** | Whether you want a short list of places to eat near the hotel. |

Press **Find my place** and the right-hand panel shows the team at work. Each agent lights up as it starts, and the panel tells you which places were found and which are being priced, so a run that takes a minute never looks frozen.

![The agents at work: the scout found four places, the cost checker priced them and the planner is choosing](docs/images/agents-at-work.png)

When they finish you see the pick, the route from home with the flight time, a budget bar split into flight, hotel and food with a marker at your limit, a plain verdict ("Within your budget", or by how much it's over), nearby restaurants, and the runner-ups.

---

## How it works

Voyagent is a small team, and like any team it works best when each member has one job.

| Agent | Its one job | Tools it has | Answers with |
| --- | --- | --- | --- |
| **Destination Scout** | Find up to five places that match your interests, inside your flight-time and time-zone limits. | Web search | A shortlist of candidates, each with flight hours, time difference and why it fits |
| **Cost Checker** | Price a return flight, the hotel for the whole stay and food for each place, and list nearby restaurants. | Web search | A cost report, one estimate per place |
| **Trip Planner** | Lead the team: ask the scout, send the shortlist to the cost checker, and pick the winner. | The scout and the cost checker, as tools | One recommendation plus up to two runner-ups |

A normal run goes like this:

```mermaid
sequenceDiagram
    autonumber
    actor You
    participant UI as Trip page
    participant S as Planning service
    participant P as Trip Planner
    participant SC as Destination Scout
    participant CC as Cost Checker
    participant W as Tavily web search

    You->>UI: Fill in the form, press "Find my place"
    UI->>S: PlanTripRequest (in a worker thread)
    S->>S: Check the trip is 1 to 30 nights
    S->>P: plan(request)
    P->>SC: find_destinations(excluded = [])
    SC->>W: flight times, time zones...
    W-->>SC: results
    SC-->>P: shortlist (up to 5 places)
    P->>CC: check_costs(shortlist)
    CC->>W: flights, hotels, food prices, restaurants...
    W-->>CC: results
    CC-->>P: cost report
    opt Nothing fits the budget
        P->>SC: find_destinations(excluded = places already checked)
        SC-->>P: new shortlist
        P->>CC: check_costs(new places)
        CC-->>P: cost report
    end
    P-->>S: TripPlan (pick + up to 2 runner-ups)
    S->>S: Add up the costs, decide "within budget" in code
    S-->>UI: PlanTripResponse
    UI-->>You: The pick, the route, the budget bar, restaurants, runner-ups
    Note over UI,P: While this runs, every step is reported to a progress tracker<br/>and the page redraws the team panel about every 0.4 s
```

The planner is told to call the scout first, then the cost checker, and to go back to the scout once, with the places already checked left out, if nothing fits the budget. Each of the two helpers can be asked at most twice per run, so a run always ends.

---

## Architecture

```mermaid
flowchart TB
    subgraph UI["Presentation (Streamlit)"]
        page["trip_page.py<br/>form, worker thread, polling"]
        progress["PlanningProgressTracker<br/>thread-safe snapshots"]
        html["HTML builders<br/>team panel and result, all text escaped"]
    end

    subgraph SVC["Service"]
        service["TripPlanningService<br/>validates dates, computes totals,<br/>decides within budget"]
    end

    subgraph AG["Agents (LangChain + OpenAI)"]
        planner["Trip Planner<br/>max 8 model calls"]
        scout["Destination Scout<br/>max 6 model calls"]
        cost["Cost Checker<br/>max 8 model calls"]
    end

    subgraph INF["Tools and providers"]
        tool["search_web tool<br/>failures become a message"]
        tavily["TavilyWebSearcher<br/>15 s timeout, 5 results"]
    end

    subgraph EXT["Outside services"]
        openai[("OpenAI<br/>gpt-5.4-mini")]
        tav[("Tavily<br/>search API")]
    end

    deps["dependencies.py<br/>wires everything together"]
    config["config.py<br/>API keys from .env"]

    page -- "PlanTripRequest" --> service
    service -- "plan()" --> planner
    planner -- "find_destinations tool<br/>(max 2 calls)" --> scout
    planner -- "check_costs tool<br/>(max 2 calls)" --> cost
    scout --> tool
    cost --> tool
    tool --> tavily --> tav
    planner & scout & cost -.-> openai
    planner -. "report_*()" .-> progress
    page -- "snapshot()" --> progress
    page --> html
    config --> deps
    deps -. builds .-> service
```

The code is layered so that each layer only knows about the one below it, and mostly through small interfaces (`typing.Protocol`) rather than concrete classes:

- **UI** (`app/ui/`). The Streamlit page reads the form into a validated `PlanTripRequest`, starts planning in a single worker thread, and polls a `PlanningProgressTracker` to redraw the team panel while the agents work. Everything the page shows is plain HTML built by small pure functions, which makes it easy to test.
- **Service** (`app/services/`). `TripPlanningService` is the boundary between "the app" and "the AI". It rejects trips that are too short or too long, calls the planner, and then does the arithmetic itself: it adds up flight, hotel and food, and decides whether the pick fits both the total budget and the nightly hotel budget.
- **Agents** (`app/agents/`). Three LangChain agents built with `create_agent`. Each one has a system prompt, a hard cap on model calls, and a Pydantic schema it must answer in. The planner's tools are the other two agents.
- **Tools and providers** (`app/tools/`, `app/providers/`). One `search_web` tool shared by the scout and the cost checker, backed by a thin adapter around the Tavily client.
- **Models** (`app/dtos/`, `app/enums/`). Frozen Pydantic models for everything that crosses a boundary: the request, each agent's answer, and the final response.
- **Wiring** (`app/dependencies.py`, `app/config.py`). One function, `build_trip_planning_service`, builds the whole object graph from settings. It's the only place that knows about `ChatOpenAI` and `TavilyClient`.

---

## Design decisions

These are the choices that shaped the project, and why.

**One lead agent with two specialists, not one big agent.** A single agent asked to find, price and choose tends to blur the steps and skip the boring ones. Splitting the work gives each agent a short, focused prompt and its own answer schema, and the specialists can be tested on their own. Making the specialists *tools* of the planner, rather than chaining them in a fixed pipeline, lets the planner decide to go back for more places when nothing fits.

**The money decision is made in code, not by the model.** Language models are not reliable at adding up three numbers and comparing them to a fourth. So the planner only copies the costs the cost checker found, and `TripPlanningService` computes the total and the "within budget" verdict. Both the total budget and the nightly hotel budget have to hold for a pick to count as within budget.

**Every agent answers in a schema.** Each agent uses LangChain's `ToolStrategy` with a Pydantic model (`DestinationShortlist`, `CostReport`, `TripPlan`). Fields have bounds: at most five candidates, at most two runner-ups, flight hours between 0 and 24, a time difference of 0 to 14 hours, costs that can't be negative. If the model doesn't produce a valid answer, the run fails cleanly instead of passing garbage to the page.

**Every run is bounded.** The scout gets 6 model calls, the cost checker 8, the planner 8, and the planner can call each helper at most twice. The OpenAI client has a 60 second timeout and 2 retries; each web search has a 15 second timeout. Agent loops can't spin forever or quietly run up a bill.

**Failures degrade, they don't crash.** A search that fails becomes a message to the agent ("Web search is unavailable right now. Continue without it.") so it can still estimate. A helper that fails becomes a message to the planner ("The Cost Checker could not finish. Plan with what you have."). Only when the planner itself can't produce a plan does the page show an error, and that error is one friendly sentence. Every OpenAI failure or missing answer turns into a single `AgentRunFailedError`, so callers only handle one kind of error.

**Live progress, because a minute is a long time to stare at a spinner.** Planning runs in a worker thread. The planner reports each step (scouting, shortlist found, pricing, choosing) to a small thread-safe tracker, and the page redraws the team panel whenever the snapshot changes. The executor is shut down without waiting so that if you change the form mid-run, Streamlit's rerun isn't stuck behind the agents.

**Nothing from a model reaches the page unescaped.** City names, reasons and restaurant names all come from the web via a model, so the HTML builders escape every one of them.

**Small seams make it testable without the network.** The planner depends on `DestinationFinder` and `CostChecker` protocols, the service on a `TripPlanner` protocol, the search tool on a `WebSearcher` protocol. The tests swap in fakes and a scripted chat model, so the whole suite runs offline and never calls OpenAI or Tavily.

**Logs are structured and keep secrets out.** Logging goes to stderr as readable lines with `key=value` fields (`agent_run_completed agent=destination_scout`, `web_search_completed result_count=5`). Search queries and API keys are never logged. Keys are held as `SecretStr`.

**Type-checked and linted.** mypy runs in strict mode and Ruff handles linting and formatting.

The [Design decisions](https://github.com/Eihab4/Voyagent/wiki/Design-Decisions) page in the wiki goes into the trade-offs in more detail.

---

## Getting started

### What you need

- **Python 3.14** or newer
- **[uv](https://docs.astral.sh/uv/)** to install dependencies and run things (it can install Python 3.14 for you)
- An **OpenAI API key**, for the agents
- A **Tavily API key**, for web search. Tavily has a free tier at [tavily.com](https://tavily.com).

### Set it up

```bash
git clone https://github.com/Eihab4/Voyagent.git
cd Voyagent
uv sync
cp .env.example .env
```

Open `.env` and fill in both keys:

```env
OPENAI_API_KEY=sk-...
TAVILY_API_KEY=tvly-...
```

`.env` is in `.gitignore`, so your keys stay on your machine.

### Run it

```bash
uv run streamlit run streamlit_app.py
```

Streamlit opens the page at <http://localhost:8501>. Fill in your trip and press **Find my place**. A run usually takes about a minute; the logs in your terminal show each agent and search as it happens.

If a key is missing, the page tells you which file to fix instead of failing on start-up.

### Change the model

The agents use `gpt-5.4-mini`. To try another OpenAI chat model, change `CHAT_MODEL_NAME` in [`app/dependencies.py`](app/dependencies.py). The timeout and retry settings sit right next to it.

---

## Running the tests

```bash
uv run pytest          # the test suite, fully offline
uv run mypy app tests  # strict type checking
uv run ruff check .    # lint
uv run ruff format .   # format
```

The tests cover the request validation, the search adapter and tool, each agent (driven by a scripted fake model, including timeouts, outages and rate limits), the planner's call limits and fallbacks, the service's budget maths, the progress tracker, and the HTML the page shows. No test touches the network.

---

## Project layout

```text
Voyagent/
├── streamlit_app.py           # Entry point: configures logging, renders the page
├── app/
│   ├── agents/
│   │   ├── scout.py           # Destination Scout
│   │   ├── cost_checker.py    # Cost Checker
│   │   ├── planner.py         # Trip Planner, its two sub-agent tools, progress protocol
│   │   ├── prompts.py         # Every system prompt, task template and fallback message
│   │   ├── structured_run.py  # Runs an agent and insists on a valid structured answer
│   │   └── errors.py          # AgentRunFailedError
│   ├── services/
│   │   └── trip_planning_service.py  # Date checks, cost totals, budget verdict
│   ├── tools/web_search.py    # The search_web LangChain tool
│   ├── providers/tavily.py    # Tavily adapter: timeout, result cap, error mapping
│   ├── dtos/                  # Pydantic models: request, agent answers, response
│   ├── enums/                 # Interests, currencies, planning stages
│   ├── ui/                    # Streamlit page, progress tracker, HTML builders, styles
│   ├── config.py              # Settings loaded from .env
│   ├── dependencies.py        # Builds the service, agents, model and search client
│   └── logging_setup.py       # key=value log lines to stderr
├── tests/                     # pytest suite with fakes for the model, search and agents
├── .streamlit/config.toml     # Theme: colours, font, minimal toolbar
├── .env.example               # The two keys you need
└── pyproject.toml             # Dependencies and tool settings
```

---

## Limits and what's next

Voyagent is honest about what it is: a planning aid built on web search and a language model.

- **Prices are estimates.** The cost checker searches for current prices, and when it can't find one it makes a careful estimate. Check the real fare and room before you book.
- **One traveller.** Flight costs are for one person, return.
- **Three currencies.** USD, EUR and GBP for now.
- **Answers vary.** Two runs with the same form can come back with different picks, because search results and model output change.

Ideas for later: more than one traveller, more currencies, links to the sources each price came from, and saving trips you liked.
