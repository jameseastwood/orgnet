# orgnet — Design document

## 1. Purpose

How much resilience, communication efficiency, and decision-making capacity
can an organization achieve for a given investment in interpersonal
relationships?

orgnet is a Python library for designing organizations around groups of
three people and comparing those designs with existing reporting structures.
A manager who connects an entire team may become a single point of failure.
Adding relationships can provide alternate routes, but each relationship
takes time to maintain. The library makes that trade-off measurable before
a reorganization.

A planner should be able to import a reporting chart, construct a proposal
for the same people, and ask what happens when a key person is unavailable.
Can people still reach each other? Which groups can still authorize work?
Who carries the extra traffic, and how many relationships must they maintain?

The library supports three tasks.

- **Construction** records people, triads, decision rules, and formal
  reporting relationships. Authors specify local arrangements. The larger
  topology emerges from those choices.
- **Analysis** compares structures under the same assumptions and failures.
  It reports trade-offs without ranking organizational designs.
- **Routing** recommends paths for a particular request given the current
  map, availability, and objective. A recommended route depends on the
  accuracy of the chart and the caller's assumptions.

Inputs describe formal organizational arrangements. A chart alone cannot
establish willingness to help, observed communication frequency, actual
elapsed time, or the likelihood that members agree. v1 uses structural
measures and explicit simulation assumptions. Survey and communication
metadata ingestion are outside the product scope.

## 2. Decisions for v1

| Question | Decision | Consequence |
|---|---|---|
| Who leads a triad? | Members are peers by default. A lead is optional. | Coordination, delegation, decision authority, and supervision can belong to different people. |
| How do we import a hierarchy? | Preserve reporting relationships exactly. | Existing charts serve as baselines without inventing triads or voting rules. |
| What establishes validity? | Begin with small, predictable graphs, then run controlled simulations. | Real-world claims require later empirical validation. |
| What does a route cost? | Default to one unit per handoff. Accept explicit costs, capacities, and availability separately. | Fewest hops is the baseline. Throughput requires a capacity model. |

## 3. Data model

Use NetworkX for graph algorithms. Keep authored records as the source of
truth and derive graph views from them. A triad is an explicit group with a
purpose and a decision rule. Three pairwise connections alone cannot
establish that a group has decision authority.

The following schema is illustrative. IDs are stable strings. People and
triads have separate ID namespaces.

```text
Person
  id
  title?
  attributes = {}

Triad
  id
  members                 exactly three distinct person IDs
  scope?                  domain of responsibility
  lead?                   member who coordinates the group
  decision_rule           majority (default), consensus, or lead_decides

Delegation
  from_triad
  to_triad
  delegate                member representing the first group in the second

ReportingLine
  report
  manager

OrgNetwork
  people                  keyed by person ID
  triads                  keyed by triad ID
  delegations
  reporting_lines
```

A lead coordinates work. A delegate represents one group in another.
A manager supervises a report. Naming someone as lead grants decision
authority only under `lead_decides`. No role automatically creates another.
For example, a lead can join a coordinating triad as a delegate while a
different person manages the team's members.

### 3.1 Validation and overlap

Reject duplicate IDs within a namespace, unknown references, repeated
members, self-reporting, leads outside their triad, and `lead_decides`
without a lead. A delegation must name two distinct triads and a person
who belongs to both. Membership in multiple groups is allowed. Report
membership burden so callers can apply their own limits.

Derive each `Link` from the intersection of two triads' member sets. Store
the shared IDs on the derived link. One shared member is a possible point
of failure. Two provide an alternative locally. Three indicate identical
membership, which can be intentional for different scopes. An empty
intersection produces no link. Explicit delegations carry direction and
purpose independently of overlap.

A shared person has one identity across the organization. Removing that
person from a scenario affects every membership and reporting line at once.
Keep the original triads intact so failures cannot silently lower quorum.

### 3.2 Decision availability

Evaluate each rule against the original three seats and the set of
available people. Assume available members can participate for this test.

| Rule | Minimum condition for a decision to be possible |
|---|---|
| `majority` | At least two members are available to supply two affirmative votes. |
| `consensus` | All three members are available to agree. |
| `lead_decides` | The designated lead is available. |

Report whether the group **could** authorize a decision. Agreement,
response times, replacements, and sequences of approvals require additional
assumptions. Track loss of a coordinator separately from loss of decision
authority. A majority triad can lose its lead and retain quorum.

## 4. Four graph views

| API | NetworkX representation | Questions |
|---|---|---|
| `membership_graph()` | Bipartite graph of people and triads, with one edge per membership | Who participates where? How many groups depend on each person? |
| `communication_graph()` | Undirected graph of people with one edge per permitted pair | Who can relay a message? Which people are essential to reachability? |
| `triad_graph()` | Undirected graph of triads with shared member IDs on each edge | How are groups connected? Where does overlap concentrate? |
| `authority_graph()` | Directed graph of people with explicit report → manager edges | Who reports to whom? Which escalation paths exist? |

Include isolated people in person-level views. Use distinct node types for
people and groups in the membership graph. Rebuild or invalidate derived
views when authored records change.

The default communication model permits two-way handoffs between members
of a triad and between a manager and a direct report. This is an explicit
modeling assumption. Allow callers to select either source or their union
and record the choice in every comparison. Preserve the supporting triad
IDs and reporting lines on each pair. Multiple reasons to communicate
create one relationship and do not automatically multiply capacity.
Directed escalation queries use the authority graph.

### 4.1 Worked example

```text
T1 = {Alice, Bob, Carol}
T2 = {Carol, David, Eve}
T3 = {Eve, Frank, Grace}

T1 ── Carol ── T2 ── Eve ── T3     (edge labels name shared people)
```

With no reporting lines, the membership graph has nine memberships, the
communication graph has nine unique relationships, and the authority
graph has no edges. The triad graph is a chain. Alice can reach Grace in
three handoffs via Carol and Eve.

If Carol is unavailable, Alice and Bob lose contact with the other four
survivors. Eight previously reachable pairs become unreachable. All three
triads still have majority quorum. If Carol instead holds sole decision
authority in T2, that group loses decision capability under the same
failure. This example is a regression test for separating connectivity
from governance.

## 5. Construction, import, and export

Author triads directly in Python or load the complete model from JSON.
Use a versioned JSON format that round-trips people, attributes, triads,
scopes, rules, delegations, and reporting lines. Regenerate derived views
after loading.

For existing charts, accept a CSV with `report_id,manager_id`. A blank
manager records a person without a listed supervisor. Include people who
appear only as managers. Preserve multiple reporting lines and flag cycles
or multiple managers when checking whether a tree export is possible.

A manager with five reports yields five reporting edges. The chart supplies
no evidence for choosing pairs of reports to form decision groups. Users
can author triads separately when they know the actual arrangements.

- Export reporting CSV from explicit reporting lines only. Explain that
  the file omits group membership and decision rules.
- Export a management tree only when the reporting graph forms a rooted
  tree covering everyone. Otherwise return a diagnostic and offer full
  JSON or DOT for a named view. Never invent a manager for a flat group.
- Export DOT for external rendering. An interactive editor is out of scope.

## 6. Analysis and failure scenarios

### 6.1 Baseline measures

Report the graph view, population, component sizes, reachable fraction of
unordered person pairs, and mean and maximum shortest distance among
reachable pairs. Report disconnected pairs separately so fragmentation
cannot masquerade as shorter routes. Use hops as a distance measure.
Elapsed time requires a timing model.

Report the number of unique communication relationships, degree per person,
and memberships per person. Include maxima and distributions because a low
average can hide a heavily burdened coordinator. These counts approximate
maintenance burden. They do not measure hours spent maintaining ties.

Report eligible and total triads by decision rule. Where no decision groups
are defined, mark decision metrics as **not applicable**. A hierarchy with
no recorded voting rules supplies no basis for estimating quorum.

### 6.2 Fragility

Use the consequences of removal as the primary measure of dependence on a
person. For each scenario, compare the surviving people in the original
graph with those same people after removal. Original paths may pass through
people who later become unavailable.

1. Disable unavailable people and their incident communication edges.
   Recompute active overlaps from surviving shared members.
2. Count newly disconnected pairs and report surviving component sizes.
   Compare distances only for pairs reachable both before and after.
3. Report groups losing a lead, a delegate, or the ability to decide.
   Identify the affected scopes.
4. When a workload and capacities are supplied, recompute delivered
   traffic and relay loads.

Use articulation points and connectivity as diagnostics. A single shared
member may have a bypass through another group. Conversely, several
apparently separate group links may all depend on the same person. Verify
individual impact on the person-level graph.

Burt's constraint can supplement the report as a measure of local contact
redundancy and brokerage. It cannot by itself quantify the consequences
of losing a person. Signed balance and reciprocated social ties require
evidence beyond the formal chart.

### 6.3 Comparing designs

The intended API looks like this. Names illustrate the contract.

```python
current = OrgNetwork.from_reporting_csv("current.csv")
proposed = OrgNetwork.from_triads(triads)

report = compare(
    current,
    proposed,
    scenarios=[
        baseline(),
        remove_people({"Carol"}),
        random_absence(rate=0.10, trials=100, seed=42),
    ],
)
```

Match people by ID and flag population differences before comparison.
Reuse each sampled absence set across designs. For targeted failures,
distinguish removing the same person everywhere from removing each
design's highest-impact person. State the ranking metric and tie policy.
Record scenario settings, graph assumptions, and variation across trials.

## 7. Routing and capacity experiments

| Input | Meaning | Default |
|---|---|---|
| Hops | Number of handoffs | One per traversed edge |
| Cost | Additive expense of each handoff | One per edge |
| Capacity | Traffic a person or connection can carry per interval | Required assumptions for flow experiments |
| Availability | Whether a person or connection can participate | Available |

Start with shortest paths on the active communication graph. Support
excluded people and caller-supplied nonnegative edge costs. Return the
path, hop count, and total cost, or explain why no route exists. Keep
authority-only escalation separate. Record the chart version or snapshot
used for the recommendation so callers can assess its currency.

For resilience, count internally node-disjoint routes as well as
edge-disjoint routes. Two paths using different edges may still depend on
one relay. For capacity experiments, model a person's relay budget by
splitting the person into an input and output node connected by a
capacity-limited edge. Specify whether endpoints consume capacity and
whether opposite directions share an edge budget.

Pairwise maximum flow measures what a single demand could achieve in
isolation. For simultaneous demands, apply one shared budget per resource
across all routes. Compare shortest-path forwarding with a documented
load-aware allocation policy under the same demand matrix. Record demand
order, tie-breaking, and whether traffic can split. Report delivered and
unmet demand, peak relay utilization, and distribution of relay load.
Do not sum independent pairwise maxima as an estimate of total throughput.

## 8. Validation and research plan

### 8.1 Predictable fixtures

| Fixture | Expected result under the default communication model |
|---|---|
| Reporting star with at least two leaves | Removing the manager isolates every leaf. |
| Reporting chain | Every internal person is an articulation point. |
| Complete communication graph of at least three people | Any single removal leaves the survivors connected. |
| Two triads sharing one person | Removing that person separates the two remaining pairs. |
| Two triads sharing two people | Removing either shared person preserves connectivity. Removing both breaks majority quorum in both groups. |
| Ring of four triads with distinct single-person joints and no other overlaps | Removing one joint leaves a route around the ring. |
| Three triads sharing only the same one person | The triad graph is complete, yet removing that person separates all three groups. |

Also test the worked example, role validation, disconnected inputs, JSON
round trips, CSV imports with arbitrary spans of control, and refusal of
invalid tree exports. Test that changing a lead alone leaves communication
paths unchanged and that a relay budget limits traffic across all its ties.

### 8.2 Controlled comparisons

Test whether overlapping triads can sustain more traffic and preserve more
reachable pairs under failure for a given relationship budget. Treat
decision availability as a separate outcome wherever rules are specified.

A tree of 101 people has 100 relationships. A chain of 50 triads in which
each new triad shares one person with its predecessor and adds two new
people has 101 people and 150 relationships. Comparing these directly
measures the effect of the whole redesign, including 50 extra ties.

Run two complementary comparisons.

- **Practical baseline.** Compare a hierarchy and proposed designs at equal
  population. Show gains and losses alongside the extra relationships and
  maximum individual burden.
- **Equal-budget controls.** Compare the triad designs with connected
  graphs generated without a triad requirement at equal population and
  edge count. Where feasible, also match degree distributions. Incidental
  triangles in a control confer no voting authority.

Vary size, overlap patterns, random absences, targeted removals, and
traffic concentration. Hold workloads, capacity assumptions, and routing
policies fixed when testing structure. Hold structure fixed when testing
routing policies. Publish cases where extra links provide little benefit
as well as cases where they help. No topology is presumed superior.

### 8.3 Empirical validation

Use real charts later to check whether the model represents actual formal
arrangements. Testing predictions about delays, bottlenecks, or decisions
also requires independent observations of those outcomes. Until then,
describe results as structural properties or conditional simulations.

## 9. Implementation order

1. People, triads, reporting lines, delegation, validation, and decision rules.
2. Four derived NetworkX views and overlap tests.
3. Construction, lossless JSON round trips, and view-specific exports.
4. Reporting CSV import and hierarchy fixtures.
5. Reachability, shortest paths, relationship burden, and removal impact.
6. Decision availability under failures and the worked regression example.
7. Reproducible comparisons across designs and scenarios.
8. Capacity-constrained routing experiments with shared relay budgets.

Defer automatic topology classification, signed relationships, multi-stage
decision propagation, time-varying organizations, and automated design
optimization. The first useful release should let a planner compare two
structures and explain exactly who loses contact or decision authority
when a particular person is absent.
