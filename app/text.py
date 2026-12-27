"""Every word and number format of the page, in French and in English."""

CITIES = {
    "amsterdam": {"fr": "Amsterdam", "en": "Amsterdam"},
    "athens": {"fr": "Athènes", "en": "Athens"},
    "barcelona": {"fr": "Barcelone", "en": "Barcelona"},
    "berlin": {"fr": "Berlin", "en": "Berlin"},
    "lisbon": {"fr": "Lisbonne", "en": "Lisbon"},
    "london": {"fr": "Londres", "en": "London"},
    "madrid": {"fr": "Madrid", "en": "Madrid"},
    "new-york-city": {"fr": "New York", "en": "New York"},
    "paris": {"fr": "Paris", "en": "Paris"},
    "rome": {"fr": "Rome", "en": "Rome"},
}

MONTHS = {
    "fr": [
        "janv.",
        "févr.",
        "mars",
        "avr.",
        "mai",
        "juin",
        "juil.",
        "août",
        "sept.",
        "oct.",
        "nov.",
        "déc.",
    ],
    "en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
}

TEXT = {
    "fr": {
        "title": "Qui tient vraiment les Airbnb ?",
        "lead": "Dans dix grandes villes, de {low} à {high} des logements ouverts sont tenus par "
        "des hôtes qui en ont au moins 10.",
        "share_title": "La part des gros hôtes",
        "share_caption": "Part des annonces ouvertes tenues par des hôtes qui ont 10 annonces ou "
        "plus dans la ville.",
        "share_change": "En neuf mois, cette part monte d'au moins un point à {up}. "
        "Elle baisse d'autant à {down}.",
        "december": "Décembre 2025",
        "september": "Septembre 2026",
        "nights_title": "Ouverts toute l'année ?",
        "nights_caption": "Nuits encore ouvertes sur les 365 prochaines, en septembre 2026. "
        "Valeur médiane des annonces qui ont reçu un avis dans l'année.",
        "nights_change": "L'écart est le plus grand à {widest} : {single} nuits pour un hôte qui a "
        "une seule annonce, {large} pour un gros hôte.",
        "nights_narrowest": "Il est le plus faible à {city} : {single} contre {large}.",
        "nights_reversed": "Il s'inverse à {cities}.",
        "nights": "nuits",
        "city_title": "Une ville de près",
        "city": "Ville",
        "listings": "Annonces",
        "open_listings": "Annonces ouvertes",
        "share": "Tenues par de gros hôtes",
        "largest": "Plus gros hôte",
        "largest_unit": "annonces",
        "since": "{points} pt depuis déc.",
        "places_title": "Les quartiers où les gros hôtes pèsent le plus",
        "places_caption": "Part des annonces ouvertes, quartiers d'au moins 30 annonces ouvertes.",
        "place": "Quartier",
        "whole_city": "Toute la ville",
        "months_title": "Les nuits encore ouvertes, mois par mois",
        "months_caption": "Part des nuits ouvertes dans les calendriers de septembre 2026.",
        "closed_title": "Les nuits qui se sont fermées pendant l'été",
        "closed_caption": "Parmi les nuits ouvertes en juin, part de celles qui sont fermées en "
        "septembre : réservées, ou bloquées par l'hôte. La source ne fait pas la différence.",
        "groups": {"1": "1 annonce", "2 to 9": "2 à 9", "10 or more": "10 ou plus"},
        "month": "Mois",
        "figures": "Voir les chiffres",
        "method_title": "Méthode et limites",
        "method": """
- **Gros hôte :** 10 annonces ou plus dans la ville. C'est un seuil choisi pour ce projet, pas un
  statut légal. Un compte peut être une agence qui gère les logements d'autres propriétaires.
- **Annonce ouverte :** au moins une nuit disponible dans les 365 prochains jours. À Paris, une
  annonce sur trois n'en a aucune.
- **Nuit fermée :** réservée ou bloquée. Rien ici ne mesure des réservations.
- **Mars 2026 :** version incomplète à {incomplete}. Elle ne sert à aucune comparaison.
- **Septembre 2026 :** pour 2\u00a0% des annonces, surtout à Madrid et à Barcelone, la source se
  contredit : son résumé n'annonce presque aucune nuit ouverte, son calendrier en montre. Cette page
  compte toujours les nuits dans les calendriers.
- **Prix :** absents de décembre, puis relevés pour des dates de séjour différentes. Aucune
  tendance de prix n'est donc publiée.
""",
        "source": "Source : [Inside Airbnb](https://insideairbnb.com/get-the-data/), versions de "
        "décembre 2025 à septembre 2026, licence CC BY 4.0. Calculs : ce projet. "
        "Site sans lien avec Airbnb.",
    },
    "en": {
        "title": "Who really runs Airbnb?",
        "lead": "In ten large cities, {low} to {high} of the open homes are held by hosts who have "
        "at least 10 of them.",
        "share_title": "The share of large hosts",
        "share_caption": "Share of the open listings held by hosts with 10 listings or more in the "
        "city.",
        "share_change": "Over nine months, this share rises by at least one point in {up}. "
        "It falls by as much in {down}.",
        "december": "December 2025",
        "september": "September 2026",
        "nights_title": "Open all year?",
        "nights_caption": "Nights still open in the next 365, in September 2026. Median of the "
        "listings reviewed in the last year.",
        "nights_change": "The gap is widest in {widest}: {single} nights for a host with a single "
        "listing, {large} for a large host.",
        "nights_narrowest": "It is narrowest in {city}: {single} against {large}.",
        "nights_reversed": "It is reversed in {cities}.",
        "nights": "nights",
        "city_title": "One city up close",
        "city": "City",
        "listings": "Listings",
        "open_listings": "Open listings",
        "share": "Held by large hosts",
        "largest": "Largest host",
        "largest_unit": "listings",
        "since": "{points} pt since Dec",
        "places_title": "Where large hosts weigh the most",
        "places_caption": "Share of the open listings, neighbourhoods with at least 30 of them.",
        "place": "Neighbourhood",
        "whole_city": "Whole city",
        "months_title": "Nights still open, month by month",
        "months_caption": "Share of open nights in the calendars of September 2026.",
        "closed_title": "Nights that closed over the summer",
        "closed_caption": "Among the nights open in June, share of those closed in September: "
        "booked, or blocked by the host. The source does not tell which.",
        "groups": {"1": "1 listing", "2 to 9": "2 to 9", "10 or more": "10 or more"},
        "month": "Month",
        "figures": "See the figures",
        "method_title": "Method and limits",
        "method": """
- **Large host:** 10 listings or more in the city. This threshold was chosen for the project, it is
  not a legal status. An account can be an agency that manages homes for other owners.
- **Open listing:** at least one night available in the next 365 days. In Paris, one listing in
  three has none.
- **Closed night:** booked or blocked. Nothing here measures bookings.
- **March 2026:** incomplete in {incomplete}. It is not used for any comparison.
- **September 2026:** for 2% of the listings, mostly in Madrid and Barcelona, the source contradicts
  itself: its summary gives almost no open night, its calendar shows some. This page always counts
  the nights in the calendars.
- **Prices:** absent in December, then collected for different stay dates. No price trend is
  published.
""",
        "source": "Source: [Inside Airbnb](https://insideairbnb.com/get-the-data/), versions of "
        "December 2025 to September 2026, CC BY 4.0. Calculations: this project. "
        "Not affiliated with Airbnb.",
    },
}

# French puts a space before these signs: it must not break the line
for _key, _value in TEXT["fr"].items():
    if isinstance(_value, str):
        TEXT["fr"][_key] = _value.replace(" ?", "\u00a0?").replace(" :", "\u00a0:")


def number(value: float, language: str) -> str:
    text = f"{value:,.0f}"
    return text.replace(",", "\u202f") if language == "fr" else text


def percent(value: float, language: str) -> str:
    text = f"{value * 100:.0f}"
    return f"{text}\u00a0%" if language == "fr" else f"{text}%"


def points(change: float, language: str) -> str:
    text = f"{change * 100:+.1f}".replace("-", "\u2212")
    return text.replace(".", ",") if language == "fr" else text


def enumerate_names(names: list[str], language: str) -> str:
    """Paris, London and Rome"""
    if len(names) < 2:
        return "".join(names)
    return f"{', '.join(names[:-1])} {'et' if language == 'fr' else 'and'} {names[-1]}"
