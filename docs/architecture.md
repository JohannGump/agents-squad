# Architecture du framework

## Principes directeurs

- **core/ ne dépend jamais de providers/** — les abstractions sont dans `core/`,
  les implémentations dans `providers/`. Seules les squads et le code applicatif
  font le lien entre les deux.
- **Les agents ne dépendent jamais de LiteLLM directement** — ils n'importent
  que `BaseLLMClient` depuis `core/models/base.py`. Le client concret est injecté.
- **LangGraph est optionnel** — le noyau tourne sans. Une squad peut être
  orchestrée avec `BaseSquad.run()` (workflow linéaire) ou avec LangGraph
  (graphe d'état). Voir `src/squads/real_estate/workflows/`.
- **MCP est optionnel** — l'abstraction `BaseMCPClient` existe dans
  `providers/mcp/` mais aucune dépendance SDK n'est requise.
- **Les providers techniques sont injectés** — scraper, LLM, mémoire, MCP :
  tout passe par le constructeur (Dependency Injection).
- **Les squads orchestrent des agents métier** — une squad crée ses agents,
  les enregistre, et définit le workflow.

---

## Concepts

### Agent

Un **Agent** est le centre d'exécution. Il reçoit une `AgentTask`, l'exécute
en utilisant un LLM, des outils, des skills et sa mémoire, et retourne un
`AgentResult`.

- Classe abstraite : `BaseAgent` dans `core/agents/base.py`
- Schémas : `AgentTask`, `AgentResult`, `AgentContext`, `AgentCapability`
- Possède exactement un `BaseLLMClient` et un `MemoryProvider`
- Possède zéro ou plusieurs `Tool` (via `ToolRegistry`)
- Possède zéro ou plusieurs `Skill` (via `SkillRegistry`)
- Ne connaît ni les autres agents, ni les squads

### Tool

Un **Tool** est une action technique concrète : scraping, API, email, lecture
de document, etc.

- Classe abstraite : `BaseTool` dans `core/tools/base.py`
- Reçoit un `dict[str, Any]` en entrée et retourne un `ToolResult`
- Enregistré dans un `ToolRegistry`
- Ne connaît pas l'agent qui l'appelle

### Skill

Une **Skill** est une logique métier réutilisable : scoring, analyse,
génération de rapport, classification, etc.

- Classe abstraite : `BaseSkill` dans `core/skills/base.py`
- Peut utiliser des `Tool`, la `Memory` et le `BaseLLMClient`
- Ne connaît pas l'agent directement
- Enregistrée dans un `SkillRegistry`

### Squad

Une **Squad** est un groupe d'agents collaborant sur un objectif commun.

- Classe abstraite : `BaseSquad` dans `core/squads/base.py`
- Possède une liste d'agents enregistrés
- Possède un état partagé (`shared_state`)
- Définit le workflow d'orchestration (méthode `run()` abstraite)
- Peut avoir une mémoire partagée entre ses agents

### Provider

Un **Provider** est une implémentation technique concrète. Il vit dans
`providers/` et implémente une abstraction de `core/`.

- `providers/llm/` → implémente `BaseLLMClient` (ex: `LiteLLMClient`)
- `providers/memory/` → implémente `MemoryProvider` (ex: `InMemoryMemoryProvider`)
- `providers/scraping/` → implémente `BaseScraperProvider`
- `providers/mcp/` → implémente `BaseMCPClient`
- `providers/vectorstores/` → futur
- `providers/databases/` → futur

### LLM Client

Abstraction du client LLM. Permet de changer de fournisseur (OpenAI,
Anthropic, Ollama, LiteLLM…) sans impacter le reste du système.

- `BaseLLMClient` dans `core/models/base.py`
- `LiteLLMClient` dans `providers/llm/litellm_client.py`
- Deux méthodes : `generate()` pour du texte, `generate_json()` pour du JSON
  typé avec validation Pydantic

### MessageBus

Système de messagerie simple pour la communication entre agents.

- `MessageBus` dans `core/messaging/bus.py`
- Messages typés : `TASK`, `RESULT`, `ERROR`, `EVENT`
- Stockage in-memory (pas de broker externe)
- Utilisable pour des architectures événementielles

### Workflow

Le workflow d'orchestration peut être :
1. **Intégré à la squad** (méthode `run()` de `BaseSquad`) — simple, pas de
   dépendance externe
2. **LangGraph** (dans `squads/<name>/workflows/`) — graphe d'état, asynchrone,
   conditionnel, optionnel

---

## Relations

```
Squad
  ├── Agent (plusieurs)
  │     ├── BaseLLMClient (1)
  │     ├── MemoryProvider (1)
  │     ├── ToolRegistry (0..* Tool)
  │     └── SkillRegistry (0..* Skill)
  │
  ├── SharedMemory (optionnel)
  └── Workflow (orchestration)
```

- `Agent` → `BaseLLMClient`, `MemoryProvider`, `ToolRegistry`, `SkillRegistry`
- `Skill` → `Tool`, `Memory`, `BaseLLMClient` (peut utiliser)
- `Squad` → `Agent` (compose), `Workflow` (compose)
- `Tool` → rien (invoqué par l'agent ou le LLM)

Aucune dépendance circulaire.
