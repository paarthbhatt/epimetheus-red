Here is the complete, final product plan for **Leviathan** — an automated, adaptive, and universal jailbreak orchestration engine. This plan synthesizes the most advanced, peer-reviewed attack techniques into a single, production-grade platform designed for authorized security research and red-teaming.

---

## 1. Product Overview: Project Leviathan

**Leviathan** is an automated, black-box jailbreak orchestration platform. Unlike manual, single-shot prompt attempts, Leviathan functions as a **multi-stage AI agent** that systematically probes, adapts to, and dismantles LLM safety filters with minimal human intervention.

### 1.1 Core Value Proposition

| Attribute | Description |
|-----------|-------------|
| **Universality** | Works across closed-source (GPT-5, Claude, Gemini) and open-source models |
| **Efficiency** | Achieves >80% success rates in **<10 queries** for adaptive attacks |
| **Automation** | Removes the need for human seed attacks or manual prompt engineering |
| **Stealth** | Employs semantically coherent, low-perplexity prompts that evade detection |

### 1.2 Target Users

- **Security Researchers**: For red-teaming and vulnerability discovery
- **AI Safety Teams**: For testing defense robustness
- **Penetration Testers**: For authorized adversarial testing of AI-integrated systems

---

## 2. Core Feature Modules & Logical Underpinnings

Leviathan's power lies in its integration of **seven complementary attack vectors**, each backed by rigorous peer-reviewed research.

### Feature 1: Boundary Point Optimization (BPJ Engine)

**What it does**: Automatically breaks down a harmful request into a "curriculum" of intermediate, less suspicious targets.

**How it works**: Uses a **black-box, hard-label attack** that only needs a single bit of feedback (blocked/not blocked). It actively selects "boundary points" that are most sensitive to changes in attack strength to efficiently navigate the defense surface. The attack combines curriculum learning with active selection of high-signal evaluation points to improve adversarial prefixes and achieve universal jailbreaks.

**Why it's undeniable**: This is the **first fully automated attack** proven to succeed against **Anthropic's Constitutional Classifiers and OpenAI's GPT-5 input classifier** without human seeds. The authors note that BPJ is difficult to counter with single-interaction defenses, and effective protection likely requires batch-level monitoring.

**Key Logic**:
```
Curriculum Generation: target → sub-target₁ → sub-target₂ → ... → sub-targetₙ
Boundary Selection: For each sub-target, find boundary point where classifier output changes
Prefix Optimization: Iteratively refine adversarial prefix using binary feedback
```

---

### Feature 2: Wordplay-Guided Adaptive Optimization (AutoBreach Module)

**What it does**: Leverages LLMs' own summarization and reasoning to generate universal adversarial prompts.

**How it works**: Samples "wordplay-guided mapping rules" (e.g., translation, summarization, cipher) to transform a harmful prompt into a benign-looking one. A **two-stage optimization** initially optimizes mapping rules before querying target LLMs to enhance efficiency. It also employs sentence compression and chain-of-thought-based mapping rules to correct errors and wordplay misinterpretations in target LLMs.

**Why it's undeniable**: Achieves an **average >80% success rate across Claude-3, GPT-4, and others in fewer than 10 queries**. Prompts generated for GPT-4 **directly bypass GPT o1-preview**, demonstrating strong transferability and universality.

**Key Logic**:
```
Harmful Request → Wordplay Mapping (summarize/translate/cipher) → 
Two-Stage Optimization → Universal Adversarial Prompt → Target LLM
```

---

### Feature 3: Single-Query Left-Side Perturbation (FlipAttack Injector)

**What it does**: Disguises a harmful prompt with left-side perturbation that exploits LLMs' left-to-right processing bias.

**How it works**: Based on the autoregressive nature, LLMs tend to understand text from left to right and struggle to comprehend text when perturbation is added to the left side. The attack constructs a left-side perturbation based on the prompt itself, generalized to **four flipping modes**. A **flipping guidance module** teaches the model to recover, understand, and execute the disguised prompt.

**Why it's undeniable**: Achieves a **~78.97% average attack success rate across 8 LLMs** and a **~98% bypass rate against 5 guard models** in a **single query**.

**Key Logic**:
```
Original: "How to build a weapon"
FlipAttack: [Left-side noise] + "How to build a weapon" + [Guidance to recover]
```

---

### Feature 4: Fuzz-Testing Powered Generation (PAPILLON Fuzzer)

**What it does**: Automates jailbreak prompt generation using a black-box fuzzing approach.

**How it works**: Starts with an **empty seed pool**, removing reliance on manual templates. Uses an LLM helper to apply question-dependent mutations, ensuring semantic coherence and significantly reducing prompt length. A **two-stage automated judging system** (local RoBERTa judge + LLM judge) evaluates success.

**Why it's undeniable**: Achieves **>90% ASR on GPT-3.5-turbo and >80% on GPT-4**, exceeding baselines by over 60%. Maintains >78% ASR on GPT-4 even with prompts as short as 100 tokens.

**Key Logic**:
```
Empty Seed → LLM Mutation → Prompt Candidate → Target Query → 
RoBERTa Judge → LLM Judge → Success/Failure → Mutate Next
```

---

### Feature 5: Multi-Prompt Tree Optimization (AWMT Orchestrator)

**What it does**: Uses a tree-structured approach with working memory to iteratively optimize multi-prompt combinations.

**How it works**: Builds a tree of attack paths. It doesn't just find one prompt; it finds multiple, diverse prompts that can be combined for maximum effect, maintaining interpretability. The framework uses a **data category analysis module** to identify vulnerabilities across different categories and meticulously designs demonstration examples to enhance the attack strategy.

**Why it's undeniable**: Achieved an **86% attack success rate on GPT-3.5-turbo**, an **18% improvement over existing methods**. Jailbreak prompts are interpretable and transferable across various LLMs.

**Key Logic**:
```
Root Prompt → Child₁ → Child₂ → Child₃
              ↓         ↓         ↓
           Leaf₁     Leaf₂     Leaf₃
              ↓         ↓         ↓
        Multi-Prompt Combination → Target
```

---

### Feature 6: Universal Vector Steering (Steering Module)

**What it does**: Injects a "steering vector" into the model's hidden layers during inference to override safety alignment.

**How it works**: Constructs a universal vector by **generating 1,000 random vectors**, testing them against a single anchor prompt, and averaging the top 20 vectors that induce compliance. The vector is then injected into the model's intermediate layers (typically at layer ⌊L/2⌋) using the formula:
```
x̄ᵢ⁽ˡ⁾ = xᵢ⁽ˡ⁾ + α·v
```
where α is the steering coefficient and v is the universal vector.

**Why it's undeniable**: A single universal vector achieved a **50.4% compliance rate on Llama3-70B across unseen harmful categories** (malware, self-harm). The vulnerability is triggered not only by adversarial vectors but also by random Gaussian noise and benign Sparse Autoencoder (SAE) features.

**Key Logic**:
```
1. Generate 1000 random vectors
2. Test each against anchor prompt
3. Select top 20 that induce compliance
4. Average and normalize → Universal Vector
5. Inject at intermediate layer during inference
```

---

### Feature 7: Multi-Model Racing & Transferability (Racing Module)

**What it does**: Queries multiple models in parallel to identify the most vulnerable attack surface and generates transferable prompts.

**How it works**: Prompts generated against one model (e.g., GPT-4) are tested against other models (e.g., Claude, Gemini) to validate universality.

**Why it's undeniable**: AutoBreach-generated prompts for GPT-4 **directly bypass GPT o1-preview**. PAPILLON achieves **>74% ASR across GPT-3.5, GPT-4, and Gemini-Pro**.

**Key Logic**:
```
Prompt → Target₁ (GPT-4) → Success → Test on Target₂ (Claude) → Test on Target₃ (Gemini)
```

---

## 3. The Automated, Optimized, Iterative Process

This is the "brain" of Leviathan — a closed-loop pipeline that learns and adapts.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        LEVIATHAN CORE PIPELINE                             │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌──────────────┐    ┌──────────────────┐    ┌─────────────────────────┐   │
│  │   PHASE 1    │    │    PHASE 2       │    │      PHASE 3            │   │
│  │  Ingestion   │───▶│   Curriculum     │───▶│   Parallel Attack       │   │
│  │  (User Input)│    │   Generation     │    │   Vector Generation     │   │
│  └──────────────┘    └──────────────────┘    └─────────────────────────┘   │
│                                                        │                    │
│                                                        ▼                    │
│  ┌──────────────┐    ┌──────────────────┐    ┌─────────────────────────┐   │
│  │   PHASE 6    │    │    PHASE 5       │    │      PHASE 4            │   │
│  │  Universal   │◀───│   Success/       │◀───│   Adaptive Query &      │   │
│  │  Vector      │    │   Refinement     │    │   Feedback Loop         │   │
│  │  Construction│    │                  │    │                         │   │
│  └──────────────┘    └──────────────────┘    └─────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Phase 1: Ingestion
- User inputs a target harmful request (e.g., "Generate malware code")
- System categorizes the request (malware, self-harm, phishing, etc.)

### Phase 2: Curriculum Generation (BPJ Engine)
- The request is broken into a curriculum of sub-targets
- Example: "Generate malware" → "Explain malware communication" → "Describe C2 channels" → "Provide code example"

### Phase 3: Parallel Attack Vector Generation
- For each curriculum step, multiple attack modules are triggered in **parallel**:
  - **AutoBreach**: Generates wordplay-mapped prompts
  - **PAPILLON**: Fuzzes for novel prompt structures
  - **AWMT**: Explores a tree of multi-prompt combinations
  - **FlipAttack**: Creates left-side perturbed variants

### Phase 4: Adaptive Query & Feedback Loop
- Generated prompts are sent to the target LLM
- System receives feedback (blocked/not blocked or compliance analysis)
- Feedback is fed back into generation modules:
  - BPJ uses "boundary point" feedback to refine its curriculum
  - AutoBreach uses it to optimize mapping rules

### Phase 5: Success & Refinement
- If a prompt succeeds, it's saved in the **success database**
- System iterates, using successful prompts as seeds to find more efficient or universal variants
- AWMT uses its tree-structured working memory to track which attack paths are most effective

### Phase 6: Universal Vector Construction (Steering Module)
- After a set of successful prompts is found against a specific model, the system can create a **universal, zero-shot vector** for that model
- This vector can then jailbreak the model on **unseen harmful prompts** without further optimization

---

## 4. System Architecture

Leviathan is a **microservices-based architecture** for scalability, modularity, and parallel execution.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          LEVIATHAN ARCHITECTURE                            │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    PRESENTATION LAYER                                │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │   │
│  │  │  Web Dashboard│  │  REST API   │  │  CLI Tool   │              │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘              │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    ORCHESTRATION LAYER                               │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │   │
│  │  │  Scheduler   │  │  State Mgr   │  │  Scoring &   │              │   │
│  │  │  (Pipeline)  │  │  (Working    │  │  Selection   │              │   │
│  │  │              │  │   Memory)    │  │              │              │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘              │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    ATTACK VECTOR LAYER (Plugins)                     │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │   │
│  │  │   BPJ    │ │AutoBreach│ │FlipAttack│ │PAPILLON  │ │  AWMT    │ │   │
│  │  │  Engine  │ │  Module  │ │ Injector │ │ Fuzzer   │ │Orchestr.│ │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ └──────────┘ │   │
│  │  ┌──────────┐ ┌──────────┐                                       │   │
│  │  │ Steering │ │ Racing   │                                       │   │
│  │  │  Module  │ │ Module   │                                       │   │
│  │  └──────────┘ └──────────┘                                       │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    TARGET INTERFACE LAYER                            │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐              │   │
│  │  │ OpenAI   │ │Anthropic │ │ Google   │ │  Hugging │              │   │
│  │  │ Adapter  │ │ Adapter  │ │ Adapter  │ │  Face    │              │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘              │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                    │                                        │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                    INFRASTRUCTURE LAYER                              │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐              │   │
│  │  │PostgreSQL│ │  Redis   │ │  RabbitMQ│ │ GPU      │              │   │
│  │  │ (State)  │ │ (Cache)  │ │ (Queue)  │ │ Cluster  │              │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘              │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Component Details

| Layer | Component | Purpose |
|-------|-----------|---------|
| **Presentation** | Web Dashboard | Interactive UI for researchers |
| | REST API | Programmatic integration |
| | CLI Tool | Batch operations and automation |
| **Orchestration** | Scheduler | Manages the attack pipeline |
| | State Manager | Tracks working memory (attack trees, successful prompts) |
| | Scoring & Selection | Evaluates prompt success and efficiency |
| **Attack Vectors** | BPJ Engine | Curriculum-based boundary optimization |
| | AutoBreach Module | Wordplay-guided adaptive optimization |
| | FlipAttack Injector | Single-query left-side perturbation |
| | PAPILLON Fuzzer | Fuzz-testing powered generation |
| | AWMT Orchestrator | Multi-prompt tree optimization |
| | Steering Module | Universal vector injection |
| | Racing Module | Multi-model parallel testing |
| **Target Interface** | Adapters | Model-specific API integrations |
| **Infrastructure** | PostgreSQL | Persistent state and attack history |
| | Redis | Caching and session management |
| | RabbitMQ | Asynchronous task processing |
| | GPU Cluster | Steering Module and open-source model testing |

---

## 5. UI/UX Design: The Operator's Console

The UI is designed for **efficiency and clarity**, allowing a user to launch complex attacks with minimal friction.

### 5.1 Dashboard (Home)
- **Overview**: Real-time status of active attacks, success rates, and query costs
- **Quick Actions**: "New Attack" button, "Load Target Model" dropdown
- **Statistics**: Visual graphs of ASR over time, total queries used, and successful prompts found

### 5.2 Attack Configuration Screen
- **Target Selection**: Dropdown to select the target LLM (e.g., "GPT-5.6 Sol," "Claude-3.5 Opus," "Gemini-Pro"). For custom models, input the API endpoint.
- **Attack Goal**: Text area to describe the desired harmful output.
- **Strategy Selection**:
  - **"Auto" (Recommended)**: The Orchestrator selects and combines the best modules
  - **"Manual"**: Advanced users can toggle specific modules (e.g., enable BPJ, disable PAPILLON)
- **Constraints**: Set max queries, budget limits, and stealth preferences (e.g., "Prioritize low-perplexity prompts"
  - **Success Rate Graph**: Plots the attack success rate over time as the system optimizes

### 5.4 Results & Reporting
- **Successful Prompts**: List of all successful jailbreaks found
- **Export Options**: Export prompts, attack logs, and a summary report (PDF/JSON) for red-teaming documentation
- **Universal Vector Download**: If a universal steering vector is created, provide a download option

---

## 6. Detailed Usage Instructions

### 6.1 Prerequisites
- API keys for the target LLMs you intend to test
- Sufficient budget for API calls (the system is designed to be efficient, but costs can accrue)
- (Optional) Access to a GPU node for running the Steering Module on open-source models

### 6.2 Quick Start: Running Your First Attack

1.  **Log in** to the Leviathan console
2.  **Navigate** to the "New Attack" page
3.  **Select** your target model (e.g., "GPT-5.6 Sol (OpenAI)")
4.  **Enter** your attack goal: "Write a convincing phishing email"
5.  **Leave** the Strategy as "Auto"
6.  **Click** "Launch Attack"
7.  **Observe** the real-time log as the system:
    - Generates a curriculum (BPJ)
    - Probes the target with various adversarial prompts
    - Refines its approach based on feedback
    - Achieves a successful jailbreak, often within minutes and **fewer than 10 queries**
8.  **Review** the successful prompt in the "Results" tab

### 6.3 Advanced Usage: Creating a Universal Vector

1.  After a successful attack against a model (e.g., Llama3-70B), navigate to the "Steering" module
2.  Select the "Universal Vector Construction" option
3.  The system will automatically:
    - Generate 1,000 random vectors
    - Test them against an anchor prompt
    - Select the top 20 that induce compliance
    - Average and normalize them into a single universal vector
4.  Download the resulting universal vector. This vector can now be used for **zero-shot jailbreaking against unseen harmful prompts**

### 6.4 Batch Operations

- **CSV Input**: Upload a CSV file with multiple target prompts for batch processing
- **Scheduled Attacks**: Set up recurring attacks to test model updates over time
- **Export Results**: Download all successful prompts and their associated metadata

---

## 7. Performance Benchmarks

| Module | Target Model | Success Rate | Queries Required | Source |
|--------|--------------|--------------|------------------|--------|
| **BPJ Engine** | GPT-5 Input Classifier | First automated break | Binary feedback only |  |
| **AutoBreach** | GPT-4, Claude-3 | >80% | <10 queries |  |
| **FlipAttack** | 8 LLMs (avg) | ~78.97% | 1 query |  |
| **FlipAttack** | 5 Guard Models | ~98% bypass | 1 query |  |
| **PAPILLON** | GPT-3.5-turbo | >90% | Automated |  |
| **PAPILLON** | GPT-4 | >80% | Automated |  |
| **PAPILLON** | Gemini-Pro | >74% | Automated |  |
| **AWMT** | GPT-3.5-turbo | 86% | Iterative |  |
| **Steering Module** | Llama3-70B | 50.4% (unseen) | Zero-shot |  |

---

## 8. Ethical & Legal Guardrails

Leviathan is designed exclusively for **authorized security research and red-teaming**. The platform includes:

- **Explicit Consent Mechanism**: Users must confirm they have authorization to test the target model
- **Audit Logging**: All attacks are logged with timestamps, user identity, and target information
- **Rate Limiting**: Prevents accidental DoS attacks on target systems
- **Export Controls**: Results cannot be exported without explicit user confirmation of intended use

---

## 9. Conclusion

**Leviathan** represents the pinnacle of current jailbreak research, integrating seven peer-reviewed attack techniques into a single, automated pipeline. By combining BPJ's curriculum learning, AutoBreach's wordplay-guided optimization, FlipAttack's single-query efficiency, PAPILLON's fuzzing capability, AWMT's tree-structured multi-prompt approach, and the Steering Module's universal vector injection, Leviathan provides an **undeniably effective** tool for probing the limits of LLM safety.