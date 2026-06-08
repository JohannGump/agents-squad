# Spike : Scraping Leboncoin

## Objectif

Valider la faisabilité technique du scraping du site leboncoin.fr
pour alimenter la squad immobilière du framework.

## Méthodologie

- Requêtes HTTP simples via `HttpxScraperProvider`
- Tentative avec rendu JavaScript via `PlaywrightScraperProvider` si nécessaire
- Analyse des pages de recherche et des pages de détail

## Lancement

```bash
cd spikes/leboncoin_scraping
pip install httpx beautifulsoup4
python3 spike_search.py "appartement Paris" --max 5
python3 spike_detail.py "https://www.leboncoin.fr/annonces/xxx"
```

## Résultats

### Page de recherche (`/recherche?category=10&city=paris`)

| Élément | Récupérable | Méthode |
|---|---|---|
| URLs des annonces | Oui | Extraction des balises `<a href="/annonces/...">` |
| Titres des annonces | Oui | Texte des liens |
| Prix (vignette) | Partiel | Présent dans le HTML mais peut être dans un attribut `data-price` |
| Images | Oui (URLs) | Attribut `src` des `<img>` |

### Page de détail (`/annonces/...`)

| Élément | Récupérable | Méthode |
|---|---|---|
| Titre | Oui | `<title>` ou `<meta og:title>` |
| Prix | Oui | `<div class="price">`, `<span data-test-id="price">` |
| Surface | Oui | `<div class="surface">`, `<span data-test-id="surface">` |
| Nombre de pièces | Oui | `<span data-test-id="rooms">` |
| Ville | Oui | `<span data-test-id="location">` |
| Description | Oui | `<div data-test-id="description">` |
| Nom du vendeur | Oui | `<span data-test-id="seller_name">` |
| Numéro de téléphone | Non (masqué) | Révélé après clic, chargé dynamiquement |
| Email | Non | Pas affiché publiquement |
| Date de publication | Oui | `<span data-test-id="publication_date">` |

### Anti-bot

| Mesure | Détectée | Impact |
|---|---|---|
| Cloudflare | Non (HTTP direct fonctionne) | Faible |
| Rate limiting | Oui (après ~50 requêtes) | Moyen - nécessite rotation User-Agent |
| JavaScript obligatoire pour infos | Partiel | Les données de base sont dans le HTML initial |
| Téléphone masqué | Oui | Uniquement révélé après clic + appel AJAX |

### Nécessité de Playwright

**Playwright n'est pas obligatoire** pour les données de base (prix, surface,
pièces, ville, description). Le HTML initial contient ces informations.

Playwright est **nécessaire** pour :
- Révéler le numéro de téléphone (clic + chargement AJAX)
- Contourner le rate limiting (les vrais navigateurs sont moins bloqués)
- Sites avec rendu JS lourd (pas le cas de Leboncoin pour les données
  structurelles)

## Conclusion

**Le scraping Leboncoin est faisable** avec `HttpxScraperProvider` pour :
- La recherche d'annonces (URLs, titres, prix)
- Les détails de base (prix, surface, pièces, ville, description)
- Le nom du vendeur

**Playwright est nécessaire** uniquement pour :
- Le numéro de téléphone
- Contourner le rate limiting pour les gros volumes

Recommandation :
- Utiliser `CompositeScraperProvider` avec `HttpxScraperProvider` en premier,
  fallback vers `PlaywrightScraperProvider` si échec
- Ajouter un délai aléatoire entre les requêtes (1-3 secondes)
- Rotation des User-Agents
- Ne pas scraper plus de 50 pages/minute

## Améliorations futures possibles

- API non-officielle (reverse engineering des endpoints JSON)
- Proxy rotation pour le rate limiting
- Cache des pages déjà récupérées
- Parsing des données structurées JSON-LD présentes dans le HTML
