# ADR 0001 : Architecture du framework agents

## Statut

Accepté

## Contexte

Nous construisons un framework Python de squads d'agents IA réutilisables.
Le framework doit permettre de composer des agents, outils, skills et mémoires
de façon modulaire, testable et extensible.

## Décisions architecturales

### 1. Agent

**Responsabilité :** Un Agent est le centre d'exécution. Il reçoit une tâche,
l'exécute en utilisant un modèle LLM, des outils, des skills, et sa mémoire,
et retourne un résultat.

**Règles :**
- Possède exactement un `BaseLLMClient` (le LLM qu'il utilise)
- Possède zéro ou plusieurs `Tool`
- Possède zéro ou plusieurs `Skill`
- Possède exactement une `Memory` (au moins court-terme)
- Ne connaît pas les autres agents
- Ne connaît pas les squads
- Est agnostique du framework d'orchestration (LangGraph, etc.)
- Dépend uniquement de `BaseLLMClient`, jamais d'un client concret (`LiteLLMClient`, etc.)

### 2. Tool

**Responsabilité :** Un Tool est une action technique concrète et exécutable :
appel API, scraping, envoi d'email, lecture de fichier, calcul, etc.

**Règles :**
- Est invoqué par l'Agent (via le LLM ou directement)
- Ne connaît pas l'Agent qui l'appelle
- Ne connaît pas les Skills
- N'a pas accès à la mémoire
- Possède un nom unique et une description (pour le LLM)
- Lève des exceptions documentées en cas d'échec
- Est enregistré dans un `ToolRegistry`

### 3. Skill

**Responsabilité :** Un Skill est une logique métier réutilisable qui peut
impliquer plusieurs étapes : analyse, scoring, enrichissement, génération de
rapport, etc.

**Règles :**
- Peut utiliser des `Tool`
- Peut utiliser la `Memory`
- Peut utiliser le `BaseLLMClient` de l'Agent
- Ne connaît pas l'Agent directement
- Est enregistré dans un `SkillRegistry`
- Retourne un résultat structuré (Pydantic)

### 4. LLM Client

**Responsabilité :** Abstraction du client LLM. Permet de changer de
modèle/gateway (OpenAI, Anthropic, Ollama, LiteLLM, etc.) sans impacter
le reste du système.

**Règles :**
- Implémente une interface `BaseLLMClient` dans `core/models/base.py`
- `LiteLLMClient` est l'implémentation par défaut dans `providers/llm/`
- Supporte le mode asynchrone
- Supporte le streaming
- Gère le cycle de vie des conversations (messages)

### 5. Memory

**Responsabilité :** Stocke et restitue l'historique des interactions de
l'Agent.

**Règles :**
- `ShortTermMemory` : conserve le contexte de la session en cours
- `LongTermMemory` : persiste les informations entre sessions
- `VectorMemory` : recherche sémantique (ajout ultérieur)
- L'Agent possède exactement une mémoire (injectée)
- La mémoire peut être partagée entre agents (via la squad)

### 6. Squad

**Responsabilité :** Groupe d'agents collaborant sur un objectif commun.
Définit le graphe de communication et l'ordre d'exécution.

**Règles :**
- Possède une liste d'Agents
- Possède un `Workflow` interne (ordonnancement)
- Possède ses propres `Tool` et `Skill` transverses
- Est le point d'entrée pour l'exécution d'une mission
- Peut partager une mémoire commune entre ses agents
- Ne dépend PAS de LangGraph (workflow fait maison ou future intégration)

## Dépendances autorisées

| Dépendance | Usage | Alternative possible |
|---|---|---|
| `pydantic>=2.0` | Validation, settings, schemas | — (imposé) |
| `litellm` | Client/gateway LLM | Tout client implémentant `BaseLLMClient` |
| `httpx` | Appels HTTP dans les Tools | `aiohttp` |
| `injector` | Dependency Injection | `fast_depends`, `dependency-injector` |

## Dépendances interdites

| Dépendance | Raison |
|---|---|
| `langchain` | Verrouillage sur un écosystème ; préférer LiteLLM + implémentation maison |
| `langgraph` | Ajout ultérieur uniquement, jamais comme dépendance obligatoire |
| `django` / `flask` | Web framework, hors scope du noyau |
| `numpy` / `pandas` | Trop lourds pour le noyau ; optionnels dans les skills |

## Relations (dépendances entre couches)

```
Squad
  ├── Agent (plusieurs)
  │     ├── BaseLLMClient (1)
  │     ├── Memory (1)
  │     ├── ToolRegistry (0..* Tool)
  │     └── SkillRegistry (0..* Skill)
  │
  ├── SharedMemory (optionnel)
  └── Workflow (orchestration des agents)
```

- `Agent` → `BaseLLMClient` (dépend)
- `Agent` → `Memory` (dépend)
- `Agent` → `ToolRegistry` → `Tool` (dépend)
- `Agent` → `SkillRegistry` → `Skill` (dépend)
- `Skill` → `Tool`, `Memory`, `BaseLLMClient` (peut utiliser)
- `Squad` → `Agent` (compose)
- `Squad` → `Workflow` (compose)

Aucune dépendance circulaire autorisée.

## Conséquences

1. Chaque composant est testable isolément (injection de dépendances)
2. Le noyau reste léger : on peut remplacer LiteLLM, le type de mémoire,
   ou ajouter un orchestrateur sans tout casser
3. Les squads concrètes (ex: `squads/real_estate/`) ne dépendent que des
   interfaces du noyau
4. LangGraph reste une option future, pas une dette technique immédiate
