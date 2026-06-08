# Agent Workflow Framework

Framework Python modulaire pour construire des **squads d'agents IA réutilisables**.
Pyramidé en trois couches : abstractions (`core/`), providers techniques (`providers/`),
squads métier (`squads/`).

## Démarrer

```bash
python3 -m venv venv && source venv/bin/activate
pip install -e ".[dev]"         # dev (pytest)
pip install -e ".[litellm]"     # avec LiteLLM
pip install -e ".[all]"         # tout
```

## Lancer la démo

```bash
PYTHONPATH=src python3 -m src.main
```

Affiche un rapport immobilier Markdown généré à partir de données fictives
( aucun appel réseau, aucune clé API ).

## Lancer les tests

```bash
PYTHONPATH=src python3 -m pytest tests/ -v --asyncio-mode=auto
```

## Ajouter une nouvelle squad

1. Créer `src/squads/<name>/schemas.py` — modèles Pydantic métier.
2. Créer `src/squads/<name>/agents/` — agents héritant de `BaseAgent`.
3. Créer `src/squads/<name>/tools/` — outils héritant de `BaseTool`.
4. Créer `src/squads/<name>/squad.py` — squad héritant de `BaseSquad`.
5. Ajouter des tests dans `tests/`.

Chaque agent reçoit ses dépendances par injection ; aucun provider concret
n'est importé dans les agents.

## Architecture

```
src/
├── core/           # Abstractions (agents, tools, skills, memory, models, messaging, squads)
├── providers/      # Implémentations techniques (llm, memory, scraping, mcp, …)
├── squads/         # Squads métier (real_estate, …)
├── config/         # Configuration
tests/              # Tests
docs/               # ADRs, architecture
```

## Principes

- **Clean Architecture** — dépendances dirigées vers l'intérieur
- **SOLID** — chaque module a une responsabilité unique
- **Async-first** — toutes les opérations I/O sont asynchrones
- **Pydantic v2** — validation et typage partout
- **Dependency Injection** — composants faiblement couplés
- **Zéro dépendance métier** — `core/` n'impose ni LangChain, ni LangGraph, ni aucun provider
