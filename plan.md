# AI Interview / Viva Agent — Project Plan

## 1. Vision

Build an AI examiner that studies a candidate's project, resume, presentation, and supporting documents **before** the interview/viva, conducts a dynamic voice-based examination, adapts questions based on answers, challenges unsupported claims, and produces an evidence-backed evaluation.

The core product principle is:

> The AI should evaluate genuine understanding and project ownership, not merely ask a predefined list of questions.

---

## 2. Primary Use Cases

### MVP: Project Viva / Final Project Review

Inputs:
- Resume
- Project report
- Project presentation/PPT
- Assignment/project requirements
- Optional GitHub repository
- Optional architecture diagrams and documentation
- Evaluation rubric

Output:
- Live voice interview
- Dynamic follow-up questions
- Transcript
- Competency scores
- Evidence supporting each score
- Identified strengths and weaknesses
- Suspicious/unsupported claims
- Final evaluation report

### Future Modes

#### Technical Interview
Resume + job description → competency map → adaptive interview → evaluation.

#### Final Presentation Defense
Presentation → slide/claim analysis → presentation Q&A → evaluation.

#### Project Ownership Verification
Project documents + code → identify candidate-specific claims → probe implementation details → assess ownership.

---

## 3. Core Product Flow

```text
Candidate / Faculty
        |
        v
+----------------------+
| Document / Repo Input|
+----------+-----------+
           |
           v
+----------------------+
| Knowledge Ingestion  |
| Agent                |
+----------+-----------+
           |
           v
+----------------------+
| Candidate / Project  |
| Knowledge Model      |
+----------+-----------+
           |
           +-------------------+
           |                   |
           v                   v
+------------------+   +------------------+
| Interview Planner|   | Evaluation Rubric|
| Agent            |   | Agent            |
+---------+--------+   +---------+--------+
          |                      |
          +----------+-----------+
                     |
                     v
             +---------------+
             | Interviewer   |
             | Agent         |
             +-------+-------+
                     |
                     v
              Voice Interface
             STT <-> TTS
                     |
                     v
               Candidate
                     |
                     v
             Response Analysis
                     |
          +----------+----------+
          |                     |
          v                     v
   Follow-up Decision     Evidence / Scoring
          |                     |
          +----------+----------+
                     |
                     v
              Final Evaluation
```

---

# 4. Multi-Agent Architecture

The system should use specialized agents operating over shared structured state rather than a simple linear chain of LLM calls.

## 4.1 Knowledge Ingestion Agent

Responsibilities:
- Parse PDFs, PPTs, documents, and repositories.
- Extract project structure.
- Extract technical concepts.
- Extract candidate claims.
- Link claims to source evidence.
- Identify contradictions between documents.
- Build searchable knowledge.

Example claim:

```text
Claim:
Candidate implemented hybrid search.

Evidence:
- Project report, page 17
- github/retrieval/hybrid_search.py

Confidence:
High
```

The ingestion layer should preserve provenance so later questions can reference the original source.

---

## 4.2 Interview Planner Agent

Creates an interview strategy before the interview.

Example:

```text
Duration: 20 minutes

Project understanding       25%
Technical depth             30%
Problem solving             20%
Project ownership           15%
Communication               10%
```

The planner creates:
- Topics
- Competencies
- Question objectives
- Difficulty progression
- Claims to verify
- Areas of uncertainty
- Time budget

The plan should be flexible rather than a rigid question script.

---

## 4.3 Interviewer Agent

Responsible for the actual conversation.

It decides:
- What to ask
- How to phrase the question
- Whether to ask a follow-up
- Whether to challenge a claim
- Whether to move to another topic
- Whether to end the interview

Possible actions:

```text
ASK_QUESTION
FOLLOW_UP
CHALLENGE_CLAIM
REQUEST_EXAMPLE
REQUEST_EXPLANATION
MOVE_TOPIC
REVISIT_TOPIC
END_INTERVIEW
```

The interviewer should optimize for information gained per unit of interview time.

---

## 4.4 Response Analysis Agent

Runs after each candidate response.

Extract:

```text
Understanding
Specificity
Correctness
Confidence
Reasoning quality
Evidence
Contradictions
Uncertainty
New claims
```

Example:

```text
Understanding: Medium
Specificity: Low
Evidence: None
Confidence: Uncertain

Next recommendation:
Ask candidate to explain why PostgreSQL was selected over MongoDB.
```

---

## 4.5 Devil's Advocate / Challenge Agent

This agent actively searches for weak or unsupported claims.

Example:

Candidate/project claim:

> The system can support one million users.

Challenge analysis:

```text
Evidence found:
- No load test
- No capacity calculation
- No deployment architecture
- No benchmark

Risk:
Unsupported scalability claim
```

The interviewer can then ask:

> What experiment did you run to validate the one-million-user scalability claim?

This agent is especially valuable for academic viva and project-defense scenarios.

---

## 4.6 Evaluation Agent

Evaluates competency based on accumulated evidence rather than overall conversational impression.

Example:

```text
Technical Depth: 7.5/10

Evidence:
+ Correctly explained embeddings
+ Explained vector similarity
+ Explained chunking tradeoffs

Weaknesses:
- Could not explain reranking
- Could not justify embedding model selection

Confidence:
High
```

Every important score should be traceable to transcript evidence.

---

# 5. Shared Interview State

Agents should communicate through a structured state rather than passing large conversational prompts between themselves.

Example:

```json
{
  "candidate": {},
  "project": {},
  "current_topic": "RAG",
  "questions_asked": [],
  "claims_tested": [],
  "evidence": [],
  "uncertainties": [],
  "competencies": {
    "technical_depth": 0.72,
    "problem_solving": 0.61,
    "project_ownership": 0.83,
    "communication": 0.78
  },
  "time_remaining_seconds": 842,
  "next_objective": "test retrieval architecture understanding"
}
```

The state should be persisted so an interview can be resumed or audited.

---

# 6. Knowledge Model

Do not rely only on a vector database.

Create a structured project/candidate model.

```text
Candidate
├── Skills
├── Experience
├── Projects
│   └── Project
│       ├── Problem
│       ├── Requirements
│       ├── Architecture
│       ├── Technologies
│       ├── Components
│       ├── Algorithms
│       ├── Tradeoffs
│       ├── Results
│       ├── Claims
│       └── Evidence
└── Presentation
    ├── Slides
    ├── Claims
    └── Visual Elements
```

Use retrieval for source material, but maintain structured entities and relationships for reasoning.

---

# 7. Evidence and Provenance

Evidence is a first-class concept.

Every extracted fact or claim should ideally have:

```text
source
source_type
page / slide / file / code_location
text_snippet
confidence
claim_id
```

This enables:

- Auditable evaluations
- Claim verification
- Better follow-up questions
- Faculty review
- Debugging of AI decisions

---

# 8. Voice Architecture

Keep the voice layer independent from reasoning.

```text
Candidate
    |
    v
Microphone
    |
    v
STT / ASR
    |
    v
Conversation State
    |
    v
Agent System
    |
    v
Response
    |
    v
TTS
    |
    v
Candidate
```

STT is the ears.

TTS is the mouth.

The agent system is the reasoning layer.

The interface should support:
- Streaming audio
- Interruptions/barge-in
- Low latency
- Silence detection
- Conversation turn detection
- Retry handling
- Transcript timestamps

---

# 9. Adaptive Questioning

The system should not follow a static question list.

Example:

### Candidate answer

> PostgreSQL is reliable and scalable.

Response analysis:

```text
Specificity: Low
Evidence: None
Depth: Low
```

Follow-up:

> What specific requirement in your project made PostgreSQL a better choice than MongoDB?

If the candidate gives a strong answer, move on.

If the candidate reveals that another teammate made the decision, update the project ownership model.

This creates a dynamic examination rather than scripted Q&A.

---

# 10. Presentation Mode

For final presentations:

```text
PPT / PDF
   |
   v
Slide Analyzer
   |
   v
Claims + Architecture + Metrics
   |
   v
Interview Plan
   |
   v
Presentation
   |
   v
AI Q&A
   |
   v
Evaluation
```

The system should understand slide context.

Example:

> On slide 14, you show a 37% improvement. What was your baseline and how did you measure it?

This is significantly more useful than generic questions about the topic.

---

# 11. Evaluation Rubric

Initial rubric for project viva:

| Competency | Weight |
|---|---:|
| Project Understanding | 25% |
| Technical Depth | 30% |
| Problem Solving | 20% |
| Project Ownership | 15% |
| Communication | 10% |

The rubric should be configurable.

For every competency:

```text
Score
Confidence
Supporting evidence
Contradicting evidence
Unanswered questions
Reasoning
```

Avoid producing only:

> Candidate is good — 8/10.

Prefer:

```text
Technical Depth: 7.5/10

Evidence:
- Correctly explained embedding generation.
- Explained vector similarity.
- Identified chunking tradeoffs.

Weakness:
- Could not explain reranking.
- Could not justify embedding model selection.

Confidence: High
```

---

# 12. Interview State Machine

A useful high-level state machine:

```text
PREPARE
   |
   v
INTRODUCE
   |
   v
BASELINE QUESTION
   |
   v
ANALYZE RESPONSE
   |
   +---- strong ----> DEEPEN
   |
   +---- weak ------> FOLLOW_UP
   |
   +---- suspicious -> CHALLENGE
   |
   +---- unclear ---> CLARIFY
   |
   +---- sufficient -> MOVE_TOPIC
   |
   v
CHECK TIME
   |
   +---- time left --> NEXT OBJECTIVE
   |
   +---- time low ---> FINAL QUESTIONS
   |
   v
END
   |
   v
EVALUATE
```

---

# 13. MVP Scope

Do not build the complete system first.

## MVP v0.1

Support:

- PDF project report
- Resume
- Text-based project knowledge extraction
- Three agents:
  - Knowledge Agent
  - Interviewer Agent
  - Evaluator Agent
- Voice input
- Voice output
- Dynamic follow-up questions
- Transcript
- Basic evaluation report

End-to-end target:

```text
Upload PDF
    ↓
System understands project
    ↓
Start voice viva
    ↓
AI asks questions
    ↓
Candidate answers
    ↓
AI adapts
    ↓
Interview ends
    ↓
Evaluation generated
```

---

# 14. MVP v0.2

Add:

- PPT ingestion
- Claim extraction
- Evidence linking
- Response analysis agent
- Structured interview state
- Configurable rubric
- Devil's Advocate agent
- Better final report

---

# 15. MVP v0.3

Add:

- GitHub ingestion
- Code understanding
- Architecture diagram analysis
- Presentation mode
- Claim verification
- Code-specific questions
- Project ownership analysis

---

# 16. Future Product Capabilities

Potential extensions:

- University viva platform
- Hiring interview platform
- Certification exams
- Technical screening
- Internal employee assessments
- AI-powered mock interviews
- Candidate practice mode
- Faculty dashboard
- Interview analytics
- Interview replay
- Multi-language interviews

---

# 17. Suggested System Components

A possible logical architecture:

```text
Frontend
├── Candidate interview UI
├── Faculty/admin dashboard
└── Evaluation viewer

API Layer
├── Authentication
├── Project management
├── Interview management
└── Evaluation APIs

Ingestion
├── PDF parser
├── PPT parser
├── DOC parser
├── GitHub connector
└── Image/diagram analyzer

Knowledge Layer
├── Document store
├── Vector index
├── Structured project database
└── Evidence/provenance store

Agent Layer
├── Knowledge Agent
├── Interview Planner
├── Interviewer
├── Response Analyzer
├── Devil's Advocate
└── Evaluator

Voice Layer
├── STT
├── TTS
├── Streaming
├── VAD
└── Turn detection

Observability
├── Agent traces
├── Model calls
├── Latency
├── Errors
└── Evaluation metrics
```

---

# 18. Important Design Principles

## 18.1 Separate interviewer and evaluator

The interviewer decides:

> What should I ask next?

The evaluator decides:

> What does this answer demonstrate?

This reduces confirmation bias and makes evaluations more defensible.

## 18.2 Evidence over impression

Scores should be grounded in transcript/project evidence.

## 18.3 Structured state over giant prompts

Agents should communicate through explicit state and events.

## 18.4 Retrieval + structure

Use RAG for source material, but don't expect embeddings alone to represent the project.

## 18.5 Time-aware interviewing

The agent should always know:

```text
time_remaining
topics_remaining
competencies_remaining
```

The goal is to maximize useful assessment within the available time.

## 18.6 Human auditability

A faculty member or interviewer should be able to understand why the AI gave a score.

---

# 19. Example Interview

### Preparation

Project:

> AI-based crop disease detection using CNN.

Extracted claims:

```text
1. Candidate trained the CNN.
2. Dataset contained 50,000 images.
3. Model achieved 94% accuracy.
4. Data augmentation improved generalization.
```

### Question 1

> Give me a brief overview of your project and your individual contribution.

### Candidate

> I mainly worked on model training and preprocessing.

State update:

```text
Ownership:
ML pipeline = likely high
Frontend = unknown
Backend = low
```

### Question 2

> You mentioned preprocessing. What preprocessing steps did you apply and why?

### Candidate

Strong answer.

### Question 3

> You report 94% accuracy. What was your validation methodology?

Candidate struggles.

Challenge agent:

```text
Concern:
Metric claim may not be well understood.

Follow-up objective:
Test train/validation/test separation and possible leakage.
```

### Question 4

> How did you ensure that images from the same source weren't present in both training and validation sets?

Now the system is actually testing understanding.

---

# 20. Security / Privacy

Because resumes, project reports, interviews, and transcripts can contain personal information:

- Encrypt stored documents.
- Encrypt transcripts.
- Apply access control.
- Minimize retained data.
- Provide deletion controls.
- Avoid using candidate data for model training by default.
- Log access to sensitive artifacts.
- Separate tenant/customer data.
- Clearly communicate recording/transcription.
- Obtain required consent before voice recording.

---

# 21. Evaluation of the AI System

The AI itself needs evaluation.

Create a benchmark consisting of human-reviewed interviews.

Measure:

### Question quality
- Relevance
- Difficulty
- Specificity
- Coverage
- Novelty

### Follow-up quality
- Does the follow-up address the previous answer?
- Does it improve assessment?

### Evaluation quality
- Agreement with expert evaluators
- Evidence grounding
- Consistency
- Calibration

### Voice quality
- STT accuracy
- TTS latency
- Turn-taking quality
- Interruption handling

### System quality
- End-to-end latency
- Cost/interview
- Failure rate
- Agent reliability

---

# 22. Key Research Questions

Before committing to implementation, investigate:

1. How much project-specific context should be retrieved for each question?
2. How do we detect memorized vs genuinely understood answers?
3. How do we distinguish candidate contribution from team contribution?
4. How should interview difficulty adapt?
5. How do we prevent the interviewer from becoming biased by early answers?
6. How do we calibrate AI scores against human examiners?
7. How do we handle hallucinated project information?
8. How much latency is acceptable for a natural conversation?
9. How should uncertainty be represented?
10. Can the system reliably identify unsupported claims?

---

# 23. Initial Technical Direction

Keep the first implementation modular.

```text
Frontend
    |
Backend / API
    |
Interview Orchestrator
    |
+---+---+---+---+
|   |   |   |   |
K   P   I   R   E
A   A   A   A   A
```

Where:

```text
KA = Knowledge Agent
PA = Planner Agent
IA = Interviewer Agent
RA = Response Analyzer
EA = Evaluator
```

Use asynchronous events where possible:

```text
interview.started
response.received
response.analyzed
claim.detected
followup.required
question.generated
answer.scored
interview.completed
evaluation.generated
```

This will make the system easier to scale and debug.

---

# 24. Suggested Repository Structure

```text
ai-interviewer/
│
├── apps/
│   ├── web/
│   └── api/
│
├── agents/
│   ├── knowledge/
│   ├── planner/
│   ├── interviewer/
│   ├── response_analyzer/
│   ├── devil_advocate/
│   └── evaluator/
│
├── ingestion/
│   ├── pdf/
│   ├── ppt/
│   ├── docs/
│   └── github/
│
├── voice/
│   ├── stt/
│   ├── tts/
│   ├── vad/
│   └── streaming/
│
├── knowledge/
│   ├── retrieval/
│   ├── project_model/
│   └── evidence/
│
├── evaluation/
│   ├── rubrics/
│   ├── benchmarks/
│   └── metrics/
│
├── tests/
│   ├── agents/
│   ├── ingestion/
│   ├── interviews/
│   └── evaluation/
│
└── docs/
    ├── architecture.md
    ├── agent-protocol.md
    └── evaluation.md
```

---

# 25. First Milestone

The first milestone should be extremely concrete:

> **A candidate uploads one project PDF and can have a 5-minute voice viva where the AI asks project-specific questions, adapts at least once based on an answer, and produces a transcript plus evidence-backed score.**

Success criteria:

- [ ] PDF successfully ingested
- [ ] Project concepts extracted
- [ ] At least 10 useful questions generated
- [ ] Interviewer can select the next question dynamically
- [ ] Candidate can answer through voice
- [ ] STT works reliably
- [ ] TTS response feels conversational
- [ ] Follow-up question uses the previous answer
- [ ] Interview state is persisted
- [ ] Final score includes evidence
- [ ] Human can inspect why each score was assigned

---

# 26. Immediate Next Steps

### Step 1 — Define the MVP contract
Decide:
- Candidate input format
- Interview duration
- Evaluation rubric
- Output format

### Step 2 — Design the state model
Define:
- Candidate
- Project
- Claim
- Evidence
- Question
- Response
- Competency
- Score
- Interview state

### Step 3 — Build ingestion
Start with:
- PDF
- Resume
- Project report

### Step 4 — Build non-voice interview
Prove that the agentic reasoning works in text first.

### Step 5 — Add voice
Connect:
- STT
- Agent orchestration
- TTS

### Step 6 — Add adaptive questioning
Implement:
- Follow-up
- Challenge
- Topic transitions
- Time management

### Step 7 — Add evidence-backed evaluation
Every score should have supporting transcript/project evidence.

### Step 8 — Benchmark against human viva
Run the same candidate/project through:
- Human examiner
- AI examiner

Compare:
- Question quality
- Scores
- Strength/weakness identification
- Agreement
- Missing evidence

---

# 27. North Star

The ultimate system should feel less like:

> "ChatGPT asking interview questions."

And more like:

> **An examiner who studied the candidate's work, knows what the candidate claims to have done, understands the project's architecture, listens carefully to every answer, notices inconsistencies, asks intelligent follow-ups, and can explain exactly why the candidate received their evaluation.**

That distinction should guide the architecture, agent design, and evaluation strategy.
